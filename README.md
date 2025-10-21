# MAD-2 Vehicle Parking App V2

## 🚀 Upgrade from MAD-1 to MAD-2

This project has been upgraded from MAD-1 to MAD-2 requirements with the following new features:

### 🛠️ Technology Stack (MAD-2)
- **Backend**: Flask API (REST endpoints)
- **Frontend**: Vue.js 3 with Bootstrap 5
- **Database**: SQLite (programmatic creation)
- **Caching**: Redis
- **Background Jobs**: Celery
- **Authentication**: JWT tokens

### 📁 Project Structure
```
vehicle_parking_app/
├── app_v2.py              # New Flask API application
├── app.py                 # Old MAD-1 Flask app (keep for reference)
├── tasks.py               # Celery background tasks
├── celery_worker.py       # Celery worker runner
├── database.py            # Database models and operations
├── requirements_v2.txt    # New dependencies
├── .env                   # Environment variables
├── api/                   # API endpoints
│   ├── auth.py           # Authentication APIs
│   ├── admin.py          # Admin APIs
│   ├── user.py           # User APIs
│   └── parking.py        # Parking data APIs
├── static/
│   └── index.html        # Vue.js SPA
├── templates/            # Old MAD-1 templates (keep for reference)
└── exports/              # CSV export storage
```

### 🆕 New Features (MAD-2)

#### 1. **API Architecture**
- RESTful API endpoints
- JWT authentication
- CORS support for frontend

#### 2. **Vue.js Frontend**
- Single Page Application (SPA)
- Responsive design with Bootstrap 5
- Real-time data updates
- Interactive charts with Chart.js

#### 3. **Redis Caching**
- User session caching
- Dashboard data caching
- API response caching
- Cache expiry management

#### 4. **Background Jobs with Celery**

##### a) Daily Reminders
- Sends notifications to inactive users
- Google Chat webhooks support
- Configurable timing (default: 6 PM daily)

##### b) Monthly Reports
- HTML email reports with user statistics
- Automated generation on 1st of each month
- Parking history analysis

##### c) CSV Export
- Async user-triggered exports
- Complete parking history download
- Background processing with status tracking

#### 5. **Performance Improvements**
- Redis caching for faster responses
- Async background processing
- Optimized database queries

### 🚀 Quick Start

#### Prerequisites
1. **Python 3.8+**
2. **Redis Server**
   - Windows: Download from [Microsoft Redis](https://github.com/microsoftarchive/redis/releases)
   - Or use Docker: `docker run -d -p 6379:6379 redis:alpine`

#### Installation
1. **Install dependencies:**
   ```bash
   pip install -r requirements_v2.txt
   ```

2. **Configure environment:**
   ```bash
   # Edit .env file with your settings
   SECRET_KEY=your-super-secret-key
   REDIS_URL=redis://localhost:6379/0
   # Add email and webhook settings
   ```

3. **Start Redis:**
   ```bash
   # Windows: Start Redis server
   redis-server
   ```

4. **Run the application:**
   ```bash
   # Terminal 1: Start Flask API
   python app_v2.py
   
   # Terminal 2: Start Celery worker
   python celery_worker.py
   ```

5. **Access the app:**
   - Open: http://localhost:5000
   - Default admin: username=`admin`, password=`admin123`

### 📱 Application Features

#### Admin Features
- Dashboard with statistics and charts
- Create/Edit/Delete parking lots
- Monitor parking spot status
- View all registered users
- Real-time occupancy tracking

#### User Features
- View available parking lots
- Book parking spots automatically
- Release booked spots
- View booking history
- Export parking data to CSV
- Monthly activity reports

### 🔧 API Endpoints

#### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration
- `GET /api/auth/profile` - Get user profile
- `PUT /api/auth/profile` - Update profile

#### Admin APIs
- `GET /api/admin/dashboard` - Admin dashboard data
- `POST /api/admin/parking-lots` - Create parking lot
- `PUT /api/admin/parking-lots/{id}` - Update parking lot
- `DELETE /api/admin/parking-lots/{id}` - Delete parking lot
- `GET /api/admin/parking-spots/status` - Spot status
- `GET /api/admin/users` - List all users

#### User APIs
- `GET /api/user/dashboard` - User dashboard
- `POST /api/user/book-spot/{lot_id}` - Book parking spot
- `POST /api/user/release-spot` - Release current spot
- `GET /api/user/parking-summary` - Booking history
- `POST /api/user/export-csv` - Trigger CSV export

#### Public APIs
- `GET /api/parking/lots` - List parking lots
- `GET /api/parking/lots/{id}/spots` - Lot details
- `GET /api/parking/stats` - Overall statistics

### 🔄 Background Jobs

#### Daily Reminders
```python
# Runs daily at 6 PM
# Sends reminders to users who haven't booked in 7 days
```

#### Monthly Reports
```python
# Runs on 1st of each month at 9 AM
# Generates and emails activity reports
```

#### CSV Export
```python
# User-triggered async job
# Exports complete parking history
```

### 📊 Database Schema

Same as MAD-1 with programmatic creation:
- `users` - User accounts and roles
- `parking_lots` - Parking lot information
- `parking_spots` - Individual parking spaces
- `reservations` - Booking records

### 🎨 Frontend Architecture

#### Vue.js Components
- **Authentication**: Login/Register forms
- **Admin Dashboard**: Statistics, charts, management
- **User Dashboard**: Lot browsing, booking
- **Responsive Design**: Mobile-friendly interface

#### State Management
- JWT token storage
- User session management
- Real-time data updates
- Alert system

### 🔧 Configuration

#### Environment Variables (.env)
```env
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=jwt-secret
REDIS_URL=redis://localhost:6379/0
MAIL_SERVER=smtp.gmail.com
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
GOOGLE_CHAT_WEBHOOK=your-webhook-url
```

### 📈 Performance Features

1. **Redis Caching**
   - User data: 1 hour TTL
   - Dashboard data: 5 minutes TTL
   - Public data: 1-2 minutes TTL

2. **Async Processing**
   - CSV exports run in background
   - Email reports don't block API
   - Real-time status updates

3. **Optimized Queries**
   - JOIN queries for related data
   - Cached statistics
   - Minimal database hits

### 🧪 Testing

#### Manual Testing Checklist
- [ ] User registration and login
- [ ] Admin dashboard functionality
- [ ] Parking lot CRUD operations
- [ ] Spot booking and release
- [ ] CSV export functionality
- [ ] Background job execution
- [ ] Cache performance
- [ ] Mobile responsiveness

### 📝 Development Notes

#### Migration from MAD-1
1. **Keep old files** for reference and comparison
2. **Database schema** remains compatible
3. **API-first approach** for better scalability
4. **Vue.js frontend** replaces Jinja2 templates

#### Code Quality
- RESTful API design
- JWT security implementation
- Error handling and validation
- Redis integration
- Celery task management

### 🎯 MAD-2 Compliance

✅ **Flask for API** - RESTful endpoints  
✅ **VueJS for UI** - Single Page Application  
✅ **Bootstrap styling** - Responsive design  
✅ **SQLite database** - Programmatic creation  
✅ **Redis caching** - Performance optimization  
✅ **Celery jobs** - Background processing  
✅ **Daily reminders** - Automated notifications  
✅ **Monthly reports** - Email generation  
✅ **CSV export** - Async file generation  

### 🚀 Next Steps

1. **Deploy to production** with proper Redis setup
2. **Configure email** for monthly reports
3. **Set up webhooks** for daily reminders
4. **Add more charts** and analytics
5. **Implement real-time** WebSocket updates
6. **Add payment integration** (optional)

## Run for Viva (quick integration)

If you want to run the app with Redis and Celery locally for a full demo (recommended for the viva), use the provided `docker-compose.yml` to bring up Redis and a worker.

1. Start Redis + Celery worker using Docker Compose (from project root):

```powershell
docker compose up -d redis
docker compose up -d celery_worker
```

2. Install Python dependencies and start the Flask app:

```powershell
python -m pip install -r requirements.txt
# Start the Flask app
python app.py
```

3. Visit http://localhost:5000 and use the demo admin account:

- username: `admin`
- password: `admin123`

Notes:
- If Docker is not available, you can run Redis locally and start a Celery worker with:

```powershell
# Start Redis manually (Windows) or via Docker
# Then in the project folder:
celery -A tasks.celery worker --loglevel=info
```

This setup will enable fully asynchronous CSV exports and background reports during the viva.

## Demo helper scripts

There are small PowerShell scripts under `scripts/` to help with demo setup and checks:

- `scripts/start-demo.ps1` — start Flask, and optionally Docker services (pass `-WithDocker`)
- `scripts/stop-demo.ps1` — stop Docker services and kill demo Python processes (best-effort)
- `scripts/pre_demo_check.ps1` — run a pre-demo integration check using `integration_test_client.py`

Example (PowerShell):

```powershell
# Start services (attempt Docker if available) and Flask
.\scripts\start-demo.ps1 -WithDocker

# Run a pre-demo check
.\scripts\pre_demo_check.ps1

# After the demo, stop services
.\scripts\stop-demo.ps1 -WithDocker
```

**Ready for MAD-2 submission!** 🎉