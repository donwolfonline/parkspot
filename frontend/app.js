// Connect to the Flask-SocketIO backend (Note: we use 5001 as previously configured)
const socket = io('http://localhost:5001');

// Initialize the map (centered on a dummy location, e.g., downtown SF)
const map = L.map('map', { zoomControl: false }).setView([37.7749, -122.4194], 16);

// Add a sleek dark-themed map layer from CARTO
L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; OpenStreetMap &copy; CARTO',
    subdomains: 'abcd',
    maxZoom: 20
}).addTo(map);

// Add zoom control to bottom right instead of default top left
L.control.zoom({ position: 'bottomright' }).addTo(map);

// Store markers so we can update/remove them
const markers = {};

// Dummy coordinates for the spots defined in backend
const spotCoordinates = {
    'spot_1': [37.7750, -122.4180],
    'spot_2': [37.7745, -122.4190],
    'spot_3': [37.7735, -122.4200],
    'spot_4': [37.7755, -122.4210],
};

// Custom icons based on status
const createIcon = (status) => {
    const color = status === 'available' ? '#4CAF50' : '#E53935';
    const shadowColor = status === 'available' ? 'rgba(76, 175, 80, 0.5)' : 'rgba(229, 57, 53, 0.5)';
    return L.divIcon({
        className: 'custom-div-icon',
        html: `<div style="background-color: ${color}; width: 24px; height: 24px; border-radius: 50%; border: 3px solid white; box-shadow: 0 0 15px ${shadowColor}; transition: background-color 0.3s ease;"></div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
        popupAnchor: [0, -15]
    });
};

// Listen for updates from the server
socket.on('spots_update', (spots) => {
    console.log('Received spots update:', spots);
    
    // Update or create markers
    for (const [spotId, data] of Object.entries(spots)) {
        if (!spotCoordinates[spotId]) continue; // Ignore if we don't have coords for this dummy spot
        
        const coords = spotCoordinates[spotId];
        const status = data.status;
        
        const popupContent = `
            <div style="font-family: 'Inter', sans-serif; text-align: center;">
                <b style="font-size: 1.1rem; color: #121212;">Spot: ${spotId}</b><br>
                <span style="color: ${status === 'available' ? '#4CAF50' : '#E53935'}; font-weight: bold;">
                    ${status.toUpperCase()}
                </span><br>
                <small style="color: #666;">Owner: ${data.owner || 'None'}</small>
            </div>
        `;
        
        if (markers[spotId]) {
            // Update existing marker icon
            markers[spotId].setIcon(createIcon(status));
            markers[spotId].getPopup().setContent(popupContent);
        } else {
            // Create new marker
            const marker = L.marker(coords, { icon: createIcon(status) }).addTo(map);
            marker.bindPopup(popupContent);
            
            // Add click listener to claim a spot if it's available
            marker.on('click', (e) => {
                if (data.status === 'available') {
                    if (confirm('Claim this spot for 10 Tokens?')) {
                        socket.emit('claim_spot', { spot_id: spotId, user: 'current_user' });
                        
                        // Update tokens
                        tokenCount -= 10;
                        tokenDisplay.innerText = tokenCount;
                        
                        // Trigger 8-bit loss animation
                        const loss = document.createElement('div');
                        loss.className = 'coin-loss-animation';
                        loss.innerHTML = '-10 🪙';
                        loss.style.left = `${e.originalEvent.clientX}px`;
                        loss.style.top = `${e.originalEvent.clientY}px`;
                        
                        document.body.appendChild(loss);
                        setTimeout(() => loss.remove(), 1500);
                    }
                }
            });
            
            markers[spotId] = marker;
        }
    }
});

// Listen for new spots
socket.on('new_spot_available', (data) => {
    console.log('New spot available:', data);
    const coords = data.coords;
    const spotId = data.id;
    
    // Add to local dictionary so future spot_updates work properly
    spotCoordinates[spotId] = coords;
    
    const marker = L.marker(coords, { icon: createIcon(data.status) }).addTo(map);
    const popupContent = `
        <div style="font-family: 'Inter', sans-serif; text-align: center;">
            <b style="font-size: 1.1rem; color: #121212;">Spot: ${spotId}</b><br>
            <span style="color: #4CAF50; font-weight: bold;">
                AVAILABLE
            </span><br>
            <small style="color: #666;">Owner: None</small>
        </div>
    `;
    marker.bindPopup(popupContent);
    marker.on('click', (e) => {
        if (data.status === 'available') {
            if (confirm('Claim this spot for 10 Tokens?')) {
                socket.emit('claim_spot', { spot_id: spotId, user: 'current_user' });
                
                // Update tokens
                tokenCount -= 10;
                tokenDisplay.innerText = tokenCount;
                
                // Trigger 8-bit loss animation
                const loss = document.createElement('div');
                loss.className = 'coin-loss-animation';
                loss.innerHTML = '-10 🪙';
                loss.style.left = `${e.originalEvent.clientX}px`;
                loss.style.top = `${e.originalEvent.clientY}px`;
                
                document.body.appendChild(loss);
                setTimeout(() => loss.remove(), 1500);
            }
        }
    });
    markers[spotId] = marker;
});

// Listen for a spot being claimed
socket.on('spot_claimed', (data) => {
    console.log('Spot claimed:', data);
    const spotId = data.spot_id;
    if (markers[spotId]) {
        map.removeLayer(markers[spotId]);
        delete markers[spotId];
    }
    if (spotCoordinates[spotId]) {
        delete spotCoordinates[spotId];
    }
});

let tokenCount = 0;
const tokenDisplay = document.getElementById('token-count');
const leaveBtn = document.getElementById('leave-btn');
const coinAnim = document.getElementById('coin-anim');

// Handle Gamification "Leave Spot"
leaveBtn.addEventListener('click', () => {
    // 1. Generate randomized GPS coordinate near map center
    const center = map.getCenter();
    const randomLat = center.lat + (Math.random() - 0.5) * 0.005;
    const randomLng = center.lng + (Math.random() - 0.5) * 0.005;
    
    // 2. Emit to backend with random coords
    socket.emit('leave_spot', { coords: [randomLat, randomLng] });
    
    // 3. Trigger 8-bit coin animation (dynamically created)
    const coin = document.createElement('div');
    coin.className = 'coin-animation';
    coin.innerHTML = '+10 🪙';
    
    const rect = leaveBtn.getBoundingClientRect();
    coin.style.left = `${rect.left + rect.width / 2}px`;
    coin.style.top = `${rect.top}px`;
    
    document.body.appendChild(coin);
    
    // Remove element after animation ends
    setTimeout(() => {
        coin.remove();
    }, 1500);
    
    // 4. Update tokens
    tokenCount += 10;
    tokenDisplay.innerText = tokenCount;
});

// Retro AI Guide Logic
const aiBtn = document.getElementById('ai-btn');
const dialogBox = document.getElementById('dialog-box');
const dialogText = document.getElementById('dialog-text');
let typingInterval;

aiBtn.addEventListener('click', async () => {
    // Reset and show dialog
    clearInterval(typingInterval);
    dialogText.innerHTML = '';
    dialogBox.classList.remove('hidden');

    try {
        const response = await fetch('http://localhost:5001/api/ai-routing');
        const data = await response.json();
        const message = data.message;
        
        // Typewriter effect
        let i = 0;
        typingInterval = setInterval(() => {
            dialogText.innerHTML += message.charAt(i);
            i++;
            if (i >= message.length) {
                clearInterval(typingInterval);
                // Hide dialog after a few seconds
                setTimeout(() => {
                    dialogBox.classList.add('hidden');
                }, 4000);
            }
        }, 50); // 50ms per character
    } catch (error) {
        console.error("Failed to fetch AI routing:", error);
        dialogText.innerHTML = 'CONNECTION ERROR...';
        setTimeout(() => dialogBox.classList.add('hidden'), 2000);
    }
});
