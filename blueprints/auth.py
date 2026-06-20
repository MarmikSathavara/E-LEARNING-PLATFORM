from flask import Blueprint, render_template, redirect, url_for, flash, session
from flask_login import login_user, logout_user, current_user, login_required
from forms import RegisterForm, LoginForm, ProfileForm
from models import db, User
import logging

bp = Blueprint('auth', __name__, url_prefix='/auth')
logger = logging.getLogger(__name__)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            try:
                if 'guest_enroll' in session:
                    course_id = session.pop('guest_enroll')
                    return redirect(url_for('courses.enroll', course_id=course_id))
            except RuntimeError:
                flash('Session error occurred. Please try again.', 'danger')
            return redirect(url_for('index'))
        flash('Invalid username or password', 'danger')
    return render_template('login.html', form=form)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegisterForm()
    if form.validate_on_submit():
        try:
            user = User(
                username=form.username.data,
                email=form.email.data,
                role=form.role.data
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            logger.info(f"User registered: {form.username.data}")
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Registration failed for {form.username.data}: {str(e)}")
            flash('Registration failed. Username or email may already exist.', 'error')
    return render_template('register.html', form=form)

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    from app import app  # Moved import inside function
    form = ProfileForm()
    if form.validate_on_submit():
        if form.avatar.data:
            # Placeholder for avatar upload logic using app.root_path
            # Example: Save file to app.root_path / 'static/uploads'
            flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.profile'))
    return render_template('profile.html', form=form)