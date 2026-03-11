from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db
import sqlite3

production_bp = Blueprint('production', __name__)

@production_bp.route('', methods=['GET'])
@jwt_required()
def get_production():
    plant_id = request.args.get('plant_id')
    date = request.args.get('date')
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    shift = request.args.get('shift')
    
    conn = get_db()
    query = '''SELECT p.*, pl.name as plant_name 
               FROM production p 
               JOIN plants pl ON p.plant_id = pl.id
               WHERE 1=1'''
    params = []
    
    if plant_id:
        query += ' AND p.plant_id = ?'
        params.append(plant_id)
    if date:
        query += ' AND p.date = ?'
        params.append(date)
    if from_date:
        query += ' AND p.date >= ?'
        params.append(from_date)
    if to_date:
        query += ' AND p.date <= ?'
        params.append(to_date)
    if shift:
        query += ' AND p.shift = ?'
        params.append(shift)
    
    query += ' ORDER BY p.date DESC, pl.name'
    
    production = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(p) for p in production]), 200

@production_bp.route('', methods=['POST'])
@jwt_required()
def create_production():
    data = request.get_json()
    conn = get_db()
    try:
        conn.execute('''INSERT INTO production (plant_id, date, quantity, shift, notes) 
                    VALUES (?, ?, ?, ?, ?)''',
                    (data['plant_id'], data['date'], data.get('quantity', 0), data.get('shift', 'A'), data.get('notes', '')))
        conn.commit()
        prod_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        prod = conn.execute('''SELECT p.*, pl.name as plant_name FROM production p JOIN plants pl ON p.plant_id = pl.id WHERE p.id = ?''', (prod_id,)).fetchone()
        conn.close()
        return jsonify(dict(prod)), 201
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 400

@production_bp.route('/<int:prod_id>', methods=['PUT'])
@jwt_required()
def update_production(prod_id):
    data = request.get_json()
    conn = get_db()
    conn.execute('''UPDATE production SET plant_id = ?, date = ?, quantity = ?, shift = ?, notes = ? WHERE id = ?''',
                (data['plant_id'], data['date'], data.get('quantity', 0), data.get('shift', 'A'), data.get('notes', ''), prod_id))
    conn.commit()
    prod = conn.execute('SELECT * FROM production WHERE id = ?', (prod_id,)).fetchone()
    conn.close()
    return jsonify(dict(prod)), 200

@production_bp.route('/<int:prod_id>', methods=['DELETE'])
@jwt_required()
def delete_production(prod_id):
    conn = get_db()
    conn.execute('DELETE FROM production WHERE id = ?', (prod_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Production deleted'}), 200
