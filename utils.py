from flask import render_template
from config import Config
import os

def generate_certificate(user, course):
    html = render_template('certificate.html', user=user, course=course)
    file_path = os.path.join('static/uploads', f'certificate_{user.id}_{course.id}.html')
    with open(file_path, 'w') as f:
        f.write(html)
    return file_path

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS