from flask import Blueprint, request, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import get_db
from datetime import datetime
import csv
import io
import sqlite3

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/export', methods=['GET'])
@jwt_required()
def export_data():
    report_type = request.args.get('type', 'daily')
    format = request.args.get('format', 'csv')
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    plant_id = request.args.get('plant_id')
    
    if not from_date:
        from_date = datetime.now().date().isoformat()
    if not to_date:
        to_date = datetime.now().date().isoformat()
    
    conn = get_db()
    
    if report_type == 'daily':
        query = '''SELECT r.date, p.name as plant, m.name as meter, m.type, m.unit, 
                          r.opening, r.closing, r.consumption, r.shift, r.notes
                   FROM readings r
                   JOIN meters m ON r.meter_id = m.id
                   JOIN plants p ON m.plant_id = p.id
                   WHERE r.date >= ? AND r.date <= ?'''
        params = [from_date, to_date]
        if plant_id:
            query += ' AND m.plant_id = ?'
            params.append(plant_id)
        query += ' ORDER BY r.date DESC, p.name, m.name'
        
        data = conn.execute(query, params).fetchall()
        conn.close()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Plant', 'Meter', 'Type', 'Unit', 'Opening', 'Closing', 'Consumption', 'Shift', 'Notes'])
        for row in data:
            writer.writerow([row['date'], row['plant'], row['meter'], row['type'], row['unit'], 
                          row['opening'], row['closing'], row['consumption'], row['shift'], row['notes']])
        
        return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=daily_report.csv'})
    
    elif report_type == 'monthly':
        query = '''SELECT strftime('%Y-%m', r.date) as month, p.name as plant,
                          SUM(r.consumption) as total_consumption,
                          SUM(pr.quantity) as total_production
                   FROM readings r
                   JOIN meters m ON r.meter_id = m.id
                   JOIN plants p ON m.plant_id = p.id
                   LEFT JOIN production pr ON pr.date = r.date AND pr.plant_id = p.id
                   WHERE r.date >= ? AND r.date <= ? AND m.type = 'main' '''
        params = [from_date, to_date]
        if plant_id:
            query += ' AND m.plant_id = ?'
            params.append(plant_id)
        query += ' GROUP BY month, p.name ORDER BY month DESC, p.name'
        
        data = conn.execute(query, params).fetchall()
        conn.close()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Month', 'Plant', 'Total Consumption (kWh)', 'Total Production', 'Efficiency (kWh/Unit)'])
        for row in data:
            efficiency = row['total_consumption'] / row['total_production'] if row['total_production'] > 0 else 0
            writer.writerow([row['month'], row['plant'], round(row['total_consumption'], 2), 
                           round(row['total_production'], 2), round(efficiency, 4)])
        
        return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=monthly_report.csv'})
    
    elif report_type == 'production':
        query = '''SELECT p.date, pl.name as plant, p.quantity, p.shift, p.notes
                   FROM production p
                   JOIN plants pl ON p.plant_id = pl.id
                   WHERE p.date >= ? AND p.date <= ?'''
        params = [from_date, to_date]
        if plant_id:
            query += ' AND p.plant_id = ?'
            params.append(plant_id)
        query += ' ORDER BY p.date DESC, pl.name'
        
        data = conn.execute(query, params).fetchall()
        conn.close()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Plant', 'Quantity', 'Shift', 'Notes'])
        for row in data:
            writer.writerow([row['date'], row['plant'], row['quantity'], row['shift'], row['notes']])
        
        return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=production_report.csv'})
    
    return jsonify({'error': 'Invalid report type'}), 400

@reports_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_report_summary():
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    
    if not from_date:
        from_date = datetime.now().date().isoformat()
    if not to_date:
        to_date = datetime.now().date().isoformat()
    
    conn = get_db()
    
    total_energy = conn.execute('''SELECT SUM(consumption) as total FROM readings r 
                                   JOIN meters m ON r.meter_id = m.id 
                                   WHERE r.date >= ? AND r.date <= ? AND m.type = 'main''',
                                   (from_date, to_date)).fetchone()['total'] or 0
    
    total_production = conn.execute('SELECT SUM(quantity) as total FROM production WHERE date >= ? AND date <= ?',
                                   (from_date, to_date)).fetchone()['total'] or 0
    
    readings_count = conn.execute('SELECT COUNT(*) as count FROM readings WHERE date >= ? AND date <= ?',
                                  (from_date, to_date)).fetchone()['count']
    
    conn.close()
    
    return jsonify({
        'period': f'{from_date} to {to_date}',
        'total_energy': round(total_energy, 2),
        'total_production': round(total_production, 2),
        'efficiency': round(total_energy/total_production, 4) if total_production > 0 else 0,
        'readings_count': readings_count
    }), 200
