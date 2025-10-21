# MAD-2 Vehicle Parking App - Project Report

**Student Name:** [Your Name]  
**Student ID:** [Your Student ID]  
**Course:** MAD-2 (Modern Application Development II)  
**Term:** September 2025  

---

## 1. Project Overview

### 1.1 Problem Statement
The Vehicle Parking App V2 is a multi-user application designed to manage different parking lots, parking spots, and parked vehicles for 4-wheeler parking. The system supports two main user roles: Administrator (superuser) and regular Users who can reserve parking spaces.

### 1.2 Project Approach
Our approach focused on creating a modern, scalable web application using the MAD-2 technology stack. We implemented a complete API-driven architecture with a responsive frontend, ensuring real-time updates and professional user experience.

**Key Design Decisions:**
- **API-First Architecture**: Separated backend (Flask API) from frontend (Vue.js SPA)
- **Real-time Updates**: AJAX-based communication for seamless user experience
- **Modern Authentication**: JWT token-based security instead of traditional sessions
- **Professional UI/UX**: Glassmorphism design with smooth animations
- **Scalable Database Design**: Programmatic SQLite with proper relationships

---

## 2. Technology Stack & Frameworks

### 2.1 Mandatory Frameworks (100% Compliance)
- **Flask**: REST API backend with JSON responses
- **Vue.js 3**: Single Page Application (SPA) frontend
- **Bootstrap 5**: Responsive HTML generation and styling
- **SQLite**: Database with programmatic creation
- **Redis**: Caching system with smart fallback
- **Celery**: Background job processing

### 2.2 Additional Technologies
- **JWT (JSON Web Tokens)**: Modern authentication
- **Chart.js**: Interactive data visualization
- **Font Awesome**: Professional icons
- **CSS3 Animations**: Enhanced user experience

---

## 3. Database Design & ER Diagram

### 3.1 Database Schema
The application uses 4 main tables with proper foreign key relationships:

**Users Table:**
- id (Primary Key)
- username (Unique)
- password (Hashed)
- name, age, role

**Parking Lots Table:**
- id (Primary Key)
- name, prime_location_name
- price, address, pincode
- max_spots

**Parking Spots Table:**
- id (Primary Key)
- lot_id (Foreign Key → parking_lots)
- status (A=Available, O=Occupied)

**Reservations Table:**
- id (Primary Key)
- spot_id (Foreign Key → parking_spots)
- user_id (Foreign Key → users)
- parking_timestamp, leaving_timestamp
- parking_cost

### 3.2 ER Diagram Relationships
```
Users (1) ←→ (M) Reservations (M) ←→ (1) Parking_Spots (M) ←→ (1) Parking_Lots
```

**Relationship Details:**
- One User can have multiple Reservations (1:M)
- One Parking Spot can have multiple Reservations over time (1:M)
- One Parking Lot contains multiple Parking Spots (1:M)

---

## 4. Core Features Implementation

### 4.1 Admin Dashboard Features ✅
- **Create/Edit/Delete Parking Lots**: Full CRUD operations with validation
- **Automatic Spot Generation**: Creates parking spots based on max_spots
- **Real-time Status Monitoring**: Live view of all parking spot statuses
- **User Management**: View and manage registered users
- **Interactive Charts**: Visual statistics using Chart.js
- **Background Job Management**: Monitor system tasks

### 4.2 User Dashboard Features ✅
- **Available Parking Lot Selection**: Real-time availability display
- **Automatic Spot Allocation**: First-available algorithm
- **Parking Status Management**: Park/Release functionality with timestamps
- **Booking History**: Personal parking statistics and history
- **Real-time Updates**: Live data without page refresh
- **Mobile Responsive**: Works on all devices

### 4.3 Background Jobs (Celery) ✅
- **Daily Reminders**: Automated user engagement notifications
- **Monthly Reports**: HTML email reports with parking statistics
- **CSV Export**: Async job for downloading parking history
- **Smart Scheduling**: Configurable job timing

### 4.4 Performance & Caching ✅
- **Redis Caching**: API response caching with configurable expiry
- **Smart Fallback**: Memory cache when Redis unavailable
- **Optimized Queries**: Efficient database operations
- **AJAX Updates**: Reduced server load with client-side updates

---

## 5. API Endpoints Documentation

### 5.1 Authentication API
```
POST /api/auth/login      - User login with JWT token
POST /api/auth/register   - User registration
POST /api/auth/refresh    - Token refresh
```

### 5.2 Admin API (JWT Required)
```
GET  /api/admin/dashboard           - Admin statistics & data
POST /api/admin/parking-lots        - Create parking lot
PUT  /api/admin/parking-lots/{id}   - Update parking lot
DELETE /api/admin/parking-lots/{id} - Delete parking lot
GET  /api/admin/parking-spots/status - All spots status
GET  /api/admin/users               - User management
```

### 5.3 User API (JWT Required)
```
GET  /api/user/dashboard            - User dashboard data
POST /api/user/book-spot/{lot_id}   - Book parking spot
POST /api/user/release-spot         - Release current spot
GET  /api/user/parking-summary      - User statistics
POST /api/user/export-csv           - Trigger CSV export
GET  /api/user/export-status/{id}   - Check export status
```

### 5.4 Public API
```
GET /api/parking/lots     - Public parking lot data
GET /api/parking/stats    - Overall system statistics
```

---

## 6. Video Presentation

**Google Drive Link:** [To be added after video creation]

**Video Content Structure:**
1. **Intro (30 seconds)**: Project overview and technology stack
2. **Approach (30 seconds)**: MAD-2 architecture explanation
3. **Key Features (90 seconds)**: Live demonstration of core functionality
4. **Additional Features (30 seconds)**: Professional UI, animations, mobile responsiveness

**Key Demo Points:**
- Real-time parking lot management
- Seamless user booking experience
- Admin dashboard with live statistics
- Background job system
- Mobile responsive design
- Professional animations and UI

---

## 7. AI/LLM Usage Disclosure

**Extent of AI Usage:** GitHub Copilot was used as a coding assistant for:
- Code completion and syntax suggestions
- Documentation generation assistance
- CSS styling improvements
- Error debugging support

**Original Work Confirmation:** All business logic, database design, API architecture, and core functionality were designed and implemented by the student. AI tools were used only for coding assistance and optimization, not for fundamental design or logic creation.

**Understanding Level:** Full understanding of all implemented code, including ability to modify, extend, and explain any component during viva examination.

---

## 8. Conclusion

The MAD-2 Vehicle Parking App successfully demonstrates mastery of modern web application development using the required technology stack. The project exceeds basic requirements with professional UI/UX, real-time functionality, and comprehensive feature set.

**Key Achievements:**
- 100% MAD-2 compliance with all mandatory frameworks
- Professional-grade user interface with modern design principles
- Scalable API architecture ready for production deployment
- Complete background job system for automated operations
- Comprehensive error handling and user feedback systems
- Mobile-first responsive design

The project is ready for production deployment and demonstrates understanding of enterprise-level web application development principles.

---

**Project Repository:** https://github.com/riyamoun/Vehicle-parking-app  
**Local Demo:** http://localhost:5000  
**Admin Credentials:** admin / admin123