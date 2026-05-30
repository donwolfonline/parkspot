# ParkSpot — Real-Time Parking Exchange 🍄

A full-stack, real-time parking spot exchange that gamifies the parking experience with a retro 8-bit theme. Drivers broadcast when they are vacating a spot ("About to Leave" alerts) and nearby users can claim it instantly. Built with a **Python/Flask + Socket.IO** backend and a **React + Leaflet** web frontend.

---

## Features

- **Live OpenStreetMap Data**: Fetches real-world parking spots dynamically around your GPS location using the Overpass API.
- **Peer-to-Peer Departure Alerts**: Users can tap "⚠️ Leaving in 2 Mins" to broadcast their intent to leave a spot. Nearby connected users instantly receive an 8-bit visual notification and a map marker update.
- **Ollama AI Guide**: Built-in AI routing (via local Ollama `qwen2.5:0.5b` model) analyzes real-time occupancy data and provides personalized, Mario-themed parking advice.
- **Gamification & Economy**: Earn 🪙 Tokens and XP by completing Daily Quests and vacating spots for others. Level up and buy cosmetic upgrades (e.g., custom car colors, Super Stars) from Toad's Paint Shop.
- **Retro 8-Bit UI**: Custom UI toolkit featuring pixel-perfect modal dialogs, CSS-animated sliding toasts, bouncing coins, and an immersive arcade aesthetic.

---

## Architecture

```
parkspot/
├── backend/
│   ├── app.py              # Flask server, Socket.IO routes, API endpoints
│   ├── parking.db          # SQLite database (Users, Stats, Tokens)
│   └── requirements.txt    # Python dependencies
│
└── frontend/
    └── index.html          # Single-file React Web App (Babel, Tailwind, Leaflet)
```

---

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com/) (running locally on port 11434 with `qwen2.5:0.5b` installed)
- Node/npm (optional, for running local dev servers like `http-server`)

---

## Running Locally

### 1. Start the Flask Backend

```bash
cd backend
pip install -r requirements.txt # Ensure Flask, Flask-SocketIO, requests are installed
python3 app.py
```
The backend will run on **http://localhost:5001**.

### 2. Start the Frontend

In a new terminal:
```bash
cd frontend
npx http-server -p 8000
```
Open **http://localhost:8000** in your browser to access the ParkSpot app.

### 3. Start Ollama (for AI Routing)

Ensure Ollama is running and you have the model pulled:
```bash
ollama run qwen2.5:0.5b
```

---

## Tech Stack

- **Backend**: Python, Flask, Flask-SocketIO, SQLite, Requests
- **Frontend**: React 18 (CDN/Babel), TailwindCSS, React-Leaflet, Socket.IO-client
- **External Services**: OpenStreetMap / Overpass API (Real-time Parking Data), Local Ollama REST API

---

## Project History
*Note: This repository originally contained a Rust/Axum + React Native prototype, but has been completely redesigned into a web-based Python/Flask architecture to support rapid prototyping of the AI guide and P2P mesh network.*
