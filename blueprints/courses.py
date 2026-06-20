from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app as app
from flask_login import login_required, current_user
from models import Course, Category, Enrollment, db, Review, Content, Video, Document, Quiz, Progress
from forms import ReviewForm, CourseForm, ProgressForm, ContentForm
from werkzeug.utils import secure_filename
import os
from certificate import generate_certificate

bp = Blueprint('courses', __name__, url_prefix='/courses')

@bp.route('/')
def list_courses():
    search = request.args.get('search')
    category_id = request.args.get('category')
    courses = Course.query.options(db.joinedload(Course.contents))
    if search:
        courses = courses.filter(Course.title.ilike(f'%{search}%'))
    if category_id:
        courses = courses.filter_by(category_id=category_id)
    courses = courses.all()
    categories = Category.query.all()
    return render_template('courses.html', courses=courses, categories=categories)

@bp.route('/<int:course_id>')
@login_required
def course_detail(course_id):
    course = Course.query.options(
        db.joinedload(Course.contents.of_type(Content)),
        db.joinedload(Course.quizzes),
        db.joinedload(Course.reviews)
    ).get_or_404(course_id)
    review_form = ReviewForm()
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    quizzes = course.quizzes
    progress_form = ProgressForm()
    
    # Handle progress data
    progress = None
    if enrollment and enrollment.progress:
        progress_list = [p for p in enrollment.progress if p.content_id or p.quiz_id]
        progress = progress_list[0] if progress_list else None

    # Calculate completion percentage for display
    total_items = len(course.contents)
    completed_items = sum(1 for p in enrollment.progress if p.content_id and p.completed) if enrollment and enrollment.progress else 0
    progress_count = (completed_items / total_items * 100) if total_items > 0 else 0

    # Generate certificate if all content is completed and not already generated
    certificate_path = enrollment.certificate_path if enrollment and enrollment.certificate_path else None
    if enrollment and enrollment.is_course_completed() and not certificate_path:
        try:
            certificate_path = generate_certificate(current_user, course)
            enrollment.certificate_path = certificate_path
            db.session.commit()
        except Exception as e:
            flash(f'Error generating certificate: {str(e)}', 'error')

    # Ensure contents are loaded and accessible
    if not hasattr(course, 'contents') or not course.contents:
        print(f"Debug - No contents found for course {course.title}")
    else:
        print(f"Debug - Course: {course.title}, Contents: {[c.title for c in course.contents]}, Contents Length: {len(course.contents)}")
        for content in course.contents:
            print(f"Debug - Content: {content.title}, Type: {content.type}, File Path: {content.file_path}")

    return render_template('course_detail.html', course=course, review_form=review_form, enrollment=enrollment, 
                          quizzes=quizzes, progress_form=progress_form, progress=progress, 
                          progress_count=progress_count, certificate_path=certificate_path)

@bp.route('/enroll/<int:course_id>')
@login_required
def enroll(course_id):
    course = Course.query.get_or_404(course_id)
    if not Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first():
        enrollment = Enrollment(user_id=current_user.id, course_id=course_id)
        db.session.add(enrollment)
        db.session.commit()
        flash('Successfully enrolled in the course!', 'success')
    else:
        flash('You are already enrolled in this course.', 'info')
    return redirect(url_for('courses.course_detail', course_id=course_id))

@bp.route('/add_review/<int:course_id>', methods=['POST'])
@login_required
def add_review(course_id):
    course = Course.query.get_or_404(course_id)
    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(
            course_id=course_id,
            user_id=current_user.id,
            rating=form.rating.data,
            comment=form.comment.data
        )
        db.session.add(review)
        db.session.commit()
        flash('Review submitted successfully!', 'success')
    else:
        flash('Invalid review data.', 'error')
    return redirect(url_for('courses.course_detail', course_id=course_id))

@bp.route('/<int:course_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    if current_user.id != course.instructor_id:
        flash('You do not have permission to edit this course.', 'error')
        return redirect(url_for('courses.course_detail', course_id=course_id))
    
    form = CourseForm()
    categories = Category.query.all()
    form.category_id.choices = [(cat.id, cat.name) for cat in categories]
    
    if form.validate_on_submit():
        course.title = form.title.data
        course.description = form.description.data
        course.price = form.price.data
        course.category_id = form.category_id.data
        
        # Update or add contents (syllabus items)
        current_content_ids = {content.id for content in course.contents}
        for content_form in form.contents.entries:
            if content_form.id.data:
                content = Content.query.get(content_form.id.data)
                if content:
                    content.title = content_form.title.data
                    content.description = content_form.description.data
                    if content_form.file.data and content_form.file.data.filename:
                        file = content_form.file.data
                        if allowed_file(file.filename):
                            filename = secure_filename(file.filename)
                            file_path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], filename)
                            os.makedirs(os.path.dirname(file_path), exist_ok=True)
                            file.save(file_path)
                            content.file_path = os.path.relpath(file_path, app.root_path)
                    current_content_ids.discard(content.id)
            else:
                content_type = content_form.type.data
                if content_type == 'video':
                    content = Video()
                elif content_type == 'document':
                    content = Document()
                else:
                    content = Content()
                content.title = content_form.title.data
                content.description = content_form.description.data
                if content_form.file.data and content_form.file.data.filename:
                    file = content_form.file.data
                    if allowed_file(file.filename):
                        filename = secure_filename(file.filename)
                        file_path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], filename)
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        file.save(file_path)
                        content.file_path = os.path.relpath(file_path, app.root_path)
                content.course_id = course.id
                db.session.add(content)
        
        # Remove contents not in the form
        for content_id in current_content_ids:
            content = Content.query.get(content_id)
            if content:
                db.session.delete(content)
        
        db.session.commit()
        flash('Course updated successfully!', 'success')
        return redirect(url_for('courses.course_detail', course_id=course_id))
    
    elif request.method == 'GET':
        form.title.data = course.title
        form.description.data = course.description
        form.price.data = course.price
        form.category_id.data = course.category_id
        form.process(obj=None)
        if course.contents:
            form.contents.entries.clear()
            for content in course.contents:
                content_data = {
                    'id': str(content.id) if content.id else '',
                    'title': content.title,
                    'description': content.description,
                    'type': content.type,
                    'file': None
                }
                content_form = ContentForm()
                content_form.process(data=content_data)
                form.contents.append_entry(content_form)
    
    return render_template('edit_course.html', form=form, course=course, submit_label='Update Course')

@bp.route('/<int:course_id>/update_progress/<int:content_id>', methods=['POST'])
@login_required
def update_progress(course_id, content_id):
    course = Course.query.get_or_404(course_id)
    content = Content.query.get_or_404(content_id)
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first()
    if not enrollment:
        flash('You must be enrolled to mark content as completed.', 'error')
        return redirect(url_for('courses.course_detail', course_id=course_id))
    
    progress = Progress.query.filter_by(enrollment_id=enrollment.id, content_id=content_id).first()
    if not progress:
        progress = Progress(enrollment_id=enrollment.id, content_id=content_id, completed=True)
        db.session.add(progress)
    else:
        progress.completed = True
    db.session.commit()
    flash('Content marked as completed!', 'success')
    return redirect(url_for('courses.course_detail', course_id=course_id))

@bp.route('/<int:course_id>/upload_content', methods=['POST'])
@login_required
def upload_content(course_id):
    course = Course.query.get_or_404(course_id)
    if current_user.id != course.instructor_id and current_user.role != 'admin':
        flash('You do not have permission to upload content.', 'error')
        return redirect(url_for('courses.course_detail', course_id=course_id))

    print("Request form data:", request.form)
    print("Request files:", request.files)

    if 'title' not in request.form or 'description' not in request.form or 'content_type' not in request.form or 'file' not in request.files:
        flash('Missing required fields or file.', 'error')
        return redirect(url_for('courses.course_detail', course_id=course_id))

    title = request.form['title']
    description = request.form['description']
    content_type = request.form['content_type']
    file = request.files['file']

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], filename)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        try:
            file.save(file_path)
            relative_path = os.path.relpath(file_path, app.root_path)
        except Exception as e:
            flash(f'Error uploading file: {str(e)}', 'error')
            return redirect(url_for('courses.course_detail', course_id=course_id))

        if content_type == 'video':
            content = Video(title=title, description=description, course_id=course_id, type='video', file_path=relative_path)
        elif content_type == 'document':
            content = Document(title=title, description=description, course_id=course_id, type='document', file_path=relative_path)
        else:
            content = Content(title=title, description=description, course_id=course_id, type=content_type, file_path=relative_path)

        db.session.add(content)
        db.session.commit()
        flash('Content uploaded successfully!', 'success')
    else:
        flash('Invalid file type or no file uploaded.', 'error')
    return redirect(url_for('courses.course_detail', course_id=course_id))

from flask import current_app as app
from werkzeug.utils import secure_filename
import os

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config.get('ALLOWED_EXTENSIONS', ['png', 'jpg', 'jpeg', 'pdf', 'mp4'])