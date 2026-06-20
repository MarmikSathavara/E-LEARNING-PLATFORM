import os

class Config:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'fixed-secret-key-for-development-please-change-in-production'
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'app.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = 'static/uploads'
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'mp4', 'doc', 'docx', 'ppt', 'pptx'}
    SERVER_NAME = '127.0.0.1:5000'
    APPLICATION_ROOT = '/'
    PREFERRED_URL_SCHEME = 'http'