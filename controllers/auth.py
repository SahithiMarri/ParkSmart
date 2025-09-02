from flask import Blueprint, render_template, request, redirect, session
import sqlite3

bp = Blueprint('auth', __name__)

@bp.route('/')
def home():
    return render_template('login.html')

@bp.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()

    if user:
        session['user_id'] = user[0]
        session['role'] = user[3]
        return redirect('/admin' if user[3] == 'admin' else '/user')
    return "Invalid login!"

@bp.route('/register')
def register_page():
    return render_template('register.html')

@bp.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, 'user')", (username, password))
    conn.commit()
    conn.close()
    return redirect('/')
