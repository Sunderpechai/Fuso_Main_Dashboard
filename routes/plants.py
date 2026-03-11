from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db

plants_bp = Blueprint('plants', __name__)

@plants_bp.route('', methods=['GET'])
@jwt_required()
def get_plants():
    conn = get_db()
    plants = conn.execute('SELECT * FROM plants ORDER BY name').fetchall()
    conn.close()
    return jsonify([dict(p) for p in plants]), 200

@plants_bp.route('', methods=['POST'])
@jwt_required()
def create_plant():
    identity = get_jwt_identity()
    if identity.get('role') != 'admin':
        return jsonify({'error': 'Admin only'}), 403
    
    data = request.get_json()
    conn = get_db()
    try:
        conn.execute('INSERT INTO plants (name, code, location, status) VALUES (?, ?, ?, ?)',
                    (data['name'], data['code'], data.get('location', ''), data.get('status', 'active')))
        conn.commit()
        plant_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        plant = conn.execute('SELECT * FROM plants WHERE id = ?', (plant_id,)).fetchone()
        conn.close()
        return jsonify(dict(plant)), 201
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@plants_bp.route('/<int:plant_id>', methods=['GET'])
@jwt_required()
def get_plant(plant_id):
    conn = get_db()
    plant = conn.execute('SELECT * FROM plants WHERE id = ?', (plant_id,)).fetchone()
    conn.close()
    if not plant:
        return jsonify({'error': 'Plant not found'}), 404
    return jsonify(dict(plant)), 200

@plants_bp.route('/<int:plant_id>', methods=['PUT'])
@jwt_required()
def update_plant(plant_id):
    identity = get_jwt_identity()
    if identity.get('role') != 'admin':
        return jsonify({'error': 'Admin only'}), 403
    
    data = request.get_json()
    conn = get_db()
    conn.execute('''UPDATE plants SET name = ?, code = ?, location = ?, status = ? WHERE id = ?''',
                (data['name'], data['code'], data.get('location', ''), data.get('status', 'active'), plant_id))
    conn.commit()
    plant = conn.execute('SELECT * FROM plants WHERE id = ?', (plant_id,)).fetchone()
    conn.close()
    return jsonify(dict(plant)), 200

@plants_bp.route('/<int:plant_id>', methods=['DELETE'])
@jwt_required()
def delete_plant(plant_id):
    identity = get_jwt_identity()
    if identity.get('role') != 'admin':
        return jsonify({'error': 'Admin only'}), 403
    
    conn = get_db()
    conn.execute('DELETE FROM plants WHERE id = ?', (plant_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Plant deleted'}), 200

@plants_bp.route('/<int:plant_id>/detail', methods=['GET'])
@jwt_required()
def get_plant_detail(plant_id):
    from datetime import datetime, timedelta
    
    conn = get_db()
    
    plant = conn.execute('SELECT * FROM plants WHERE id = ?', (plant_id,)).fetchone()
    if not plant:
        conn.close()
        return jsonify({'error': 'Plant not found'}), 404
    
    meters = conn.execute('SELECT * FROM meters WHERE plant_id = ?', (plant_id,)).fetchall()
    
    today = datetime.now().date().isoformat()
    current_month = datetime.now().date().replace(day=1).isoformat()
    
    today_energy = conn.execute('''SELECT SUM(r.consumption) as total 
                                   FROM readings r JOIN meters m ON r.meter_id = m.id
                                   WHERE m.plant_id = ? AND r.date = ? AND m.type = 'main' ''',
                                  (plant_id, today)).fetchone()['total'] or 0
    
    mtd_energy = conn.execute('''SELECT SUM(r.consumption) as total 
                                  FROM readings r JOIN meters m ON r.meter_id = m.id
                                  WHERE m.plant_id = ? AND r.date >= ? AND m.type = 'main' ''',
                                 (plant_id, current_month)).fetchone()['total'] or 0
    
    total_production = conn.execute('''SELECT SUM(quantity) as total FROM production 
                                        WHERE plant_id = ? AND date = ?''',
                                    (plant_id, today)).fetchone()['total'] or 0
    
    mtd_production = conn.execute('''SELECT SUM(quantity) as total FROM production 
                                     WHERE plant_id = ? AND date >= ?''',
                                   (plant_id, current_month)).fetchone()['total'] or 0
    
    # Last 30 days data for chart
    thirty_days_ago = (datetime.now() - timedelta(days=30)).date().isoformat()
    daily_data = conn.execute('''SELECT r.date, SUM(r.consumption) as consumption
                                 FROM readings r JOIN meters m ON r.meter_id = m.id
                                 WHERE m.plant_id = ? AND r.date >= ? AND m.type = 'main'
                                 GROUP BY r.date ORDER BY r.date''',
                                (plant_id, thirty_days_ago)).fetchall()
    
    conn.close()
    
    return jsonify({
        'plant': dict(plant),
        'meters': [dict(m) for m in meters],
        'kpis': {
            'today_energy': round(today_energy, 2),
            'mtd_energy': round(mtd_energy, 2),
            'today_production': round(total_production, 2),
            'mtd_production': round(mtd_production, 2),
            'efficiency': round(today_energy / total_production, 4) if total_production > 0 else 0
        },
        'daily_data': [{'date': d['date'], 'consumption': d['consumption']} for d in daily_data]
    }), 200

@plants_bp.route('/<int:plant_id>/production', methods=['GET'])
@jwt_required()
def get_plant_production(plant_id):
    from datetime import datetime, timedelta
    
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    
    if not from_date:
        from_date = (datetime.now() - timedelta(days=30)).date().isoformat()
    if not to_date:
        to_date = datetime.now().date().isoformat()
    
    conn = get_db()
    production = conn.execute('''SELECT * FROM production 
                                  WHERE plant_id = ? AND date >= ? AND date <= ?
                                  ORDER BY date DESC''',
                             (plant_id, from_date, to_date)).fetchall()
    conn.close()
    
    return jsonify([dict(p) for p in production]), 200
