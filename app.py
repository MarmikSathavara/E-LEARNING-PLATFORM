from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user, login_required
from flask_migrate import Migrate
from flask_wtf import CSRFProtect
import os
import csv
from datetime import datetime
from werkzeug.utils import secure_filename
from models import db, User, Course, Category, Enrollment, Progress, Quiz, Question, Content, Video, Document
from config import Config
from blueprints.auth import bp as auth_bp
from blueprints.courses import bp as courses_bp
from blueprints.dashboard import bp as dashboard_bp
from blueprints.instructor import bp as instructor_bp
from blueprints.admin import bp as admin_bp
from blueprints.quiz import bp as quiz_bp
from blueprints.discussion import bp as discussion_bp
from certificate import generate_certificate    
import logging

# Set up logging with timestamps
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Start the app
app = Flask(__name__)
app.config.from_object(Config)

# Ensure UPLOAD_FOLDER exists
upload_folder = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'])
if not os.path.exists(upload_folder):
    os.makedirs(upload_folder)

# Utility function to check allowed file types
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Ensure the instance directory exists
db_path = os.path.join(os.path.dirname(__file__), 'instance', 'app.db')
instance_dir = os.path.dirname(db_path)
if not os.path.exists(instance_dir):
    os.makedirs(instance_dir)

# Set up the database and migrations
db.init_app(app)
migrate = Migrate(app, db)

# Custom Jinja filters
def ends_with(value, suffixes):
    if not value:
        return False
    value = str(value).lower().replace(' ', '')
    return value.endswith(tuple(suffixes))

def split(value, delimiter='.'):
    if not value:
        return []
    return str(value).split(delimiter)

app.jinja_env.filters['endswith'] = ends_with
app.jinja_env.filters['split'] = split

def seed_data():
    with app.app_context():
        try:
            if User.query.count() == 0:
                admin = User(username="admin", email="admin@example.com", role="admin")
                admin.set_password("adminpass")
                db.session.add(admin)
                user = User(username="testuser", email="test@example.com", role="instructor")
                user.set_password("testpassword")
                db.session.add(user)
                db.session.commit()
                logger.info("Added test users")
            if Category.query.count() == 0:
                categories = [
                    Category(name="Programming"),
                    Category(name="Business"),
                    Category(name="Design"),
                    Category(name="Marketing"),
                    Category(name="Data Science")
                ]
                db.session.add_all(categories)
                db.session.commit()
                logger.info("Added test categories")
            if Course.query.count() == 0:
                courses_csv = os.path.join(os.path.dirname(__file__), 'data', 'courses.csv')
                if os.path.exists(courses_csv):
                    with open(courses_csv, 'r') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            course = Course(
                                title=row['title'],
                                description=row['description'],
                                category_id=int(row['category_id']),
                                price=float(row['price']),
                                rating=float(row['rating']),
                                instructor_id=User.query.filter_by(username="testuser").first().id
                            )
                            video_file = secure_filename('sample.mp4')
                            video_path = os.path.join(app.config['UPLOAD_FOLDER'], video_file)
                            if not os.path.exists(os.path.join(app.root_path, video_path)):
                                try:
                                    with open(os.path.join(app.root_path, video_path), 'wb') as f:
                                        f.write(b'')
                                    logger.info(f"Created placeholder video at {video_path}")
                                except Exception as e:
                                    logger.error(f"Failed to create placeholder video: {str(e)}")
                            video = Video(title="Intro Video", description="Introduction", file_path=video_path, type='video')

                            doc_file = secure_filename('sample.pdf')
                            doc_path = os.path.join(app.config['UPLOAD_FOLDER'], doc_file)
                            if not os.path.exists(os.path.join(app.root_path, doc_path)):
                                try:
                                    with open(os.path.join(app.root_path, doc_path), 'wb') as f:
                                        f.write(b'')
                                    logger.info(f"Created placeholder document at {doc_path}")
                                except Exception as e:
                                    logger.error(f"Failed to create placeholder document: {str(e)}")
                            document = Document(title="Course Notes", description="Notes", file_path=doc_path, type='document')

                            course.contents.extend([video, document])
                            db.session.add(course)
                    db.session.commit()
                    logger.info("Added test courses from CSV with sample video and document")
                else:
                    logger.warning(f"courses.csv not found at {courses_csv}")
            logger.info(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
            return True
        except Exception as e:
            logger.error(f"Database problem: {str(e)}")
            return False

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(courses_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(instructor_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(quiz_bp)
app.register_blueprint(discussion_bp)

# Index route
@app.route('/')
def index():
    from models import Course, Category
    categories = Category.query.all() or []
    if current_user.is_authenticated:
        popular_courses = Course.query.all() or []
    else:
        popular_courses = Course.query.limit(2).all() or []
    return render_template('index.html', popular_courses=popular_courses, categories=categories)

# Handle file upload for course content
@app.route('/courses/upload_content/<int:course_id>', methods=['POST'])
def upload_content(course_id):
    from models import Course, Video, Document
    course = Course.query.get_or_404(course_id)
    if 'file' not in request.files:
        flash('No file part', 'error')
        return redirect(request.url)
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'error')
        return redirect(request.url)
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], filename)
        try:
            file.save(file_path)
            logger.info(f"File saved successfully at {file_path}")
        except Exception as e:
            logger.error(f"Failed to save file: {str(e)}")
            flash('Error saving file', 'error')
            return redirect(request.url)
        relative_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        content_type = request.form.get('content_type')
        title = request.form.get('title')
        description = request.form.get('description')

        if content_type == 'video':
            content = Video(title=title, description=description, file_path=relative_path, type='video')
        elif content_type == 'document':
            content = Document(title=title, description=description, file_path=relative_path, type='document')
        else:
            flash('Invalid content type', 'error')
            return redirect(request.url)

        course.contents.append(content)
        db.session.commit()
        flash('Content uploaded successfully!', 'success')
        return redirect(url_for('courses.course_detail', course_id=course_id))
    else:
        flash('File type not allowed', 'error')
        return redirect(request.url)

# Generate and assign certificate after quiz submission
@app.route('/quiz/generate_certificate/<int:course_id>', methods=['GET'])
@login_required
def generate_certificate_route(course_id):
    course = Course.query.get_or_404(course_id)
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    if not enrollment:
        flash('You must be enrolled in the course to generate a certificate.', 'error')
        return redirect(url_for('courses.course_detail', course_id=course_id))

    all_content_completed = enrollment.is_course_completed()
    quiz_passed = any(p.completed and p.score >= 80 for p in enrollment.progress if p.quiz_id)
    if all_content_completed and quiz_passed and not enrollment.certificate_path:
        certificate_path = generate_certificate(current_user, course)
        if certificate_path and os.path.exists(os.path.join(app.root_path, 'static', certificate_path)):
            enrollment.certificate_path = certificate_path
            db.session.commit()
            flash('Certificate generated successfully!', 'success')
        else:
            flash('Failed to generate certificate. Please check the file path.', 'error')
    elif not all_content_completed or not quiz_passed:
        flash('You must complete all syllabus content and pass the quiz with 80% or higher to generate a certificate.', 'error')
    return redirect(url_for('courses.course_detail', course_id=course_id))

# This is the corrected startup block
if __name__ == '__main__':
    with app.app_context():
        if not os.path.exists(db_path):
            db.create_all()
            logger.info("Database tables created.")
            logger.info("Seeding data...")
            if seed_data():
                logger.info("Data seeded successfully.")
            else:
                logger.warning("Data seeding failed.")
        else:
            logger.info("Database already exists.")
            try:
                logger.info("Checking for pending migrations...")
                from flask_migrate import upgrade
                upgrade(directory='migrations')
                logger.info("Migrations applied successfully.")
            except Exception as e:
                logger.error(f"Failed to apply migrations: {str(e)}")
                logger.warning("Please run 'flask db upgrade' manually to resolve schema issues.")

    app.run(debug=True)