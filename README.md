# 💰 Enterprise ExpenseTracker Web Application

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Bootstrap 5](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Chart.js](https://img.shields.io/badge/Chart.js-4.0-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)

A feature-rich, enterprise-grade personal finance management application built following strict **Model-View-Controller (MVC)** software architecture. It features interactive financial charts, monthly budget limits with automatic warning systems, multi-parametric ledger filtering, custom document exports (PDF, Excel, CSV), and theme preference customization.

---

## ✨ Enterprise Features Summary

### 📊 1. Analytics & Interactive Charts (Chart.js)
- **Real-Time Financial Dashboard**: 9 real-time metrics (Monthly Income/Expense, Total Savings, Budget Remaining, Total Transactions, Today's Expense, Averages).
- **Interactive Visualizations**:
  - **Pie Chart**: Category-wise expenditure breakdown.
  - **Doughnut Chart**: Income vs Expense ratio.
  - **Bar & Line Combination**: 12-month spending trends and cash flow history.

### 🎯 2. Budget & Goal Management
- Set monthly spend limits with real-time visual progress bars.
- Dynamic red warning alerts when monthly expenditures exceed allocated budget thresholds.

### 📂 3. Complete Financial Ledger & Exports
- **Expense & Income CRUD**: Categorize expenses (*Food, Travel, Shopping, Bills, Education, Health, Entertainment, Others*).
- **Search & Multi-Filtering**: Instant case-insensitive keyword search combined with date range and amount bounds.
- **Document Generation**: One-click download of styled **PDF** summary documents, **Excel** workbooks (`.xlsx`), and **CSV** ledgers.

### ⚙️ 4. Security & Customization
- **Werkzeug Security**: Cryptographic password hashing (`pbkdf2:sha256`).
- **CSRF & Session Protection**: Flask-WTF forms and authenticated session validation.
- **User Settings**: Dark/Light mode theme toggling and multi-currency formatting (`$ USD`, `₹ INR`, `€ EUR`).

---

## 🏗️ Technical Architecture (MVC Pattern)

```text
ExpenseTracker/
├── app.py              # Application Factory (create_app)
├── config.py           # Database URI & Environment Configuration
├── extensions.py       # Decoupled SQLAlchemy, LoginManager, Migrate instances
├── models.py           # User, Expense, Income, Budget, UserSettings ORM Models
├── forms.py            # WTForms Validation Classes
├── routes.py           # Controller Routing Logic & API Endpoints
│
├── static/
│   ├── css/style.css   # Poppins typography & Glassmorphism Design System
│   └── images/         # User uploaded profile pictures
│
├── templates/          # Jinja2 HTML5 Views
│   ├── base.html       # Base Layout with Toast Alerts & Nav
│   ├── dashboard.html  # Analytics Dashboard & Chart.js Canvases
│   ├── budget/         # Monthly Budget Views
│   ├── profile/        # User Profile Management
│   ├── settings/       # Theme & Currency Preferences
│   ├── reports/        # Analytics & Export Downloads
│   └── errors/         # Custom 404 & 500 Pages
│
└── tests/
    └── test_app.py     # Pytest Automated Test Suite
```

---

## 🚀 Local Installation & Setup Guide

### 1. Clone the Repository & Navigate
```bash
git clone https://github.com/your-username/ExpenseTracker.git
cd ExpenseTracker
```

### 2. Set Up Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Launch Application
```bash
python app.py
```
Visit **`http://127.0.0.1:5000/`** in your browser!

### 5. Execute Automated Unit Tests
```bash
pytest
```

---

## 🌐 Cloud Deployment Guide (Render)

1. Push your codebase to GitHub.
2. Create a new **Web Service** on [Render](https://render.com/).
3. Connect your GitHub repository.
4. Set Build Command: `pip install -r requirements.txt`
5. Set Start Command: `gunicorn app:app`
6. Environment Variables: Add `SECRET_KEY` and `PYTHON_VERSION=3.12.3`.

---

## 📄 License
This project is open-source and available under the MIT License.
