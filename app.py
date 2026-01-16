from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

DB_CONFIG = {
    'dbname': 'classroom_db',
    'user': 'postgres',
    'password': 'root',
    'host': 'localhost',
    'port': '5432'
}

def test_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.close()
        print("✅ Database connection successful!")
        return True
    except psycopg2.OperationalError as e:
        print(f"❌ Database connection failed!")
        print(f"Error: {e}")
        print("\nTroubleshooting steps:")
        print("1. Check if PostgreSQL service is running")
        print("2. Verify database 'classroom_db' exists")
        print("3. Check username and password in DB_CONFIG")
        print("4. Ensure port 5432 is correct")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except psycopg2.Error as e:
        print(f"Database connection error: {e}")
        return None

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role', 'student')
        
        if not username or not password:
            flash('Username and password are required.', 'danger')
            return render_template('register.html')
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')
        
        hashed_password = generate_password_hash(password)
        conn = get_db_connection()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                    (username, hashed_password, role)
                )
                conn.commit()
                cur.close()
                conn.close()
                flash('Registration successful! Please log in.', 'success')
                return redirect(url_for('login'))
            except psycopg2.IntegrityError:
                conn.rollback()
                conn.close()
                flash('Username already exists.', 'danger')
            except Exception as e:
                conn.rollback()
                conn.close()
                flash(f'Registration failed: {str(e)}', 'danger')
        else:
            flash('Database connection failed.', 'danger')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cur.fetchone()
            cur.close()
            conn.close()
            
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                flash(f'Welcome back, {username}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password.', 'danger')
        else:
            flash('Database connection failed.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db_connection()
    stats = {'classrooms': 0, 'my_reservations': 0, 'total_reservations': 0, 'total_users': 0}
    
    if conn:
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT COUNT(*) as count FROM classrooms")
            stats['classrooms'] = cur.fetchone()['count']
            
            cur.execute("SELECT COUNT(*) as count FROM reservations WHERE user_id = %s", (session['user_id'],))
            stats['my_reservations'] = cur.fetchone()['count']
            
            if session.get('role') == 'admin':
                cur.execute("SELECT COUNT(*) as count FROM reservations")
                stats['total_reservations'] = cur.fetchone()['count']
                cur.execute("SELECT COUNT(*) as count FROM users")
                stats['total_users'] = cur.fetchone()['count']
            cur.close()
            conn.close()
        except Exception as e:
            print(f"Error fetching stats: {e}")
            flash(f'Error loading dashboard data: {str(e)}', 'danger')
            if conn: conn.close()
    else:
        flash('Database connection failed.', 'danger')
    
    return render_template('dashboard.html', stats=stats)

@app.route('/classrooms')
@login_required
def classrooms():
    conn = get_db_connection()
    classrooms_list = []
    if conn:
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM classrooms ORDER BY name")
            classrooms_list = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            print(f"Error fetching classrooms: {e}")
            flash(f'Error loading classrooms: {str(e)}', 'danger')
            if conn: conn.close()
    else:
        flash('Database connection failed.', 'danger')
    return render_template('classrooms.html', classrooms=classrooms_list)

@app.route('/classroom/add', methods=['GET', 'POST'])
@admin_required
def add_classroom():
    if request.method == 'POST':
        name = request.form.get('name')
        capacity = request.form.get('capacity')
        if not name or not capacity:
            flash('Name and capacity are required.', 'danger')
            return render_template('add_classroom.html')
        try:
            capacity = int(capacity)
            if capacity <= 0: raise ValueError
        except ValueError:
            flash('Capacity must be a positive number.', 'danger')
            return render_template('add_classroom.html')
        conn = get_db_connection()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute("INSERT INTO classrooms (name, capacity) VALUES (%s, %s)", (name, capacity))
                conn.commit()
                cur.close()
                conn.close()
                flash('Classroom added successfully!', 'success')
                return redirect(url_for('classrooms'))
            except Exception as e:
                conn.rollback()
                conn.close()
                flash(f'Error adding classroom: {str(e)}', 'danger')
    return render_template('add_classroom.html')

@app.route('/classroom/edit/<int:classroom_id>', methods=['GET', 'POST'])
@admin_required
def edit_classroom(classroom_id):
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form.get('name')
        capacity = request.form.get('capacity')
        if not name or not capacity:
            flash('Name and capacity are required.', 'danger')
            return redirect(url_for('edit_classroom', classroom_id=classroom_id))
        try:
            capacity = int(capacity)
            if capacity <= 0: raise ValueError
        except ValueError:
            flash('Capacity must be a positive number.', 'danger')
            return redirect(url_for('edit_classroom', classroom_id=classroom_id))
        if conn:
            try:
                cur = conn.cursor()
                cur.execute("UPDATE classrooms SET name = %s, capacity = %s WHERE id = %s", (name, capacity, classroom_id))
                conn.commit()
                cur.close()
                conn.close()
                flash('Classroom updated successfully!', 'success')
                return redirect(url_for('classrooms'))
            except Exception as e:
                conn.rollback()
                conn.close()
                flash(f'Error updating classroom: {str(e)}', 'danger')
    classroom = None
    if conn:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM classrooms WHERE id = %s", (classroom_id,))
        classroom = cur.fetchone()
        cur.close()
        conn.close()
    if not classroom:
        flash('Classroom not found.', 'danger')
        return redirect(url_for('classrooms'))
    return render_template('edit_classroom.html', classroom=classroom)

@app.route('/classroom/delete/<int:classroom_id>')
@admin_required
def delete_classroom(classroom_id):
    conn = get_db_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM classrooms WHERE id = %s", (classroom_id,))
            conn.commit()
            cur.close()
            conn.close()
            flash('Classroom deleted successfully!', 'success')
        except Exception as e:
            conn.rollback()
            conn.close()
            flash(f'Error deleting classroom: {str(e)}', 'danger')
    return redirect(url_for('classrooms'))

@app.route('/reserve', methods=['GET', 'POST'])
@login_required
def reserve():
    if request.method == 'POST':
        classroom_id = request.form.get('classroom_id')
        date = request.form.get('date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        if not classroom_id or not date or not start_time or not end_time:
            flash('All fields are required.', 'danger')
            return redirect(url_for('reserve'))
        try:
            from datetime import datetime as dt
            start_dt = dt.strptime(start_time, '%H:%M')
            end_dt = dt.strptime(end_time, '%H:%M')
            if end_dt <= start_dt:
                flash('End time must be after start time.', 'danger')
                return redirect(url_for('reserve'))
            time_slot = f"{start_time}-{end_time}"
        except ValueError:
            flash('Invalid time format.', 'danger')
            return redirect(url_for('reserve'))
        try:
            reservation_date = datetime.strptime(date, '%Y-%m-%d').date()
            if reservation_date < datetime.now().date():
                flash('Cannot reserve for past dates.', 'danger')
                return redirect(url_for('reserve'))
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('reserve'))
        conn = get_db_connection()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute("""
                    SELECT * FROM reservations 
                    WHERE classroom_id = %s 
                    AND date = %s 
                    AND (time_slot = %s OR time_slot LIKE %s)
                """, (classroom_id, date, time_slot, f"%{start_time}%"))
                existing = cur.fetchone()
                if existing:
                    flash('This time slot conflicts with an existing reservation.', 'warning')
                else:
                    cur.execute(
                        "INSERT INTO reservations (user_id, classroom_id, date, time_slot) VALUES (%s, %s, %s, %s)",
                        (session['user_id'], classroom_id, date, time_slot)
                    )
                    conn.commit()
                    flash(f'Reservation successful for {time_slot}!', 'success')
                    cur.close()
                    conn.close()
                    return redirect(url_for('my_reservations'))
                cur.close()
                conn.close()
            except Exception as e:
                conn.rollback()
                conn.close()
                flash(f'Error making reservation: {str(e)}', 'danger')
    conn = get_db_connection()
    classrooms_list = []
    if conn:
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM classrooms ORDER BY name")
            classrooms_list = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            if conn: conn.close()
    return render_template('reserve.html', classrooms=classrooms_list)

@app.route('/my-reservations')
@login_required
def my_reservations():
    conn = get_db_connection()
    reservations_list = []
    if conn:
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("""
                SELECT r.*, c.name as classroom_name, c.capacity 
                FROM reservations r 
                JOIN classrooms c ON r.classroom_id = c.id 
                WHERE r.user_id = %s 
                ORDER BY r.date DESC, r.time_slot
            """, (session['user_id'],))
            reservations_list = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            flash(f'Error loading reservations: {str(e)}', 'danger')
            if conn: conn.close()
    return render_template('my_reservations.html', reservations=reservations_list, now=datetime.now())

@app.route('/all-reservations')
@admin_required
def all_reservations():
    conn = get_db_connection()
    reservations_list = []
    if conn:
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("""
                SELECT r.*, c.name as classroom_name, u.username 
                FROM reservations r 
                JOIN classrooms c ON r.classroom_id = c.id 
                JOIN users u ON r.user_id = u.id 
                ORDER BY r.date DESC, r.time_slot
            """)
            reservations_list = cur.fetchall()
            cur.close()
            conn.close()
        except Exception as e:
            flash(f'Error loading reservations: {str(e)}', 'danger')
            if conn: conn.close()
    else:
        flash('Database connection failed.', 'danger')
    return render_template('all_reservations.html', reservations=reservations_list)

@app.route('/reservation/delete/<int:reservation_id>')
@login_required
def delete_reservation(reservation_id):
    conn = get_db_connection()
    if conn:
        try:
            cur = conn.cursor()
            if session['role'] == 'admin':
                cur.execute("DELETE FROM reservations WHERE id = %s", (reservation_id,))
            else:
                cur.execute("DELETE FROM reservations WHERE id = %s AND user_id = %s", (reservation_id, session['user_id']))
            if cur.rowcount > 0:
                conn.commit()
                flash('Reservation cancelled successfully!', 'success')
            else:
                flash('Reservation not found or access denied.', 'danger')
            cur.close()
            conn.close()
        except Exception as e:
            conn.rollback()
            conn.close()
            flash(f'Error cancelling reservation: {str(e)}', 'danger')
    if session['role'] == 'admin':
        return redirect(url_for('all_reservations'))
    return redirect(url_for('my_reservations'))

if __name__ == '__main__':
    print("\n" + "="*50)
    print("Testing Database Connection...")
    print("="*50)
    if test_db_connection():
        print("\n🚀 Starting Flask application...")
        print("📱 Open http://localhost:5000 in your browser")
        print("="*50 + "\n")
        app.run(debug=True)
    else:
        print("\n⚠️  Please fix database connection issues before running the app.")
        print("="*50 + "\n")
