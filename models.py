from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    """Callback function for Flask-Login user reload."""
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    """User authentication and profile model."""
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    profile_pic = db.Column(db.String(100), nullable=False, default='default.jpg')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    expenses = db.relationship('Expense', backref='author', lazy=True, cascade='all, delete-orphan')
    incomes = db.relationship('Income', backref='author', lazy=True, cascade='all, delete-orphan')
    budgets = db.relationship('Budget', backref='author', lazy=True, cascade='all, delete-orphan')
    settings = db.relationship('UserSettings', backref='author', uselist=False, lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"

class Expense(db.Model):
    """Expense record model."""
    __tablename__ = 'expense'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    description = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"<Expense {self.title} - ${self.amount}>"

class Income(db.Model):
    """Income record model."""
    __tablename__ = 'income'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    description = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"<Income {self.title} - ${self.amount}>"

class Budget(db.Model):
    """Monthly Budget limit model."""
    __tablename__ = 'budget'

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    month = db.Column(db.Integer, nullable=False) # 1 - 12
    year = db.Column(db.Integer, nullable=False)  # e.g. 2026
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"<Budget {self.month}/{self.year} - ${self.amount}>"

class UserSettings(db.Model):
    """User preferences model."""
    __tablename__ = 'user_settings'

    id = db.Column(db.Integer, primary_key=True)
    currency = db.Column(db.String(10), nullable=False, default='USD') # USD, INR, EUR
    theme = db.Column(db.String(10), nullable=False, default='dark')   # dark, light
    date_format = db.Column(db.String(20), nullable=False, default='%Y-%m-%d')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f"<UserSettings {self.currency} - {self.theme}>"
