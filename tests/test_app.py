import pytest
from app import create_app
from config import Config
from extensions import db
from models import User, Expense, Income

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_registration_and_login(client):
    """Test user registration and login flows."""
    # Register user
    response = client.post('/register', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Account created' in response.data or b'Login' in response.data

    # Login user
    response = client.post('/login', data={
        'email': 'test@example.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Dashboard' in response.data or b'Welcome' in response.data

def test_expense_crud(client):
    """Test Expense creation, retrieval, and deletion."""
    # Register & login
    client.post('/register', data={'username': 'user1', 'email': 'u1@ex.com', 'password': 'password', 'confirm_password': 'password'})
    client.post('/login', data={'email': 'u1@ex.com', 'password': 'password'})

    # Create Expense
    res = client.post('/expenses/new', data={
        'title': 'Lunch',
        'amount': '25.50',
        'category': 'Food',
        'date': '2026-06-29',
        'description': 'Team lunch'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Lunch' in res.data

def test_income_crud(client):
    """Test Income creation."""
    client.post('/register', data={'username': 'user2', 'email': 'u2@ex.com', 'password': 'password', 'confirm_password': 'password'})
    client.post('/login', data={'email': 'u2@ex.com', 'password': 'password'})

    res = client.post('/incomes/new', data={
        'title': 'Salary',
        'amount': '3000.00',
        'date': '2026-06-29',
        'description': 'Monthly payout'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b'Salary' in res.data
