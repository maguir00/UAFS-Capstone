# app.py - Flask application factory and initialization

import os
from flask import Flask
from flask_cors import CORS
from config import config
from models import db

def create_app(config_name=None):
    """Application factory function"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    CORS(app)
    
    # Register blueprints
    from routes.events import events_bp
    from routes.history import history_bp
    
    app.register_blueprint(events_bp, url_prefix='/api')
    app.register_blueprint(history_bp, url_prefix='/api')
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
