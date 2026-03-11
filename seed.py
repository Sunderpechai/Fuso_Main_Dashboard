"""
Seed script to populate database with demo data
Run with: flask seed or python seed.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import get_db, init_db
from datetime import datetime, timedelta
import random

def seed_data():
    print("Initializing database...")
    init_db()
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if data already exists
    existing_users = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users > 0:
        response = input("Database already has data. Do you want to reset and reseed? (yes/no): ")
        if response.lower() != 'yes':
            print("Seeding cancelled.")
            conn.close()
            return
        # Reset tables
        cursor.execute("DELETE FROM readings")
        cursor.execute("DELETE FROM production")
        cursor.execute("DELETE FROM meters")
        cursor.execute("DELETE FROM plants")
        cursor.execute("DELETE FROM users")
        conn.commit()
    
    print("Creating users...")
    # Create users
    users = [
        ('Admin', 'admin@elforge.com', 'admin123', 'admin'),
        ('Operator', 'operator@elforge.com', 'operator123', 'operator'),
        ('Manager', 'manager@elforge.com', 'manager123', 'manager')
    ]
    cursor.executemany("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)", users)
    
    print("Creating plants...")
    # Create plants (without specifying ID)
    plants = [
        ('Archi & Automotive', 'ARCHI', 'Chennai - Unit 1', 'active'),
        ('IG Plant', 'IG', 'Chennai - Unit 2', 'active'),
        ('Utility Plant', 'UTIL', 'Chennai - Central', 'active')
    ]
    cursor.executemany("INSERT INTO plants (name, code, location, status) VALUES (?, ?, ?, ?)", plants)
    
    print("Creating meters...")
    # Create meters (without specifying ID to let SQLite auto-increment)
    meters = [
        # Archi & Automotive meters
        (1, 'Main Incomer - ARCHI', 'main', 'kWh', 'active'),
        (1, 'Utilities - Lighting', 'utility', 'kWh', 'active'),
        (1, 'Utilities - HVAC', 'utility', 'kWh', 'active'),
        (1, 'Utilities - Compressed Air', 'utility', 'kWh', 'active'),
        # IG Plant meters
        (2, 'Main Incomer - IG', 'main', 'kWh', 'active'),
        (2, 'Utilities - Lighting', 'utility', 'kWh', 'active'),
        (2, 'Utilities - HVAC', 'utility', 'kWh', 'active'),
        (2, 'Utilities - Water Treatment', 'utility', 'kWh', 'active'),
        # Utility Plant meters
        (3, 'Main Incomer - UTIL', 'main', 'kWh', 'active'),
        (3, 'DG Set 1', 'utility', 'kWh', 'active'),
        (3, 'DG Set 2', 'utility', 'kWh', 'active'),
        (3, 'Solar Generation', 'utility', 'kWh', 'active'),
    ]
    cursor.executemany("INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)", meters)
    
    print("Generating 60 days of readings and production data...")
    
    # Generate 60 days of data
    today = datetime.now().date()
    start_date = today - timedelta(days=60)
    
    for days_ago in range(60):
        date = start_date + timedelta(days=days_ago)
        
        # Skip some dates randomly for realism
        if random.random() < 0.1:
            continue
            
        # Generate readings for each meter
        for meter_id in range(1, 13):
            # Base consumption varies by meter type
            if meter_id in [1, 5, 9]:  # Main incomers
                base = random.uniform(800, 2000)
            elif meter_id in [2, 6, 10]:  # Lighting
                base = random.uniform(50, 150)
            elif meter_id in [3, 7, 11]:  # HVAC/DG
                base = random.uniform(200, 500)
            else:  # Other utilities
                base = random.uniform(100, 300)
            
            # Add some variation by day of week
            if date.weekday() >= 5:  # Weekend
                base *= 0.6
            
            opening = random.uniform(1000, 5000)
            closing = opening + base + random.uniform(-50, 50)
            
            consumption = closing - opening
            if consumption < 0:
                consumption = base
            
            shift = random.choice(['A', 'B', 'C'])
            notes = '' if random.random() > 0.2 else f"Reading taken by operator {random.choice(['John', 'Mike', 'Steve'])}"
            
            cursor.execute('''INSERT INTO readings (meter_id, date, opening, closing, consumption, shift, notes) 
                           VALUES (?, ?, ?, ?, ?, ?, ?)''',
                         (meter_id, date, round(opening, 2), round(closing, 2), round(consumption, 2), shift, notes))
        
        # Generate production data for each plant
        for plant_id in range(1, 4):
            # Production only for main plants, not utility
            if plant_id == 3:
                continue
                
            if plant_id == 1:  # Archi & Automotive
                base_qty = random.uniform(200, 500)
            else:  # IG Plant
                base_qty = random.uniform(150, 400)
            
            # Weekend reduction
            if date.weekday() >= 5:
                base_qty *= 0.5
            
            quantity = base_qty + random.uniform(-30, 30)
            if quantity < 0:
                quantity = base_qty
                
            shift = random.choice(['A', 'B', 'C'])
            notes = '' if random.random() > 0.3 else f"Production as per plan {random.choice(['P1', 'P2', 'P3'])}"
            
            cursor.execute('''INSERT INTO production (plant_id, date, quantity, shift, notes) 
                           VALUES (?, ?, ?, ?, ?)''',
                         (plant_id, date, round(quantity, 2), shift, notes))
    
    conn.commit()
    conn.close()
    
    print("\n" + "="*50)
    print("SEEDING COMPLETE!")
    print("="*50)
    print("\nDemo Users:")
    print("  Admin:    admin@elforge.com / admin123")
    print("  Operator: operator@elforge.com / operator123")
    print("  Manager:  manager@elforge.com / manager123")
    print("\nPlants Created: 3")
    print("Meters Created: 12")
    print("Readings Generated: ~720 (60 days x 12 meters)")
    print("Production Records: ~108 (60 days x 2 plants)")
    print("\nRun 'flask run' or 'python run.py' to start the server")

if __name__ == '__main__':
    seed_data()
