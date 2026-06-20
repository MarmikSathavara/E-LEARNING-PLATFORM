from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from forms import DiscussionForm, PostForm
from models import db, Discussion, Post

bp = Blueprint('discussion', __name__, url_prefix='/discussion')

@bp.route('/<int:course_id>')
@login_required
def course_discussions(course_id):
    discussions = Discussion.query.filter_by(course_id=course_id).all()
    return render_template('discussions.html', discussions=discussions, course_id=course_id)

@bp.route('/create/<int:course_id>', methods=['GET', 'POST'])
@login_required
def create_discussion(course_id):
    form = DiscussionForm()
    if form.validate_on_submit():
        discussion = Discussion(title=form.title.data, course_id=course_id)
        db.session.add(discussion)
        post = Post(content=form.content.data, user_id=current_user.id, discussion=discussion)
        db.session.add(post)
        db.session.commit()
        return redirect(url_for('discussion.course_discussions', course_id=course_id))
    return render_template('discussion_create.html', form=form)

@bp.route('/<int:discussion_id>')
@login_required
def view_discussion(discussion_id):
    discussion = Discussion.query.get_or_404(discussion_id)
    return render_template('discussion.html', discussion=discussion)

@bp.route('/post/<int:discussion_id>', methods=['POST'])
@login_required
def add_post(discussion_id):
    form = PostForm()
    if form.validate_on_submit():
        post = Post(content=form.content.data, user_id=current_user.id, discussion_id=discussion_id)
        db.session.add(post)
        db.session.commit()
    return redirect(url_for('discussion.view_discussion', discussion_id=discussion_id))