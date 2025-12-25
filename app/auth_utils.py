from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'ADMIN':
            flash("Erişim reddedildi. Yönetici yetkisi gerekiyor.", "danger")
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

def customer_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'CUSTOMER':
            flash("Erişim reddedildi. Müşteri girişi yapınız.", "danger")
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

def courier_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') not in ['COURIER', 'ADMIN']:
            flash("Erişim reddedildi. Kurye veya Yönetici girişi yapınız.", "danger")
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

def get_dashboard_url(role):
    if role == 'ADMIN':
        return url_for('main.admin_dashboard')
    elif role == 'CUSTOMER':
        return url_for('main.customer_dashboard_view')
    elif role == 'COURIER':
        return url_for('main.courier_dashboard_view')
    return url_for('main.home')
