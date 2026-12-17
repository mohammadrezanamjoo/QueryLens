import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import sqlglot
from sqlglot import exp
from cryptography.fernet import Fernet
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool

DATA = Path(os.getenv('QUERYLENS_DATA', './data'))
DATA.mkdir(parents=True, exist_ok=True)
key_path = DATA / 'secret.key'
if not key_path.exists():
    fd = os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(Fernet.generate_key())
cipher = Fernet(key_path.read_bytes())

@contextmanager
def db():
    conn = sqlite3.connect(DATA / 'querylens.db')
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

with db() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS connections (id TEXT PRIMARY KEY, name TEXT, secret BLOB);
    CREATE TABLE IF NOT EXISTS history (id TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP, result TEXT);''')

app = FastAPI(title='QueryLens', version='0.1.0')

class Connection(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    host: str = Field(min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    database: str = Field(min_length=1)
    username: str = Field(min_length=1)
    password: str
    sslmode: str = 'prefer'

class Analysis(BaseModel):
    connection_id: str
    sql: str = Field(min_length=1, max_length=100000)
    execute: bool = False
    execution_confirmed: bool = False


def validate_sql(sql):
    try:
        statements = sqlglot.parse(sql, read='postgres')
    except sqlglot.errors.ParseError:
        raise HTTPException(400, 'SQL could not be parsed.')
    if len(statements) != 1 or not isinstance(statements[0], exp.Query):
        raise HTTPException(400, 'Submit one SELECT query only.')
    tree = statements[0]
    if any(isinstance(n, (exp.Insert, exp.Update, exp.Delete, exp.Create, exp.Drop, exp.Into, exp.Lock, exp.Command)) for n in tree.walk()):
        raise HTTPException(400, 'Only read-only SELECT queries are supported.')
    return tree


def summarize(plan, sql):
    root = plan['Plan']
    nodes, recommendations = [], []
    def rule(code, node, evidence, suggestion):
        recommendations.append(dict(problem=code, evidence=evidence, explanation=f"Observed in {node['Node Type']}.", suggestion=suggestion, expected_benefit='May reduce work; measure with representative data.', confidence='medium', limitations='Plan evidence alone does not establish index suitability or workload impact.'))
    def walk(node, depth=0):
        nodes.append({'type': node['Node Type'], 'depth': depth, 'cost': node.get('Total Cost', 0), 'rows': node.get('Plan Rows', 0), 'actual_rows': node.get('Actual Rows')})
        if node['Node Type'] == 'Seq Scan' and node.get('Plan Rows', 0) >= 10000:
            rule('Large sequential scan', node, f"{node.get('Relation Name', 'table')}: {node['Plan Rows']} estimated output rows", 'Inspect filter selectivity and existing indexes before considering an index. A sequential scan may be optimal.')
        if node.get('Sort Space Type') == 'Disk':
            rule('Sort spilled to disk', node, f"{node.get('Sort Space Used')} kB on disk", 'Review sorted rows, ordering indexes and session work_mem.')
        estimated, actual = node.get('Plan Rows', 0), node.get('Actual Rows')
        if actual is not None and max(estimated, actual) >= 100 and max(estimated, actual) / max(1, min(estimated, actual)) >= 10:
            rule('Row estimate mismatch', node, f'Estimated {estimated}; actual {actual} per loop', 'Review statistics with your DBA; consider ANALYZE and correlated columns.')
        for child in node.get('Plans', []):
            walk(child, depth + 1)
    walk(root)
    tree = validate_sql(sql)
    if tree.find(exp.Offset):
        rule('OFFSET pagination', root, 'Query contains OFFSET', 'For deep pages, consider keyset pagination with a stable unique ordering.')
    return dict(sql=sql, plan=plan, nodes=nodes, recommendations=recommendations, execution_ms=plan.get('Execution Time'), planning_ms=plan.get('Planning Time'), total_cost=root.get('Total Cost', 0))


def engine_for(connection_id):
    with db() as c:
        row = c.execute('SELECT secret FROM connections WHERE id=?', (connection_id,)).fetchone()
    if not row:
        raise HTTPException(404, 'Connection not found.')
    cfg = json.loads(cipher.decrypt(row['secret']))
    return create_engine(URL.create('postgresql+psycopg', username=cfg['username'], password=cfg['password'], host=cfg['host'], port=cfg['port'], database=cfg['database']), connect_args={'connect_timeout': 5, 'sslmode': cfg['sslmode']}, poolclass=NullPool)

@app.get('/api/health')
def health():
    return {'status': 'ok'}

@app.get('/api/connections')
def connections():
    with db() as c:
        return [dict(r) for r in c.execute('SELECT id,name FROM connections')]

@app.post('/api/connections', status_code=201)
def add_connection(cfg: Connection):
    if cfg.sslmode not in ('disable', 'allow', 'prefer', 'require', 'verify-ca', 'verify-full'):
        raise HTTPException(400, 'Invalid SSL mode.')
    identifier = str(uuid4())
    with db() as c:
        c.execute('INSERT INTO connections VALUES (?,?,?)', (identifier, cfg.name, cipher.encrypt(json.dumps(cfg.model_dump()).encode())))
    return {'id': identifier, 'name': cfg.name}

@app.delete('/api/connections/{identifier}', status_code=204)
def delete_connection(identifier: str):
    with db() as c:
        c.execute('DELETE FROM connections WHERE id=?', (identifier,))

@app.post('/api/analyze')
def analyze(request: Analysis):
    validate_sql(request.sql)
    if request.execute and not request.execution_confirmed:
        raise HTTPException(400, 'Explicit execution confirmation is required.')
    engine = engine_for(request.connection_id)
    try:
        with engine.connect() as conn:
            with conn.begin():
                conn.exec_driver_sql('SET TRANSACTION READ ONLY')
                conn.exec_driver_sql("SET LOCAL statement_timeout = '10s'")
                conn.exec_driver_sql("SET LOCAL lock_timeout = '2s'")
                options = 'ANALYZE, BUFFERS, FORMAT JSON' if request.execute else 'FORMAT JSON'
                raw = conn.exec_driver_sql(f'EXPLAIN ({options}) ' + request.sql).scalar_one()
                result = summarize(raw[0], request.sql)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, 'Database analysis failed. Check connectivity, permissions, SQL, and timeouts.')
    finally:
        engine.dispose()
    result['id'] = str(uuid4())
    with db() as c:
        c.execute('INSERT INTO history (id,result) VALUES (?,?)', (result['id'], json.dumps(result)))
    return result

@app.get('/api/history')
def history():
    with db() as c:
        return [dict(created_at=r['created_at'], **json.loads(r['result'])) for r in c.execute('SELECT * FROM history ORDER BY rowid DESC LIMIT 50')]

@app.get('/api/demo')
def demo():
    return summarize({'Plan': {'Node Type': 'Sort', 'Total Cost': 3200, 'Plan Rows': 18000, 'Sort Key': ['created_at DESC'], 'Plans': [{'Node Type': 'Seq Scan', 'Relation Name': 'orders', 'Total Cost': 2100, 'Plan Rows': 18000, 'Filter': '(total > 100)'}]}}, 'SELECT * FROM orders WHERE total > 100 ORDER BY created_at DESC')
