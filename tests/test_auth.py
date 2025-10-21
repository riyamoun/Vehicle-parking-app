def test_register_and_login(client):
    # Register a new user
    resp = client.post('/api/auth/register', json={
        'name': 'Test User',
        'age': 22,
        'username': 'testuser',
        'password': 'testpass',
        'email': 'testuser@example.com'
    })
    assert resp.status_code in (200, 201)

    # Login with the new user
    resp = client.post('/api/auth/login', json={'username': 'testuser', 'password': 'testpass'})
    assert resp.status_code == 200
    data = resp.get_json()
    assert 'access_token' in data
