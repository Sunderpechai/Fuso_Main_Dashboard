import sys
sys.path.insert(0, '.')

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta
from models import init_db
from routes.auth import auth_bp
from routes.plants import plants_bp
from routes.meters import meters_bp
from routes.readings import readings_bp
from routes.production import production_bp
from routes.dashboard import dashboard_bp
from routes.reports import reports_bp
from routes.settings import settings_bp
from flask import render_template, redirect, url_for

app = Flask(__name__)
app.config['SECRET_KEY'] = 'elforge_energy_monitoring_2024_secret_key_123'
app.config['JWT_SECRET_KEY'] = 'elforge_jwt_secret_key_2024_secure_key_32bytes'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

CORS(app)
jwt = JWTManager(app)

app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(plants_bp, url_prefix='/api/plants')
app.register_blueprint(meters_bp, url_prefix='/api/meters')
app.register_blueprint(readings_bp, url_prefix='/api/readings')
app.register_blueprint(production_bp, url_prefix='/api/production')
app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
app.register_blueprint(reports_bp, url_prefix='/api/reports')
app.register_blueprint(settings_bp, url_prefix='/api/settings')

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

@app.route('/plant/<int:plant_id>')
def plant_detail_page(plant_id):
    return render_template('plant_detail.html')

if __name__ == '__main__':
    init_db()
    print("Starting Flask server...")
    print("Routes loaded:")
    for rule in app.url_map.iter_rules():
        print(f"  {rule.endpoint}: {rule.rule}")
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
