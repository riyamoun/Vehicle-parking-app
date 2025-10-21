from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from database import get_db, hash_password, verify_password
import json
import hashlib
from functools import wraps

auth_bp = Blueprint('auth', __name__)


def rate_limit(rule: str):
    """Runtime-safe decorator to apply Flask-Limiter rules if limiter is initialized on the app."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            try:
                limiter = getattr(current_app, 'limiter', None)
                if not limiter and hasattr(current_app, 'extensions'):
                    limiter = current_app.extensions.get('limiter')
                if limiter:
                    return limiter.limit(rule)(f)(*args, **kwargs)
            except Exception:
                pass
            return f(*args, **kwargs)
        return wrapped
    return decorator


@auth_bp.route('/login', methods=['POST'])
@rate_limit('5 per minute')
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    db = get_db()
    user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

    password_ok = False
    if user:
        stored = user['password']

        # Try modern verify
        if verify_password(stored, password):
            password_ok = True
        else:
            # Compatibility check: older installs may have raw sha256 hex
            try:
                if len(stored) == 64 and all(c in '0123456789abcdef' for c in stored.lower()):
                    sha = hashlib.sha256(password.encode()).hexdigest()
                    if sha == stored:
                        password_ok = True
                        # Upgrade hash to PBKDF2 (store new hash)
                        try:
                            new_hash = hash_password(password)
                            db.execute('UPDATE users SET password = ? WHERE id = ?', (new_hash, user['id']))
                            db.commit()
                            current_app.logger.info(f"Upgraded password hash for user {user['username']}")
                        except Exception:
                            current_app.logger.exception('Failed to upgrade password hash')
            except Exception:
                pass

    if user and password_ok:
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
        except Exception:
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
@rate_limit('3 per minute')
def register():
    data = request.get_json() or {}
    name = data.get('name')
    age = data.get('age')
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')

    if not all([name, age, username, password]):
        return jsonify({'error': 'All fields are required'}), 400

    db = get_db()
    try:
        db.execute(
            'INSERT INTO users (username, password, name, age, role, email) VALUES (?, ?, ?, ?, ?, ?)', 
            (username, hash_password(password), name, int(age), 'user', email)
        )
        db.commit()
        return jsonify({'message': 'Registration successful'}), 201
    except Exception:
        current_app.logger.exception('Registration failed')
        return jsonify({'error': 'Username already exists or invalid data'}), 409


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    try:
        user_id = int(get_jwt_identity())
        current_app.logger.debug(f"Profile request for user_id: {user_id}")

        # Get from database
        db = get_db()
        user = db.execute('SELECT id, username, name, age, role, email FROM users WHERE id = ?', (user_id,)).fetchone()

        if user:
            user_data = dict(user)
            return jsonify({'user': user_data})

        return jsonify({'error': 'User not found'}), 404

    except Exception as e:
        current_app.logger.exception('Profile error')
        return jsonify({'error': 'Failed to get profile', 'details': str(e)}), 500


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    name = data.get('name')
    age = data.get('age')
    password = data.get('password')
    email = data.get('email')

    if not name or not age:
        return jsonify({'error': 'Name and age are required'}), 400

    db = get_db()
    try:
        if password:
            db.execute(
                'UPDATE users SET name = ?, age = ?, password = ?, email = ? WHERE id = ?',
                (name, int(age), hash_password(password), email, user_id)
            )
        else:
            db.execute(
                'UPDATE users SET name = ?, age = ?, email = ? WHERE id = ?',
                (name, int(age), email, user_id)
            )
        db.commit()

        # Update cache (best-effort)
        try:
            current_app.redis.delete(f"user:{user_id}")
        except Exception:
            pass

        return jsonify({'message': 'Profile updated successfully'})
    except Exception as e:
        current_app.logger.exception('Failed to update profile')
        return jsonify({'error': 'Failed to update profile'}), 500
