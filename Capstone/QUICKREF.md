# Quick Reference - Flask App Structure

## Starting the App
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python run.py

# Access at http://localhost:5000
```

## Project Layout

```
app/
├── __init__.py      ← Application factory
├── models.py        ← Database models
├── config.py        ← Configuration classes
├── routes/          ← API blueprints
│   ├── events.py    ← /api/events endpoints
│   └── history.py   ← /api/history endpoints
└── static/          ← Frontend assets
    ├── index.html           ← Calendar page
    ├── HistoryView.html     ← History page
    ├── landing.html         ← Home page
    ├── css/                 ← 6 stylesheets
    └── js/                  ← 4 JavaScript modules

run.py              ← Entry point
requirements.txt    ← Dependencies
seed_db.py          ← Seed database
```

## Key Files

| File | Purpose |
|------|---------|
| `app/__init__.py` | Flask app factory, blueprint registration, CORS setup |
| `app/models.py` | SQLAlchemy models (CalendarEvent, CalendarHistory) |
| `app/config.py` | Development/Testing/Production configs |
| `app/routes/events.py` | Calendar events CRUD API |
| `app/routes/history.py` | History records CRUD API |
| `run.py` | Start the app |

## API Endpoints

```
GET    /api/events              List all events
POST   /api/events              Create event
GET    /api/events/<id>         Get event
PUT    /api/events/<id>         Update event
DELETE /api/events/<id>         Delete event

GET    /api/history             List all records
POST   /api/history             Create record
GET    /api/history/<id>        Get record
PUT    /api/history/<id>        Update record
DELETE /api/history/<id>        Delete record
```

## Frontend Routes

```
GET  /                  → app/static/landing.html
GET  /static/*          → Files from app/static/
```

## Common Tasks

### Add a New API Route
```python
# In app/routes/new_feature.py
from flask import Blueprint
from app.models import db

new_bp = Blueprint('new_feature', __name__)

@new_bp.route('/new', methods=['GET'])
def get_new():
    return {'message': 'Hello'}, 200
```

Then register in `app/__init__.py`:
```python
from app.routes.new_feature import new_bp
app.register_blueprint(new_bp, url_prefix='/api')
```

### Seed Database
```bash
python seed_db.py
```

### Run in Production
```bash
export FLASK_ENV=production
export DATABASE_URL=mysql://user:pass@host/db
gunicorn -w 4 "app:create_app()"
```

## Environment Variables

```bash
FLASK_ENV=development              # development, testing, production
FLASK_APP=app                      # Flask app module
DATABASE_URL=sqlite:///plantpilot.db  # Database connection
```

## Database

### Auto-Creation
Tables are created automatically on app startup.

### Query Examples
```python
# Get all events
events = CalendarEvent.query.all()

# Filter by date
events = CalendarEvent.query.filter_by(date='2026-03-19').all()

# Add new event
event = CalendarEvent(date='2026-03-19', event_type='water', label='Water tomatoes', text='Daily watering')
db.session.add(event)
db.session.commit()
```

## Frontend Integration

### API Service
```javascript
const apiService = new ApiService('http://localhost:5000/api');

// Get events
const events = await apiService.getEvents();

// Create event
await apiService.createEvent({
    date: '2026-03-19',
    event_type: 'water',
    label: 'Water plants',
    text: 'Daily watering schedule'
});
```

## Import Patterns

### In Routes
```python
from flask import Blueprint, request, jsonify
from app.models import db, CalendarEvent
from datetime import datetime
```

### In Tests
```python
from app import create_app
from app.models import db

app = create_app('testing')
with app.app_context():
    db.create_all()
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| ModuleNotFoundError | Install requirements: `pip install -r requirements.txt` |
| Database not found | Run `python run.py` once to create it |
| CORS errors | Check API is at `/api/*` and CORS is enabled |
| Static files 404 | Verify Flask is serving from `app/static/` |
| Port already in use | Change port in `run.py`: `app.run(port=5001)` |

## Performance Tips

1. Use `/api/events?date=2026-03-19` to filter at API level
2. Frontend pagination for large datasets
3. Add database indexes on frequently queried fields
4. Use Gunicorn with multiple workers in production
5. Enable response caching for read-only endpoints

## Security Checklist

- [ ] CORS configured for trusted origins only
- [ ] Input validation on all endpoints
- [ ] SQL injection prevented by ORM
- [ ] CSRF protection enabled in production
- [ ] Environment variables not hardcoded
- [ ] Database backups in place
- [ ] Error messages don't leak sensitive info

## Testing Template

```python
def test_get_events():
    app = create_app('testing')
    client = app.test_client()
    
    with app.app_context():
        db.create_all()
        # Add test data
        response = client.get('/api/events')
        assert response.status_code == 200
```

## Documentation Files

- **STRUCTURE.md** - Detailed architecture
- **MIGRATION.md** - How we restructured
- **VERIFICATION.md** - Checklist of changes
- **README.md** - Original setup guide
- **QUICKSTART.md** - 5-minute start

---

**Version**: 1.0  
**Last Updated**: March 2026  
**Status**:  Production Ready
