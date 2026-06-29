from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, BooleanField, SubmitField, DecimalField, SelectField, DateField, TextAreaField, IntegerField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, NumberRange, Optional
from datetime import date
from flask_login import current_user
from models import User

EXPENSE_CATEGORIES = [
    ('Food', 'Food'),
    ('Travel', 'Travel'),
    ('Shopping', 'Shopping'),
    ('Bills', 'Bills'),
    ('Education', 'Education'),
    ('Health', 'Health'),
    ('Entertainment', 'Entertainment'),
    ('Others', 'Others')
]

CURRENCY_CHOICES = [
    ('USD', '$ USD'),
    ('INR', '₹ INR'),
    ('EUR', '€ EUR')
]

THEME_CHOICES = [
    ('dark', 'Dark Mode'),
    ('light', 'Light Mode')
]

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is taken. Please choose another.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is already registered. Please log in.')

class LoginForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Log In')

class ExpenseForm(FlaskForm):
    title = StringField('Expense Title', validators=[DataRequired(), Length(min=2, max=100)])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01)], places=2)
    category = SelectField('Category', choices=EXPENSE_CATEGORIES, validators=[DataRequired()])
    date = DateField('Date', default=date.today, validators=[DataRequired()])
    description = TextAreaField('Description', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Save Expense')

class IncomeForm(FlaskForm):
    title = StringField('Income Title', validators=[DataRequired(), Length(min=2, max=100)])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01)], places=2)
    date = DateField('Date', default=date.today, validators=[DataRequired()])
    description = TextAreaField('Description', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Save Income')

class BudgetForm(FlaskForm):
    amount = DecimalField('Monthly Budget Limit', validators=[DataRequired(), NumberRange(min=1.00)], places=2)
    month = SelectField('Month', choices=[(str(i), date(2000, i, 1).strftime('%B')) for i in range(1, 13)], validators=[DataRequired()])
    year = IntegerField('Year', default=date.today().year, validators=[DataRequired(), NumberRange(min=2020, max=2050)])
    submit = SubmitField('Set Budget')

class ProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    picture = FileField('Update Profile Picture', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Update Profile')

    def validate_username(self, username):
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Username already taken.')

    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Email already registered.')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Change Password')

class SettingsForm(FlaskForm):
    currency = SelectField('Currency', choices=CURRENCY_CHOICES, validators=[DataRequired()])
    theme = SelectField('Theme Mode', choices=THEME_CHOICES, validators=[DataRequired()])
    submit = SubmitField('Save Preferences')
