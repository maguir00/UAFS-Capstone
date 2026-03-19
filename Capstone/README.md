# PlantPilot Calendar - Flask Backend Integration

This is a refactored version of the PlantPilot calendar application with Flask backend and modular file structure.

## Project Structure

```
Capstone/
├── routes/
│   ├── __init__.py         # Routes package initialization
│   ├── events.py           # Calendar events API endpoints
│   └── history.py          # History data API endpoints
├── css/
│   ├── variables.css       # CSS variables and theme colors
│   ├── base.css            # Base styles and layout
│   ├── components.css      # Reusable component styles
│   ├── calendar.css        # Calendar-specific styles
│   └── timeline.css        # Timeline and history styles
├── database/
│   ├── migrations/         # (Reference only - Flask handles schema)
│   └── seeds/              # (Reference only - seed_db.py replaces this)
├── js/
│   ├── api.js              # API service for database communication
│   ├── calendar.js         # Calendar logic and rendering
│   └── events.js           # Event handlers and user interactions
├── app.py                  # Flask application factory
├── config.py               # Flask configuration
├── models.py               # SQLAlchemy database models
├── seed_db.py              # Database seeding script
├── requirements.txt        # Python dependencies
├── calendar.html           # Original single-file version (backup)
└── index.html              # Main calendar application
```

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Initialize the Database

The database is automatically created when the Flask app starts. To populate it with seed data:

```bash
python seed_db.py
```

### 3. Configure the Application

Edit `config.py` to customize settings:

```python
# For development (default)
SQLALCHEMY_DATABASE_URI = 'sqlite:///plantpilot.db'

# For MySQL
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://user:password@localhost/plantpilot'

# For PostgreSQL
SQLALCHEMY_DATABASE_URI = 'postgresql://user:password@localhost/plantpilot'
```

### 4. Run the Flask Application

**Development Mode:**

```bash
python app.py
```

The application will start at `http://localhost:5000`

**With Environment Variables:**

```bash
# Windows (PowerShell)
$env:FLASK_ENV = "development"
$env:FLASK_APP = "app.py"
python app.py

# Linux/Mac
export FLASK_ENV=development
export FLASK_APP=app.py
python app.py
```

### 5. Access the Calendar

1. Open the Flask backend: `http://localhost:5000`
2. Serve the frontend (separate HTTP server or use Flask to serve static files)

**Using Flask to serve static files:**

Create a `static/` folder and place `index.html` and other frontend files there, then the frontend will be available at `http://localhost:5000/static/index.html`

## API Endpoints

### Events API

- **GET** `/api/events` - Get all events
- **GET** `/api/events?date=2026-03-19` - Get events for a specific date
- **GET** `/api/events/<id>` - Get a specific event
- **POST** `/api/events` - Create a new event
- **PUT** `/api/events/<id>` - Update an event
- **DELETE** `/api/events/<id>` - Delete an event

**Request/Response Examples:**

```javascript
// Create event
POST /api/events
{
  "date": "2026-03-20",
  "event_type": "water",
  "label": "Water Plants",
  "text": "Water all outdoor plants"
}

// Response
{
  "success": true,
  "id": 8,
  "data": {
    "id": 8,
    "date": "2026-03-20",
    "event_type": "water",
    "label": "Water Plants",
    "text": "Water all outdoor plants",
    "created_at": "2026-03-19T10:30:00",
    "updated_at": "2026-03-19T10:30:00"
  }
}
```

### History API

- **GET** `/api/history` - Get all history records
- **GET** `/api/history?date=2026-03-19` - Get history for a specific date
- **GET** `/api/history/<id>` - Get a specific history record
- **POST** `/api/history` - Create a history record
- **PUT** `/api/history/<id>` - Update a history record
- **DELETE** `/api/history/<id>` - Delete a history record

**Request/Response Examples:**

```javascript
// Create history
POST /api/history
{
  "date": "2026-03-20",
  "soil_moisture": 35,
  "soil_ph": 6.5,
  "soil_nutrients": "Good",
  "watering_notes": "Watered plants",
  "weather_high": 72,
  "weather_low": 55,
  "weather_humidity": 52
}

// Response
{
  "success": true,
  "id": 5,
  "data": {
    "id": 5,
    "date": "2026-03-20",
    "soil_moisture": 35,
    "soil_ph": 6.5,
    "soil_nutrients": "Good",
    "watering_notes": "Watered plants",
    "weather_high": 72,
    "weather_low": 55,
    "weather_humidity": 52,
    "created_at": "2026-03-19T10:30:00",
    "updated_at": "2026-03-19T10:30:00"
  }
}
```

## Database Models

### CalendarEvent Model

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| date | Date | Event date |
| event_type | String | Type of event (water, feed, weather, soil, task) |
| label | String | Short event label |
| text | Text | Detailed event description |
| created_at | DateTime | Creation timestamp |
| updated_at | DateTime | Last update timestamp |

### CalendarHistory Model

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| date | Date | History date |
| soil_moisture | Integer | Soil moisture percentage |
| soil_ph | Float | Soil pH level |
| soil_nutrients | String | Nutrient status |
| watering_notes | Text | Watering details |
| weather_high | Integer | High temperature in °F |
| weather_low | Integer | Low temperature in °F |
| weather_humidity | Integer | Humidity percentage |
| created_at | DateTime | Creation timestamp |
| updated_at | DateTime | Last update timestamp |

## File Organization

### Backend Files

**app.py** - Flask application factory that:
- Initializes Flask app with configuration
- Sets up SQLAlchemy database
- Registers blueprints (routes)
- Creates database tables on startup

**config.py** - Configuration management:
- Development, Testing, and Production configs
- Database URI settings
- Flask settings

**models.py** - SQLAlchemy models:
- CalendarEvent model
- CalendarHistory model
- `to_dict()` methods for JSON serialization

**routes/events.py** - Event endpoints:
- GET all/specific events
- POST create event
- PUT update event
- DELETE event

**routes/history.py** - History endpoints:
- GET all/specific history records
- POST create record
- PUT update record
- DELETE record

**seed_db.py** - Database initialization script

### Frontend Files

- **CSS files** - Organized by concern (variables, base, components, calendar, timeline)
- **JavaScript files** - Modular design (api.js, calendar.js, events.js)
- **index.html** - Main HTML file referencing all modules

## Features

✅ Flask backend with SQLAlchemy ORM  
✅ Database-backed event storage  
✅ Calendar month navigation  
✅ Click day to view/add events  
✅ History data integration  
✅ Responsive design  
✅ CRUD REST API  
✅ Modular CSS and JavaScript  
✅ Database seeding script  
✅ CORS enabled for cross-origin requests  
✅ Error handling and validation  

## Database Drivers

The default configuration uses SQLite, but you can use other databases:

**SQLite (default):**
```
pip install -r requirements.txt
```

**MySQL:**
```
pip install mysql-connector-python
# Or
pip install PyMySQL
# Update DATABASE_URL in config.py
```

**PostgreSQL:**
```
pip install psycopg2-binary
# Update DATABASE_URL in config.py
```

## Development vs Production

**Development:**
- SQLite database (plantpilot.db)
- Debug mode enabled
- CORS enabled
- Automatic table creation

**Production:**
- Use PostgreSQL or MySQL
- Set `FLASK_ENV=production`
- Configure proper database credentials
- Use a production WSGI server (Gunicorn, uWSGI)

```bash
# Production example with Gunicorn
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

## Troubleshooting

**Database connection error:**
- Check DATABASE_URL in config.py
- Ensure database server is running
- Verify credentials for remote databases

**CORS errors:**
- Flask-CORS is configured to allow all origins by default
- For production, configure specific allowed origins in app.py

**Port already in use:**
```bash
python app.py --port 8000
# Or modify port in app.py
```

## Future Enhancements

- User authentication and authorization
- Multi-user support with user-specific events
- Event notifications and reminders
- More detailed history tracking
- Search and filter functionality
- Export calendar to iCal format
- Mobile app integration
- Automated testing with pytest
- API documentation with Swagger/OpenAPI

