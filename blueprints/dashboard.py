from flask import Blueprint, render_template
from flask_login import login_required, current_user
from models import Enrollment
from recommendations import get_recommendations

bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@bp.route('/')
@login_required
def dashboard():
    enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
    recommendations = get_recommendations(current_user.id)
    return render_template('dashboard.html', enrollments=enrollments, recommendations=recommendations)