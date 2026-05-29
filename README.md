# ParkSpot — Real-Time Parking Exchange

A full-stack, real-time parking spot exchange. Drivers broadcast when they are vacating a spot and nearby users can claim it instantly. Built with a **Rust/Axum WebSocket** backend and a **React Native** mobile frontend.

---

## Architecture

```
parkspot/
├── backend/                        # Rust / Cargo — WebSocket server
│   └── src/
│       ├── main.rs                 # Entry point (Tokio + Axum)
│       ├── models.rs               # ParkingSpot, message enums
│       ├── state.rs                # Arc<RwLock<AppState>>
│       ├── routes.rs               # HTTP + WS upgrade routes
│       └── ws_handler.rs          # Per-connection handler
│
└── frontend/                       # React Native (TypeScript)
    ├── App.tsx                     # Entry — renders HomeScreen
    ├── babel.config.js             # Reanimated plugin (must be last)
    └── src/
        ├── types/
        │   └── parkspot.ts         # TypeScript mirror of Rust protocol
        ├── utils/
        │   └── websocket.ts        # Typed WS client + auto-reconnect
        ├── hooks/
        │   └── useParkSpot.ts      # React hook wrapping WS lifecycle
        ├── components/
        │   ├── ParkingMapView.tsx  # react-native-maps marker display
        │   └── GamificationOverlay.tsx  # 8-bit coin animation (Reanimated)
        └── screens/
            └── HomeScreen.tsx      # Root screen; mockSpotLeft() lives here
```

### Key Design Decisions

| Concern | Solution |
|---|---|
| Concurrency | `tokio` multi-threaded runtime |
| WebSocket | `axum` `WebSocketUpgrade` extractor |
| Shared state | `Arc<RwLock<AppState>>` |
| Per-client messaging | Unbounded `tokio::sync::mpsc` channel |
| Serialisation | `serde_json` with tagged enums |

---

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Rust + Cargo | ≥ 1.75 | `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs \| sh` |
| Node.js | ≥ 18 LTS | `https://nodejs.org` |
| Xcode | ≥ 15 (iOS) | macOS only |
| CocoaPods | ≥ 1.14 | `sudo gem install cocoapods` |
| Android Studio | Latest (Android) | Optional |

---

## Running Locally

```bash
# 1. Clone / enter the repo
cd parkspot/backend

# 2. Start the server in development mode
cargo run

# 3. (Optional) Enable verbose logging
RUST_LOG=parkspot_server=debug,tower_http=debug cargo run

# 4. (Optional) expose on port 3000 (matches the frontend default)
HOST=0.0.0.0 PORT=3000 cargo run
```

The server starts on **`ws://127.0.0.1:8080/ws`** by default.  
The React Native frontend connects to **`ws://localhost:3000/ws`** — start the backend with `PORT=3000` when running both together.

### Build for Production

```bash
cargo build --release
./target/release/parkspot-server
```

---

## HTTP Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Health check — returns `{"status":"ok"}` |
| `GET` | `/ws` | WebSocket upgrade endpoint |
| `GET` | `/stats` | Live stats: active users, spot counts |

---

## WebSocket Protocol

All messages are **JSON** with a mandatory `"type"` discriminant field.

### Client → Server Messages

#### `join` — Announce yourself
```json
{ "type": "join", "username": "alice" }
```

#### `leave` — Graceful disconnect
```json
{ "type": "leave" }
```

#### `spot_available` — You are about to vacate a spot
```json
{ "type": "spot_available", "latitude": 51.5074, "longitude": -0.1278 }
```

#### `claim_spot` — Reserve a spot someone else announced
```json
{ "type": "claim_spot", "spot_id": "550e8400-e29b-41d4-a716-446655440000" }
```

#### `list_spots` — Request all currently available spots
```json
{ "type": "list_spots" }
```

### Server → Client Messages

#### `welcome` — Sent to the joining client only
```json
{ "type": "welcome", "user_id": "...", "active_users": 3 }
```

#### `user_joined` — Broadcast when someone joins
```json
{ "type": "user_joined", "user_id": "...", "username": "alice", "active_users": 3 }
```

#### `user_left` — Broadcast when someone disconnects
```json
{ "type": "user_left", "user_id": "...", "active_users": 2 }
```

#### `spot_available` — Broadcast when a new spot is announced
```json
{
  "type": "spot_available",
  "spot": {
    "id": "...",
    "latitude": 51.5074,
    "longitude": -0.1278,
    "status": "available",
    "held_by": null,
    "updated_at": "2024-01-01T12:00:00Z"
  }
}
```

#### `spot_claimed` — Broadcast when a spot is claimed
```json
{ "type": "spot_claimed", "spot_id": "...", "claimed_by": "..." }
```

#### `spot_list` — Response to `list_spots`
```json
{ "type": "spot_list", "spots": [ ... ] }
```

#### `error` — Sent on invalid actions
```json
{ "type": "error", "code": "CLAIM_FAILED", "message": "Spot ... is not available" }
```

---

## Quick Test with `websocat`

```bash
# Install websocat
brew install websocat

# Connect
websocat ws://127.0.0.1:8080/ws

# Paste these one at a time:
{"type":"join","username":"alice"}
{"type":"spot_available","latitude":51.5074,"longitude":-0.1278}
{"type":"list_spots"}
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Bind address |
| `PORT` | `8080` | Listen port |
| `RUST_LOG` | `info` | Log filter (uses `tracing` / `env-filter`) |

---

## Frontend — Running the React Native App

### 1. Install JS dependencies
```bash
cd frontend
npm install --legacy-peer-deps
```

### 2. iOS native linking
```bash
cd ios && bundle exec pod install && cd ..
```

### 3. Start Metro bundler
```bash
npx react-native start
```

### 4. Run on device / simulator
```bash
# iOS
npx react-native run-ios

# Android
npx react-native run-android
```

### Gamification demo
Tap **"🏁 I'm Leaving (+10 🪙)"** in the bottom bar to trigger the coin burst animation without a live server.

---

## Project Roadmap

- [ ] Persistence layer (PostgreSQL via `sqlx`)
- [ ] JWT authentication middleware
- [ ] Geospatial radius queries
- [ ] Rate limiting per connection
- [ ] Prometheus metrics endpoint
- [ ] Push notifications for nearby spot alerts
- [ ] Leaderboard for top token earners
# parkspot
