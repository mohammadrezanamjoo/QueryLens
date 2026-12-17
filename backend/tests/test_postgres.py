import os
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_HOST'), reason='Set TEST_POSTGRES_HOST to run PostgreSQL integration')
def test_real_postgres_explain():
    client = TestClient(app)
    conn = client.post('/api/connections', json=dict(name='integration',host=os.environ['TEST_POSTGRES_HOST'],port=int(os.getenv('TEST_POSTGRES_PORT','5432')),database='postgres',username='postgres',password='test')).json()
    try:
        for execute in (False, True):
            response = client.post('/api/analyze', json=dict(connection_id=conn['id'],sql='SELECT * FROM generate_series(1,100) AS n',execute=execute,execution_confirmed=execute))
            assert response.status_code == 200, response.text
            assert response.json()['nodes']
            assert (response.json()['execution_ms'] is not None) == execute
        assert client.get('/api/history').status_code == 200
    finally:
        client.delete('/api/connections/'+conn['id'])
