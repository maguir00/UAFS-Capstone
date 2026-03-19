# Flask App Structure Migration Guide

## Overview

Your PlantPilot application has been restructured to follow Flask best practices with a cohesive application factory pattern.

## What Changed

### Before (Flat Structure)
```
Capstone/
├── app.py                    # Mixed concerns
├── config.py
├── models.py
├── routes/                   # Separate from app
├── seed_db.py
└── [HTML, CSS, JS files]    # Scattered location
```

### After (Proper Flask Structure)
```
Capstone/
├── app/                      # Application package
│   ├── __init__.py          # Factory
│   ├── models.py            # ORM
│   ├── config.py            # Config
│   ├── routes/              # API routes
│   └── static/              # All frontend assets
├── run.py                   # Entry point
├── seed_db.py               # Seed script
└── requirements.txt         # Dependencies
```

## Key Improvements

### 1. Application Factory Pattern
**File**: `app/__init__.py`

```python
def create_app(config_name=None):
    app = Flask(__name__)
    # Initialize extensions
    # Register blueprints
    # Create tables
    return app
```

**Benefits**:
- Easy testing with different configurations
- Multiple app instances
- Clean separation of concerns
- Environment-based configuration

### 2. Organized Routes
**Files**: `app/routes/events.py`, `app/routes/history.py`

- Blueprint-based structure
- Updated imports: `from app.models import db`
- All CRUD operations clearly separated

### 3. Centralized Configuration
**File**: `app/config.py`

Three configuration classes:
- `DevelopmentConfig`: SQLite + Debug mode
- `TestingConfig`: In-memory database
- `ProductionConfig`: Configurable database URL

### 4. Static File Organization
**Directory**: `app/static/`

All frontend assets served by Flask:
- HTML files: `index.html`, `HistoryView.html`, `landing.html`
- CSS: 6 modular stylesheets
- JavaScript: 4 module files with async/await patterns

### 5. Entry Point
**File**: `run.py`

Single, clean entry point:

```bash
python run.py
```

## Migration Details

### File Locations

| Old Location | New Location |
|--------------|--------------|
| `models.py` | `app/models.py` |
| `config.py` | `app/config.py` |
| `routes/events.py` | `app/routes/events.py` |
| `routes/history.py` | `app/routes/history.py` |
| `routes/__init__.py` | `app/routes/__init__.py` |
| `index.html` | `app/static/index.html` |
| `HistoryView.html` | `app/static/HistoryView.html` |
| `landing.html` | `app/static/landing.html` |
| `css/` | `app/static/css/` |
| `js/` | `app/static/js/` |

### Import Changes

**Old**:
```python
from models import db, CalendarEvent
from config import config
```

**New**:
```python
from app.models import db, CalendarEvent
from app.config import config
```

### Running the App

**Old**:
```bash
python app.py
```

**New**:
```bash
python run.py
```

### Static File Paths

**Old HTML** (in root directory):
```html
<link rel="stylesheet" href="css/variables.css">
<script src="js/api.js"></script>
```

**New HTML** (in app/static/):
```html
<link rel="stylesheet" href="/static/css/variables.css">
<script src="/static/js/api.js"></script>
```

## URL Structure

| Page | URL |
|------|-----|
| Landing/Home | `http://localhost:5000/` |
| Calendar | `http://localhost:5000/static/index.html` |
| History | `http://localhost:5000/static/HistoryView.html` |
| API Events | `http://localhost:5000/api/events` |
| API History | `http://localhost:5000/api/history` |

## Configuration Management

### Development (Default)
```bash
python run.py
```
- Debug mode enabled
- SQLite database
- CORS enabled

### Production
```bash
export FLASK_ENV=production
export DATABASE_URL=mysql://user:pass@host/db
python run.py
```

### Testing
```bash
export FLASK_ENV=testing
python -m pytest
```

## Database

### Auto-Creation
Database tables are automatically created on app startup:
```python
with app.app_context():
    db.create_all()
```

### Seeding Data
```bash
python seed_db.py
```

### Database File
SQLite database is created at: `plantpilot.db` (in project root)

## API Endpoints

All endpoints are now consistently prefixed with `/api`:

```
GET    /api/events              # List all events
POST   /api/events              # Create event
GET    /api/events/<id>         # Get specific event
PUT    /api/events/<id>         # Update event
DELETE /api/events/<id>         # Delete event

GET    /api/history             # List all history records
POST   /api/history             # Create record
GET    /api/history/<id>        # Get specific record
PUT    /api/history/<id>        # Update record
DELETE /api/history/<id>        # Delete record
```

## Frontend Integration

### API Service
The frontend `js/api.js` connects to Flask via:
```javascript
const apiService = new ApiService('http://localhost:5000/api');
```

### Static File Serving
Flask automatically serves:
- HTML pages from `app/static/`
- CSS from `app/static/css/`
- JavaScript from `app/static/js/`
- Images and other assets from `app/static/`

## Development Tools

### Requirements
All dependencies are in `requirements.txt`:
```
Flask==3.0.0
Flask-CORS==4.0.0
Flask-SQLAlchemy==3.1.1
SQLAlchemy==2.0.23
python-dotenv==1.0.0
```

### Installing
```bash
pip install -r requirements.txt
```

## Testing

### Unit Tests
Place test files in a `tests/` directory:
```bash
python -m pytest
```

### Environment Isolation
The factory pattern allows easy test setup:
```python
app = create_app('testing')
with app.app_context():
    db.create_all()
    # Run tests
```

## Deployment Options

### Local Development
```bash
python run.py
```

### Gunicorn (Production)
```bash
pip install gunicorn
gunicorn -w 4 "app:create_app()"
```

### Docker
Create `Dockerfile`:
```dockerfile
FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "app:create_app()"]
```

## Best Practices Applied

 **Cohesive Structure**: All application code under `app/` package  
 **Clear Separation**: Models, routes, config in separate modules  
 **Factory Pattern**: Enables testing and configuration management  
 **Blueprint Organization**: Routes are modular and composable  
 **Static Asset Serving**: Flask serves frontend assets with proper headers  
 **Configuration Management**: Environment-based, not hardcoded  
 **Documentation**: Clear structure for team collaboration  

## Common Tasks

### Adding a New API Route
1. Create function in `app/routes/new_feature.py`
2. Create blueprint: `new_bp = Blueprint('new_feature', __name__)`
3. Register in `app/__init__.py`: `app.register_blueprint(new_bp, url_prefix='/api')`

### Adding a New Model
1. Create class in `app/models.py`
2. Inherit from `db.Model`
3. Tables auto-create on app startup

### Adding Frontend Assets
1. Place in `app/static/` subdirectory
2. Reference with `/static/` prefix in HTML
3. Flask serves automatically

### Changing Database
1. Update `DATABASE_URL` environment variable
2. Or modify `app/config.py` default
3. App creates tables automatically

## Next Steps

1.  Start the app: `python run.py`
2.  Verify pages load: `http://localhost:5000/`
3.  Check API: `http://localhost:5000/api/events`
4.  Seed data: `python seed_db.py`
5.  Test calendar and history functionality

## Support

For questions about the structure, refer to:
- `STRUCTURE.md` - Detailed architecture documentation
- `README.md` - Original setup and usage guide
- `QUICKSTART.md` - Quick start guide
