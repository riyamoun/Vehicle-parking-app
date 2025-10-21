Vehicle Parking App - V2
MAD II - Project Report (Concise)

Students: [Your Name]
Date: May 2025

1. Project statement
A multi-user vehicle parking management application with Admin and User roles. Admin manages parking lots and spots; Users can register, book and release spots and export parking history.

2. Approach
- Flask API backend with JWT auth
- SQLite programmatic DB initialization and lightweight migrations
- Redis for caching (optional, fallback to memory if not available)
- Celery + Redis for background jobs (daily reminders, monthly reports, CSV exports)
- Frontend: Vue.js SPA (served from static/) or Jinja2 entry point

3. Key features implemented
- Admin/user roles with JWT based protection and role decorators
- Secure password hashing with Werkzeug; compatibility upgrade from SHA-256
- CSV export background job with sync fallback
- Caching and rate-limiting (Flask-Limiter runtime-safe integration)
- Unit tests (pytest) for auth and export flows

4. ER Diagram (see ER_DIAGRAM.txt)

5. API endpoints (see API_ENDPOINTS.md)

6. How to run (short)
- python -m pip install -r requirements.txt
- Option A (recommended): Use Docker for Redis
  - docker compose up -d redis
  - docker compose up -d celery_worker
  - python app.py
- Option B (no Docker): python app.py (sync fallback will be used for exports)

7. Notes on AI usage
- Assistant: code suggestions and edits were made via an automated assistant; the student curated and verified changes.

8. Files included
- Source code, `README.md`, `PROJECT_REPORT.md`, `ER_DIAGRAM.txt`, `API_ENDPOINTS.md`, `scripts/`, `tests/`.
