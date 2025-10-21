Pre-demo checklist (quick)

1. Install dependencies
   - python -m pip install -r requirements.txt
2. (Optional) Start Redis and Celery via Docker
   - docker compose up -d redis
   - docker compose up -d celery_worker
3. Start Flask
   - python app.py
4. Run pre-demo check (optional)
   - .\scripts\pre_demo_check.ps1
5. Verify admin login: admin/admin123
6. Trigger CSV export from user dashboard and download file
7. Stop services after demo
   - .\scripts\stop-demo.ps1 -WithDocker
