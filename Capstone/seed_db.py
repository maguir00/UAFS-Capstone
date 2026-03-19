# seed_db.py - Populate database with initial data

from app import create_app
from models import db, CalendarEvent, CalendarHistory
from datetime import datetime

def seed_database():
    """Seed the database with initial data"""
    app = create_app()
    
    with app.app_context():
        # Clear existing data
        CalendarEvent.query.delete()
        CalendarHistory.query.delete()
        
        # Seed calendar events
        events_data = [
            {
                'date': datetime(2026, 3, 17).date(),
                'event_type': 'water',
                'label': 'Watering',
                'text': 'Scheduled watering for raised beds and herb section.'
            },
            {
                'date': datetime(2026, 3, 19).date(),
                'event_type': 'feed',
                'label': 'Fertilizer',
                'text': 'Add a balanced fertilizer mix to support crop growth.'
            },
            {
                'date': datetime(2026, 3, 20).date(),
                'event_type': 'weather',
                'label': 'Weather Log',
                'text': 'Record rainfall, temperature, and humidity for the week.'
            },
            {
                'date': datetime(2026, 3, 21).date(),
                'event_type': 'soil',
                'label': 'Soil Check',
                'text': 'Check moisture, pH, and nutrient levels.'
            },
            {
                'date': datetime(2026, 3, 26).date(),
                'event_type': 'task',
                'label': 'Inspection',
                'text': 'Review overall garden health and inspect leaves.'
            },
            {
                'date': datetime(2026, 4, 2).date(),
                'event_type': 'water',
                'label': 'Watering',
                'text': 'Start the month with a regular watering cycle.'
            },
            {
                'date': datetime(2026, 4, 5).date(),
                'event_type': 'feed',
                'label': 'Fertilizer',
                'text': 'Apply compost and nutrients to the beds.'
            }
        ]
        
        for event_data in events_data:
            event = CalendarEvent(**event_data)
            db.session.add(event)
        
        # Seed history data
        history_data = [
            {
                'date': datetime(2026, 3, 17).date(),
                'soil_moisture': 31,
                'soil_ph': 6.4,
                'soil_nutrients': 'Moderate',
                'watering_notes': 'Scheduled watering planned for 7:00 AM.',
                'weather_high': 74,
                'weather_low': 56,
                'weather_humidity': 50
            },
            {
                'date': datetime(2026, 3, 19).date(),
                'soil_moisture': 39,
                'soil_ph': 6.5,
                'soil_nutrients': 'Good',
                'watering_notes': 'No watering scheduled this day.',
                'weather_high': 75,
                'weather_low': 57,
                'weather_humidity': 48
            },
            {
                'date': datetime(2026, 3, 20).date(),
                'soil_moisture': 37,
                'soil_ph': 6.6,
                'soil_nutrients': 'Good',
                'watering_notes': 'Light irrigation the previous evening.',
                'weather_high': 72,
                'weather_low': 54,
                'weather_humidity': 61
            },
            {
                'date': datetime(2026, 3, 21).date(),
                'soil_moisture': 35,
                'soil_ph': 6.5,
                'soil_nutrients': 'Moderate',
                'watering_notes': 'No watering recorded yet.',
                'weather_high': 71,
                'weather_low': 53,
                'weather_humidity': 55
            }
        ]
        
        for history in history_data:
            record = CalendarHistory(**history)
            db.session.add(record)
        
        # Commit changes
        db.session.commit()
        print('Database seeded successfully!')

if __name__ == '__main__':
    seed_database()
