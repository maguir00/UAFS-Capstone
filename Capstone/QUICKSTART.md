# Quick Start Guide - PlantPilot Calendar with Flask

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## 5-Minute Setup

### Step 1: Install Dependencies

```bash
cd Capstone
pip install -r requirements.txt
```

### Step 2: Initialize Database

```bash
python seed_db.py
```

This creates a SQLite database (`plantpilot.db`) and populates it with sample data.

### Step 3: Start the Flask Server

```bash
python app.py
```

You should see:
```
 * Running on http://localhost:5000
```

### Step 4: Open the Calendar

1. Open a terminal in the `Capstone` directory
2. Start a simple HTTP server for the frontend:

```bash
# Python 3
python -m http.server 8000

# Or using Node.js (if installed)
npx http-server
```

3. Navigate to `http://localhost:8000/index.html`

## What's Running

- **Flask API Server**: http://localhost:5000
  - `/api/events` - Events API
  - `/api/history` - History API
  
- **Frontend Server**: http://localhost:8000
  - `/index.html` - Calendar application

## Testing the API

### Using curl

Get all events:
```bash
curl http://localhost:5000/api/events
```

Create an event:
```bash
curl -X POST http://localhost:5000/api/events \
  -H "Content-Type: application/json" \
  -d '{
    "date": "2026-03-25",
    "event_type": "water",
    "label": "Water Plants",
    "text": "Water all plants thoroughly"
  }'
```

### Using Postman

1. Import the API endpoints into Postman
2. Set base URL to `http://localhost:5000`
3. Test the endpoints

## File Structure Quick Reference

```
app.py              # Flask application entry point
config.py           # Configuration settings
models.py           # Database models (CalendarEvent, CalendarHistory)
seed_db.py          # Database seeding script
requirements.txt    # Python dependencies

routes/
  events.py         # Event API endpoints
  history.py        # History API endpoints

js/
  api.js            # API client for frontend
  calendar.js       # Calendar logic
  events.js         # Event handlers

css/
  variables.css     # Theme colors
  base.css          # Base styles
  components.css    # Reusable components
  calendar.css      # Calendar styles
  timeline.css      # Timeline styles

index.html          # Main calendar page
```

## Common Commands

```bash
# Start Flask server
python app.py

# Reseed database with initial data
python seed_db.py

# Run with specific port
python app.py --port 8000

# Set environment variables (PowerShell)
$env:FLASK_ENV = "production"
python app.py
```

## Database

The application uses SQLite by default (`plantpilot.db`).

To inspect the database:

```bash
# Using SQLite CLI
sqlite3 plantpilot.db

# View tables
.tables

# View calendar_events
SELECT * FROM calendar_events;

# View calendar_history
SELECT * FROM calendar_history;
```

## Troubleshooting

**Port 5000 already in use:**
```bash
# Use a different port
python app.py --port 8080
```

**ModuleNotFoundError: No module named 'flask'**
```bash
# Install dependencies again
pip install -r requirements.txt
```

**Database locked error:**
- Close any open database connections
- Delete `plantpilot.db` and run `python seed_db.py` again

**CORS errors in browser console:**
- Ensure Flask is running on port 5000
- Check API URL in `js/api.js` points to `http://localhost:5000/api`

## Next Steps

1. Explore the API endpoints in `http://localhost:5000/api/events`
2. Try adding new events through the calendar UI
3. Check the database with `sqlite3 plantpilot.db`
4. Customize the calendar styling in `css/` files
5. Add more features to the API in `routes/` directory

## Documentation

- API documentation: See `README.md`
- Flask docs: https://flask.palletsprojects.com/
- SQLAlchemy docs: https://docs.sqlalchemy.org/
- Bootstrap docs: https://getbootstrap.com/docs/
