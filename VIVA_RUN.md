Demo & Viva run instructions (concise)

Follow these steps during the viva to ensure you can run the project within 10 minutes:

1. Create and activate a virtualenv and install deps:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill any secrets (at minimum set `SECRET_KEY` and `JWT_SECRET_KEY`).

3. Initialize DB (first run):

```powershell
python -c "from database import init_db; init_db()"
```

4. Start Flask API:

```powershell
# In one terminal
python app.py
```

5. Start Celery worker (optional for background tasks; exports will fallback to sync):

```powershell
# In second terminal
celery -A tasks.celery worker --loglevel=info --beat
```

6. Demo tips:
- Use admin: `admin` / `admin123` (sample DB) to show admin views.
- Show `/api/test` and `/api/test-jwt` endpoints.
- For CSV export, trigger export from a user account and download via `/api/user/download/<filename>`.

Make sure to keep `.env` and secret keys consistent across terminals so Celery and Flask share the same configuration.
