from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required
from database import init_db, create_admin
from dotenv import load_dotenv
import os
from datetime import datetime

# Load environment variables
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-for-parking-app')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = False  # For development
    app.config['JWT_ALGORITHM'] = 'HS256'  # Specify algorithm
    
    # Initialize extensions
    CORS(app)
    jwt = JWTManager(app)
    # JWT Manager set up; limiter will be configured after Redis initialization so
    # it can use Redis storage when available (recommended).
    
    # JWT Error Handlers with enhanced logging
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        print(f"🔴 JWT: Token expired for user {jwt_payload.get('sub')}")
        return jsonify({'error': 'Token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        print(f"🔴 JWT: Invalid token - {error}")
        return jsonify({'error': 'Invalid token', 'details': str(error)}), 422
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        print(f"🔴 JWT: Missing token - {error}")
        return jsonify({'error': 'Authorization token required'}), 401
    
    @jwt.additional_claims_loader
    def add_claims_to_jwt(identity):
        return {'user_id': identity}
    
    @jwt.user_identity_loader
    def user_identity_lookup(user):
        return user
    
    # Initialize Redis (with fallback)
    redis_available = False
    try:
        import redis
        app.redis = redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379/0'))
        # Test connection
        app.redis.ping()
        redis_available = True
        print("✅ Redis connected successfully!")
    except Exception as e:
        print(f"⚠️ Redis not available: {e}")
        print("💡 Using memory cache fallback")
        # Simple in-memory cache fallback
        app.redis = type('MockRedis', (), {
            'get': lambda self, key: None,
            'set': lambda self, key, value: None,
            'setex': lambda self, key, timeout, value: None,
            'delete': lambda self, key: None,
            'ping': lambda self: True
        })()

    # Optionally initialize Flask-Limiter if installed. Initialize after Redis so
    # a Redis storage backend can be used for rate limiting when available.
    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        # Use Redis storage only if Redis connection is verified; otherwise use in-memory storage
        if redis_available:
            storage = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        else:
            storage = 'memory://'

        limiter = Limiter(key_func=get_remote_address, storage_uri=storage,
                          default_limits=["200 per day", "50 per hour"]) 
        limiter.init_app(app)
        app.limiter = limiter
    except Exception:
        app.limiter = None
    
    # Initialize database
    init_db()
    
    # Run lightweight migrations to keep existing DBs compatible
    try:
        from database import migrate_db
        migrate_db()
    except Exception as e:
        print(f"⚠️ DB migration skipped/failed: {e}")
    create_admin()

    # EXPORT_DIR config for task-generated files
    export_dir = os.path.abspath(os.getenv('EXPORT_DIR', os.path.join(app.instance_path, 'exports')))
    os.makedirs(export_dir, exist_ok=True)
    app.config['EXPORT_DIR'] = export_dir
    # Export to environment so tasks (which read os.getenv) use the same directory
    try:
        os.environ['EXPORT_DIR'] = export_dir
    except Exception:
        pass
    
    # Register API blueprints
    from api.auth import auth_bp
    from api.admin import admin_bp
    from api.user import user_bp
    from api.parking import parking_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(parking_bp, url_prefix='/api/parking')
    
    # Debug endpoint to check database
    from flask_jwt_extended import get_jwt_identity, jwt_required

    def is_admin(user_id: int) -> bool:
        from database import get_db
        db = get_db()
        u = db.execute('SELECT role FROM users WHERE id = ?', (user_id,)).fetchone()
        return bool(u and u['role'] == 'admin')

    @app.route('/api/debug/db')
    @jwt_required()
    def debug_db():
        try:
            user_id = int(get_jwt_identity())
            if not is_admin(user_id):
                return jsonify({'error': 'Admin access required'}), 403
        except Exception:
            return jsonify({'error': 'Unauthorized'}), 401

        from database import get_db
        db = get_db()
        users = db.execute('SELECT id, username, name, role FROM users').fetchall()
        lots = db.execute('SELECT * FROM parking_lots').fetchall()
        spots = db.execute('SELECT * FROM parking_spots').fetchall()
        return jsonify({
            'users': [dict(u) for u in users],
            'parking_lots': [dict(l) for l in lots], 
            'parking_spots': [dict(s) for s in spots]
        })
    
    # Simple test endpoint (no auth required)
    @app.route('/api/test')
    def test():
        return jsonify({
            'status': 'success',
            'message': 'API is working!',
            'timestamp': datetime.now().isoformat()
        })
    
    # Test JWT endpoint
    @app.route('/api/test-jwt')
    @jwt_required()
    def test_jwt():
        from flask_jwt_extended import get_jwt_identity
        user_id = int(get_jwt_identity())
        return jsonify({
            'status': 'success',
            'message': 'JWT is working!',
            'user_id': user_id
        })
    
    # Serve Vue.js static files
    @app.route('/')
    def serve_vue_root():
        return app.send_static_file('index.html')
    
    @app.route('/<path:path>')
    def serve_vue(path=''):
        # Try to serve the requested file, fallback to index.html for SPA routing
        try:
            return app.send_static_file(path)
        except:
            return app.send_static_file('index.html')
    
    return app

if __name__ == '__main__':
    app = create_app()
    print("🚀 Starting Vehicle Parking App v2...")
    print("📱 Open: http://localhost:5000")
    print("👤 Admin login: username='admin', password='admin123'")
    app.run(debug=False, port=5000)