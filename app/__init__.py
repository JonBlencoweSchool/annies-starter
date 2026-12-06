import os
import sqlite3
from flask import Flask, render_template, request, jsonify, send_from_directory

app = Flask(__name__)

# Place database.db in the root folder (one level up from app/)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_NAME = os.path.join(BASE_DIR, 'database.db')

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS flavours (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            image_url TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            flavour_id INTEGER,
            reviewer TEXT NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT NOT NULL,
            FOREIGN KEY (flavour_id) REFERENCES flavours (id)
        )
    ''')
    
    c.execute('SELECT COUNT(*) FROM flavours')
    if c.fetchone()[0] == 0:
        seed_flavours = [
            ("Sofala Gold", "Creamy vanilla ice cream packed with crunchy honeycomb pieces.", "/static/images/sofala-gold.jpg"),
            ("Bridle Track", "A rich chocolate-based rocky road style ice cream packed with marshmallows and Turkish delight.", "/static/images/bridle-track.jpg"),
            ("Caramel Choc Chip", "A creamy homemade ice cream that blends smooth caramel with chocolate chips.", "/static/images/caramel-choc-chip.jpeg")
        ]
        c.executemany('INSERT INTO flavours (name, description, image_url) VALUES (?, ?, ?)', seed_flavours)
    
    conn.commit()
    conn.close()

# Runs automatically when the 'app' package is imported
init_db()

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    flavours = c.execute('SELECT * FROM flavours').fetchall()
    reviews = c.execute('''
        SELECT reviews.*, flavours.name as flavour_name 
        FROM reviews 
        JOIN flavours ON reviews.flavour_id = flavours.id
        ORDER BY reviews.id DESC
    ''').fetchall()
    conn.close()
    
    return render_template('index.html', flavours=flavours, reviews=reviews)

# API Endpoint to receive reviews (both online and synced from offline)
@app.route('/api/reviews', methods=['POST'])
def add_review():
    data = request.get_json()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        'INSERT INTO reviews (flavour_id, reviewer, rating, comment) VALUES (?, ?, ?, ?)',
        (data['flavour_id'], data['reviewer'], data['rating'], data['comment'])
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "success"}), 201

# Serve Service Worker from root so its scope covers the entire app
@app.route('/sw.js')
def service_worker():
    return send_from_directory('static', 'sw.js', mimetype='application/javascript')
