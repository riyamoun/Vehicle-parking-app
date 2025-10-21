from app import create_app
from database import init_db

app = create_app()
init_db()
client = app.test_client()

# Register
resp = client.post('/api/auth/register', json={
    'name': 'ClientTest',
    'age': 29,
    'username': 'clienttest',
    'password': 'clientpass',
    'email': 'client@example.com'
})
print('register', resp.status_code, resp.get_data(as_text=True))

# Login
resp = client.post('/api/auth/login', json={'username':'clienttest','password':'clientpass'})
print('login', resp.status_code, resp.get_data(as_text=True))
if resp.status_code==200:
    token = resp.get_json()['access_token']
    headers = {'Authorization': f'Bearer {token}'}
    # Trigger export (will use sync fallback)
    r2 = client.post('/api/user/export-csv', headers=headers)
    print('export', r2.status_code, r2.get_data(as_text=True))
    try:
        data = r2.get_json()
    except Exception:
        data = {}
    if r2.status_code==200 and data.get('download_url'):
        dl = data['download_url']
        r3 = client.get(dl, headers=headers)
        print('download', r3.status_code)
    else:
        print('no download')
