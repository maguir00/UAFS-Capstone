# PlantPilot - Flask Application Structure

A modern Flask-based garden monitoring application with a clean, modular architecture.

## Project Structure

```
Capstone/
├── app/                          # Main Flask application package
│   ├── __init__.py               # Application factory
│   ├── models.py                 # SQLAlchemy ORM models
│   ├── config.py                 # Environment-based configuration
│   ├── routes/                   # API blueprints
│   │   ├── __init__.py
│   │   ├── events.py             # /api/events endpoints
│   │   └── history.py            # /api/history endpoints
│   ├── static/                   # Frontend assets (served by Flask)
│   │   ├── css/                  # Stylesheets
│   │   │   ├── variables.css
│   │   │   ├── base.css
│   │   │   ├── components.css
│   │   │   ├── calendar.css
│   │   │   ├── timeline.css
│   │   │   └── history.css
│   │   ├── js/                   # JavaScript modules
│   │   │   ├── api.js            # API service layer
│   │   │   ├── calendar.js       # Calendar logic
│   │   │   ├── events.js         # Event handlers
│   │   │   └── history.js        # History data management
│   │   └── *.html                # HTML pages
│   │       ├── landing.html      # Home page
│   │       ├── index.html        # Calendar view
│   │       └── HistoryView.html  # History view
│   └── templates/                # (Optional) Flask templates
├── run.py                        # Entry point
├── requirements.txt              # Python dependencies
├── plantpilot.db                 # SQLite database (created at runtime)
└── README.md                     # Documentation
```

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables (Optional)

Create a `.env` file:

```env
FLASK_ENV=development
FLASK_APP=app
DATABASE_URL=sqlite:///plantpilot.db
```

### 3. Run the Application

```bash
python run.py
```

The application will start at `http://localhost:5000`

- **Landing Page**: `http://localhost:5000/`
- **Calendar**: `http://localhost:5000/static/index.html`
- **History**: `http://localhost:5000/static/HistoryView.html`

### 4. Populate Database (Optional)

To seed the database with sample data:

```bash
python seed_db.py
```

## Application Architecture

### Backend (Flask)

**Application Factory Pattern** (`app/__init__.py`):
- Initializes Flask with configuration
- Sets up SQLAlchemy ORM
- Enables CORS for cross-origin requests
- Registers API blueprints
- Creates database tables automatically

**Models** (`app/models.py`):
- `CalendarEvent`: Stores garden events (watering, fertilizer, weather, soil checks)
- `CalendarHistory`: Stores time-series history data (soil moisture, pH, temperature, humidity)

**API Blueprints**:
- `routes/events.py`: Full CRUD operations for calendar events
- `routes/history.py`: Full CRUD operations for history records

**Configuration** (`app/config.py`):
- Development: SQLite with debug mode
- Testing: In-memory SQLite
- Production: Configurable via `DATABASE_URL` environment variable

### Frontend (Static Files)

All frontend assets are served from `app/static/`:

**CSS** - Modular organization:
- `variables.css`: Color variables and theming
- `base.css`: Global styles and layout
- `components.css`: Reusable UI components
- `calendar.css`: Calendar-specific styling
- `timeline.css`: Timeline component styles
- `history.css`: History page styling

**JavaScript** - Class-based modules:
- `api.js`: `ApiService` class for API communication
- `calendar.js`: `Calendar` class for calendar logic
- `events.js`: Event handlers and initialization
- `history.js`: `HistoryManager` class for history data

**HTML** - Clean semantic markup:
- `landing.html`: Marketing/home page
- `index.html`: Interactive calendar view
- `HistoryView.html`: History and analytics view

## API Endpoints

All endpoints are prefixed with `/api`

### Events

- `GET /api/events` - Get all events
- `GET /api/events?date=2026-03-19` - Get events for specific date
- `GET /api/events/<id>` - Get single event
- `POST /api/events` - Create new event
- `PUT /api/events/<id>` - Update event
- `DELETE /api/events/<id>` - Delete event

### History

- `GET /api/history` - Get all history records
- `GET /api/history?date=2026-03-19` - Get records for specific date
- `GET /api/history/<id>` - Get single record
- `POST /api/history` - Create new history record
- `PUT /api/history/<id>` - Update history record
- `DELETE /api/history/<id>` - Delete history record

## Development Workflow

### Running Tests

```bash
python -m pytest
```

### Creating Database Migrations

Uses Flask-SQLAlchemy automatic schema detection:

```python
with app.app_context():
    db.create_all()
```

### Deploying to Production

Update environment variables:

```bash
export FLASK_ENV=production
export DATABASE_URL=mysql://user:pass@host/db
python run.py
```

Or use Gunicorn:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

## File Organization Benefits

 **Separation of Concerns**: Models, routes, config, and static assets are isolated  
 **Scalability**: Easy to add new routes and models  
 **Maintainability**: Clear file structure and naming conventions  
 **Testability**: Factory pattern allows easy test environment setup  
 **Reusability**: Blueprint-based routes are modular and composable  
 **Asset Management**: Flask serves static files with proper caching headers  

## Configuration

### Environment Variables

- `FLASK_ENV`: development, testing, or production
- `FLASK_APP`: app module (default: app)
- `DATABASE_URL`: Database connection string (default: sqlite:///plantpilot.db)

### Database Support

- **SQLite** (default): Single-file, no setup required
- **MySQL**: Update `DATABASE_URL` to `mysql://user:pass@host/db`
- **PostgreSQL**: Update `DATABASE_URL` to `postgresql://user:pass@host/db`

## Key Dependencies

- **Flask 3.0.0**: Web framework
- **Flask-CORS 4.0.0**: Cross-origin request handling
- **Flask-SQLAlchemy 3.1.1**: ORM integration
- **SQLAlchemy 2.0.23**: Database abstraction layer
- **python-dotenv 1.0.0**: Environment variable management

## Best Practices

1. **Always use the factory pattern** - Enables testing and multiple app instances
2. **Keep routes in blueprints** - Organize by domain/feature
3. **Use models for all database access** - Centralize ORM logic
4. **Configure via environment** - Never hardcode secrets
5. **Serve static files via Flask** - Ensures consistency across environments
6. **Use CORS carefully** - Only allow trusted origins in production

## Troubleshooting

**Database file not found**: Ensure `run.py` is executed from the project root

**Import errors**: Verify you're running from the project directory with proper Python path

**CORS errors**: Check that API calls are hitting `/api/*` endpoints

**Static files 404**: Ensure Flask is serving from `app/static/` directory

For more information, see the full documentation in the repository.
