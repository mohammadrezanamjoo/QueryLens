import os
import tempfile
os.environ['QUERYLENS_DATA'] = tempfile.mkdtemp()
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app, validate_sql, summarize

client = TestClient(app)

@pytest.mark.parametrize('sql', ['DELETE FROM users', 'SELECT 1; SELECT 2', 'SELECT * INTO backup FROM users', 'WITH x AS (DELETE FROM users RETURNING *) SELECT * FROM x', 'SELECT * FROM users FOR UPDATE'])
def test_reject_unsafe_sql(sql):
    with pytest.raises(HTTPException):
        validate_sql(sql)

@pytest.mark.parametrize('sql', ['SELECT 1', 'WITH x AS (SELECT 1) SELECT * FROM x', 'SELECT 1 UNION SELECT 2'])
def test_accept_select(sql):
    assert validate_sql(sql) is not None

def test_connections_never_return_credentials():
    response = client.post('/api/connections', json=dict(name='test', host='localhost', database='postgres', username='reader', password='very-secret'))
    assert response.status_code == 201
    assert 'very-secret' not in client.get('/api/connections').text
    assert 'password' not in response.text
    identifier = response.json()['id']
    assert client.delete('/api/connections/'+identifier).status_code == 204

def test_confirmation_required():
    response = client.post('/api/analyze', json=dict(connection_id='missing', sql='SELECT 1', execute=True))
    assert response.status_code == 400
    assert 'confirmation' in response.text

def test_demo_contains_plan_and_evidence():
    result = client.get('/api/demo').json()
    assert len(result['nodes']) == 2
    assert result['execution_ms'] is None
    assert result['recommendations'][0]['evidence']

def test_disk_sort_and_estimation_rules():
    result = summarize({'Plan': {'Node Type': 'Sort', 'Plan Rows': 1000, 'Actual Rows': 1, 'Sort Space Type': 'Disk', 'Sort Space Used': 2048}}, 'SELECT 1')
    assert {r['problem'] for r in result['recommendations']} == {'Sort spilled to disk', 'Row estimate mismatch'}

def test_history_serialization():
    import json
    from app.main import db
    with db() as c:
        c.execute('INSERT INTO history (id,result) VALUES (?,?)', ('test-result', json.dumps({'id':'test-result','sql':'SELECT 1'})))
    response = client.get('/api/history')
    assert response.status_code == 200
    assert response.json()[0]['id'] == 'test-result'
