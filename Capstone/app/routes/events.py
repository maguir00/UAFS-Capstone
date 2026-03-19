# app/routes/events.py - Calendar events API routes

from flask import Blueprint, request, jsonify
from datetime import datetime
from app.models import db, CalendarEvent

events_bp = Blueprint('events', __name__)

@events_bp.route('/events', methods=['GET'])
def get_events():
    """Get all events or events for a specific date"""
    date_param = request.args.get('date')
    
    try:
        if date_param:
            # Get events for specific date
            events = CalendarEvent.query.filter_by(date=datetime.fromisoformat(date_param).date()).all()
        else:
            # Get all events
            events = CalendarEvent.query.all()
        
        return jsonify({
            'success': True,
            'data': [event.to_dict() for event in events]
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@events_bp.route('/events/<int:event_id>', methods=['GET'])
def get_event(event_id):
    """Get a specific event by ID"""
    try:
        event = CalendarEvent.query.get(event_id)
        if not event:
            return jsonify({
                'success': False,
                'error': 'Event not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': event.to_dict()
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@events_bp.route('/events', methods=['POST'])
def create_event():
    """Create a new event"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data or not all(key in data for key in ['date', 'event_type', 'label', 'text']):
            return jsonify({
                'success': False,
                'error': 'Missing required fields: date, event_type, label, text'
            }), 400
        
        # Parse date
        event_date = datetime.fromisoformat(data['date']).date()
        
        # Create event
        event = CalendarEvent(
            date=event_date,
            event_type=data['event_type'],
            label=data['label'],
            text=data['text']
        )
        
        db.session.add(event)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'id': event.id,
            'data': event.to_dict()
        }), 201
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': f'Invalid date format: {str(e)}'
        }), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@events_bp.route('/events/<int:event_id>', methods=['PUT'])
def update_event(event_id):
    """Update an event"""
    try:
        event = CalendarEvent.query.get(event_id)
        if not event:
            return jsonify({
                'success': False,
                'error': 'Event not found'
            }), 404
        
        data = request.get_json()
        
        # Update fields
        if 'date' in data:
            event.date = datetime.fromisoformat(data['date']).date()
        if 'event_type' in data:
            event.event_type = data['event_type']
        if 'label' in data:
            event.label = data['label']
        if 'text' in data:
            event.text = data['text']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'data': event.to_dict()
        }), 200
    except ValueError as e:
        return jsonify({
            'success': False,
            'error': f'Invalid date format: {str(e)}'
        }), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@events_bp.route('/events/<int:event_id>', methods=['DELETE'])
def delete_event(event_id):
    """Delete an event"""
    try:
        event = CalendarEvent.query.get(event_id)
        if not event:
            return jsonify({
                'success': False,
                'error': 'Event not found'
            }), 404
        
        db.session.delete(event)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Event deleted successfully'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
