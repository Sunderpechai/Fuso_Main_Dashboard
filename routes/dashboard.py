from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db
from datetime import datetime, timedelta
import sqlite3

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_summary():
    date = request.args.get('date', datetime.now().date().isoformat())
    plant_id = request.args.get('plant_id')
    
    conn = get_db()
    
    today_query = '''SELECT SUM(r.consumption) as total_energy 
                    FROM readings r 
                    JOIN meters m ON r.meter_id = m.id 
                    WHERE r.date = ? AND m.type = 'main' '''
    params = [date]
    if plant_id:
        today_query += ' AND m.plant_id = ?'
        params.append(plant_id)
    
    today_energy = conn.execute(today_query, params).fetchone()['total_energy'] or 0
    
    current_month = datetime.now().date().replace(day=1)
    mtd_query = '''SELECT SUM(r.consumption) as mtd_energy 
                   FROM readings r 
                   JOIN meters m ON r.meter_id = m.id 
                   WHERE r.date >= ? AND m.type = 'main' '''
    mtd_params = [current_month.isoformat()]
    if plant_id:
        mtd_query += ' AND m.plant_id = ?'
        mtd_params.append(plant_id)
    
    mtd_energy = conn.execute(mtd_query, mtd_params).fetchone()['mtd_energy'] or 0
    
    util_query = '''SELECT SUM(r.consumption) as util_energy 
                    FROM readings r 
                    JOIN meters m ON r.meter_id = m.id 
                    WHERE r.date = ? AND m.type = 'utility' '''
    util_params = [date]
    if plant_id:
        util_query += ' AND m.plant_id = ?'
        util_params.append(plant_id)
    
    util_energy = conn.execute(util_query, util_params).fetchone()['util_energy'] or 0
    
    prod_query = '''SELECT SUM(quantity) as total_production 
                    FROM production 
                    WHERE date = ? '''
    prod_params = [date]
    if plant_id:
        prod_query += ' AND plant_id = ?'
        prod_params.append(plant_id)
    
    total_production = conn.execute(prod_query, prod_params).fetchone()['total_production'] or 0
    
    energy_per_unit = (today_energy / total_production) if total_production > 0 else 0
    
    plants_count = conn.execute("SELECT COUNT(*) as count FROM plants WHERE status = 'active'").fetchone()['count']
    meters_count = conn.execute("SELECT COUNT(*) as count FROM meters WHERE status = 'active'").fetchone()['count']
    
    conn.close()
    
    return jsonify({
        'total_energy_today': round(today_energy, 2),
        'mtd_energy': round(mtd_energy, 2),
        'utilities_consumption': round(util_energy, 2),
        'total_production': round(total_production, 2),
        'energy_per_unit': round(energy_per_unit, 4),
        'active_plants': plants_count,
        'active_meters': meters_count,
        'date': date
    }), 200

@dashboard_bp.route('/charts', methods=['GET'])
@jwt_required()
def get_charts():
    plant_id = request.args.get('plant_id')
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    
    if not from_date:
        from_date = (datetime.now() - timedelta(days=30)).date().isoformat()
    if not to_date:
        to_date = datetime.now().date().isoformat()
    
    conn = get_db()
    
    daily_query = '''SELECT r.date, SUM(r.consumption) as consumption
                     FROM readings r
                     JOIN meters m ON r.meter_id = m.id
                     WHERE r.date >= ? AND r.date <= ? AND m.type = 'main' '''
    params = [from_date, to_date]
    if plant_id:
        daily_query += ' AND m.plant_id = ?'
        params.append(plant_id)
    daily_query += ' GROUP BY r.date ORDER BY r.date'
    
    daily_data = conn.execute(daily_query, params).fetchall()
    
    plant_query = '''SELECT p.name, SUM(r.consumption) as consumption
                     FROM readings r
                     JOIN meters m ON r.meter_id = m.id
                     JOIN plants p ON m.plant_id = p.id
                     WHERE r.date >= ? AND r.date <= ? '''
    plant_params = [from_date, to_date]
    if plant_id:
        plant_query += ' AND m.plant_id = ?'
        plant_params.append(plant_id)
    plant_query += ' GROUP BY p.name'
    
    plant_data = conn.execute(plant_query, plant_params).fetchall()
    
    util_query = '''SELECT m.name as meter_name, SUM(r.consumption) as consumption
                    FROM readings r
                    JOIN meters m ON r.meter_id = m.id
                    WHERE r.date >= ? AND r.date <= ? AND m.type = 'utility' '''
    util_params = [from_date, to_date]
    if plant_id:
        util_query += ' AND m.plant_id = ?'
        util_params.append(plant_id)
    util_query += ' GROUP BY m.name'
    
    util_data = conn.execute(util_query, util_params).fetchall()
    
    prod_query = '''SELECT p.name as plant_name, SUM(pr.quantity) as production
                    FROM production pr
                    JOIN plants p ON pr.plant_id = p.id
                    WHERE pr.date >= ? AND pr.date <= ? '''
    prod_params = [from_date, to_date]
    if plant_id:
        prod_query += ' AND pr.plant_id = ?'
        prod_params.append(plant_id)
    prod_query += ' GROUP BY p.name'
    
    prod_data = conn.execute(prod_query, prod_params).fetchall()
    
    eff_query = '''SELECT r.date, 
                          SUM(r.consumption) as energy,
                          SUM(pr.quantity) as production
                   FROM readings r
                   JOIN meters m ON r.meter_id = m.id
                   JOIN production pr ON pr.date = r.date AND m.plant_id = pr.plant_id
                   WHERE r.date >= ? AND r.date <= ? AND m.type = 'main' '''
    eff_params = [from_date, to_date]
    if plant_id:
        eff_query += ' AND m.plant_id = ?'
        eff_params.append(plant_id)
    eff_query += ' GROUP BY r.date ORDER BY r.date'
    
    efficiency_data = conn.execute(eff_query, eff_params).fetchall()
    
    conn.close()
    
    return jsonify({
        'daily_trend': [{'date': d['date'], 'consumption': d['consumption']} for d in daily_data],
        'plant_comparison': [{'name': p['name'], 'consumption': p['consumption']} for p in plant_data],
        'utilities': [{'name': u['meter_name'], 'consumption': u['consumption']} for u in util_data],
        'production': [{'name': p['plant_name'], 'production': p['production']} for p in prod_data],
        'efficiency': [{'date': e['date'], 'energy': e['energy'], 'production': e['production'], 'efficiency': round(e['production']/e['energy'], 4) if e['energy'] > 0 else 0} for e in efficiency_data]
    }), 200

@dashboard_bp.route('/monthly', methods=['GET'])
@jwt_required()
def get_monthly():
    year = request.args.get('year', datetime.now().year)
    
    conn = get_db()
    query = '''SELECT strftime('%m', date) as month, SUM(consumption) as total
               FROM readings r
               JOIN meters m ON r.meter_id = m.id
               WHERE strftime('%Y', date) = ? AND m.type = 'main'
               GROUP BY month ORDER BY month'''
    
    data = conn.execute(query, (str(year),)).fetchall()
    conn.close()
    
    return jsonify([{'month': d['month'], 'consumption': d['total']} for d in data]), 200
