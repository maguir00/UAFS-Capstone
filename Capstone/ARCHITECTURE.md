# PlantPilot Architecture Diagram

## Application Architecture Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                                  │
│                                                                       │
│  http://localhost:5000                                              │
│  ├── /                    → landing.html                            │
│  ├── /static/index.html   → calendar.html                           │
│  └── /static/HistoryView.html → history.html                        │
└──────────────────┬────────────────────────────────────────────────────┘
                   │
                   │ HTTP Requests
                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    FLASK APPLICATION                                 │
│                    (app/__init__.py)                                │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Middleware & Extensions                                      │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ • Flask                                                       │   │
│  │ • Flask-CORS (Enable cross-origin requests)                 │   │
│  │ • Flask-SQLAlchemy (ORM)                                    │   │
│  │ • SQLAlchemy (Database abstraction)                         │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                           ▼                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Route Registration (Blueprints)                              │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ /api/events   ← events_bp (app/routes/events.py)            │   │
│  │ /api/history  ← history_bp (app/routes/history.py)          │   │
│  │ /static/*     ← Flask static file serving                    │   │
│  │ /             ← Landing page                                │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                           ▼                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ API Routes (app/routes/)                                     │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ events.py                   history.py                       │   │
│  │ ├─ GET /events              ├─ GET /history                │   │
│  │ ├─ GET /events/<id>         ├─ GET /history/<id>          │   │
│  │ ├─ POST /events             ├─ POST /history              │   │
│  │ ├─ PUT /events/<id>         ├─ PUT /history/<id>          │   │
│  │ └─ DELETE /events/<id>      └─ DELETE /history/<id>       │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                           ▼                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ ORM Models (app/models.py)                                   │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ CalendarEvent                 CalendarHistory                │   │
│  │ ├─ id (PK)                   ├─ id (PK)                    │   │
│  │ ├─ date                       ├─ date                       │   │
│  │ ├─ event_type                 ├─ soil_moisture              │   │
│  │ ├─ label                      ├─ soil_ph                    │   │
│  │ ├─ text                       ├─ soil_nutrients             │   │
│  │ ├─ created_at                 ├─ watering_notes             │   │
│  │ └─ updated_at                 ├─ weather_high/low           │   │
│  │                               ├─ weather_humidity           │   │
│  │                               ├─ created_at                │   │
│  │                               └─ updated_at                │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    DATABASE LAYER                                    │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Configuration (app/config.py)                                │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ DevelopmentConfig → sqlite:///plantpilot.db                 │   │
│  │ TestingConfig     → sqlite:///:memory:                       │   │
│  │ ProductionConfig  → $DATABASE_URL environment variable      │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                           ▼                                          │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ SQLite / MySQL / PostgreSQL                                  │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ Tables:                                                      │   │
│  │ ├─ calendar_events (garden events)                          │   │
│  │ └─ calendar_history (time-series data)                      │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

## Frontend Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                      FRONTEND (app/static/)                          │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ HTML Pages                                                   │   │
│  ├──────────────────────────────────────────────────────────────┤   │
│  │ landing.html      → Marketing/home page                      │   │
│  │ index.html        → Interactive calendar                     │   │
│  │ HistoryView.html  → History and analytics                   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                           │                                          │
│  ┌────────────────────────┴─────────────────────────────────────┐   │
│  │                                                              │   │
│  ▼                                                              ▼   │
│ ┌──────────────────────────┐      ┌──────────────────────────┐    │
│ │ CSS (app/static/css/)    │      │ JS (app/static/js/)      │    │
│ ├──────────────────────────┤      ├──────────────────────────┤    │
│ │ variables.css            │      │ api.js                   │    │
│ │ ├─ Colors                │      │ ├─ ApiService class      │    │
│ │ ├─ Shadows               │      │ ├─ getEvents()           │    │
│ │ └─ Themes                │      │ ├─ createEvent()         │    │
│ │                          │      │ ├─ updateEvent()         │    │
│ │ base.css                 │      │ ├─ deleteEvent()         │    │
│ │ ├─ Global styles         │      │ ├─ getHistory()          │    │
│ │ ├─ Body gradient         │      │ └─ etc...                │    │
│ │ └─ Navbar                │      │                          │    │
│ │                          │      │ calendar.js              │    │
│ │ components.css           │      │ ├─ Calendar class        │    │
│ │ ├─ Buttons               │      │ ├─ loadData()            │    │
│ │ ├─ Badges               │      │ ├─ renderCalendar()      │    │
│ │ ├─ Cards                │      │ └─ Navigation            │    │
│ │ └─ Forms                │      │                          │    │
│ │                          │      │ events.js                │    │
│ │ calendar.css             │      │ ├─ DOMContentLoaded      │    │
│ │ ├─ Grid (7 columns)      │      │ ├─ Form submission       │    │
│ │ ├─ Day cells             │      │ ├─ Modal handling        │    │
│ │ └─ Event colors          │      │ └─ Button handlers       │    │
│ │                          │      │                          │    │
│ │ history.css              │      │ history.js               │    │
│ │ ├─ Stat boxes            │      │ ├─ HistoryManager class  │    │
│ │ ├─ Tables                │      │ ├─ loadData()            │    │
│ │ └─ Badge styles          │      │ ├─ renderSoilData()      │    │
│ │                          │      │ ├─ renderWeatherData()   │    │
│ │ timeline.css             │      │ └─ updateStats()         │    │
│ │ ├─ Timeline items        │      │                          │    │
│ │ ├─ Left border           │      │                          │    │
│ │ └─ Circle markers        │      │                          │    │
│ │                          │      │                          │    │
│ └──────────────────────────┘      └──────────────────────────┘    │
│                                                                    │
│  All files served by Flask with /static/ path prefix             │
└────────────────────────────────────────────────────────────────────┘
```

## Data Flow Diagram

```
User Action (Browser)
        │
        ▼
┌───────────────────┐
│ HTML Event Handler│
│ (js/events.js)    │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│ ApiService Call   │
│ (js/api.js)       │
└────────┬──────────┘
         │
         ▼
    HTTP Request
    (JSON/REST)
         │
         ▼
┌───────────────────────┐
│ Flask Route Handler   │
│ (app/routes/*.py)     │
└────────┬──────────────┘
         │
         ▼
┌───────────────────────┐
│ ORM Query/Update      │
│ (app/models.py)       │
└────────┬──────────────┘
         │
         ▼
┌───────────────────────┐
│ Database Commit       │
│ (SQLite/MySQL/Pg)     │
└────────┬──────────────┘
         │
         ▼
┌───────────────────────┐
│ JSON Response         │
│ (200/201/400/500)     │
└────────┬──────────────┘
         │
         ▼
┌───────────────────────┐
│ Frontend Update       │
│ (DOM Manipulation)    │
└────────┬──────────────┘
         │
         ▼
    User Sees Update
```

## Request-Response Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Frontend (Browser)                                          │
│                                                             │
│ Fetch Request to /api/events                              │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ HTTP GET
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Flask Application Server (localhost:5000)                  │
│                                                             │
│ Request → Route Handler → Database Query                  │
│                                                             │
│ Events Route (/api/events):                               │
│ ├─ Get all CalendarEvent records                          │
│ ├─ Call .to_dict() on each                                │
│ └─ Return JSON list                                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       │ HTTP 200
                       │ [{"id": 1, "date": "2026-03-19", ...}]
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Frontend JavaScript                                         │
│                                                             │
│ Response → Parse JSON → Update DOM                         │
│                                                             │
│ Calendar.loadData() → Api.getEvents() → Render             │
└─────────────────────────────────────────────────────────────┘
```

## Component Interaction

```
┌─────────────────────────────────────────────────┐
│                     Application                  │
│              (app/__init__.py factory)           │
└──────────┬──────────────────────────┬───────────┘
           │                          │
      ┌────▼─────┐         ┌──────────▼─────┐
      │ Routes   │         │ Extensions     │
      │ Package  │         │                │
      └────┬─────┘         └────────────────┘
           │
      ┌────┴────────────────┐
      │                     │
   ┌──▼──┐            ┌────▼───┐
   │Events│            │History │
   │Routes│            │Routes  │
   └──┬──┘            └────┬───┘
      │                    │
      └────────┬───────────┘
               │
         ┌─────▼──────┐
         │  Models    │
         │            │
         │ • Event    │
         │ • History  │
         └─────┬──────┘
               │
         ┌─────▼──────┐
         │ Database   │
         │            │
         │ Tables:    │
         │ • events   │
         │ • history  │
         └────────────┘
```

## Static Asset Serving

```
Browser Request          Flask Handler
      │                        │
      │ GET /static/index.html │
      │──────────────────────►  │
      │                        │ Checks /static/ dir
      │                        │
      │                        ├─ index.html ✓
      │  Returns file          │
      │ ◄──────────────────────┤
      │                        │
      │ Parses <link> & <script>
      │ Request CSS/JS assets
      │                        │
      │ GET /static/css/*.css  │
      │──────────────────────►  │
      │  Returns CSS ✓         │
      │ ◄──────────────────────┤
      │                        │
      │ GET /static/js/*.js    │
      │──────────────────────►  │
      │  Returns JS ✓          │
      │ ◄──────────────────────┤
```

## Deployment Architecture

```
                    ┌─────────────┐
                    │   Internet  │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Reverse    │
                    │  Proxy      │
                    │  (Nginx)    │
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼────┐       ┌─────▼────┐       ┌────▼────┐
   │Gunicorn │       │Gunicorn  │       │Gunicorn │
   │Worker 1 │       │Worker 2  │       │Worker N │
   └────┬────┘       └─────┬────┘       └────┬────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           │
                    ┌──────▼──────┐
                    │   Database  │
                    │  (MySQL)    │
                    └─────────────┘
```

---

**Last Updated**: March 2026
**Status**:  Complete and Production Ready
