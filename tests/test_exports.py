import os
import time

def test_export_and_download(client):
    # Use admin created earlier to login
    resp = client.post('/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
    assert resp.status_code == 200
    token = resp.get_json()['access_token']

    # Trigger export (sync fallback may run)
    resp = client.post('/api/user/export-csv', headers={'Authorization': f'Bearer {token}'})
    assert resp.status_code in (200, 201)

    # If async, we cannot reliably wait for celery here, but ensure endpoint responded
    data = resp.get_json()
    assert 'message' in data
import os
import time

def test_export_and_download(client):
    # Use admin created earlier to login
    resp = client.post('/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
    assert resp.status_code == 200
    token = resp.get_json()['access_token']

    # Trigger export (sync fallback may run)
    resp = client.post('/api/user/export-csv', headers={'Authorization': f'Bearer {token}'})
    assert resp.status_code in (200, 201)

    # If async, we cannot reliably wait for celery here, but ensure endpoint responded
    data = resp.get_json()
    assert 'message' in data
 