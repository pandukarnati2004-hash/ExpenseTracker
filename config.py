import os

# Base directory of the application
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """
    Configuration settings for the Flask Expense Tracker application.
    """
    # Secret key for signing session cookies and securing forms against CSRF attacks
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-12345'

    # SQLite Database URI configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'expense_tracker.db')

    # Disable modification tracking to conserve memory resources
    SQLALCHEMY_TRACK_MODIFICATIONS = False
