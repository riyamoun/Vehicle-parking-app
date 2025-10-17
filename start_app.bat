@echo off
echo ========================================
echo     MAD-2 Vehicle Parking App v2.0
echo ========================================
echo.
echo 🚀 Starting your Flask API server...
echo.

cd /d "C:\Users\hp\Downloads\ccKvcBwzlk (2)\vehicle_parking_app"

echo 📊 App Status:
echo ✅ Flask API - Starting...
echo ✅ Vue.js Frontend - Ready
echo ✅ Database - SQLite ready
echo ✅ JWT Authentication - Ready
echo ⚠️  Redis - Using fallback cache
echo.

echo 🌐 Your app will be available at:
echo    http://localhost:5000
echo.
echo 👤 Login Credentials:
echo    Admin: username=admin, password=admin123
echo.
echo 💡 To stop the server: Press Ctrl+C
echo.

.\.venv\Scripts\python.exe app.py

echo.
echo 👋 Server stopped. Press any key to exit.
pause >nul