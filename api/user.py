from flask import Blueprint, request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_db
import json
import datetime
from tasks import trigger_csv_export

user_bp = Blueprint('user', __name__)

def user_required():
    """Decorator to check if user is regular user"""
    def decorator(f):
        @jwt_required()
        def wrapper(*args, **kwargs):
            user_id = int(get_jwt_identity())
            
            # Check cache first (with Redis fallback)
            cached_user = None
            try:
                if hasattr(current_app, 'redis'):
                    cached_user = current_app.redis.get(f"user:{user_id}")
            except:
                pass  # Redis not available, skip cache
            
            if cached_user:
                user_data = json.loads(cached_user)
                if user_data['role'] != 'user':
                    return jsonify({'error': 'User access required'}), 403
            else:
                # Check database
                db = get_db()
                user = db.execute('SELECT role FROM users WHERE id = ?', (user_id,)).fetchone()
                if not user or user['role'] != 'user':
                    return jsonify({'error': 'User access required'}), 403
            
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

@user_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_user_dashboard():
    try:
        user_id = int(get_jwt_identity())  # Convert string back to int
        print(f"🔍 Dashboard request from user_id: {user_id}")
        db = get_db()
        
        # Get available parking lots with spot counts (simplified query first)
        parking_lots = db.execute('SELECT * FROM parking_lots').fetchall()
        print(f"📍 Found {len(parking_lots)} parking lots")
        
        # Get user's current booking
        current_booking = db.execute('''
            SELECT r.*, ps.id as spot_id, pl.name as lot_name, pl.price
            FROM reservations r 
            JOIN parking_spots ps ON r.spot_id = ps.id 
            JOIN parking_lots pl ON ps.lot_id = pl.id 
            WHERE r.user_id = ? AND r.leaving_timestamp IS NULL
        ''', (user_id,)).fetchone()
        
        # Get user's booking history (last 5 for now)
        booking_history = db.execute('''
            SELECT r.parking_timestamp, r.leaving_timestamp, pl.name as lot_name
            FROM reservations r 
            JOIN parking_spots ps ON r.spot_id = ps.id 
            JOIN parking_lots pl ON ps.lot_id = pl.id 
            WHERE r.user_id = ? 
            ORDER BY r.parking_timestamp DESC 
            LIMIT 5
        ''', (user_id,)).fetchall()
        
        # For each parking lot, get spot counts separately
        lots_with_counts = []
        for lot in parking_lots:
            lot_dict = dict(lot)
            
            # Get spot counts for this lot
            spot_counts = db.execute('''
                SELECT 
                    COUNT(*) as total_spots,
                    SUM(CASE WHEN status = 'A' THEN 1 ELSE 0 END) as available_spots
                FROM parking_spots 
                WHERE lot_id = ?
            ''', (lot['id'],)).fetchone()
            
            lot_dict['total_spots'] = spot_counts['total_spots'] if spot_counts else 0
            lot_dict['available_spots'] = spot_counts['available_spots'] if spot_counts else 0
            lots_with_counts.append(lot_dict)
        
        dashboard_data = {
            'parking_lots': lots_with_counts,
            'current_booking': dict(current_booking) if current_booking else None,
            'booking_history': [dict(booking) for booking in booking_history]
        }
        
        return jsonify(dashboard_data)
        
    except Exception as e:
        print(f"Dashboard error: {e}")
        return jsonify({'error': 'Failed to load dashboard', 'details': str(e)}), 500

@user_bp.route('/book-spot/<int:lot_id>', methods=['POST'])
@jwt_required()
def book_spot(lot_id):
    user_id = int(get_jwt_identity())
    db = get_db()
    
    # Check if user already has an active booking
    existing_booking = db.execute(
        'SELECT * FROM reservations WHERE user_id = ? AND leaving_timestamp IS NULL',
        (user_id,)
    ).fetchone()
    
    if existing_booking:
        return jsonify({'error': 'You already have an active booking'}), 400
    
    # Find available spot
    spot = db.execute(
        'SELECT * FROM parking_spots WHERE lot_id = ? AND status = "A" LIMIT 1',
        (lot_id,)
    ).fetchone()
    
    if not spot:
        return jsonify({'error': 'No available spots in this lot'}), 400
    
    # Get lot price
    lot = db.execute('SELECT price FROM parking_lots WHERE id = ?', (lot_id,)).fetchone()
    if not lot:
        return jsonify({'error': 'Invalid parking lot'}), 400
    
    try:
        # Use a small retry loop to mitigate transient locking
        import time
        attempts = 0
        while True:
            try:
                # Begin transaction
                db.execute('BEGIN IMMEDIATE')
                db.execute('UPDATE parking_spots SET status = "O" WHERE id = ?', (spot['id'],))
                db.execute(
                    'INSERT INTO reservations (spot_id, user_id, parking_timestamp, parking_cost) VALUES (?, ?, ?, ?)',
                    (spot['id'], user_id, datetime.datetime.now().isoformat(), lot['price'])
                )
                db.commit()
                break
            except Exception as inner:
                db.rollback()
                if 'locked' in str(inner).lower() and attempts < 3:
                    attempts += 1
                    time.sleep(0.2 * attempts)
                    continue
                raise
        
        # Clear user cache (with fallback)
        try:
            current_app.redis.delete(f"user:{user_id}:dashboard")
            current_app.redis.delete("admin:dashboard")
            current_app.redis.delete("admin:spots_status")
        except:
            pass  # Redis not available, skip cache clearing
        
        return jsonify({'message': 'Parking spot booked successfully', 'spot_id': spot['id']})
    
    except Exception as e:
        # Log the exact failure for debugging and return details in dev
        try:
            current_app.logger.exception(f"Failed to book spot for user {user_id} in lot {lot_id}")
        except Exception:
            pass
        return jsonify({'error': 'Failed to book spot', 'details': str(e)}), 500

@user_bp.route('/release-spot', methods=['POST'])
@jwt_required()
def release_spot():
    user_id = int(get_jwt_identity())
    db = get_db()
    
    # Find active reservation
    reservation = db.execute(
        'SELECT * FROM reservations WHERE user_id = ? AND leaving_timestamp IS NULL',
        (user_id,)
    ).fetchone()
    
    if not reservation:
        return jsonify({'error': 'No active booking found'}), 400
    
    try:
        # Use a small retry loop to mitigate transient locking
        import time
        attempts = 0
        while True:
            try:
                db.execute('BEGIN IMMEDIATE')
                db.execute('UPDATE parking_spots SET status = "A" WHERE id = ?', (reservation['spot_id'],))
                db.execute(
                    'UPDATE reservations SET leaving_timestamp = ? WHERE id = ?',
                    (datetime.datetime.now().isoformat(), reservation['id'])
                )
                db.commit()
                break
            except Exception as inner:
                db.rollback()
                if 'locked' in str(inner).lower() and attempts < 3:
                    attempts += 1
                    time.sleep(0.2 * attempts)
                    continue
                raise
        
        # Clear caches (with fallback)
        try:
            current_app.redis.delete(f"user:{user_id}:dashboard")
            current_app.redis.delete("admin:dashboard")
            current_app.redis.delete("admin:spots_status")
        except:
            pass  # Redis not available, skip cache clearing
        
        return jsonify({'message': 'Parking spot released successfully'})
    
    except Exception as e:
        return jsonify({'error': 'Failed to release spot'}), 500

@user_bp.route('/parking-summary', methods=['GET'])
@jwt_required()
def get_parking_summary():
    user_id = int(get_jwt_identity())
    db = get_db()
    
    cache_key = f"user:{user_id}:summary"
    try:
        cached_data = current_app.redis.get(cache_key)
    except Exception:
        cached_data = None
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    # Get user's parking history with statistics
    reservations = db.execute('''
        SELECT r.*, pl.name as lot_name, pl.price,
               CASE 
                   WHEN r.leaving_timestamp IS NOT NULL 
                   THEN (julianday(r.leaving_timestamp) - julianday(r.parking_timestamp)) * 24
                   ELSE NULL 
               END as duration_hours
        FROM reservations r 
        JOIN parking_spots ps ON r.spot_id = ps.id 
        JOIN parking_lots pl ON ps.lot_id = pl.id 
        WHERE r.user_id = ? 
        ORDER BY r.parking_timestamp DESC
    ''', (user_id,)).fetchall()
    
    # Calculate summary statistics
    total_bookings = len(reservations)
    total_cost = sum(float(r['parking_cost'] or 0) for r in reservations)
    completed_bookings = [r for r in reservations if r['leaving_timestamp']]
    avg_duration = sum(float(r['duration_hours'] or 0) for r in completed_bookings) / len(completed_bookings) if completed_bookings else 0
    
    # Most used parking lot
    lot_usage = {}
    for r in reservations:
        lot_name = r['lot_name']
        lot_usage[lot_name] = lot_usage.get(lot_name, 0) + 1
    
    most_used_lot = max(lot_usage.items(), key=lambda x: x[1])[0] if lot_usage else None
    
    summary_data = {
        'reservations': [dict(r) for r in reservations],
        'statistics': {
            'total_bookings': total_bookings,
            'total_cost': round(total_cost, 2),
            'average_duration_hours': round(avg_duration, 2),
            'most_used_lot': most_used_lot
        }
    }
    
    # Cache for 5 minutes (best-effort)
    try:
        current_app.redis.setex(cache_key, 300, json.dumps(summary_data))
    except Exception:
        pass
    
    return jsonify(summary_data)

@user_bp.route('/export-csv', methods=['POST'])
@jwt_required()
def export_csv():
    user_id = int(get_jwt_identity())
    # Prefer async; fallback to sync if broker not reachable
    try:
        task = trigger_csv_export.delay(user_id)
        return jsonify({'message': 'CSV export initiated', 'task_id': task.id, 'mode': 'async'})
    except Exception:
        # Synchronous fallback
        try:
            # Use sync helper when Celery is not available
            from tasks import export_csv_sync
            result = export_csv_sync(user_id)
            if result.get('status') == 'completed':
                return jsonify({
                    'message': 'CSV export completed',
                    'status': 'SUCCESS',
                    'download_url': result.get('download_url'),
                    'mode': 'sync'
                })
            return jsonify({'error': 'CSV export failed', 'details': result}), 500
        except Exception as e:
            return jsonify({'error': 'Failed to export CSV', 'details': str(e)}), 500

@user_bp.route('/export-status/<task_id>', methods=['GET'])
@jwt_required()
def get_export_status(task_id):
    """Check the status of CSV export task"""
    try:
        from celery.result import AsyncResult
        task = AsyncResult(task_id)
        
        if task.state == 'PENDING':
            response = {'status': 'PENDING', 'message': 'Task is waiting to be processed'}
        elif task.state == 'PROGRESS':
            response = {'status': 'PROGRESS', 'message': task.info.get('message', 'Processing...')}
        elif task.state == 'SUCCESS':
            response = {
                'status': 'SUCCESS',
                'message': 'CSV export completed',
                'download_url': task.result.get('download_url')
            }
        else:
            response = {'status': 'FAILURE', 'message': 'Export failed'}
        
        return jsonify(response)
    
    except Exception as e:
        return jsonify({'error': 'Failed to get export status'}), 500

@user_bp.route('/download/<path:filename>', methods=['GET'])
@jwt_required()
def download_export(filename):
    from werkzeug.utils import secure_filename
    import os
    safe_name = secure_filename(filename)
    # Use configured EXPORT_DIR from app config if available
    export_dir = current_app.config.get('EXPORT_DIR') or os.path.abspath(os.path.join(current_app.root_path, '..', 'exports'))
    file_path = os.path.join(export_dir, safe_name)
    if not os.path.isfile(file_path):
        return jsonify({'error': 'File not found'}), 404
    try:
        return send_from_directory(export_dir, safe_name, as_attachment=True, download_name=safe_name, mimetype='text/csv')
    except Exception as e:
        return jsonify({'error': 'Failed to download file', 'details': str(e)}), 500

@user_bp.route('/parking-history', methods=['GET'])
@jwt_required()
def get_parking_history():
    """Get user's parking history"""
    try:
        user_id = int(get_jwt_identity())
        db = get_db()
        
        # Get user's parking history including completed and active bookings
        history = db.execute('''
            SELECT 
                r.id,
                r.parking_timestamp,
                r.leaving_timestamp,
                r.parking_cost,
                ps.id as spot_id,
                pl.name as lot_name,
                pl.price as hourly_rate
            FROM reservations r
            JOIN parking_spots ps ON r.spot_id = ps.id
            JOIN parking_lots pl ON ps.lot_id = pl.id
            WHERE r.user_id = ?
            ORDER BY r.parking_timestamp DESC
        ''', (user_id,)).fetchall()
        
        def parse_dt(val):
            if not val:
                return None
            try:
                return datetime.datetime.fromisoformat(val)
            except Exception:
                try:
                    # Common fallback format
                    return datetime.datetime.strptime(val, "%Y-%m-%d %H:%M:%S")
                except Exception:
                    return None

        history_data = []
        for booking in history:
            booking_dict = dict(booking)
            
            # Calculate total cost dynamically (safe parsing)
            total_cost = None
            start_dt = parse_dt(booking_dict.get('parking_timestamp'))
            end_dt = parse_dt(booking_dict.get('leaving_timestamp')) or datetime.datetime.now()
            try:
                rate = float(booking_dict.get('hourly_rate') or 0)
            except Exception:
                rate = 0.0

            if start_dt:
                duration_hours = max(1, (end_dt - start_dt).total_seconds() / 3600)
                total_cost = round(duration_hours * rate, 2)
            booking_dict['total_cost'] = total_cost
            
            history_data.append(booking_dict)
        
        return jsonify({'history': history_data})
        
    except Exception as e:
        msg = f"Error getting parking history: {str(e)}"
        try:
            current_app.logger.error(msg)
        except Exception:
            print(msg)
        return jsonify({'error': 'Failed to load parking history', 'details': str(e)}), 500