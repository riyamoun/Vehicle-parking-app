import requests, time
base='http://127.0.0.1:5000'
# Register
r = requests.post(base+'/api/auth/register', json={'name':'Int Test','age':30,'username':'inttest','password':'pass123','email':'int@example.com'})
print('register', r.status_code, r.text)
# Login
r = requests.post(base+'/api/auth/login', json={'username':'inttest','password':'pass123'})
print('login', r.status_code, r.text)
if r.status_code==200:
    token = r.json()['access_token']
    headers={'Authorization':f'Bearer {token}'}
    # Trigger export
    r2 = requests.post(base+'/api/user/export-csv', headers=headers)
    print('export', r2.status_code, r2.text)
    try:
        data = r2.json()
    except Exception:
        data={}
    if r2.status_code==200 and data.get('download_url'):
        dl = base + data['download_url']
        r3 = requests.get(dl, headers=headers)
        print('download', r3.status_code)
    else:
        print('no download url in response or export not completed')
