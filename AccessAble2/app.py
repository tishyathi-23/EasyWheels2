from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3, os

app = Flask(__name__)
app.secret_key = "accessable_demo_secret"
DB = "database.db"

# ---------- DATABASE ----------
def get_db_connection():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    recreate = not os.path.exists(DB)
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS places (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    lat REAL,
                    lng REAL,
                    accessibility TEXT,
                    features TEXT,
                    rating REAL,
                    added_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    place_id INTEGER,
                    name TEXT,
                    rating INTEGER,
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS contact (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    email TEXT,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''')
    conn.commit()

    if recreate:
        try:
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", ("admin", "1234"))
        except:
            pass

        # Sample Indian accessible places
        samples = [
            ("Phoenix Marketcity (Chennai)", 12.9915, 80.2177, "full", "Ramps, Elevators, Accessible restrooms", 4.5, "system"),
            ("Apollo Hospital (Chennai)", 13.0691, 80.2433, "full", "Level entrance, lifts, staff assistance", 4.7, "system"),
            ("Express Avenue Mall (Chennai)", 13.0610, 80.2680, "full", "Ramps, reserved parking, lifts", 4.6, "system"),
            ("MG Road Metro (Bengaluru)", 12.9756, 77.6050, "partial", "Elevator present, some narrow gates", 4.0, "system"),
            ("Forum Mall (Bengaluru)", 12.9352, 77.6145, "full", "Ramps, wide doors, accessible washrooms", 4.4, "system"),
            ("IIT Madras (Chennai)", 12.9903, 80.2337, "full", "Ramps & accessible buildings", 4.8, "system"),
            ("Chennai Central Station", 13.0827, 80.2757, "partial", "Ramps and lifts but crowds", 4.1, "system"),
            ("Marina Beach Promenade", 13.0500, 80.2824, "partial", "Wheelchair path but sandy edges", 4.0, "system"),
            ("Tidel Park (Chennai)", 12.9858, 80.2496, "full", "Fully accessible complex", 4.6, "system"),
            ("Spencer Plaza (Chennai)", 13.0628, 80.2713, "partial", "Ramps in some sections", 4.0, "system")
        ]
        c.executemany(
            "INSERT INTO places (name, lat, lng, accessibility, features, rating, added_by) VALUES (?, ?, ?, ?, ?, ?, ?)",
            samples
        )
        conn.commit()
    conn.close()

init_db()

# ---------- AUTH ----------
@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username')
        p = request.form.get('password')
        conn = get_db_connection()
        c = conn.cursor()

        # Check if user exists
        c.execute("SELECT * FROM users WHERE username=?", (u,))
        user = c.fetchone()

        if not user:
            flash("User does not exist. Please register.", "warning")
            return redirect(url_for('login'))

        # Check password
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
        if c.fetchone():
            session['username'] = u
            conn.close()
            return redirect(url_for('home'))

        flash("Incorrect password. Try again.", "danger")
        conn.close()
        return redirect(url_for('login'))

    return render_template('login.html')


from flask import request, redirect, render_template
import sqlite3

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        with sqlite3.connect('database.db', timeout=10) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()

        return redirect('/login')
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

# ---------- PAGES ----------
@app.route('/home')
def home():
    if 'username' not in session: return redirect(url_for('index'))
    return render_template('home.html', username=session['username'])

@app.route('/map')
def map_page():
    if 'username' not in session: return redirect(url_for('index'))
    return render_template('map.html')

@app.route('/add_place')
def add_place_page():
    if 'username' not in session: return redirect(url_for('index'))
    return render_template('add_place.html')

@app.route('/feedback')
def feedback_page():
    if 'username' not in session: return redirect(url_for('index'))
    return render_template('feedback.html')

@app.route('/contact')
def contact_page():
    if 'username' not in session: return redirect(url_for('index'))
    return render_template('contact.html')

# ---------- API ----------
@app.route('/api/places', methods=['GET'])
def api_places():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM places").fetchall()
    conn.close()
    results = [
        {
            "id": r["id"], "name": r["name"], "lat": r["lat"], "lng": r["lng"],
            "accessibility": r["accessibility"], "features": r["features"],
            "rating": r["rating"], "added_by": r["added_by"]
        } for r in rows
    ]
    return jsonify(results)

@app.route('/api/add_place', methods=['POST'])
def api_add_place():
    name = request.form.get('name')
    lat = request.form.get('latitude')
    lng = request.form.get('longitude')
    features = request.form.get('features')
    description = request.form.get('description') or ""
    user = session.get('username', 'anonymous')

    if not lat or not lng:
        return jsonify({"status": "error", "message": "Location not selected"}), 400

    conn = get_db_connection()
    conn.execute("""
        INSERT INTO places (name, lat, lng, accessibility, features, rating, added_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, lat, lng, "unknown", features + " | " + description, 0, user))

    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "message": "Place added"})



@app.route('/api/feedback', methods=['POST'])
def api_feedback():
    if 'username' not in session: return jsonify({"error":"login required"}),403
    data = request.get_json()
    place_id = data.get('place_id')
    name = data.get('name')
    rating = int(data.get('rating'))
    comment = data.get('comment')
    conn = get_db_connection()
    conn.execute("INSERT INTO feedback (place_id,name,rating,comment) VALUES (?,?,?,?)",
                 (place_id,name,rating,comment))
    conn.commit(); conn.close()
    return jsonify({"status":"ok"})

@app.route('/api/contact', methods=['POST'])
def api_contact():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    message = data.get('message')
    conn = get_db_connection()
    conn.execute("INSERT INTO contact (name,email,message) VALUES (?,?,?)",(name,email,message))
    conn.commit(); conn.close()
    return jsonify({"status":"ok"})

if __name__ == '__main__':
    app.run(debug=True)
