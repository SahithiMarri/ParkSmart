from flask import Blueprint, render_template, request, redirect, session
import sqlite3
from datetime import datetime

bp = Blueprint('parking', __name__)

@bp.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect('/')
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("SELECT * FROM parking_lots")
    lots = c.fetchall()
    conn.close()
    return render_template('admin_dashboard.html', lots=lots)

@bp.route('/add_lot', methods=['POST'])
def add_lot():
    name = request.form['name']
    address = request.form['address']
    pin = request.form['pincode']
    price = float(request.form['price'])
    max_spots = int(request.form['spots'])

    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("INSERT INTO parking_lots (name, address, pincode, price_per_hour, max_spots) VALUES (?, ?, ?, ?, ?)",
              (name, address, pin, price, max_spots))
    lot_id = c.lastrowid

    for _ in range(max_spots):
        c.execute("INSERT INTO parking_spots (lot_id) VALUES (?)", (lot_id,))
    conn.commit()
    conn.close()
    return redirect('/admin')

@bp.route('/user')
def user_dashboard():
    if session.get('role') != 'user':
        return redirect('/')
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("SELECT * FROM parking_lots")
    lots = c.fetchall()
    conn.close()
    return render_template('user_dashboard.html', lots=lots)

@bp.route('/book/<int:lot_id>')
def book_spot(lot_id):
    user_id = session['user_id']
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("SELECT id FROM parking_spots WHERE lot_id=? AND status='A' LIMIT 1", (lot_id,))
    spot = c.fetchone()

    if spot:
        spot_id = spot[0]
        c.execute("UPDATE parking_spots SET status='O' WHERE id=?", (spot_id,))
        c.execute("INSERT INTO reservations (spot_id, user_id, parking_timestamp) VALUES (?, ?, ?)",
                  (spot_id, user_id, datetime.now()))
        conn.commit()
    conn.close()
    return redirect('/user')

@bp.route('/release')
def release_spot():
    user_id = session['user_id']
    now = datetime.now()
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("SELECT * FROM reservations WHERE user_id=? AND leaving_timestamp IS NULL", (user_id,))
    res = c.fetchone()

    if res:
        start = datetime.fromisoformat(res[3])
        duration = (now - start).total_seconds() / 3600
        cost = round(duration * 10, 2)  # assuming 10/hr for now
        c.execute("UPDATE reservations SET leaving_timestamp=?, cost=? WHERE id=?",
                  (now, cost, res[0]))
        c.execute("UPDATE parking_spots SET status='A' WHERE id=?", (res[1],))
        conn.commit()
    conn.close()
    return redirect('/user')
