# Add this import at the top
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Database setup
def init_db():
    with sqlite3.connect('database.db') as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'trainer'))
        )''')

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        with sqlite3.connect('database.db') as conn:
            try:
                conn.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                             (name, email, password, role))
                conn.commit()
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                return "User already exists."
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        with sqlite3.connect('database.db') as conn:
            user = conn.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password)).fetchone()
            if user:
                session['user_id'] = user[0]
                session['role'] = user[4]
                return redirect(url_for('dashboard') if user[4] == 'user' else url_for('trainer_dashboard'))
            else:
                return "Invalid credentials."
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' in session and session['role'] == 'user':
        return render_template('dashboard.html')
    return redirect(url_for('login'))

@app.route('/trainer_dashboard')
def trainer_dashboard():
    if 'user_id' in session and session['role'] == 'trainer':
        return render_template('trainer_dashboard.html')
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    if not os.path.exists('database.db'):
        init_db()
    app.run(debug=True)

from flask import flash

# Update init_db() function to create bookings table
def init_db():
    with sqlite3.connect('database.db') as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'trainer'))
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            trainer_name TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')

# Add route to handle booking form POST
@app.route('/book_session', methods=['POST'])
def book_session():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    trainer_name = request.form['trainer']
    date = request.form['date']
    time = request.form['time']

    with sqlite3.connect('database.db') as conn:
        conn.execute("INSERT INTO bookings (user_id, trainer_name, date, time) VALUES (?, ?, ?, ?)",
                     (user_id, trainer_name, date, time))
        conn.commit()
    
    flash("Session booked successfully!")
    return redirect(url_for('dashboard'))

# Modify trainer_dashboard route to show bookings for the logged-in trainer
@app.route('/trainer_dashboard')
def trainer_dashboard():
    if 'user_id' in session and session['role'] == 'trainer':
        with sqlite3.connect('database.db') as conn:
            trainer = conn.execute("SELECT name FROM users WHERE id = ?", (session['user_id'],)).fetchone()
            trainer_name = trainer[0] if trainer else ""
            bookings = conn.execute("SELECT b.id, u.name, b.date, b.time FROM bookings b JOIN users u ON b.user_id = u.id WHERE b.trainer_name = ? ORDER BY b.date, b.time", (trainer_name,)).fetchall()
        return render_template('trainer_dashboard.html', bookings=bookings)
    return redirect(url_for('login'))

