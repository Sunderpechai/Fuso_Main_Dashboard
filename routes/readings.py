from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db
import sqlite3

readings_bp = Blueprint('readings', __name__)

@readings_bp.route('', methods=['GET'])
@jwt_required()
def get_readings():
    meter_id = request.args.get('meter_id')
    plant_id = request.args.get('plant_id')
    date = request.args.get('date')
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    
    conn = get_db()
    query = '''SELECT r.*, m.name as meter_name, m.type, m.unit, p.name as plant_name 
               FROM readings r 
               JOIN meters m ON r.meter_id = m.id 
               JOIN plants p ON m.plant_id = p.id
               WHERE 1=1'''
    params = []
    
    if meter_id:
        query += ' AND r.meter_id = ?'
        params.append(meter_id)
    if plant_id:
        query += ' AND m.plant_id = ?'
        params.append(plant_id)
    if date:
        query += ' AND r.date = ?'
        params.append(date)
    if from_date:
        query += ' AND r.date >= ?'
        params.append(from_date)
    if to_date:
        query += ' AND r.date <= ?'
        params.append(to_date)
    
    query += ' ORDER BY r.date DESC, m.name'
    
    readings = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in readings]), 200

@readings_bp.route('', methods=['POST'])
@jwt_required()
def create_reading():
    data = request.get_json()
    opening = float(data.get('opening', 0))
    closing = float(data.get('closing', 0))
    consumption = closing - opening
    
    conn = get_db()
    try:
        conn.execute('''INSERT INTO readings (meter_id, date, opening, closing, consumption, shift, notes) 
                    VALUES (?, ?, ?, ?, ?, ?, ?)''',
                    (data['meter_id'], data['date'], opening, closing, consumption, data.get('shift', 'A'), data.get('notes', '')))
        conn.commit()
        reading_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        reading = conn.execute('''SELECT r.*, m.name as meter_name FROM readings r JOIN meters m ON r.meter_id = m.id WHERE r.id = ?''', (reading_id,)).fetchone()
        conn.close()
        return jsonify(dict(reading)), 201
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@readings_bp.route('/<int:reading_id>', methods=['PUT'])
@jwt_required()
def update_reading(reading_id):
    data = request.get_json()
    opening = float(data.get('opening', 0))
    closing = float(data.get('closing', 0))
    consumption = closing - opening
    
    conn = get_db()
    conn.execute('''UPDATE readings SET meter_id = ?, date = ?, opening = ?, closing = ?, consumption = ?, shift = ?, notes = ? WHERE id = ?''',
                (data['meter_id'], data['date'], opening, closing, consumption, data.get('shift', 'A'), data.get('notes', ''), reading_id))
    conn.commit()
    reading = conn.execute('SELECT * FROM readings WHERE id = ?', (reading_id,)).fetchone()
    conn.close()
    return jsonify(dict(reading)), 200

@readings_bp.route('/<int:reading_id>', methods=['DELETE'])
@jwt_required()
def delete_reading(reading_id):
    conn = get_db()
    conn.execute('DELETE FROM readings WHERE id = ?', (reading_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Reading deleted'}), 200
