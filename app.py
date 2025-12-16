import os
import random
import string
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_mail import Mail, Message
from sqlalchemy.exc import IntegrityError 
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ============================================================================
# 1. KONFIGURASI APLIKASI
# ============================================================================

app = Flask(__name__)

# Config Keamanan
app.secret_key = os.getenv('SECRET_KEY', 'kunci_rahasia_super_aman_12345')

# --- KONFIGURASI DATABASE (MySQL XAMPP) ---
# Format: mysql+pymysql://username:password@host/nama_database
# Username default XAMPP: root
# Password default XAMPP: (kosong)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/ecommerce_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Config Email (Untuk OTP)
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', os.getenv('MAIL_USERNAME'))

# Inisialisasi Extension
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# ============================================================================
# 2. DATA DUMMY PRODUK
# ============================================================================

PRODUCTS = [
    {'id': 1, 'name': 'Laptop Gaming G1', 'price': 15500000, 'description': 'Laptop bertenaga dengan GPU terbaru.'},
    {'id': 2, 'name': 'Smartphone X Pro', 'price': 7800000, 'description': 'Layar AMOLED, kamera 108MP.'},
    {'id': 3, 'name': 'Keyboard Mekanikal K60', 'price': 850000, 'description': 'Switch Brown, lampu RGB.'},
    {'id': 4, 'name': 'Mouse Wireless M7', 'price': 250000, 'description': 'Ergonomis dan baterai tahan lama.'}
]

# ============================================================================
# 3. DATABASE MODELS (USER & OTP)
# ============================================================================

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    pin_hash = db.Column(db.String(128), nullable=True)
    is_admin = db.Column(db.Boolean, default=False)
    
    # Keamanan Login
    login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    otp_codes = db.relationship('OTPCode', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def set_pin(self, pin):
        self.pin_hash = bcrypt.generate_password_hash(pin).decode('utf-8')
    
    def check_pin(self, pin):
        if not self.pin_hash: return False
        return bcrypt.check_password_hash(self.pin_hash, pin)

    def is_locked(self):
        if self.locked_until and self.locked_until > datetime.utcnow():
            return True
        return False
    
    def increment_login_attempts(self):
        self.login_attempts += 1
        if self.login_attempts >= 5: # Max 5 percobaan
            self.locked_until = datetime.utcnow() + timedelta(minutes=15)
        db.session.commit()
    
    def reset_login_attempts(self):
        self.login_attempts = 0
        self.locked_until = None
        db.session.commit()

class OTPCode(db.Model):
    __tablename__ = 'otp_codes'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    code = db.Column(db.String(6), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    
    def is_valid(self):
        return not self.is_used and self.expires_at > datetime.utcnow()
    
    def mark_used(self):
        self.is_used = True
        db.session.commit()

# ============================================================================
# 4. HELPER FUNCTIONS & DECORATORS
# ============================================================================

def generate_otp():
    return ''.join(random.choices(string.digits, k=6))

def send_otp_email(user, otp_code):
    try:
        msg = Message(subject='🔐 Kode OTP Login', recipients=[user.email])
        msg.body = f"Kode OTP Anda adalah: {otp_code}. Berlaku 5 menit."
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Gagal kirim email: {e}")
        return False

def create_otp_for_user(user):
    OTPCode.query.filter_by(user_id=user.id, is_used=False).update({'is_used': True})
    otp = generate_otp()
    new_otp = OTPCode(user_id=user.id, code=otp, expires_at=datetime.utcnow() + timedelta(minutes=5))
    db.session.add(new_otp)
    db.session.commit()
    return otp, send_otp_email(user, otp)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            flash('Silakan login terlebih dahulu untuk mengakses halaman ini.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================================
# 5. ROUTE AUTH: REGISTER, LOGIN, VERIFY, LOGOUT
# ============================================================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if session.get('logged_in'):
        return redirect(url_for('home'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        pin = request.form.get('pin')

        user_exists = User.query.filter((User.username == username) | (User.email == email)).first()
        
        if user_exists:
            error = "Username atau Email sudah terdaftar. Silakan Login."
        else:
            try:
                # 1. BUAT USER BARU
                new_user = User(username=username, email=email, is_admin=False)
                new_user.set_password(password)
                new_user.set_pin(pin)
                
                # 2. SIMPAN KE DB
                db.session.add(new_user)
                db.session.commit()
                
                # 3. KIRIM OTP
                otp, sent = create_otp_for_user(new_user)
                
                # Setup Session Verifikasi
                session['temp_user_id'] = new_user.id
                session['mfa_method'] = 'email'
                
                if sent:
                    flash('Registrasi berhasil! Kode verifikasi telah dikirim ke email Anda.', 'success')
                else:
                    session['demo_otp'] = otp
                    flash(f'Email gagal. (Demo OTP: {otp})', 'warning')
                
                return redirect(url_for('verify')) 
            
            except IntegrityError:
                db.session.rollback()
                error = "Terjadi kesalahan: Username/Email sudah digunakan."
            except Exception as e:
                db.session.rollback()
                print(e)
                error = "Terjadi kesalahan sistem."
            
    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('logged_in'):
        if session.get('is_admin'):
            return redirect(url_for('dashboard'))
        else:
            return redirect(url_for('profile'))
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        method = request.form.get('method', 'pin')
        
        user = User.query.filter_by(username=username).first()
        
        if not user:
            error = "Username tidak ditemukan."
        elif user.is_locked():
            error = "Akun terkunci sementara karena terlalu banyak percobaan."
        elif not user.check_password(password):
            user.increment_login_attempts()
            error = "Password salah."
        else:
            session['temp_user_id'] = user.id
            session['mfa_method'] = method
            
            if method == 'email':
                otp, sent = create_otp_for_user(user)
                if not sent:
                    session['demo_otp'] = otp
                    flash(f'Email gagal. (Demo Mode OTP: {otp})', 'warning')
            
            return redirect(url_for('verify'))
            
    return render_template('login.html', error=error)

@app.route('/verify', methods=['GET', 'POST'])
def verify():
    if 'temp_user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['temp_user_id'])
    method = session.get('mfa_method', 'pin')
    error = None
    
    if request.method == 'POST':
        code = request.form.get('input_code')
        valid = False
        
        if method == 'pin':
            valid = user.check_pin(code)
        elif method == 'email':
            otp_record = OTPCode.query.filter_by(user_id=user.id, code=code, is_used=False).first()
            if otp_record and otp_record.is_valid():
                otp_record.mark_used()
                valid = True
        
        if valid:
            user.reset_login_attempts()
            session['logged_in'] = True
            session['user_id'] = user.id
            session['user_name'] = user.username
            session['is_admin'] = user.is_admin
            
            session.pop('temp_user_id', None)
            session.pop('mfa_method', None)
            session.pop('demo_otp', None)
            
            flash('Login Berhasil!', 'success')
            
            if user.is_admin:
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('profile'))
        else:
            user.increment_login_attempts()
            error = "Kode Verifikasi / PIN Salah."
            
    return render_template('verify_pin_otp.html', method=method, error=error, demo_otp=session.get('demo_otp'))

@app.route('/resend-otp', methods=['POST'])
def resend_otp():
    if 'temp_user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['temp_user_id'])
    if not user:
        return redirect(url_for('login'))
    
    otp, sent = create_otp_for_user(user)
    
    if sent:
        flash('✅ OTP baru telah dikirim ke email Anda.', 'success')
    else:
        session['demo_otp'] = otp
        flash(f'⚠️ Email gagal dikirim. (Demo Mode: {otp})', 'warning')
    
    return redirect(url_for('verify'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('home'))

# ============================================================================
# 6. ROUTE PUBLIC
# ============================================================================

@app.route('/')
def home():
    return render_template('index.html', products=PRODUCTS)

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/pricing')
def pricing():
    return render_template('pricing.html')

@app.route('/profile')
@login_required
def profile():
    user = User.query.get(session['user_id'])
    return render_template('profil.html', user=user)

# ============================================================================
# 7. ROUTE ADMIN
# ============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    
    if not user.is_admin:
        flash("Akses Ditolak. Halaman ini khusus Administrator.", "danger")
        return redirect(url_for('profile')) 
        
    return render_template('dashboard.html', user=user)

@app.route('/products')
@login_required
def products():
    if not session.get('is_admin'): return redirect(url_for('profile'))
    return render_template('kelola_produk.html', products=PRODUCTS)

@app.route('/orders')
@login_required
def orders():
    if not session.get('is_admin'): return redirect(url_for('profile'))
    return render_template('pesanan.html')

@app.route('/customers')
@login_required
def customers():
    if not session.get('is_admin'): return redirect(url_for('profile'))
    all_users = User.query.all()
    return render_template('pelanggan.html', users=all_users)

@app.route('/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if not session.get('is_admin'):
        flash("Akses ditolak.", "danger")
        return redirect(url_for('profile'))
    
    user_to_delete = User.query.get_or_404(user_id)
    
    if user_to_delete.id == session['user_id']:
        flash("Anda tidak bisa menghapus akun Anda sendiri.", "warning")
        return redirect(url_for('customers'))
    
    try:
        db.session.delete(user_to_delete)
        db.session.commit()
        flash(f"User '{user_to_delete.username}' berhasil dihapus.", "success")
    except Exception as e:
        db.session.rollback()
        flash("Terjadi kesalahan saat menghapus user.", "danger")
        print(e)
        
    return redirect(url_for('customers'))

# ============================================================================
# MAIN PROGRAM (FIXED)
# ============================================================================

if __name__ == '__main__':
    with app.app_context():
        # Pastikan Anda sudah membuat database 'ecommerce_db' di HeidiSQL sebelum menjalankan ini
        # db.drop_all()  <-- KITA HAPUS INI AGAR DATA TIDAK HILANG
        
        # Buat tabel di MySQL jika belum ada
        db.create_all()
        print("Mengecek database MySQL...")
        
        # Buat admin jika belum ada
        if not User.query.filter_by(username='admin').first():
            print("--- Membuat User Admin Default ---")
            admin = User(username='admin', email='admin@example.com', is_admin=True)
            admin.set_password('admin123')
            admin.set_pin('123456')
            db.session.add(admin)
            db.session.commit()
        else:
            print("--- User Admin sudah ada di database ---")
            
    print("Aplikasi berjalan. Data aman di MySQL.")
    app.run(debug=True)