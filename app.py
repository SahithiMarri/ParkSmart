from flask import Flask, render_template, request, redirect, url_for, session, flash

import sqlite3
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

def get_db_connection():
    conn = sqlite3.connect('parking_app.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'user':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return render_template('index.html')

# -------------------- AUTH --------------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        return process_login(request.form['username'], request.form['password'], role='user')
    return render_template('login.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        return process_login(request.form['username'], request.form['password'], role='admin')
    return render_template('admin_login.html')

def process_login(username, password, role):
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? AND password = ? AND role = ?',
        (username, password, role)
    ).fetchone()
    conn.close()

    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']

        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))
    else:
        flash('Invalid credentials', 'error')
        return redirect(url_for('admin_login' if role == 'admin' else 'login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        existing_user = conn.execute(
            'SELECT * FROM users WHERE username = ? OR email = ?',
            (username, email)
        ).fetchone()

        if existing_user:
            flash('Username or email already exists', 'error')
        else:
            conn.execute(
                'INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)',
                (username, email, password, 'user')
            )
            conn.commit()
            flash('Registration successful! Please login.', 'success')
        conn.close()
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# -------------------- ADMIN --------------------

@app.route('/admin')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    total_lots = conn.execute('SELECT COUNT(*) as count FROM parking_lots').fetchone()['count']
    total_spots = conn.execute('SELECT COUNT(*) as count FROM parking_spots').fetchone()['count']
    occupied_spots = conn.execute('SELECT COUNT(*) as count FROM parking_spots WHERE status = "O"').fetchone()['count']
    total_users = conn.execute('SELECT COUNT(*) as count FROM users WHERE role = "user"').fetchone()['count']
    conn.close()

    stats = {
        'total_lots': total_lots,
        'total_spots': total_spots,
        'available_spots': total_spots - occupied_spots,
        'occupied_spots': occupied_spots,
        'total_users': total_users
    }

    return render_template('admin/dashboard.html', stats=stats)

@app.route('/admin/lots')
@admin_required
def admin_lots():
    conn = get_db_connection()
    lots = conn.execute('''
        SELECT l.*, 
               COUNT(s.id) as total_spots,
               SUM(CASE WHEN s.status = 'A' THEN 1 ELSE 0 END) as available_spots,
               SUM(CASE WHEN s.status = 'O' THEN 1 ELSE 0 END) as occupied_spots
        FROM parking_lots l
        LEFT JOIN parking_spots s ON l.id = s.lot_id
        GROUP BY l.id
        ORDER BY l.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('admin/lots.html', lots=lots)

@app.route('/admin/lots/create', methods=['GET', 'POST'])
@admin_required
def create_lot():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        address = request.form['address']
        pincode = request.form['pincode']
        max_spots = int(request.form['max_spots'])

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO parking_lots (name, price_per_hour, address, pincode, max_spots)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, price, address, pincode, max_spots))
        lot_id = cursor.lastrowid

        for spot_num in range(1, max_spots + 1):
            cursor.execute('''
                INSERT INTO parking_spots (lot_id, spot_number, status)
                VALUES (?, ?, 'A')
            ''', (lot_id, spot_num))

        conn.commit()
        conn.close()
        flash(f'Parking lot "{name}" created with {max_spots} spots!', 'success')
        return redirect(url_for('admin_lots'))

    return render_template('admin/create_lot.html')

@app.route('/admin/lots/<int:lot_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_lot(lot_id):
    conn = get_db_connection()
    if request.method == 'POST':
        conn.execute('''
            UPDATE parking_lots 
            SET name = ?, price_per_hour = ?, address = ?, pincode = ?
            WHERE id = ?
        ''', (
            request.form['name'],
            float(request.form['price']),
            request.form['address'],
            request.form['pincode'],
            lot_id
        ))
        conn.commit()
        conn.close()
        flash('Parking lot updated successfully!', 'success')
        return redirect(url_for('admin_lots'))

    lot = conn.execute('SELECT * FROM parking_lots WHERE id = ?', (lot_id,)).fetchone()
    conn.close()
    return render_template('admin/edit_lot.html', lot=lot)

@app.route('/admin/lots/<int:lot_id>/delete', methods=['POST'])
@admin_required
def delete_lot(lot_id):
    conn = get_db_connection()
    occupied_spots = conn.execute(
        'SELECT COUNT(*) as count FROM parking_spots WHERE lot_id = ? AND status = "O"',
        (lot_id,)
    ).fetchone()['count']

    if occupied_spots > 0:
        flash('Cannot delete lot with occupied spots!', 'error')
    else:
        conn.execute('DELETE FROM parking_lots WHERE id = ?', (lot_id,))
        conn.commit()
        flash('Parking lot deleted successfully!', 'success')

    conn.close()
    return redirect(url_for('admin_lots'))

@app.route('/admin/users')
@admin_required
def admin_users():
    conn = get_db_connection()
    users = conn.execute('''
        SELECT u.*, COUNT(r.id) as total_reservations
        FROM users u
        LEFT JOIN reservations r ON u.id = r.user_id
        WHERE u.role = 'user'
        GROUP BY u.id
        ORDER BY u.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('admin/users.html', users=users)

@app.route('/admin/stats')
@admin_required
def admin_stats():
    conn = get_db_connection()
    lots_data = conn.execute('''
        SELECT l.name, 
               COUNT(s.id) as total_spots,
               SUM(CASE WHEN s.status = 'A' THEN 1 ELSE 0 END) as available,
               SUM(CASE WHEN s.status = 'O' THEN 1 ELSE 0 END) as occupied
        FROM parking_lots l
        LEFT JOIN parking_spots s ON l.id = s.lot_id
        GROUP BY l.id, l.name
    ''').fetchall()
    conn.close()
    return render_template('admin/stats.html', lots_data=lots_data)

# -------------------- USER --------------------

@app.route('/user')
@login_required
def user_dashboard():
    conn = get_db_connection()
    active_reservations = conn.execute('''
        SELECT r.*, s.spot_number, l.name as lot_name, l.price_per_hour
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots l ON s.lot_id = l.id
        WHERE r.user_id = ? AND r.status = 'active'
        ORDER BY r.parking_in_time DESC
    ''', (session['user_id'],)).fetchall()

    recent_history = conn.execute('''
        SELECT r.*, s.spot_number, l.name as lot_name
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots l ON s.lot_id = l.id
        WHERE r.user_id = ? AND r.status = 'completed'
        ORDER BY r.parking_out_time DESC
        LIMIT 5
    ''', (session['user_id'],)).fetchall()
    conn.close()

    return render_template('user/dashboard.html',
                           active_reservations=active_reservations,
                           recent_history=recent_history)



@app.route('/user/lots')
@login_required
def user_lots():
    conn = get_db_connection()
    lots = conn.execute('''
        SELECT l.*, 
               COUNT(s.id) as total_spots,
               SUM(CASE WHEN s.status = 'A' THEN 1 ELSE 0 END) as available_spots
        FROM parking_lots l
        LEFT JOIN parking_spots s ON l.id = s.lot_id
        GROUP BY l.id
        HAVING available_spots > 0
        ORDER BY l.name
    ''').fetchall()
    conn.close()
    return render_template('user/lots.html', lots=lots)

@app.route('/user/reserve/<int:lot_id>', methods=['POST'])
@login_required
def reserve_spot(lot_id):
    conn = get_db_connection()
    # Check if user already has an active reservation
    active_reservation = conn.execute('''
        SELECT * FROM reservations WHERE user_id = ? AND status = 'active' LIMIT 1
    ''', (session['user_id'],)).fetchone()
    if active_reservation:
        flash('You already have an active reservation. Please release your current spot before booking another.', 'error')
        conn.close()
        return redirect(url_for('user_dashboard'))
    spot = conn.execute('''
        SELECT * FROM parking_spots 
        WHERE lot_id = ? AND status = 'A'
        ORDER BY spot_number LIMIT 1
    ''', (lot_id,)).fetchone()

    if not spot:
        flash('No available spots in this lot!', 'error')
    else:
        conn.execute('INSERT INTO reservations (spot_id, user_id) VALUES (?, ?)',
                     (spot['id'], session['user_id']))
        conn.execute('UPDATE parking_spots SET status = "O" WHERE id = ?',
                     (spot['id'],))
        conn.commit()
        flash(f'Successfully reserved spot #{spot["spot_number"]}!', 'success')

    conn.close()
    return redirect(url_for('user_dashboard'))

@app.route('/user/release/<int:reservation_id>', methods=['POST'])
@login_required
def release_spot(reservation_id):
    conn = get_db_connection()
    reservation = conn.execute('''
        SELECT r.*, s.spot_number, l.price_per_hour
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots l ON s.lot_id = l.id
        WHERE r.id = ? AND r.user_id = ?
    ''', (reservation_id, session['user_id'])).fetchone()

    if reservation:
        parking_in = datetime.fromisoformat(reservation['parking_in_time'])
        parking_out = datetime.now()
        duration = (parking_out - parking_in).total_seconds() / 3600
        cost = duration * reservation['price_per_hour']

        conn.execute('''
            UPDATE reservations 
            SET parking_out_time = ?, cost = ?, status = 'completed'
            WHERE id = ?
        ''', (parking_out, cost, reservation_id))

        conn.execute('UPDATE parking_spots SET status = "A" WHERE id = ?',
                     (reservation['spot_id'],))
        conn.commit()
        flash(f'Spot released! Total cost: ${cost:.2f}', 'success')

    conn.close()
    return redirect(url_for('user_dashboard'))

@app.route('/user/history')
@login_required
def user_history():
    conn = get_db_connection()
    history = conn.execute('''
        SELECT r.*, s.spot_number, l.name as lot_name, l.address
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots l ON s.lot_id = l.id
        WHERE r.user_id = ?
        ORDER BY r.parking_in_time DESC
    ''', (session['user_id'],)).fetchall()

    total_cost = sum(r['cost'] or 0 for r in history)
    conn.close()
    return render_template('user/history.html',
                           history=history,
                           total_reservations=len(history),
                           total_cost=total_cost)

@app.cli.command('create-admin')
def create_admin():
    conn = get_db_connection()
    existing = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
            ('admin', 'admin@example.com', 'adminpass', 'admin')
        )
        conn.commit()
        print("✅ Admin user created: admin / adminpass")
    else:
        print("⚠️ Admin user already exists.")
    conn.close()


if __name__ == '__main__':
    app.run(debug=True, port=5000)
