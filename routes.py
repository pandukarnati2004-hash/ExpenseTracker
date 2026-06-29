import os
import io
import csv
from datetime import datetime, date, timedelta
from flask import render_template, url_for, flash, redirect, request, abort, jsonify, send_file
from flask_login import login_user, current_user, logout_user, login_required
from sqlalchemy import func, extract
from werkzeug.utils import secure_filename
import openpyxl
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from extensions import db
from models import User, Expense, Income, Budget, UserSettings
from forms import (RegistrationForm, LoginForm, ExpenseForm, IncomeForm, 
                   BudgetForm, ProfileForm, ChangePasswordForm, SettingsForm, EXPENSE_CATEGORIES)

def save_picture(form_picture, app):
    """Save user uploaded profile picture with unique filename."""
    random_hex = os.urandom(8).hex()
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(app.root_path, 'static/images', picture_fn)
    
    # Ensure static/images directory exists
    os.makedirs(os.path.dirname(picture_path), exist_ok=True)
    form_picture.save(picture_path)
    return picture_fn

def register_routes(app):
    """Register all application controllers and API endpoints."""

    # Context Processor for User Preferences (Currency Symbol & Theme)
    @app.context_processor
    def inject_user_settings():
        currency_symbol = '$'
        theme_mode = 'dark'
        if current_user.is_authenticated:
            settings = UserSettings.query.filter_by(user_id=current_user.id).first()
            if settings:
                theme_mode = settings.theme
                if settings.currency == 'INR':
                    currency_symbol = '₹'
                elif settings.currency == 'EUR':
                    currency_symbol = '€'
                else:
                    currency_symbol = '$'
        return dict(currency_symbol=currency_symbol, theme_mode=theme_mode)

    @app.route("/")
    @app.route("/home")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return render_template('index.html')

    @app.route("/register", methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = RegistrationForm()
        if form.validate_on_submit():
            user = User(username=form.username.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            # Initialize default user settings
            settings = UserSettings(user_id=user.id, currency='USD', theme='dark')
            db.session.add(settings)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
        return render_template('register.html', title='Register', form=form)

    @app.route("/login", methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember.data)
                flash(f'Welcome back, {user.username}!', 'success')
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('dashboard'))
            flash('Invalid credentials.', 'danger')
        return render_template('login.html', title='Login', form=form)

    @app.route("/logout")
    def logout():
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('index'))

    # --- PHASE 1 & 2: UPGRADED DASHBOARD & CHARTS API ---

    @app.route("/dashboard")
    @login_required
    def dashboard():
        user_id = current_user.id
        today = date.today()
        current_month = today.month
        current_year = today.year

        # All time totals
        all_incomes = Income.query.filter_by(user_id=user_id).all()
        all_expenses = Expense.query.filter_by(user_id=user_id).all()

        total_income = sum(i.amount for i in all_incomes)
        total_expense = sum(e.amount for e in all_expenses)
        total_savings = total_income - total_expense
        total_transactions = len(all_incomes) + len(all_expenses)

        # Monthly analytics
        monthly_incomes = [i.amount for i in all_incomes if i.date.month == current_month and i.date.year == current_year]
        monthly_expenses = [e.amount for e in all_expenses if e.date.month == current_month and e.date.year == current_year]

        monthly_income_sum = sum(monthly_incomes)
        monthly_expense_sum = sum(monthly_expenses)

        # Today's expense
        todays_expense_sum = sum(e.amount for e in all_expenses if e.date == today)

        # Averages
        avg_income = (total_income / len(all_incomes)) if all_incomes else 0.0
        avg_expense = (total_expense / len(all_expenses)) if all_expenses else 0.0

        # Budget check
        budget_obj = Budget.query.filter_by(user_id=user_id, month=current_month, year=current_year).first()
        budget_amount = budget_obj.amount if budget_obj else 0.0
        budget_remaining = budget_amount - monthly_expense_sum
        budget_pct = min(100.0, round((monthly_expense_sum / budget_amount * 100), 1)) if budget_amount > 0 else 0.0
        budget_exceeded = monthly_expense_sum > budget_amount if budget_amount > 0 else False

        recent_expenses = Expense.query.filter_by(user_id=user_id).order_by(Expense.date.desc(), Expense.id.desc()).limit(5).all()
        recent_incomes = Income.query.filter_by(user_id=user_id).order_by(Income.date.desc(), Income.id.desc()).limit(5).all()

        return render_template(
            'dashboard.html',
            title='Dashboard',
            total_income=total_income,
            total_expense=total_expense,
            total_savings=total_savings,
            total_transactions=total_transactions,
            monthly_income=monthly_income_sum,
            monthly_expense=monthly_expense_sum,
            todays_expense=todays_expense_sum,
            avg_income=avg_income,
            avg_expense=avg_expense,
            budget_amount=budget_amount,
            budget_remaining=budget_remaining,
            budget_pct=budget_pct,
            budget_exceeded=budget_exceeded,
            recent_expenses=recent_expenses,
            recent_incomes=recent_incomes
        )

    @app.route("/api/chart-data")
    @login_required
    def chart_data():
        """JSON endpoint feeding dynamic database analytics into Chart.js."""
        user_id = current_user.id
        today = date.today()

        # 1. Expense by Category (Pie Chart)
        cat_stats = db.session.query(Expense.category, func.sum(Expense.amount)).filter_by(user_id=user_id).group_by(Expense.category).all()
        pie_labels = [c[0] for c in cat_stats]
        pie_data = [float(c[1]) for c in cat_stats]

        # 2. Income vs Expense Total (Doughnut Chart)
        inc_total = db.session.query(func.sum(Income.amount)).filter_by(user_id=user_id).scalar() or 0.0
        exp_total = db.session.query(func.sum(Expense.amount)).filter_by(user_id=user_id).scalar() or 0.0

        # 3. Last 12 Months Trend (Line & Bar Charts)
        months_labels = []
        monthly_exp_data = []
        monthly_inc_data = []

        for i in range(11, -1, -1):
            # Calculate year and month for 12 months back
            m = (today.month - i - 1) % 12 + 1
            y = today.year + (today.month - i - 1) // 12
            month_name = date(y, m, 1).strftime('%b %Y')
            months_labels.append(month_name)

            exp_sum = db.session.query(func.sum(Expense.amount)).filter(Expense.user_id==user_id, extract('month', Expense.date)==m, extract('year', Expense.date)==y).scalar() or 0.0
            inc_sum = db.session.query(func.sum(Income.amount)).filter(Income.user_id==user_id, extract('month', Income.date)==m, extract('year', Income.date)==y).scalar() or 0.0

            monthly_exp_data.append(float(exp_sum))
            monthly_inc_data.append(float(inc_sum))

        return jsonify({
            'pie': {'labels': pie_labels, 'data': pie_data},
            'doughnut': {'labels': ['Total Income', 'Total Expense'], 'data': [float(inc_total), float(exp_total)]},
            'bar_line': {'labels': months_labels, 'income': monthly_inc_data, 'expense': monthly_exp_data}
        })

    # --- PHASE 3: MONTHLY BUDGET MANAGEMENT ---

    @app.route("/budget", methods=['GET', 'POST'])
    @login_required
    def budget():
        today = date.today()
        form = BudgetForm()
        if form.validate_on_submit():
            m = int(form.month.data)
            y = int(form.year.data)
            amt = float(form.amount.data)

            existing = Budget.query.filter_by(user_id=current_user.id, month=m, year=y).first()
            if existing:
                existing.amount = amt
                flash('Monthly budget updated successfully!', 'success')
            else:
                new_budget = Budget(user_id=current_user.id, month=m, year=y, amount=amt)
                db.session.add(new_budget)
                flash('Monthly budget set successfully!', 'success')
            db.session.commit()
            return redirect(url_for('budget'))

        user_budgets = Budget.query.filter_by(user_id=current_user.id).order_by(Budget.year.desc(), Budget.month.desc()).all()
        return render_template('budget/index.html', title='Budget Management', form=form, user_budgets=user_budgets)

    @app.route("/budget/<int:id>/delete", methods=['POST'])
    @login_required
    def delete_budget(id):
        b = Budget.query.get_or_404(id)
        if b.user_id != current_user.id:
            abort(403)
        db.session.delete(b)
        db.session.commit()
        flash('Budget record deleted.', 'info')
        return redirect(url_for('budget'))

    # --- EXPENSE & INCOME CRUD ---

    @app.route("/expenses")
    @login_required
    def expenses():
        page = request.args.get('page', 1, type=int)
        search_query = request.args.get('q', '', type=str).strip()
        category_filter = request.args.get('category', '', type=str)
        min_amount = request.args.get('min_amount', type=float)
        max_amount = request.args.get('max_amount', type=float)

        query = Expense.query.filter_by(user_id=current_user.id)
        if search_query:
            query = query.filter((Expense.title.ilike(f'%{search_query}%')) | (Expense.description.ilike(f'%{search_query}%')))
        if category_filter:
            query = query.filter_by(category=category_filter)
        if min_amount is not None:
            query = query.filter(Expense.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(Expense.amount <= max_amount)

        pagination = query.order_by(Expense.date.desc(), Expense.id.desc()).paginate(page=page, per_page=10, error_out=False)
        return render_template('expenses/index.html', title='Expenses', expenses=pagination.items, pagination=pagination, categories=EXPENSE_CATEGORIES, search_query=search_query, category_filter=category_filter, min_amount=min_amount, max_amount=max_amount)

    @app.route("/expenses/new", methods=['GET', 'POST'])
    @login_required
    def add_expense():
        form = ExpenseForm()
        if form.validate_on_submit():
            expense = Expense(title=form.title.data, amount=float(form.amount.data), category=form.category.data, date=form.date.data, description=form.description.data, user_id=current_user.id)
            db.session.add(expense)
            db.session.commit()
            flash('Expense recorded!', 'success')
            return redirect(url_for('expenses'))
        return render_template('expenses/form.html', title='Add Expense', form=form, action='Add')

    @app.route("/expenses/<int:id>")
    @login_required
    def expense_detail(id):
        expense = Expense.query.get_or_404(id)
        if expense.user_id != current_user.id:
            abort(403)
        return render_template('expenses/detail.html', title=expense.title, expense=expense)

    @app.route("/expenses/<int:id>/edit", methods=['GET', 'POST'])
    @login_required
    def edit_expense(id):
        expense = Expense.query.get_or_404(id)
        if expense.user_id != current_user.id:
            abort(403)
        form = ExpenseForm(obj=expense)
        if form.validate_on_submit():
            expense.title = form.title.data
            expense.amount = float(form.amount.data)
            expense.category = form.category.data
            expense.date = form.date.data
            expense.description = form.description.data
            db.session.commit()
            flash('Expense updated!', 'success')
            return redirect(url_for('expenses'))
        return render_template('expenses/form.html', title='Edit Expense', form=form, action='Edit')

    @app.route("/expenses/<int:id>/delete", methods=['POST'])
    @login_required
    def delete_expense(id):
        expense = Expense.query.get_or_404(id)
        if expense.user_id != current_user.id:
            abort(403)
        db.session.delete(expense)
        db.session.commit()
        flash('Expense deleted.', 'info')
        return redirect(url_for('expenses'))

    @app.route("/incomes")
    @login_required
    def incomes():
        page = request.args.get('page', 1, type=int)
        search_query = request.args.get('q', '', type=str).strip()
        min_amount = request.args.get('min_amount', type=float)
        max_amount = request.args.get('max_amount', type=float)

        query = Income.query.filter_by(user_id=current_user.id)
        if search_query:
            query = query.filter((Income.title.ilike(f'%{search_query}%')) | (Income.description.ilike(f'%{search_query}%')))
        if min_amount is not None:
            query = query.filter(Income.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(Income.amount <= max_amount)

        pagination = query.order_by(Income.date.desc(), Income.id.desc()).paginate(page=page, per_page=10, error_out=False)
        return render_template('incomes/index.html', title='Income', incomes=pagination.items, pagination=pagination, search_query=search_query, min_amount=min_amount, max_amount=max_amount)

    @app.route("/incomes/new", methods=['GET', 'POST'])
    @login_required
    def add_income():
        form = IncomeForm()
        if form.validate_on_submit():
            income = Income(title=form.title.data, amount=float(form.amount.data), date=form.date.data, description=form.description.data, user_id=current_user.id)
            db.session.add(income)
            db.session.commit()
            flash('Income logged!', 'success')
            return redirect(url_for('incomes'))
        return render_template('incomes/form.html', title='Add Income', form=form, action='Add')

    @app.route("/incomes/<int:id>/edit", methods=['GET', 'POST'])
    @login_required
    def edit_income(id):
        income = Income.query.get_or_404(id)
        if income.user_id != current_user.id:
            abort(403)
        form = IncomeForm(obj=income)
        if form.validate_on_submit():
            income.title = form.title.data
            income.amount = float(form.amount.data)
            income.date = form.date.data
            income.description = form.description.data
            db.session.commit()
            flash('Income updated!', 'success')
            return redirect(url_for('incomes'))
        return render_template('incomes/form.html', title='Edit Income', form=form, action='Edit')

    @app.route("/incomes/<int:id>/delete", methods=['POST'])
    @login_required
    def delete_income(id):
        income = Income.query.get_or_404(id)
        if income.user_id != current_user.id:
            abort(403)
        db.session.delete(income)
        db.session.commit()
        flash('Income deleted.', 'info')
        return redirect(url_for('incomes'))

    # --- REPORTS & PHASE 5 EXPORTS ---

    @app.route("/reports")
    @login_required
    def reports():
        user_id = current_user.id
        cat_stats = db.session.query(Expense.category, func.sum(Expense.amount)).filter_by(user_id=user_id).group_by(Expense.category).all()
        category_data = [{'category': c[0], 'total': c[1]} for c in cat_stats]
        total_exp = sum(i['total'] for i in category_data) if category_data else 1.0
        for i in category_data:
            i['percentage'] = round((i['total'] / total_exp) * 100, 1)

        total_inc = db.session.query(func.sum(Income.amount)).filter_by(user_id=user_id).scalar() or 0.0
        total_exp_val = db.session.query(func.sum(Expense.amount)).filter_by(user_id=user_id).scalar() or 0.0
        net_savings = total_inc - total_exp_val
        savings_rate = round((net_savings / total_inc * 100), 1) if total_inc > 0 else 0.0

        return render_template('reports/index.html', title='Reports', category_data=category_data, total_income=total_inc, total_expense=total_exp_val, net_savings=net_savings, savings_rate=savings_rate)

    @app.route("/export/expenses/excel")
    @login_required
    def export_expenses_excel():
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Expenses Report"
        ws.append(["ID", "Title", "Amount", "Category", "Date", "Description"])

        user_expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
        for exp in user_expenses:
            ws.append([exp.id, exp.title, exp.amount, exp.category, exp.date.strftime('%Y-%m-%d'), exp.description or ''])

        file_stream = io.BytesIO()
        wb.save(file_stream)
        file_stream.seek(0)
        return send_file(file_stream, download_name="expenses_report.xlsx", as_attachment=True, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    @app.route("/export/expenses/pdf")
    @login_required
    def export_expenses_pdf():
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = [Paragraph(f"Expense Summary Report - {current_user.username}", styles['Heading1']), Spacer(1, 12)]

        data = [["Title", "Category", "Date", "Amount"]]
        user_expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
        for exp in user_expenses:
            data.append([exp.title, exp.category, exp.date.strftime('%Y-%m-%d'), f"${exp.amount:.2f}"])

        t = Table(data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#6366f1')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1'))
        ]))
        story.append(t)
        doc.build(story)
        buffer.seek(0)
        return send_file(buffer, download_name="expenses_report.pdf", as_attachment=True, mimetype="application/pdf")

    @app.route("/export/reports/csv")
    @login_required
    def export_reports_csv():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Type', 'Title', 'Amount', 'Category/Source', 'Date', 'Description'])

        expenses = Expense.query.filter_by(user_id=current_user.id).all()
        incomes = Income.query.filter_by(user_id=current_user.id).all()

        for exp in expenses:
            writer.writerow(['Expense', exp.title, exp.amount, exp.category, exp.date.strftime('%Y-%m-%d'), exp.description or ''])
        for inc in incomes:
            writer.writerow(['Income', inc.title, inc.amount, 'Income', inc.date.strftime('%Y-%m-%d'), inc.description or ''])

        mem = io.BytesIO()
        mem.write(output.getvalue().encode('utf-8'))
        mem.seek(0)
        return send_file(mem, download_name="full_financial_report.csv", as_attachment=True, mimetype="text/csv")

    # --- PHASE 4 & 6: PROFILE & SETTINGS ---

    @app.route("/profile", methods=['GET', 'POST'])
    @login_required
    def profile():
        form = ProfileForm(obj=current_user)
        if form.validate_on_submit():
            if form.picture.data:
                picture_file = save_picture(form.picture.data, app)
                current_user.profile_pic = picture_file
            current_user.username = form.username.data
            current_user.email = form.email.data
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))

        image_file = url_for('static', filename='images/' + current_user.profile_pic)
        total_exp_count = Expense.query.filter_by(user_id=current_user.id).count()
        total_inc_count = Income.query.filter_by(user_id=current_user.id).count()

        return render_template('profile/index.html', title='Profile', form=form, image_file=image_file, total_exp_count=total_exp_count, total_inc_count=total_inc_count)

    @app.route("/profile/password", methods=['GET', 'POST'])
    @login_required
    def change_password():
        form = ChangePasswordForm()
        if form.validate_on_submit():
            if current_user.check_password(form.current_password.data):
                current_user.set_password(form.new_password.data)
                db.session.commit()
                flash('Password updated successfully!', 'success')
                return redirect(url_for('profile'))
            else:
                flash('Current password incorrect.', 'danger')
        return render_template('profile/password.html', title='Change Password', form=form)

    @app.route("/settings", methods=['GET', 'POST'])
    @login_required
    def settings():
        user_settings = UserSettings.query.filter_by(user_id=current_user.id).first()
        if not user_settings:
            user_settings = UserSettings(user_id=current_user.id)
            db.session.add(user_settings)
            db.session.commit()

        form = SettingsForm(obj=user_settings)
        if form.validate_on_submit():
            user_settings.currency = form.currency.data
            user_settings.theme = form.theme.data
            db.session.commit()
            flash('Preferences updated!', 'success')
            return redirect(url_for('settings'))

        return render_template('settings/index.html', title='Settings', form=form)

    # --- PHASE 9: CUSTOM ERROR HANDLERS ---

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html', title='404 Not Found'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('errors/500.html', title='500 Internal Error'), 500
