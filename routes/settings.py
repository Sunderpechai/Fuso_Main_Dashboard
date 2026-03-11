from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import json
import bcrypt
from models import get_db

settings_bp = Blueprint('settings', __name__)

def is_admin():
    try:
        identity = get_jwt_identity()
        return identity and identity.get('role') == 'admin'
    except:
        return False

@settings_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    if not is_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    conn = get_db()
    users = conn.execute('SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return jsonify([dict(u) for u in users]), 200

@settings_bp.route('/users', methods=['POST'])
@jwt_required()
def create_user():
    if not is_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    data = request.get_json()
    
    if not all([data.get('name'), data.get('email'), data.get('password')]):
        return jsonify({'error': 'All fields required'}), 400
    
    hashed = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt())
    
    conn = get_db()
    try:
        conn.execute('INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
                    (data['name'], data['email'], hashed.decode('utf-8'), data.get('role', 'operator')))
        conn.commit()
        return jsonify({'message': 'User created successfully'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    finally:
        conn.close()

@settings_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    if not is_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    data = request.get_json()
    conn = get_db()
    
    if data.get('password'):
        hashed = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt())
        conn.execute('UPDATE users SET name = ?, email = ?, role = ?, password = ? WHERE id = ?',
                    (data['name'], data['email'], data['role'], hashed.decode('utf-8'), user_id))
    else:
        conn.execute('UPDATE users SET name = ?, email = ?, role = ? WHERE id = ?',
                    (data['name'], data['email'], data['role'], user_id))
    
    conn.commit()
    conn.close()
    return jsonify({'message': 'User updated successfully'}), 200

@settings_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    if not is_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'User deleted successfully'}), 200

@settings_bp.route('/all', methods=['GET'])
@jwt_required()
def get_settings():
    conn = get_db()
    settings = conn.execute('SELECT * FROM settings').fetchall()
    conn.close()
    
    settings_dict = {s['key']: s['value'] for s in settings}
    return jsonify(settings_dict), 200

@settings_bp.route('/update', methods=['POST'])
@jwt_required()
def update_settings():
    if not is_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    data = request.get_json()
    conn = get_db()
    
    for key, value in data.items():
        conn.execute('''INSERT OR REPLACE INTO settings (key, value, updated_at) 
                    VALUES (?, ?, CURRENT_TIMESTAMP)''', (key, value))
    
    conn.commit()
    conn.close()
    return jsonify({'message': 'Settings updated successfully'}), 200

@settings_bp.route('/alerts', methods=['GET'])
@jwt_required()
def get_alerts():
    status = request.args.get('status', 'active')
    
    conn = get_db()
    query = '''SELECT a.*, p.name as plant_name, m.name as meter_name 
               FROM alerts a 
               LEFT JOIN plants p ON a.plant_id = p.id 
               LEFT JOIN meters m ON a.meter_id = m.id'''
    
    if status:
        query += f" WHERE a.status = '{status}'"
    query += ' ORDER BY a.created_at DESC LIMIT 50'
    
    alerts = conn.execute(query).fetchall()
    conn.close()
    return jsonify([dict(a) for a in alerts]), 200

@settings_bp.route('/alerts/<int:alert_id>/acknowledge', methods=['POST'])
@jwt_required()
def acknowledge_alert(alert_id):
    conn = get_db()
    conn.execute('''UPDATE alerts SET status = 'acknowledged', acknowledged_at = CURRENT_TIMESTAMP 
                WHERE id = ?''', (alert_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Alert acknowledged'}), 200

@settings_bp.route('/alerts/check', methods=['POST'])
@jwt_required()
def check_alerts():
    """Check for high consumption and create alerts"""
    data = request.get_json()
    threshold = data.get('threshold', 1000)
    
    conn = get_db()
    
    # Get today's high consumption readings
    high_consumption = conn.execute('''SELECT r.*, m.name as meter_name, p.name as plant_name
                                    FROM readings r
                                    JOIN meters m ON r.meter_id = m.id
                                    JOIN plants p ON m.plant_id = p.id
                                    WHERE r.consumption > ? AND r.date = date('now')
                                    AND m.type = 'main' ''', (threshold,)).fetchall()
    
    alerts_created = 0
    for reading in high_consumption:
        # Check if alert already exists for this meter today
        existing = conn.execute('''SELECT id FROM alerts WHERE meter_id = ? AND date(created_at) = date('now') 
                                AND alert_type = 'high_consumption' ''', (reading['meter_id'],)).fetchone()
        
        if not existing:
            conn.execute('''INSERT INTO alerts (plant_id, meter_id, alert_type, message, threshold, current_value)
                        VALUES (?, ?, 'high_consumption', ?, ?, ?)''',
                       (reading['plant_id'], reading['meter_id'], 
                        f"High consumption alert: {reading['meter_name']} used {reading['consumption']:.2f} kWh",
                        threshold, reading['consumption']))
            alerts_created += 1
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': f'{alerts_created} alerts created'}), 200
