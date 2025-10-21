API Endpoints (summary)

Auth
- POST /api/auth/register -> register user (name, age, username, password, email)
- POST /api/auth/login -> login (username, password) -> returns JWT
- GET /api/auth/profile -> get profile (JWT required)
- PUT /api/auth/profile -> update profile (JWT required)

Admin
- GET /api/admin/dashboard -> admin dashboard (admin only)
- POST /api/admin/parking-lots -> create parking lot (admin only)
- PUT /api/admin/parking-lots/{id} -> update lot (admin only)
- DELETE /api/admin/parking-lots/{id} -> delete lot (admin only)
- GET /api/admin/parking-spots/status -> get spots status (admin only)
- GET /api/admin/users -> list users (admin only)

User
- GET /api/user/dashboard -> user dashboard
- POST /api/user/book-spot/{lot_id} -> book spot
- POST /api/user/release-spot -> release current spot
- GET /api/user/parking-summary -> stats
- POST /api/user/export-csv -> trigger CSV export
- GET /api/user/export-status/{task_id} -> check export status
- GET /api/user/download/{filename} -> download CSV

Public
- GET /api/parking/lots -> list lots
- GET /api/parking/lots/{id}/spots -> lot details
- GET /api/parking/stats -> overall stats

Notes
- Admin endpoints require the admin role via `@admin_required()` decorator
- Rate-limiting is applied to auth endpoints if Flask-Limiter is available
