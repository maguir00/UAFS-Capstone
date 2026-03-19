# app/__init__.py - Application factory

import os
from flask import Flask
from flask_cors import CORS

def create_app(config_name=None):
    """Application factory function"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__, 
                static_folder='static', 
                static_url_path='/static',
                template_folder='templates')
    
    # Load configuration
    from app.config import config
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    from app.models import db
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    # Register blueprints
    from app.routes.events import events_bp
    from app.routes.history import history_bp
    
    app.register_blueprint(events_bp, url_prefix='/api')
    app.register_blueprint(history_bp, url_prefix='/api')
    
    # Register static file routes for served assets
    @app.route('/')
    def serve_landing():
        from flask import send_from_directory
        return send_from_directory(app.static_folder, 'landing.html')
    
    @app.route('/<path:filename>')
    def serve_static(filename):
        from flask import send_from_directory
        if filename.endswith(('.html', '.css', '.js')):
            return send_from_directory(app.static_folder, filename)
        return app.send_static_file(filename)
    
    return app
