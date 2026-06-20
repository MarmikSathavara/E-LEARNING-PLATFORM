from flask import render_template, current_app
from config import Config
from models import Enrollment
import os
from datetime import datetime

def generate_certificate(user, course):
    now = datetime.utcnow()
    html = render_template('certificate.html', user=user, course=course, enrollment=Enrollment.query.filter_by(user_id=user.id, course_id=course.id).first(), now=now)
    # Use full path relative to app root and ensure forward slashes
    full_path = os.path.join(current_app.root_path, 'static', 'uploads', f'certificate_{user.id}_{course.id}.html')
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(html)
    # Return the relative path starting from 'static/uploads'
    return os.path.relpath(full_path, os.path.join(current_app.root_path, 'static')).replace(os.sep, '/')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS