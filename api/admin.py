from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from database import get_db
import json
import datetime

admin_bp = Blueprint('admin', __name__)

def admin_required():
    """Decorator to check if user is admin"""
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
                if user_data['role'] != 'admin':
                    return jsonify({'error': 'Admin access required'}), 403
            else:
                # Check database
                db = get_db()
                user = db.execute('SELECT role FROM users WHERE id = ?', (user_id,)).fetchone()
                if not user or user['role'] != 'admin':
                    return jsonify({'error': 'Admin access required'}), 403
            
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

@admin_bp.route('/dashboard', methods=['GET'])
@admin_required()
def get_dashboard():
    db = get_db()
    
    # Check cache first
    cache_key = "admin:dashboard"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    # Get parking lots
    parking_lots = db.execute('SELECT * FROM parking_lots').fetchall()
    
    # Get users
    users = db.execute('SELECT id, username, name, age FROM users WHERE role = "user"').fetchall()
    
    # Get summary statistics
    total_spots = db.execute('SELECT COUNT(*) as count FROM parking_spots').fetchone()['count']
    occupied_spots = db.execute('SELECT COUNT(*) as count FROM parking_spots WHERE status = "O"').fetchone()['count']
    available_spots = total_spots - occupied_spots
    
    dashboard_data = {
        'parking_lots': [dict(lot) for lot in parking_lots],
        'users': [dict(user) for user in users],
        'statistics': {
            'total_spots': total_spots,
            'occupied_spots': occupied_spots,
            'available_spots': available_spots,
            'total_lots': len(parking_lots),
            'total_users': len(users)
        }
    }
    
    # Cache for 5 minutes
    current_app.redis.setex(cache_key, 300, json.dumps(dashboard_data))
    
    return jsonify(dashboard_data)

@admin_bp.route('/parking-lots', methods=['POST'])
@admin_required()
def create_parking_lot():
    data = request.get_json()
    
    required_fields = ['name', 'prime_location_name', 'price', 'address', 'pincode', 'max_spots']
    if not all(field in data for field in required_fields):
        return jsonify({'error': 'All fields are required'}), 400
    
    db = get_db()
    try:
        # Create parking lot
        cursor = db.execute(
            '''INSERT INTO parking_lots (name, prime_location_name, price, address, pincode, max_spots) 
               VALUES (?, ?, ?, ?, ?, ?)''',
            (data['name'], data['prime_location_name'], float(data['price']), 
             data['address'], data['pincode'], int(data['max_spots']))
        )
        lot_id = cursor.lastrowid
        
        # Create parking spots
        for i in range(int(data['max_spots'])):
            db.execute(
                'INSERT INTO parking_spots (lot_id, status) VALUES (?, ?)',
                (lot_id, 'A')  # A = Available
            )
        
        db.commit()
        
        # Clear cache (with fallback)
        try:
            current_app.redis.delete("admin:dashboard")
        except:
            pass  # Redis not available
        
        return jsonify({'message': 'Parking lot created successfully', 'lot_id': lot_id}), 201
    
    except Exception as e:
        return jsonify({'error': 'Failed to create parking lot'}), 500

@admin_bp.route('/parking-lots/<int:lot_id>', methods=['PUT'])
@admin_required()
def update_parking_lot(lot_id):
    data = request.get_json()
    db = get_db()
    
    try:
        # Get current lot info
        current_lot = db.execute('SELECT * FROM parking_lots WHERE id = ?', (lot_id,)).fetchone()
        if not current_lot:
            return jsonify({'error': 'Parking lot not found'}), 404
        
        # Update parking lot
        db.execute(
            '''UPDATE parking_lots SET name = ?, prime_location_name = ?, price = ?, 
               address = ?, pincode = ?, max_spots = ? WHERE id = ?''',
            (data.get('name', current_lot['name']),
             data.get('prime_location_name', current_lot['prime_location_name']),
             float(data.get('price', current_lot['price'])),
             data.get('address', current_lot['address']),
             data.get('pincode', current_lot['pincode']),
             int(data.get('max_spots', current_lot['max_spots'])),
             lot_id)
        )
        
        # Handle spot count changes
        new_max_spots = int(data.get('max_spots', current_lot['max_spots']))
        current_spots = db.execute('SELECT COUNT(*) as count FROM parking_spots WHERE lot_id = ?', (lot_id,)).fetchone()['count']
        
        if new_max_spots > current_spots:
            # Add new spots
            for i in range(new_max_spots - current_spots):
                db.execute('INSERT INTO parking_spots (lot_id, status) VALUES (?, ?)', (lot_id, 'A'))
        elif new_max_spots < current_spots:
            # Remove spots (only available ones)
            spots_to_remove = current_spots - new_max_spots
            available_spots = db.execute(
                'SELECT id FROM parking_spots WHERE lot_id = ? AND status = "A" LIMIT ?',
                (lot_id, spots_to_remove)
            ).fetchall()
            
            if len(available_spots) < spots_to_remove:
                return jsonify({'error': 'Cannot reduce spots, some are occupied'}), 400
            
            for spot in available_spots:
                db.execute('DELETE FROM parking_spots WHERE id = ?', (spot['id'],))
        
        db.commit()
        
        # Clear cache
        current_app.redis.delete("admin:dashboard")
        
        return jsonify({'message': 'Parking lot updated successfully'})
    
    except Exception as e:
        return jsonify({'error': 'Failed to update parking lot'}), 500

@admin_bp.route('/parking-lots/<int:lot_id>', methods=['DELETE'])
@admin_required()
def delete_parking_lot(lot_id):
    db = get_db()
    
    # Check if any spots are occupied
    occupied_count = db.execute(
        'SELECT COUNT(*) as count FROM parking_spots WHERE lot_id = ? AND status = "O"',
        (lot_id,)
    ).fetchone()['count']
    
    if occupied_count > 0:
        return jsonify({'error': 'Cannot delete lot, some spots are occupied'}), 400
    
    try:
        # Delete spots first (foreign key constraint)
        db.execute('DELETE FROM parking_spots WHERE lot_id = ?', (lot_id,))
        # Delete lot
        db.execute('DELETE FROM parking_lots WHERE id = ?', (lot_id,))
        db.commit()
        
        # Clear cache
        current_app.redis.delete("admin:dashboard")
        
        return jsonify({'message': 'Parking lot deleted successfully'})
    
    except Exception as e:
        return jsonify({'error': 'Failed to delete parking lot'}), 500

@admin_bp.route('/parking-spots/status', methods=['GET'])
@admin_required()
def get_parking_spots_status():
    db = get_db()
    
    cache_key = "admin:spots_status"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    spots = db.execute('''
        SELECT ps.*, pl.name as lot_name, u.username, u.name as user_name, 
               r.parking_timestamp, r.parking_cost
        FROM parking_spots ps 
        JOIN parking_lots pl ON ps.lot_id = pl.id 
        LEFT JOIN reservations r ON ps.id = r.spot_id AND r.leaving_timestamp IS NULL 
        LEFT JOIN users u ON r.user_id = u.id
        ORDER BY pl.name, ps.id
    ''').fetchall()
    
    spots_data = [dict(spot) for spot in spots]
    
    # Cache for 2 minutes
    current_app.redis.setex(cache_key, 120, json.dumps(spots_data))
    
    return jsonify({'spots': spots_data})

@admin_bp.route('/users', methods=['GET'])
@admin_required()
def get_users():
    db = get_db()
    
    cache_key = "admin:users"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    users = db.execute('SELECT id, username, name, age FROM users WHERE role = "user"').fetchall()
    users_data = [dict(user) for user in users]
    
    # Cache for 10 minutes
    current_app.redis.setex(cache_key, 600, json.dumps(users_data))
    
    return jsonify({'users': users_data})

# Duplicate functions removed - using the first versions above