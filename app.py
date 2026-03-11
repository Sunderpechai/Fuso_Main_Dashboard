from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'elforge_energy_monitoring_2024_secret_key'
app.config['JWT_SECRET_KEY'] = 'elforge_jwt_secret_key_2024'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

CORS(app)
jwt = JWTManager(app)

from models import init_db
from routes.auth import auth_bp
from routes.plants import plants_bp
from routes.meters import meters_bp
from routes.readings import readings_bp
from routes.production import production_bp
from routes.dashboard import dashboard_bp
from routes.reports import reports_bp

@app.route('/')
def index():
    return redirect(url_for('login_page'))

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/plants')
def plants_page():
    return render_template('plants.html')

@app.route('/meters')
def meters_page():
    return render_template('meters.html')

@app.route('/readings')
def readings_page():
    return render_template('readings.html')

@app.route('/production')
def production_page():
    return render_template('production.html')

@app.route('/reports')
def reports_page():
    return render_template('reports.html')

@app.route('/settings')
def settings_page():
    return render_template('settings.html')

if __name__ == '__main__':
    init_db()
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
