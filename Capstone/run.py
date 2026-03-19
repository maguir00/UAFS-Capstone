#!/usr/bin/env python
# run.py - Application entry point

import os
from app import create_app
from app.models import db

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
