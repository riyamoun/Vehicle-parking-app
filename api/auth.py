from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from database import get_db, hash_password
import json

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    db = get_db()
    user = db.execute(
        'SELECT * FROM users WHERE username = ? AND password = ?', 
        (username, hash_password(password))
    ).fetchone()
    
    if user:
        access_token = create_access_token(identity=str(user['id']))
        
        # Cache user info in Redis (with fallback)
        user_data = {
            'id': user['id'],
            'username': user['username'],
            'name': user['name'],
            'role': user['role']
        }
        try:
            if hasattr(current_app, 'redis'):
                current_app.redis.setex(f"user:{user['id']}", 3600, json.dumps(user_data))
        except:
            pass  # Redis not available, skip caching
        
        return jsonify({
            'access_token': access_token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'name': user['name'],
                'role': user['role']
            }
        })
    
    return jsonify({'error': 'Invalid credentials'}), 401

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name')
    age = data.get('age')
    username = data.get('username')
    password = data.get('password')
    
    if not all([name, age, username, password]):
        return jsonify({'error': 'All fields are required'}), 400
    
    db = get_db()
    try:
        db.execute(
            'INSERT INTO users (username, password, name, age, role) VALUES (?, ?, ?, ?, ?)', 
            (username, hash_password(password), name, int(age), 'user')
        )
        db.commit()
        return jsonify({'message': 'Registration successful'}), 201
    except Exception as e:
        return jsonify({'error': 'Username already exists'}), 409

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        user_id = int(get_jwt_identity())
        print(f"Profile request for user_id: {user_id}")
        
        # Get from database
        db = get_db()
        user = db.execute('SELECT id, username, name, age, role FROM users WHERE id = ?', (user_id,)).fetchone()
        
        if user:
            user_data = dict(user)
            print(f"Found user: {user_data}")
            return jsonify({'user': user_data})
        
        print(f"User not found for id: {user_id}")
        return jsonify({'error': 'User not found'}), 404
        
    except Exception as e:
        print(f"Profile error: {e}")
        return jsonify({'error': 'Failed to get profile', 'details': str(e)}), 500

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    data = request.get_json()
    
    name = data.get('name')
    age = data.get('age')
    password = data.get('password')
    
    if not name or not age:
        return jsonify({'error': 'Name and age are required'}), 400
    
    db = get_db()
    try:
        if password:
            db.execute(
                'UPDATE users SET name = ?, age = ?, password = ? WHERE id = ?',
                (name, int(age), hash_password(password), user_id)
            )
        else:
            db.execute(
                'UPDATE users SET name = ?, age = ? WHERE id = ?',
                (name, int(age), user_id)
            )
        db.commit()
        
        # Update cache (best-effort)
        try:
            current_app.redis.delete(f"user:{user_id}")
        except Exception:
            pass
        
        return jsonify({'message': 'Profile updated successfully'})
    except Exception as e:
        return jsonify({'error': 'Failed to update profile'}), 500