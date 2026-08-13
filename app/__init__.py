"""
app/__init__.py
Application factory — creates and configures the Flask app.
"""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# Shared SQLAlchemy instance (imported by models and other modules)
db = SQLAlchemy()


def create_app(config_object="config.Config"):
    """
    Flask application factory.
    Creates the app, initialises extensions, and registers blueprints.
    """
    app = Flask(__name__, instance_relative_config=True)

    # Load configuration from config.py
    app.config.from_object(config_object)

    # Ensure the instance folder exists (holds the SQLite database)
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialise SQLAlchemy with this app
    db.init_app(app)

    # ---- Register Blueprints ----
    from app.auth import auth_bp
    from app.routes import game_bp
    from app.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(game_bp)
    app.register_blueprint(admin_bp)

    # Create database tables if they don't exist yet
    with app.app_context():
        db.create_all()

    return app
