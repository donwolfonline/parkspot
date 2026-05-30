from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import time
import math
import random

app = Flask(__name__)
app.config['SECRET_KEY'] = 'parkspot-secret'

# Use threading async mode (no eventlet/gevent needed)
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins="*")

# In-memory dictionary to track dummy parking spots
parking_spots = {
    'spot_1': {'id': 'spot_1', 'status': 'available', 'owner': None, 'locked_by': None},
    'spot_2': {'id': 'spot_2', 'status': 'occupied',  'owner': 'user_A', 'locked_by': None},
    'spot_3': {'id': 'spot_3', 'status': 'available', 'owner': None, 'locked_by': None},
    'spot_4': {'id': 'spot_4', 'status': 'available', 'owner': None, 'locked_by': None},
}

intents_to_leave = {}

@app.route('/')
def index():
    return "ParkSpot backend is running 🚗"

import requests

# ── Overpass API Parking Cache ──
_parking_cache = {}  # key: (lat_rounded, lng_rounded) -> { 'data': [...], 'timestamp': time.time() }
_CACHE_TTL = 300  # 5 minutes

def _estimate_occupancy(capacity):
    """Estimate parking occupancy based on time of day and day of week."""
    now = datetime.datetime.now()
    hour = now.hour
    is_weekend = now.weekday() >= 5
    
    if 7 <= hour < 9 or 17 <= hour < 19:
        base_pct = random.uniform(0.80, 0.95)
    elif 9 <= hour < 17:
        base_pct = random.uniform(0.60, 0.80)
    elif 19 <= hour < 23:
        base_pct = random.uniform(0.30, 0.50)
    else:
        base_pct = random.uniform(0.05, 0.20)
    
    if is_weekend:
        base_pct = max(0.05, base_pct - 0.20)
    
    if capacity and capacity > 0:
        return int(base_pct * capacity)
    return base_pct

def _get_crowdsource_adjustment(osm_id):
    """Check recent crowdsourced reports (last 30 min) and adjust."""
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute(
        'SELECT status, COUNT(*) FROM parking_reports WHERE osm_id = ? AND reported_at > datetime("now", "-30 minutes") GROUP BY status',
        (str(osm_id),)
    )
    rows = c.fetchall()
    conn.close()
    
    available_count = 0
    full_count = 0
    for status, count in rows:
        if status == 'available':
            available_count = count
        elif status == 'full':
            full_count = count
    
    if available_count > full_count:
        return -0.20  # reported as more available
    elif full_count > available_count:
        return 0.20   # reported as fuller
    return 0.0

@app.route('/api/ai-routing')
def ai_routing():
    lat = request.args.get('lat', type=float, default=51.505)
    lng = request.args.get('lng', type=float, default=-0.09)
    
    try:
        # Get real parking spots
        spots = fetch_real_parking_data(lat, lng, radius=800)
        
        # Filter for available spots (occupancy < 50%)
        available_spots = [s for s in spots if s.get('occupancy_pct', 100) < 80]
        
        if available_spots:
            spot_names = [s.get('name', 'Street Parking') for s in available_spots[:3]]
            spot_list = ", ".join(spot_names)
            prompt = f"You are a retro Super Mario themed parking assistant. There are available parking spots at: {spot_list}. Give a 1-sentence routing advice on where to park and end with a Mario emoji."
            status = "clear"
        else:
            prompt = "You are a retro Super Mario themed parking assistant. There are no parking spots available nearby. Give a 1-sentence encouraging advice and end with a Mario emoji."
            status = "crowded"
            
        response = requests.post('http://localhost:11434/api/generate', json={
            "model": "qwen2.5:0.5b",
            "prompt": prompt,
            "stream": False
        }, timeout=10)
        response.raise_for_status()
        ai_message = response.json().get('response', 'Error parsing AI response.')
        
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
    
    # Clean up stale intents to leave
    current_time = time.time()
    stale_users = []
    for uname, intent in intents_to_leave.items():
        minutes = intent.get('minutes', 2)
        if current_time - intent.get('timestamp', current_time) > (minutes * 60 + 300):
            stale_users.append(uname)
    for u in stale_users:
        del intents_to_leave[u]
        
    emit('intents_to_leave_sync', intents_to_leave)

@socketio.on('intent_to_leave')
def handle_intent_to_leave(data):
    username = data.get('username')
    if not username:
        return
    data['timestamp'] = time.time()
    intents_to_leave[username] = data
    emit('incoming_departure_alert', data, broadcast=True)

import uuid

def check_and_reset_daily_quest(username):
    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT last_active_date FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    
    today = datetime.date.today().isoformat()
    if user and user['last_active_date'] != today:
        c.execute('UPDATE users SET spots_left_today = 0, quest_claimed = 0, last_active_date = ? WHERE username = ?', (today, username))
        conn.commit()
    conn.close()

def check_level_up(current_xp, current_level):
    xp_needed = current_level * 100
    if current_xp >= xp_needed:
        return current_level + 1, True
    return current_level, False

def award_xp(username, xp_to_add, tokens_to_add, sid, is_leave_spot=False):
    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT tokens, xp, level, spots_left_today, quest_claimed FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    if user:
        new_xp = (user['xp'] if user['xp'] else 0) + xp_to_add
        new_tokens = (user['tokens'] if user['tokens'] else 0) + tokens_to_add
        current_level = user['level'] if user['level'] else 1
        new_level, leveled_up = check_level_up(new_xp, current_level)
        
        new_spots_left = user['spots_left_today'] if user['spots_left_today'] else 0
        if is_leave_spot:
            new_spots_left = min(3, new_spots_left + 1)
            
        quest_claimed = user['quest_claimed'] if user['quest_claimed'] else 0
        
        c.execute('UPDATE users SET xp = ?, level = ?, tokens = ?, spots_left_today = ? WHERE username = ?', 
                  (new_xp, new_level, new_tokens, new_spots_left, username))
        conn.commit()
        emit('user_stats_updated', {
            'username': username,
            'tokens': new_tokens,
            'xp': new_xp,
            'level': new_level,
            'leveled_up': leveled_up,
            'spots_left_today': new_spots_left,
            'quest_claimed': quest_claimed
        }, to=sid)
    conn.close()

@socketio.on('leave_spot')
def handle_leave_spot(data):
    coords = data.get('coords')
    if coords:
        new_spot_id = data.get('id', f"spot_{uuid.uuid4().hex[:8]}")
        driver_name = data.get('driver_name', 'Unknown Driver')
        driver_color = data.get('driver_color', '#FFFFFF')
        
        spot_data = {
            'id': new_spot_id, 
            'status': 'available', 
            'owner': None, 
            'locked_by': None,
            'coords': coords,
            'driver_name': driver_name,
            'driver_color': driver_color
        }
        
        parking_spots[new_spot_id] = spot_data
        print(f"New spot dynamically available at {coords} by {driver_name}")
        emit('new_spot_available', spot_data, broadcast=True)
        # Also emit full list for consistency
        emit('spots_update', parking_spots, broadcast=True)
        
        # Award XP and Tokens for leaving a spot
        if driver_name and driver_name not in ('Unknown Driver', 'npc_driver'):
            award_xp(driver_name, 20, 10, request.sid, is_leave_spot=True)

@socketio.on('claim_spot')
def handle_claim_spot(data):
    spot_id = data.get('spot_id')
    user = data.get('user', 'unknown_user')
    if spot_id in parking_spots and parking_spots[spot_id]['status'] == 'available':
        locked_by = parking_spots[spot_id].get('locked_by')
        if locked_by and locked_by != user:
            emit('claim_error', {'message': 'This spot is locked by a Super Star!'}, to=request.sid)
            return
            
        # Remove spot from dictionary upon claim
        del parking_spots[spot_id]
        print(f"Spot {spot_id} claimed by {user} and removed")
        emit('spot_claimed', {'spot_id': spot_id}, broadcast=True)
        # Broadcast the updated state to all connected clients
        emit('spots_update', parking_spots, broadcast=True)
        
        # Award XP for claiming a spot
        if user and user not in ('unknown_user', 'npc_driver'):
            award_xp(user, 10, -10, request.sid)

@socketio.on('use_super_star')
def handle_use_super_star(data):
    spot_id = data.get('spot_id')
    username = data.get('username')
    
    if not spot_id or not username:
        return
        
    if spot_id not in parking_spots or parking_spots[spot_id]['status'] != 'available':
        return
        
    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT super_stars FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    
    if user and user['super_stars'] > 0:
        c.execute('UPDATE users SET super_stars = super_stars - 1 WHERE username = ?', (username,))
        conn.commit()
        
        parking_spots[spot_id]['locked_by'] = username
        print(f"Spot {spot_id} locked by Super Star {username}!")
        
        emit('spot_locked', {'spot_id': spot_id, 'username': username}, broadcast=True)
        emit('spots_update', parking_spots, broadcast=True)
    conn.close()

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
        
    return jsonify({
        'message': 'User registered successfully!',
        'username': username,
        'tokens': 50,
        'car_color': '#FFFFFF',
        'xp': 0,
        'level': 1,
        'super_stars': 0,
        'spots_left_today': 0,
        'quest_claimed': 0
    }), 201

@app.route('/api/leaderboard', methods=['GET'])
def leaderboard():
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute('SELECT username, tokens FROM users ORDER BY tokens DESC LIMIT 5')
    rows = c.fetchall()
    conn.close()

    leaders = [{'username': row[0], 'tokens': row[1]} for row in rows]
    return jsonify(leaders), 200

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
    
    if user and check_password_hash(user['password'], password):
        check_and_reset_daily_quest(user['username'])
        # Re-fetch user after potential reset
        c.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = c.fetchone()
        
        return jsonify({
            'message': 'Login successful',
            'username': user['username'],
            'tokens': user['tokens'],
            'car_color': user['car_color'] if user['car_color'] else '#FFFFFF',
            'xp': user['xp'] if user['xp'] else 0,
            'level': user['level'] if user['level'] else 1,
            'super_stars': user['super_stars'] if user['super_stars'] else 0,
            'spots_left_today': user['spots_left_today'] if user['spots_left_today'] else 0,
            'quest_claimed': user['quest_claimed'] if user['quest_claimed'] else 0
        }), 200
    
    conn.close()
    return jsonify({'error': 'Invalid username or password'}), 401

def fetch_real_parking_data(lat, lng, radius=500):
    if lat is None or lng is None:
        return []
    
    # Round for cache key (~ 100m precision)
    cache_key = (round(lat, 3), round(lng, 3), radius)
    
    # Check cache
    cached = _parking_cache.get(cache_key)
    if cached and (time.time() - cached['timestamp']) < _CACHE_TTL:
        return cached['data']
    
    # Compute bounding box from center + radius
    lat_delta = radius / 111320.0
    lng_delta = radius / (111320.0 * math.cos(math.radians(lat)))
    south = lat - lat_delta
    north = lat + lat_delta
    west = lng - lng_delta
    east = lng + lng_delta
    
    overpass_query = f"""
    [out:json][timeout:15];
    (
      nwr["amenity"="parking"]({south},{west},{north},{east});
    );
    out center 50;
    """
    
    try:
        resp = requests.get(
            'https://overpass-api.de/api/interpreter',
            params={'data': overpass_query},
            headers={'User-Agent': 'ParkSpotApp/1.0'},
            timeout=15
        )
        resp.raise_for_status()
        osm_data = resp.json()
    except Exception as e:
        print(f"Overpass API error: {e}")
        return []
    
    results = []
    for element in osm_data.get('elements', [])[:50]:
        tags = element.get('tags', {})
        
        # Get center coordinates
        if element['type'] == 'node':
            elat, elng = element.get('lat'), element.get('lon')
        else:
            center = element.get('center', {})
            elat, elng = center.get('lat'), center.get('lon')
        
        if not elat or not elng:
            continue
        
        osm_id = str(element.get('id', ''))
        capacity_str = tags.get('capacity', '')
        capacity = int(capacity_str) if capacity_str.isdigit() else None
        
        # Estimate occupancy
        base_occupied = _estimate_occupancy(capacity)
        crowd_adj = _get_crowdsource_adjustment(osm_id)
        
        if capacity and capacity > 0:
            occupied = max(0, min(capacity, int(base_occupied + crowd_adj * capacity)))
            occupancy_pct = round((occupied / capacity) * 100)
        else:
            occupancy_pct = round(min(100, max(0, (base_occupied + crowd_adj) * 100)))
            occupied = None
        
        results.append({
            'osm_id': osm_id,
            'name': tags.get('name', 'Parking'),
            'lat': elat,
            'lng': elng,
            'capacity': capacity,
            'type': tags.get('parking', 'surface'),
            'access': tags.get('access', 'public'),
            'fee': tags.get('fee', 'unknown'),
            'occupied': occupied,
            'occupancy_pct': occupancy_pct
        })
    
    _parking_cache[cache_key] = {
        'timestamp': time.time(),
        'data': results
    }
    return results

@app.route('/api/parking/real', methods=['GET'])
def get_real_parking():
    lat = request.args.get('lat', type=float)
    lng = request.args.get('lng', type=float)
    radius = request.args.get('radius', 500, type=int)
    
    if lat is None or lng is None:
        return jsonify({'error': 'lat and lng are required'}), 400
    
    results = fetch_real_parking_data(lat, lng, radius)
    return jsonify(results), 200

@app.route('/api/parking/report', methods=['POST'])
def report_parking():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No JSON data provided'}), 400
    
    username = data.get('username')
    osm_id = data.get('osm_id')
    status = data.get('status')  # 'available' or 'full'
    
    if not username or not osm_id or status not in ('available', 'full'):
        return jsonify({'success': False, 'message': 'username, osm_id, and status (available/full) are required'}), 400
    
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute('INSERT INTO parking_reports (username, osm_id, status) VALUES (?, ?, ?)',
              (username, str(osm_id), status))
    conn.commit()
    conn.close()
    
    # Award 5 XP for reporting
    # (We don't have a socket sid here, so we just update the DB directly)
    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT xp, level FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    if user:
        new_xp = (user['xp'] or 0) + 5
        current_level = user['level'] or 1
        new_level, _ = check_level_up(new_xp, current_level)
        c.execute('UPDATE users SET xp = ?, level = ? WHERE username = ?', (new_xp, new_level, username))
        conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Reported as {status}. +5 XP!'}), 200

def init_db():
    conn = sqlite3.connect('parking.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE,
            password TEXT,
            tokens INTEGER DEFAULT 50,
            car_color TEXT DEFAULT '#FFFFFF',
            xp INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            super_stars INTEGER DEFAULT 0,
            spots_left_today INTEGER DEFAULT 0,
            quest_claimed BOOLEAN DEFAULT 0,
            last_active_date TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS parking_reports (
            id INTEGER PRIMARY KEY,
            username TEXT,
            osm_id TEXT,
            status TEXT,
            reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Migrate existing DBs
    try:
        c.execute("ALTER TABLE users ADD COLUMN car_color TEXT DEFAULT '#FFFFFF'")
    except sqlite3.OperationalError:
        pass  # Column already exists
    try:
        c.execute("ALTER TABLE users ADD COLUMN xp INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN level INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN super_stars INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN spots_left_today INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN quest_claimed BOOLEAN DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_active_date TEXT")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()

@app.route('/api/shop/buy', methods=['POST'])
def shop_buy():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No JSON data provided'}), 400

    username = data.get('username')
    color    = data.get('color')
    price    = data.get('price', 0)

    if not username or not color:
        return jsonify({'success': False, 'message': 'username and color are required'}), 400

    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT tokens FROM users WHERE username = ?', (username,))
    user = c.fetchone()

    if not user:
        conn.close()
        return jsonify({'success': False, 'message': 'User not found'}), 404

    if user['tokens'] < price:
        conn.close()
        return jsonify({'success': False, 'message': 'Not enough coins!'}), 200

    new_tokens = user['tokens'] - price
    
    if color == 'super_star':
        c.execute('UPDATE users SET tokens = ?, super_stars = super_stars + 1 WHERE username = ?',
                  (new_tokens, username))
    else:
        c.execute('UPDATE users SET tokens = ?, car_color = ? WHERE username = ?',
                  (new_tokens, color, username))
                  
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'new_tokens': new_tokens, 'new_color': color}), 200

@app.route('/api/quest/claim', methods=['POST'])
def quest_claim():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'No JSON data provided'}), 400

    username = data.get('username')
    if not username:
        return jsonify({'success': False, 'message': 'username is required'}), 400

    conn = sqlite3.connect('parking.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT tokens, spots_left_today, quest_claimed FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'success': False, 'message': 'User not found'}), 404
        
    spots_left = user['spots_left_today'] if user['spots_left_today'] else 0
    quest_claimed = user['quest_claimed'] if user['quest_claimed'] else 0
    
    if spots_left >= 3 and not quest_claimed:
        new_tokens = (user['tokens'] if user['tokens'] else 0) + 50
        c.execute('UPDATE users SET tokens = ?, quest_claimed = 1 WHERE username = ?', (new_tokens, username))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'reward': 50, 'new_tokens': new_tokens}), 200
        
    conn.close()
    return jsonify({'success': False, 'message': 'Quest not complete or already claimed'}), 400

if __name__ == '__main__':
    init_db()
    print("Starting ParkSpot backend on http://localhost:5001")
    socketio.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False, allow_unsafe_werkzeug=True)
