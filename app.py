from flask import Flask
from config import Config
from extensions import db, login_manager, migrate
from routes import register_routes

def create_app(config_class=Config):
    """
    Application Factory pattern function.
    Initializes and configures the Flask application instance.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions with app instance
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    # Register application routes
    register_routes(app)

    # Automatically create database tables for development if they don't exist
    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
