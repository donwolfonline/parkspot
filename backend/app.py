from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'parkspot-secret'

# Use threading async mode (no eventlet/gevent needed)
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins="*")

# In-memory dictionary to track dummy parking spots
parking_spots = {
    'spot_1': {'id': 'spot_1', 'status': 'available', 'owner': None},
    'spot_2': {'id': 'spot_2', 'status': 'occupied',  'owner': 'user_A'},
    'spot_3': {'id': 'spot_3', 'status': 'available', 'owner': None},
    'spot_4': {'id': 'spot_4', 'status': 'available', 'owner': None},
}

@app.route('/')
def index():
    return "ParkSpot backend is running 🚗"

import requests

@app.route('/api/ai-routing')
def ai_routing():
    available_spots = [spot for spot in parking_spots.values() if spot['status'] == 'available']
    
    prompt = f"You are a retro Super Mario themed parking assistant. Based on these available spots: {available_spots}, give a 1-sentence routing advice and end with a Mario emoji."
    
    try:
        response = requests.post('http://localhost:11434/api/generate', json={
            "model": "qwen2.5:0.5b",
            "prompt": prompt,
            "stream": False
        }, timeout=10)
        response.raise_for_status()
        ai_message = response.json().get('response', 'Error parsing AI response.')
        
        status = "crowded" if len(available_spots) < 2 else "clear"
        return jsonify({"status": status, "message": ai_message.strip()})
    except Exception as e:
        print(f"Ollama error: {e}")
        return jsonify({"status": "error", "message": "The AI is offline! Look for a spot manually! 🍄"})

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response

@socketio.on('connect')
def handle_connect():
    print("Client connected")
    emit('spots_update', parking_spots)

import uuid

@socketio.on('leave_spot')
def handle_leave_spot(data):
    coords = data.get('coords')
    if coords:
        new_spot_id = f"spot_{uuid.uuid4().hex[:8]}"
        parking_spots[new_spot_id] = {'id': new_spot_id, 'status': 'available', 'owner': None, 'coords': coords}
        print(f"New spot dynamically available at {coords}")
        emit('new_spot_available', {'id': new_spot_id, 'status': 'available', 'owner': None, 'coords': coords}, broadcast=True)
        # Also emit full list for consistency
        emit('spots_update', parking_spots, broadcast=True)

@socketio.on('claim_spot')
def handle_claim_spot(data):
    spot_id = data.get('spot_id')
    user = data.get('user', 'unknown_user')
    if spot_id in parking_spots and parking_spots[spot_id]['status'] == 'available':
        # Remove spot from dictionary upon claim
        del parking_spots[spot_id]
        print(f"Spot {spot_id} claimed by {user} and removed")
        emit('spot_claimed', {'spot_id': spot_id}, broadcast=True)
        # Broadcast the updated state to all connected clients
        emit('spots_update', parking_spots, broadcast=True)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400
        
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400
        
    hashed_password = generate_password_hash(password)
    
    try:
        conn = sqlite3.connect('parking.db')
        c = conn.cursor()
        c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_password))
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username already exists'}), 400
    finally:
        conn.close()
        
    return jsonify({'message': 'User registered successfully!'}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON data provided'}), 400
        
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400
        
    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    
    if user and check_password_hash(user['password'], password):
        return jsonify({
            'message': 'Login successful',
            'username': user['username'],
            'tokens': user['tokens']
        }), 200
        
    return jsonify({'error': 'Invalid username or password'}), 401

def init_db():
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            password TEXT,
            tokens INTEGER DEFAULT 50
        )
    ''')
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Starting ParkSpot backend on http://localhost:5001")
    socketio.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False, allow_unsafe_werkzeug=True)
