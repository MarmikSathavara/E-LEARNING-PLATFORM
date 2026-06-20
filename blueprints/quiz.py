# quiz.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Quiz, Question, Progress, db, Enrollment
import traceback

bp = Blueprint('quiz', __name__, url_prefix='/quiz')

@bp.route('/<int:quiz_id>')
@login_required
def take_quiz(quiz_id):
    quiz = Quiz.query.options(db.joinedload(Quiz.questions)).get_or_404(quiz_id)
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=quiz.course_id).first()
    
    if not enrollment:
        flash('You must be enrolled in the course to take the quiz.', 'error')
        return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
    
    progress = Progress.query.filter_by(enrollment_id=enrollment.id, quiz_id=quiz_id).first()
    attempts = progress.attempts if progress else 0
    
    if not quiz.questions:
        flash('This quiz has no questions. Please contact the instructor.', 'warning')
        return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
    
    # NOTE: Your existing code logic seems to allow only 2 attempts
    # if progress and progress.completed and attempts >= 2:
    #    flash('You have exhausted your quiz attempts.', 'error')
    #    return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
    
    return render_template('take_quiz.html', quiz=quiz, progress=progress, attempts=attempts)

@bp.route('/submit/<int:quiz_id>', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    try:
        quiz = Quiz.query.options(db.joinedload(Quiz.questions)).get_or_404(quiz_id)
        enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=quiz.course_id).first()
        if not enrollment:
            flash('You must be enrolled in the course to submit a quiz.', 'error')
            return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
        
        progress = Progress.query.filter_by(enrollment_id=enrollment.id, quiz_id=quiz_id).first()
        if not progress:
            progress = Progress(enrollment_id=enrollment.id, quiz_id=quiz_id, attempts=1)
            db.session.add(progress)
        else:
            progress.attempts = min(progress.attempts + 1, 2)
        
        score = 0
        total = len(quiz.questions)
        answered_count = 0
        
        # Iterating through questions to check answers
        for i, question in enumerate(quiz.questions):
            answer_key = f'question_{i}'
            if answer_key in request.form:
                answered_count += 1
                try:
                    selected_option = int(request.form[answer_key])
                    if selected_option == question.correct_answer:
                        score += 1
                except (ValueError, TypeError):
                    print(f"Invalid answer format for question {i + 1}.")
        
        if answered_count == 0:
            flash('Please select at least one answer to submit.', 'warning')
            return redirect(url_for('quiz.take_quiz', quiz_id=quiz_id))
        
        if total == 0:
            flash('No questions available to score.', 'warning')
            progress.score = 0.0
        else:
            progress.score = (score / total) * 100
        
        progress.completed = progress.score >= 80
        progress.last_attempt_date = db.func.now()
        db.session.commit()
        
        return redirect(url_for('quiz.quiz_result', quiz_id=quiz_id))
    
    except Exception as e:
        print(f"Error in submit_quiz: {str(e)}")
        print(traceback.format_exc())
        flash('An error occurred while submitting the quiz. Please try again.', 'error')
        return redirect(url_for('quiz.take_quiz', quiz_id=quiz_id)), 400

@bp.route('/result/<int:quiz_id>')
@login_required
def quiz_result(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    enrollment = Enrollment.query.filter_by(user_id=current_user.id, course_id=quiz.course_id).first()
    if not enrollment:
        flash('You must be enrolled in the course to view the result.', 'error')
        return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
        
    progress = Progress.query.filter_by(enrollment_id=enrollment.id, quiz_id=quiz_id).first()
    if not progress:
        flash('No progress found for this quiz.', 'warning')
        return redirect(url_for('courses.course_detail', course_id=quiz.course_id))
    
    return render_template('quiz_result.html', progress=progress)