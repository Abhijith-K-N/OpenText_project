# Guess the Word — Wordle-Style Flask Game

A full-stack Wordle-style word guessing game built with Python/Flask, SQLite, and vanilla JS.

---

## Features

- 🟩 Wordle-style 5-letter word guessing game
- 👥 Two roles: **player** and **admin**
- 🔒 Secure registration with username/password validation + hashed passwords
- 📅 Daily limits: up to **3 words per day**, **5 attempts per word**
- 🎨 Color-coded feedback: green (correct), orange (wrong position), grey (absent)
- 📊 Admin reports: daily stats and per-user activity tables
- 🎭 Win/loss modals with smooth animations

---

## Setup Instructions

### 1. Clone / download the project

```bash
cd OpenText_project
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Seed the database

This creates the 20 target words and an admin user:

```bash
python seed.py
```

**Admin credentials (created by seed.py):**
| Field    | Value    |
|----------|----------|
| Username | `Admin1` |
| Password | `Admin$1` |

### 5. Run the application

```bash
python run.py
```

Open your browser at **http://localhost:5000**

---

## Project Structure

```
OpenText_project/
├── app/
│   ├── __init__.py        # App factory
│   ├── models.py          # SQLAlchemy models (User, Word, GameRound, Guess)
│   ├── auth.py            # Auth blueprint (register, login, logout)
│   ├── routes.py          # Game blueprint (dashboard, play, guess submission)
│   ├── admin.py           # Admin blueprint (reports)
│   ├── game_logic.py      # Pure functions: evaluate_guess, validators
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/          # login.html, register.html
│   │   ├── game/          # dashboard.html, play.html
│   │   └── admin/         # dashboard.html, daily_report.html, user_report.html
│   └── static/
│       ├── css/style.css
│       └── js/game.js
├── seed.py
├── run.py
├── config.py
├── requirements.txt
└── .gitignore
```

---

## Game Rules

1. A player can attempt up to **3 different words per day**
2. Each word allows up to **5 guesses**
3. After each guess:
   - 🟩 **Green** — correct letter, correct position
   - 🟨 **Orange/Yellow** — letter exists but wrong position
   - ⬛ **Grey** — letter not in the word
4. Duplicate letters are handled correctly (standard Wordle logic)
5. Guessing the word correctly → **Win** modal
6. Using all 5 attempts without success → **Loss** modal

---

## Validation Rules

### Username
- Minimum **5 characters**
- Must contain at least one **uppercase** letter
- Must contain at least one **lowercase** letter

### Password
- Minimum **5 characters**
- Must contain at least one **letter**
- Must contain at least one **number** (0–9)
- Must contain at least one special character from: **`$ % *`**

---

## Admin Reports

Log in with admin credentials and navigate to:

- **Daily Report** (`/admin/daily-report`) — pick a date → see distinct players and wins
- **User Report** (`/admin/user-report`) — pick a player → see per-day activity table

---

## Tech Stack

| Layer      | Technology                |
|------------|---------------------------|
| Backend    | Python 3.x + Flask 3.x    |
| Database   | SQLite via SQLAlchemy 2.x |
| Frontend   | Jinja2 + Vanilla JS + CSS |
| Auth       | Werkzeug (password hash)  |
