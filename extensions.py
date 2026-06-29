from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate

# Initialize SQLAlchemy ORM instance without binding to an application yet
db = SQLAlchemy()

# Initialize Flask-Login manager for session user handling
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'
login_manager.login_message = 'Please log in to access this page.'

# Initialize Flask-Migrate instance for handling database migrations
migrate = Migrate()
