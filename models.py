import sqlite3
from datetime import datetime, timedelta
import random

DATABASE = 'ems.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'operator',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS plants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        location TEXT,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS meters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plant_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        type TEXT DEFAULT 'utility',
        unit TEXT DEFAULT 'kWh',
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (plant_id) REFERENCES plants(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        meter_id INTEGER NOT NULL,
        date DATE NOT NULL,
        opening REAL DEFAULT 0,
        closing REAL DEFAULT 0,
        consumption REAL DEFAULT 0,
        shift TEXT DEFAULT 'A',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (meter_id) REFERENCES meters(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS production (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plant_id INTEGER NOT NULL,
        date DATE NOT NULL,
        quantity REAL DEFAULT 0,
        shift TEXT DEFAULT 'A',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (plant_id) REFERENCES plants(id)
    )''')
    
    # Settings table
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT UNIQUE NOT NULL,
        value TEXT,
        description TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Alerts table
    c.execute('''CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plant_id INTEGER,
        meter_id INTEGER,
        alert_type TEXT NOT NULL,
        message TEXT NOT NULL,
        threshold REAL,
        current_value REAL,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        acknowledged_at TIMESTAMP,
        FOREIGN KEY (plant_id) REFERENCES plants(id),
        FOREIGN KEY (meter_id) REFERENCES meters(id)
    )''')
    
    existing_users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users == 0:
        c.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                 ('Admin', 'admin@elforge.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIq.z7NQeG', 'admin'))
        c.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                 ('Operator', 'operator@elforge.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIq.z7NQeG', 'operator'))
        
        # Default settings
        settings = [
            ('tariff_rate', '8.50', 'Cost per kWh'),
            ('currency', 'INR', 'Currency symbol'),
            ('high_consumption_threshold', '1000', 'Alert threshold for high consumption'),
            ('low_power_factor_threshold', '0.85', 'Minimum acceptable power factor'),
            ('company_name', 'ELFORGE Energy Monitoring', 'Company name'),
            ('company_address', 'Vel Tech University, Chennai', 'Company address'),
            ('alert_email', 'admin@elforge.com', 'Email for alert notifications'),
        ]
        c.executemany("INSERT INTO settings (key, value, description) VALUES (?, ?, ?)", settings)
        
        c.execute("INSERT INTO plants (name, code, location, status) VALUES (?, ?, ?, ?)",
                 ('Archi & Automotive', 'ARCHI', 'Chennai', 'active'))
        c.execute("INSERT INTO plants (name, code, location, status) VALUES (?, ?, ?, ?)",
                 ('IG Plant', 'IG', 'Chennai', 'active'))
        
        c.execute("INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)",
                 (1, 'Main Incomer', 'main', 'kWh', 'active'))
        c.execute("INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)",
                 (1, 'Utilities - Power', 'utility', 'kWh', 'active'))
        c.execute("INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)",
                 (2, 'Main Incomer', 'main', 'kWh', 'active'))
        c.execute("INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)",
                 (2, 'Utilities - Power', 'utility', 'kWh', 'active'))
        
        today = datetime.now().date()
        for days_ago in range(60):
            date = today - timedelta(days=days_ago)
            for meter_id in range(1, 5):
                opening = random.uniform(1000, 5000)
                closing = opening + random.uniform(100, 500)
                consumption = closing - opening
                shift = random.choice(['A', 'B', 'C'])
                
                c.execute('''INSERT INTO readings (meter_id, date, opening, closing, consumption, shift)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                    (meter_id, date, opening, closing, consumption, shift))
            
            for plant_id in range(1, 3):
                quantity = random.uniform(100, 1000)
                shift = random.choice(['A', 'B', 'C'])
                
                c.execute('''INSERT INTO production (plant_id, date, quantity, shift)
                    VALUES (?, ?, ?, ?)''',
                    (plant_id, date, quantity, shift))
    
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
