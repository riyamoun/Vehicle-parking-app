from app import create_app
import os
import tempfile
import pytest

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_integration_flow(client):
    # 1. Register
    register_data = {
        'name': 'Integration Test',
        'age': 30,
        'username': 'inttest',
        'password': 'pass123',
        'email': 'int@example.com'
    }
    response = client.post('/api/auth/register', json=register_data)
    assert response.status_code == 200
    
    # 2. Login
    login_data = {
        'username': 'inttest',
        'password': 'pass123'
    }
    response = client.post('/api/auth/login', json=login_data)
    assert response.status_code == 200
    token = response.get_json()['token']
    
    # 3. Export CSV
    headers = {'Authorization': f'Bearer {token}'}
    response = client.post('/api/user/export-csv', headers=headers)
    assert response.status_code == 200
    
    # 4. Download export
    response = client.get('/api/user/download-export', headers=headers)
    assert response.status_code == 200
    assert response.headers['Content-Type'] == 'text/csv'
    
    print("Integration test passed successfully!")