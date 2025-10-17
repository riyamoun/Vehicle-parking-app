from flask import Blueprint, jsonify, current_app
from database import get_db
import json

parking_bp = Blueprint('parking', __name__)

@parking_bp.route('/lots', methods=['GET'])
def get_parking_lots():
    """Get all parking lots with availability info - Public endpoint"""
    db = get_db()
    
    cache_key = "public:parking_lots"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    lots = db.execute('''
        SELECT pl.*, 
               COUNT(ps.id) as total_spots,
               SUM(CASE WHEN ps.status = 'A' THEN 1 ELSE 0 END) as available_spots,
               SUM(CASE WHEN ps.status = 'O' THEN 1 ELSE 0 END) as occupied_spots
        FROM parking_lots pl 
        LEFT JOIN parking_spots ps ON pl.id = ps.lot_id 
        GROUP BY pl.id
        ORDER BY pl.name
    ''').fetchall()
    
    lots_data = [dict(lot) for lot in lots]
    
    # Cache for 1 minute (frequent updates expected)
    current_app.redis.setex(cache_key, 60, json.dumps(lots_data))
    
    return jsonify({'parking_lots': lots_data})

@parking_bp.route('/lots/<int:lot_id>/spots', methods=['GET'])
def get_lot_spots(lot_id):
    """Get all spots in a specific parking lot"""
    db = get_db()
    
    cache_key = f"lot:{lot_id}:spots"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    # Check if lot exists
    lot = db.execute('SELECT * FROM parking_lots WHERE id = ?', (lot_id,)).fetchone()
    if not lot:
        return jsonify({'error': 'Parking lot not found'}), 404
    
    spots = db.execute('''
        SELECT ps.*, r.parking_timestamp, u.name as user_name
        FROM parking_spots ps 
        LEFT JOIN reservations r ON ps.id = r.spot_id AND r.leaving_timestamp IS NULL
        LEFT JOIN users u ON r.user_id = u.id
        WHERE ps.lot_id = ?
        ORDER BY ps.id
    ''', (lot_id,)).fetchall()
    
    spots_data = {
        'lot': dict(lot),
        'spots': [dict(spot) for spot in spots]
    }
    
    # Cache for 30 seconds (real-time updates needed)
    current_app.redis.setex(cache_key, 30, json.dumps(spots_data))
    
    return jsonify(spots_data)

@parking_bp.route('/stats', methods=['GET'])
def get_parking_stats():
    """Get overall parking statistics - Public endpoint"""
    db = get_db()
    
    cache_key = "public:parking_stats"
    cached_data = current_app.redis.get(cache_key)
    
    if cached_data:
        return jsonify(json.loads(cached_data))
    
    # Overall statistics
    total_lots = db.execute('SELECT COUNT(*) as count FROM parking_lots').fetchone()['count']
    total_spots = db.execute('SELECT COUNT(*) as count FROM parking_spots').fetchone()['count']
    occupied_spots = db.execute('SELECT COUNT(*) as count FROM parking_spots WHERE status = "O"').fetchone()['count']
    available_spots = total_spots - occupied_spots
    
    # Today's bookings
    today_bookings = db.execute('''
        SELECT COUNT(*) as count 
        FROM reservations 
        WHERE DATE(parking_timestamp) = DATE('now')
    ''').fetchone()['count']
    
    # Most popular lots (by booking count)
    popular_lots = db.execute('''
        SELECT pl.name, COUNT(r.id) as booking_count
        FROM parking_lots pl
        LEFT JOIN parking_spots ps ON pl.id = ps.lot_id
        LEFT JOIN reservations r ON ps.id = r.spot_id
        GROUP BY pl.id, pl.name
        ORDER BY booking_count DESC
        LIMIT 5
    ''').fetchall()
    
    stats_data = {
        'overview': {
            'total_lots': total_lots,
            'total_spots': total_spots,
            'occupied_spots': occupied_spots,
            'available_spots': available_spots,
            'occupancy_rate': round((occupied_spots / total_spots * 100) if total_spots > 0 else 0, 1)
        },
        'today_bookings': today_bookings,
        'popular_lots': [dict(lot) for lot in popular_lots]
    }
    
    # Cache for 2 minutes
    current_app.redis.setex(cache_key, 120, json.dumps(stats_data))
    
    return jsonify(stats_data)