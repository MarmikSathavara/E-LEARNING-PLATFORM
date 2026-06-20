from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, FloatField, SelectField, FileField, FieldList, FormField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, Length
from models import User
from flask_wtf.file import FileAllowed, FileRequired
from werkzeug.datastructures import FileStorage

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(message="Username is required.")])
    password = PasswordField('Password', validators=[DataRequired(message="Password is required.")])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(message="Username is required."), Length(max=100)])
    email = StringField('Email', validators=[DataRequired(message="Email is required."), Email(message="Invalid email address.")])
    password = PasswordField('Password', validators=[DataRequired(message="Password is required."), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(message="Confirm password is required."), EqualTo('password', message="Passwords must match.")])
    role = SelectField('Role', choices=[('student', 'Student'), ('instructor', 'Instructor'), ('admin', 'Admin')], validators=[DataRequired(message="Role is required.")])
    submit = SubmitField('Register')

    def validate_username(self, username):
        if User.query.filter_by(username=username.data).first():
            raise ValidationError('Username already exists.')

    def validate_email(self, email):
        if User.query.filter_by(email=email.data).first():
            raise ValidationError('Email already exists.')

class ContentForm(FlaskForm):
    id = StringField('id')  # Added for existing content identification
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(max=500)])
    file = FileField('Upload File (Video, PDF, Doc, PPT)', validators=[FileAllowed(['mp4', 'pdf', 'doc', 'docx', 'ppt', 'pptx', 'png', 'jpg', 'jpeg', 'gif'], 'Only videos, PDFs, Word, PPT, or images allowed!')])
    type = SelectField('Type', choices=[('video', 'Video'), ('document', 'Document')], validators=[DataRequired()])

    def validate_file(self, file):
        if file.data and file.data.content_length > 50 * 1024 * 1024:  # 50MB limit
            raise ValidationError('File size exceeds 50MB limit.')

class CourseForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(max=500)])
    price = FloatField('Price', default=0.0, render_kw={'readonly': True})
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    contents = FieldList(FormField(ContentForm), min_entries=0)
    submit = SubmitField('Create Course')

class QuestionForm(FlaskForm):
    text = TextAreaField('Question Text', validators=[DataRequired(), Length(max=500)])
    options = TextAreaField('Options (JSON list)', validators=[DataRequired(), Length(max=500)])
    correct_answer = StringField('Correct Answer Index', validators=[DataRequired(), Length(max=10)])

class QuizForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    questions = FieldList(FormField(QuestionForm), min_entries=1)
    submit = SubmitField('Save Quiz')

class DiscussionForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=100)])
    content = TextAreaField('Content', validators=[Length(max=1000)])
    submit = SubmitField('Create Discussion')

class PostForm(FlaskForm):
    content = TextAreaField('Content', validators=[DataRequired(), Length(max=1000)])
    submit = SubmitField('Post')

class ReviewForm(FlaskForm):
    rating = FloatField('Rating', validators=[DataRequired()])
    comment = TextAreaField('Comment', validators=[Length(max=500)])
    submit = SubmitField('Submit Review')

class ProfileForm(FlaskForm):
    avatar = FileField('Avatar', validators=[FileAllowed(['png', 'jpg', 'jpeg', 'gif'], 'Images only!')])
    submit = SubmitField('Update Profile')

class DeleteCourseForm(FlaskForm):
    pass  # Empty form, CSRF is handled automatically

class ProgressForm(FlaskForm):
    submit = SubmitField('Mark as Completed')