# app/routes/history.py - Calendar history data API routes

from flask import Blueprint, request, jsonify
from datetime import datetime
from app.models import db, CalendarHistory

history_bp = Blueprint('history', __name__)

@history_bp.route('/history', methods=['GET'])
def get_history():
    """Get all history records or history for a specific date"""
    date_param = request.args.get('date')
    
    try:
        if date_param:
            # Get history for specific date
            history = CalendarHistory.query.filter_by(date=datetime.fromisoformat(date_param).date()).all()
        else:
            # Get all history records
            history = CalendarHistory.query.all()
        
        return jsonify({
            'success': True,
            'data': [record.to_dict() for record in history]
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@history_bp.route('/history/<int:history_id>', methods=['GET'])
def get_history_record(history_id):
    """Get a specific history record by ID"""
    try:
        record = CalendarHistory.query.get(history_id)
        if not record:
            return jsonify({
                'success': False,
                'error': 'History record not found'
            }), 404
        
        return jsonify({
            'success': True,
            'data': record.to_dict()
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@history_bp.route('/history', methods=['POST'])
def create_history():
    """Create a new history record"""
    try:
        data = request.get_json()
        
        # Validate required field
        if not data or 'date' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing required field: date'
            }), 400
        
        # Parse date
        history_date = datetime.fromisoformat(data['date']).date()
        
        # Create history record
        record = CalendarHistory(
            date=history_date,
            soil_moisture=data.get('soil_moisture'),
            soil_ph=data.get('soil_ph'),
            soil_nutrients=data.get('soil_nutrients'),
            watering_notes=data.get('watering_notes'),
            weather_high=data.get('weather_high'),
            weather_low=data.get('weather_low'),
            weather_humidity=data.get('weather_humidity')
        )
        
        db.session.add(record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'id': record.id,
            'data': record.to_dict()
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

@history_bp.route('/history/<int:history_id>', methods=['PUT'])
def update_history(history_id):
    """Update a history record"""
    try:
        record = CalendarHistory.query.get(history_id)
        if not record:
            return jsonify({
                'success': False,
                'error': 'History record not found'
            }), 404
        
        data = request.get_json()
        
        # Update fields
        if 'date' in data:
            record.date = datetime.fromisoformat(data['date']).date()
        if 'soil_moisture' in data:
            record.soil_moisture = data['soil_moisture']
        if 'soil_ph' in data:
            record.soil_ph = data['soil_ph']
        if 'soil_nutrients' in data:
            record.soil_nutrients = data['soil_nutrients']
        if 'watering_notes' in data:
            record.watering_notes = data['watering_notes']
        if 'weather_high' in data:
            record.weather_high = data['weather_high']
        if 'weather_low' in data:
            record.weather_low = data['weather_low']
        if 'weather_humidity' in data:
            record.weather_humidity = data['weather_humidity']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'data': record.to_dict()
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

@history_bp.route('/history/<int:history_id>', methods=['DELETE'])
def delete_history(history_id):
    """Delete a history record"""
    try:
        record = CalendarHistory.query.get(history_id)
        if not record:
            return jsonify({
                'success': False,
                'error': 'History record not found'
            }), 404
        
        db.session.delete(record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'History record deleted successfully'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
