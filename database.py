import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# SQLite helpers for better concurrency on Windows and small apps
SQLITE_TIMEOUT_SECS = 10

def hash_password(password: str) -> str:
    """Generate a salted password hash using Werkzeug (PBKDF2 by default).

    Keeps function name for backwards compatibility with existing code.
    """
    return generate_password_hash(password)

def verify_password(stored_hash: str, password: str) -> bool:
    """Verify a plaintext password against the stored hash."""
    try:
        return check_password_hash(stored_hash, password)
    except Exception:
        return False

def init_db():
    conn = sqlite3.connect('parking.db', timeout=SQLITE_TIMEOUT_SECS, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    # Improve concurrency & locking behavior
    try:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA foreign_keys=ON')
        c.execute('PRAGMA busy_timeout=10000')
    except Exception:
        pass
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        role TEXT NOT NULL,
        email TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS parking_lots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        prime_location_name TEXT NOT NULL,
        price REAL NOT NULL,
        address TEXT NOT NULL,
        pincode TEXT NOT NULL,
        max_spots INTEGER NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS parking_spots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lot_id INTEGER,
        status TEXT NOT NULL,
        FOREIGN KEY (lot_id) REFERENCES parking_lots(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        spot_id INTEGER,
        user_id INTEGER,
        parking_timestamp TEXT,
        leaving_timestamp TEXT,
        parking_cost REAL,
        FOREIGN KEY (spot_id) REFERENCES parking_spots(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    conn.commit()

    # Ensure lightweight migrations run for older DB files before inserting sample data
    try:
        migrate_db()
    except Exception:
        pass

    # Add sample data if tables are empty
    if c.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
        c.execute('INSERT INTO users (username, password, name, age, role, email) VALUES (?, ?, ?, ?, ?, ?)', 
                 ('admin', hash_password('admin123'), 'Admin', 30, 'admin', 'admin@example.com'))
        c.execute('INSERT INTO users (username, password, name, age, role, email) VALUES (?, ?, ?, ?, ?, ?)', 
                 ('user1', hash_password('user1234'), 'Amit Kumar', 25, 'user', 'amit.kumar@example.com'))
        c.execute('INSERT INTO users (username, password, name, age, role, email) VALUES (?, ?, ?, ?, ?, ?)', 
                 ('user2', hash_password('user5678'), 'Priya Singh', 28, 'user', 'priya.singh@example.com'))
    if c.execute('SELECT COUNT(*) FROM parking_lots').fetchone()[0] == 0:
        lots = [
            ('Central Mall', 'Connaught Place', 50.0, 'Main Road, City Center', '110001', 10),
            ('Airport Parking', 'IGI Airport', 100.0, 'Airport Road', '110002', 15),
            ('Metro Station', 'Rajiv Chowk', 30.0, 'Metro Lane', '110003', 8)
        ]
        for name, prime_location_name, price, address, pincode, max_spots in lots:
            c.execute('INSERT INTO parking_lots (name, prime_location_name, price, address, pincode, max_spots) VALUES (?, ?, ?, ?, ?, ?)', 
                      (name, prime_location_name, price, address, pincode, max_spots))
            lot_id = c.lastrowid
            for _ in range(max_spots):
                c.execute('INSERT INTO parking_spots (lot_id, status) VALUES (?, ?)', (lot_id, 'A'))
    conn.commit()
    conn.close()

def create_admin():
    pass  # Now handled in init_db with sample data

def get_db():
    conn = sqlite3.connect('parking.db', timeout=SQLITE_TIMEOUT_SECS, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=10000')
    except Exception:
        pass
    return conn

def migrate_db():
    """Lightweight migrations to align existing DBs with current schema."""
    conn = sqlite3.connect('parking.db', timeout=SQLITE_TIMEOUT_SECS, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    def has_column(table: str, column: str) -> bool:
        try:
            c.execute(f"PRAGMA table_info({table})")
            for row in c.fetchall():
                if row[1] == column:
                    return True
        except Exception:
            return False
        return False

    # Ensure reservations.parking_cost exists
    if not has_column('reservations', 'parking_cost'):
        try:
            c.execute('ALTER TABLE reservations ADD COLUMN parking_cost REAL')
            conn.commit()
        except Exception:
            # Ignore if migration runs concurrently or fails on some edge DBs
            pass

    # Ensure reservations.leaving_timestamp exists (older DBs may miss it)
    if not has_column('reservations', 'leaving_timestamp'):
        try:
            c.execute('ALTER TABLE reservations ADD COLUMN leaving_timestamp TEXT')
            conn.commit()
        except Exception:
            pass

    # Ensure users.email exists independently
    if not has_column('users', 'email'):
        try:
            c.execute('ALTER TABLE users ADD COLUMN email TEXT')
            conn.commit()
        except Exception:
            pass

    conn.close()
