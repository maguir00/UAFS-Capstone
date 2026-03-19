# app/models.py - SQLAlchemy database models

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class CalendarEvent(db.Model):
    """Calendar event model"""
    __tablename__ = 'calendar_events'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    event_type = db.Column(db.String(50), nullable=False)
    label = db.Column(db.String(255), nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'event_type': self.event_type,
            'label': self.label,
            'text': self.text,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class CalendarHistory(db.Model):
    """Calendar history data model"""
    __tablename__ = 'calendar_history'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    soil_moisture = db.Column(db.Integer)
    soil_ph = db.Column(db.Float)
    soil_nutrients = db.Column(db.String(100))
    watering_notes = db.Column(db.Text)
    weather_high = db.Column(db.Integer)
    weather_low = db.Column(db.Integer)
    weather_humidity = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'soil_moisture': self.soil_moisture,
            'soil_ph': self.soil_ph,
            'soil_nutrients': self.soil_nutrients,
            'watering_notes': self.watering_notes,
            'weather_high': self.weather_high,
            'weather_low': self.weather_low,
            'weather_humidity': self.weather_humidity,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
