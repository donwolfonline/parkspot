import socketio
import time
import random
import uuid

# Connect to the Flask backend (running on 5001)
sio = socketio.Client()

# NPC character roster
npc_names = ["Mario", "Luigi", "Bowser", "Yoshi", "Toad", "Princess Peach", "Wario", "Waluigi", "Donkey Kong", "Rosalina"]
colors = ["#FF0000", "#00CC00", "#FF6600", "#00FF88", "#FFAAAA", "#FF69B4", "#FFFF00", "#AA00FF", "#8B4513", "#87CEEB"]

# Keep track of available spots internally for the simulation
available_spots = []

@sio.on('connect')
def on_connect():
    print("Simulator connected to server! 🎮")

@sio.on('spots_update')
def on_spots_update(spots):
    # Update internal state of available spots
    global available_spots
    available_spots = [spot_id for spot_id, data in spots.items() if data['status'] == 'available']

@sio.on('new_spot_available')
def on_new_spot(data):
    # We can also track new spots individually
    if data['status'] == 'available' and data['id'] not in available_spots:
        available_spots.append(data['id'])

@sio.on('spot_claimed')
def on_spot_claimed(data):
    # Remove from available spots if it's there
    spot_id = data.get('spot_id')
    if spot_id in available_spots:
        available_spots.remove(spot_id)

def start_simulation():
    try:
        # Our backend runs on 5001, overriding the prompt's 5000 to ensure it works
        sio.connect('http://localhost:5001')
    except Exception as e:
        print(f"Failed to connect to server: {e}")
        return

    # Base coordinates for downtown SF (matches frontend app.js)
    base_lat = 37.7749
    base_lng = -122.4194

    print("Starting City Simulator... 🚗")
    
    while True:
        # Trigger every 2 to 5 seconds randomly
        time.sleep(random.uniform(2.0, 5.0))
        
        # 70% chance to leave a spot (generate new spot)
        # 30% chance to claim a spot (if any exist)
        action_prob = random.random()
        
        if action_prob < 0.7 or len(available_spots) == 0:
            # Action A: Leave a spot — emit rich NPC payload
            random_lat = base_lat + (random.random() - 0.5) * 0.01
            random_lng = base_lng + (random.random() - 0.5) * 0.01
            spot_id = f"spot_{uuid.uuid4().hex[:8]}"
            driver_name = random.choice(npc_names)
            driver_color = random.choice(colors)

            payload = {
                'coords': { 'lat': random_lat, 'lng': random_lng },
                'id': spot_id,
                'driver_name': driver_name,
                'driver_color': driver_color
            }

            sio.emit('leave_spot', payload)
            print(f"[{driver_name}] left spot {spot_id} at [{random_lat:.5f}, {random_lng:.5f}]")
        
        else:
            # Action B: Claim a spot
            spot_to_claim = random.choice(available_spots)
            sio.emit('claim_spot', {'spot_id': spot_to_claim, 'user': 'npc_driver'})
            print(f"NPC claimed spot {spot_to_claim} (Total Available: {len(available_spots) - 1})")

if __name__ == '__main__':
    start_simulation()
