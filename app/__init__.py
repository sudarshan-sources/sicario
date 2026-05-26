"""
Application factory for Sicario Restaurant System.
Initializes Flask app, database, SocketIO, and registers blueprints.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import get_config


# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name: str | None = None) -> Flask:
    """
    Application factory function.
    
    Args:
        config_name: Configuration name (development, testing, production)
    
    Returns:
        Configured Flask application instance
    """
    app = Flask(__name__)
    
    # Load configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    config = get_config()
    app.config.from_object(config)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(
        app,
        cors_allowed_origins='*',
        async_mode='eventlet',
        ping_timeout=60,
        ping_interval=25,
    )
    limiter.init_app(app)
    
    # Configure login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # Create upload directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['QR_CODE_FOLDER'], exist_ok=True)
    
    # Setup logging
    setup_logging(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register user loader
    from app.models.user import User
    
    @login_manager.user_loader
    def load_user(user_id):
        """Load user by ID for Flask-Login."""
        return User.query.get(int(user_id))
    
    # Create tables and seed database
    with app.app_context():
        db.create_all()
    
    # Register error handlers
    register_error_handlers(app)
    
    # Register SocketIO events
    from app import socketio_events
    
    return app


def register_blueprints(app: Flask) -> None:
    """Register all application blueprints."""
    
    # Authentication blueprint
    from app.auth import auth_bp
    app.register_blueprint(auth_bp)
    
    # Customer blueprint
    from app.customer import customer_bp
    app.register_blueprint(customer_bp)
    
    # Kitchen blueprint
    from app.kitchen import kitchen_bp
    app.register_blueprint(kitchen_bp)
    
    # Waiter blueprint
    from app.waiter import waiter_bp
    app.register_blueprint(waiter_bp)
    
    # Admin blueprint
    from app.admin import admin_bp
    app.register_blueprint(admin_bp)


def setup_logging(app: Flask) -> None:
    """Configure application logging."""
    
    if not app.debug:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        
        file_handler = RotatingFileHandler(
            'logs/sicario.log',
            maxBytes=10240000,
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        
        app.logger.setLevel(logging.INFO)
        app.logger.info('Sicario Restaurant System startup')


def register_error_handlers(app: Flask) -> None:
    """Register error handlers for HTTP exceptions."""
    
    @app.errorhandler(404)
    def not_found_error(error):
        """Handle 404 errors."""
        return {'error': 'Resource not found', 'code': 'NOT_FOUND'}, 404
    
    @app.errorhandler(403)
    def forbidden_error(error):
        """Handle 403 errors."""
        return {'error': 'Access forbidden', 'code': 'FORBIDDEN'}, 403
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        db.session.rollback()
        return {'error': 'Internal server error', 'code': 'INTERNAL_ERROR'}, 500
