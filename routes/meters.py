from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db

meters_bp = Blueprint('meters', __name__)

@meters_bp.route('', methods=['GET'])
@jwt_required()
def get_meters():
    plant_id = request.args.get('plant_id')
    conn = get_db()
    if plant_id:
        meters = conn.execute('SELECT * FROM meters WHERE plant_id = ? ORDER BY type, name', (plant_id,)).fetchall()
    else:
        meters = conn.execute('SELECT m.*, p.name as plant_name FROM meters m JOIN plants p ON m.plant_id = p.id ORDER BY p.name, m.type, m.name').fetchall()
    conn.close()
    return jsonify([dict(m) for m in meters]), 200

@meters_bp.route('', methods=['POST'])
@jwt_required()
def create_meter():
    data = request.get_json()
    conn = get_db()
    try:
        conn.execute('INSERT INTO meters (plant_id, name, type, unit, status) VALUES (?, ?, ?, ?, ?)',
                    (data['plant_id'], data['name'], data.get('type', 'utility'), data.get('unit', 'kWh'), data.get('status', 'active')))
        conn.commit()
        meter_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        meter = conn.execute('SELECT * FROM meters WHERE id = ?', (meter_id,)).fetchone()
        conn.close()
        return jsonify(dict(meter)), 201
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@meters_bp.route('/<int:meter_id>', methods=['PUT'])
@jwt_required()
def update_meter(meter_id):
    data = request.get_json()
    conn = get_db()
    conn.execute('''UPDATE meters SET plant_id = ?, name = ?, type = ?, unit = ?, status = ? WHERE id = ?''',
                (data['plant_id'], data['name'], data.get('type'), data.get('unit'), data.get('status'), meter_id))
    conn.commit()
    meter = conn.execute('SELECT * FROM meters WHERE id = ?', (meter_id,)).fetchone()
    conn.close()
    return jsonify(dict(meter)), 200

@meters_bp.route('/<int:meter_id>', methods=['DELETE'])
@jwt_required()
def delete_meter(meter_id):
    identity = get_jwt_identity()
    if identity.get('role') != 'admin':
        return jsonify({'error': 'Admin only'}), 403
    
    conn = get_db()
    conn.execute('DELETE FROM meters WHERE id = ?', (meter_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Meter deleted'}), 200
