import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

from flask import Blueprint, render_template, redirect, url_for, jsonify, request, flash
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from forms import CourseForm, QuizForm, ContentForm
from models import db, Course, Category, Quiz, Question, Video, Document
import os
from werkzeug.utils import secure_filename

bp = Blueprint('instructor', __name__, url_prefix='/instructor')
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'mp4', 'doc', 'docx', 'ppt', 'pptx'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB limit

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_file_size(file):
    return file and file.content_length <= MAX_FILE_SIZE

class DeleteCourseForm(FlaskForm):
    pass

@bp.route('/create_course', methods=['GET', 'POST'])
@login_required
def create_course():
    if current_user.role not in ['instructor', 'admin']:
        return redirect(url_for('index'))
    form = CourseForm()
    form.category_id.choices = [(c.id, c.name) for c in Category.query.all()]
    logger.debug(f"Form object: {form}")
    logger.debug(f"Form fields: {form._fields}")
    if request.method == 'POST':
        logger.debug(f"Request form data: {request.form}")
        logger.debug(f"Request files: {request.files}")
        try:
            if 'submit' in request.form:
                from app import app
                course = Course(
                    title=request.form.get('title'),
                    description=request.form.get('description'),
                    price=float(request.form.get('price', 0.0)),
                    category_id=int(request.form.get('category_id')),
                    instructor_id=current_user.id
                )
                db.session.add(course)
                db.session.flush()
                has_errors = False
                
                content_count = max(int(request.form.get('content_count', 0)), len([k for k in request.form.keys() if k.startswith('contents-') and k.endswith('-title')]))
                logger.debug(f"Processing {content_count} content items")
                for i in range(content_count):
                    title = request.form.get(f'contents-{i}-title')
                    description = request.form.get(f'contents-{i}-description')
                    content_type = request.form.get(f'contents-{i}-type')
                    file = request.files.get(f'contents-{i}-file')
                    logger.debug(f"Content {i}: title={title}, description={description}, type={content_type}, file={file}")
                    if title and description and content_type and file and allowed_file(file.filename) and check_file_size(file):
                        filename = secure_filename(file.filename)
                        file_path = os.path.join(app.root_path, UPLOAD_FOLDER, filename)
                        os.makedirs(os.path.join(app.root_path, UPLOAD_FOLDER), exist_ok=True)
                        try:
                            file.save(file_path)
                            content = Video(title=title, description=description, course_id=course.id, file_path=os.path.relpath(file_path, app.root_path)) if content_type == 'video' else Document(title=title, description=description, course_id=course.id, file_path=os.path.relpath(file_path, app.root_path))
                            db.session.add(content)
                            logger.debug(f"Successfully added content: {title}, Course ID: {course.id}")
                        except Exception as e:
                            flash(f'Failed to upload {filename}: {str(e)}', 'error')
                            has_errors = True
                    else:
                        if not file:
                            flash(f'No file selected for content {i}.', 'warning')
                        elif not allowed_file(file.filename):
                            flash(f'Invalid file type for {file.filename} in content {i}. Allowed types: {", ".join(ALLOWED_EXTENSIONS)}', 'error')
                        elif not check_file_size(file):
                            flash(f'File {file.filename} in content {i} exceeds the 50MB limit.', 'error')
                        has_errors = True
                
                if not has_errors:
                    db.session.commit()
                    logger.info(f"Course created: {course.title} with all syllabus content")
                    flash('Course created successfully with all syllabus content!', 'success')
                    return redirect(url_for('instructor.instructor_dashboard'))
                else:
                    db.session.rollback()
                    flash('Course creation failed due to upload issues. Please fix the errors and try again.', 'error')
        except Exception as e:
            logger.error(f"Error processing create_course: {str(e)}", exc_info=True)
            flash(f'An unexpected error occurred: {str(e)}', 'error')
    return render_template('course_create.html', form=form)

@bp.route('/delete_course/<int:course_id>', methods=['POST'])
@login_required
def delete_course(course_id):
    form = DeleteCourseForm()
    if form.validate_on_submit():
        course = Course.query.get_or_404(course_id)
        if course.instructor_id != current_user.id and current_user.role != 'admin':
            flash('Unauthorized', 'error')
            return redirect(url_for('instructor.instructor_dashboard'))
        try:
            db.session.delete(course)
            db.session.commit()
            logger.info(f"Course deleted: {course.title}")
            flash('Course deleted successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash('Error deleting course. Please contact support.', 'error')
            logger.error(f"Delete course error: {e}")
    else:
        flash('Invalid request', 'error')
    return redirect(url_for('instructor.instructor_dashboard'))

@bp.route('/create_quiz/<int:course_id>', methods=['GET', 'POST'])
@login_required
def create_quiz(course_id):
    logger.info(f"Accessing create_quiz for course_id: {course_id}")
    form = QuizForm()
    if form.validate_on_submit():
        logger.info(f"Form data: {request.form}")
        quiz = Quiz(title=form.title.data, course_id=course_id)
        
        for q_form in form.questions:
            if q_form.text.data and q_form.options.data and q_form.correct_answer.data:
                try:
                    options = eval(q_form.options.data) if isinstance(q_form.options.data, str) else q_form.options.data
                    correct_answer = int(q_form.correct_answer.data)
                    if not isinstance(options, list) or correct_answer >= len(options) or correct_answer < 0:
                        raise ValueError("Invalid options or correct answer index")
                    
                    question = Question(text=q_form.text.data, options=options, correct_answer=correct_answer)
                    quiz.questions.append(question)
                    
                except (ValueError, SyntaxError) as e:
                    logger.error(f"Invalid question data: {str(e)}")
                    flash(f"Invalid question data: {str(e)}. Please ensure options are a valid list and correct answer is a valid index.", 'error')
                    db.session.rollback()
                    return render_template('quiz_create.html', form=form, course_id=course_id)
        
        try:
            db.session.add(quiz)
            db.session.commit()
            logger.info(f"Quiz created for course_id: {course_id}")
            flash('Quiz saved successfully!', 'success')
            return redirect(url_for('instructor.instructor_dashboard'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to save quiz for course_id {course_id}: {str(e)}")
            flash('Failed to save quiz. Please try again.', 'error')
    else:
        if request.method == 'POST':
            logger.error(f"Form validation failed: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    flash(f"{getattr(form, field).label.text if hasattr(form, field) else field}: {error}", 'error')
    course = Course.query.get_or_404(course_id)
    if course.instructor_id != current_user.id and current_user.role != 'admin':
        logger.warning(f"Unauthorized access to create_quiz for course_id: {course_id} by user_id: {current_user.id}")
        return redirect(url_for('index'))
    return render_template('quiz_create.html', form=form, course_id=course_id)

@bp.route('/upload_quiz/<int:course_id>/<int:quiz_id>', methods=['GET', 'POST'])
@login_required
def upload_quiz(course_id, quiz_id):
    logger.info(f"Accessing upload_quiz for quiz_id: {quiz_id}")
    quiz = Quiz.query.get_or_404(quiz_id)
    course = Course.query.get_or_404(course_id)
    if course.instructor_id != current_user.id and current_user.role != 'admin':
        logger.warning(f"Unauthorized access to upload_quiz for quiz_id: {quiz_id} by user_id: {current_user.id}")
        return redirect(url_for('index'))
    if request.method == 'POST':
        from app import app
        file = request.files.get('file')
        if file and allowed_file(file.filename) and check_file_size(file):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.root_path, UPLOAD_FOLDER, filename)
            os.makedirs(os.path.join(app.root_path, UPLOAD_FOLDER), exist_ok=True)
            file.save(file_path)
            quiz.file_path = os.path.relpath(file_path, app.root_path)
            db.session.commit()
            logger.info(f"Quiz uploaded for quiz_id: {quiz_id}")
            flash('Quiz uploaded successfully!', 'success')
            return redirect(url_for('instructor.instructor_dashboard'))
        elif not file:
            flash('No file selected for quiz upload.', 'warning')
        elif not allowed_file(file.filename):
            flash(f'Invalid file type for {file.filename}. Allowed types: {", ".join(ALLOWED_EXTENSIONS)}', 'error')
        elif not check_file_size(file):
            flash(f'File {file.filename} exceeds the 50MB limit.', 'error')
    return render_template('upload_quiz.html', course_id=course_id, quiz_id=quiz_id)

@bp.route('/add_question/<int:course_id>', methods=['POST'])
@login_required
def add_question(course_id):
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'message': 'Please log in'}), 401
    try:
        course = Course.query.get_or_404(course_id)
        if course.instructor_id != current_user.id and current_user.role != 'admin':
            return jsonify({'success': False, 'message': 'Unauthorized'}), 403
        return jsonify({'success': True, 'message': 'Question addition handled client-side'})
    except Exception as e:
        logger.error(f"Error in add_question for course_id {course_id}: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/')
@login_required
def instructor_dashboard():
    if current_user.role not in ['instructor', 'admin']:
        flash('You do not have permission to access this page.', 'error')
        return redirect(url_for('index'))
    courses = Course.query.filter_by(instructor_id=current_user.id).all()
    form = DeleteCourseForm()
    return render_template('instructor_dashboard.html', courses=courses, form=form)