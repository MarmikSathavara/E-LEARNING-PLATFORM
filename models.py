from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

db = SQLAlchemy()

# Bridge table for many-to-many between User and Group
user_group = db.Table('user_group',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('group_id', db.Integer, db.ForeignKey('group.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='student')
    avatar = db.Column(db.String(200))
    groups = db.relationship('Group', secondary=user_group, backref=db.backref('users', lazy=True), lazy=True)
    permissions = db.Column(db.JSON)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Group(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True)

class Content(db.Model):
    __tablename__ = 'content'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    type = db.Column(db.String(50))
    file_path = db.Column(db.String(200))  # For uploaded files
    is_viewed = db.Column(db.Boolean, default=False)
    progress = db.relationship('Progress', back_populates='content')
    __mapper_args__ = {'polymorphic_identity': 'content', 'polymorphic_on': type}

class Video(Content):
    __tablename__ = None
    __mapper_args__ = {'polymorphic_identity': 'video'}

class Document(Content):
    __tablename__ = None
    __mapper_args__ = {'polymorphic_identity': 'document'}

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    instructor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'))
    price = db.Column(db.Float, default=0.0)
    rating = db.Column(db.Float, default=0.0)
    contents = db.relationship('Content', backref='course', lazy='joined', cascade='all, delete-orphan')
    enrollments = db.relationship('Enrollment', backref='course', lazy=True)
    reviews = db.relationship('Review', backref='course', lazy=True)
    quizzes = db.relationship('Quiz', backref='course', lazy=True)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True)
    courses = db.relationship('Course', backref='category', lazy=True)

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    date_enrolled = db.Column(db.DateTime, default=datetime.utcnow)
    certificate_path = db.Column(db.String(200), nullable=True)  # Allow null initially
    progress = db.relationship('Progress', backref='enrollment', lazy=True)

    def is_course_completed(self):
        if not self.progress:
            return False
        # Check if all content items are marked as completed and at least one quiz is passed with 80% or higher
        content_progress = [p for p in self.progress if p.content_id]
        quiz_progress = [p for p in self.progress if p.quiz_id and p.completed and p.score >= 80]
        return all(p.completed for p in content_progress) and len(quiz_progress) > 0

class Progress(db.Model):
    __tablename__ = 'progress'
    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(db.Integer, db.ForeignKey('enrollment.id'), nullable=False)
    content_id = db.Column(db.Integer, db.ForeignKey('content.id'))
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'))
    completed = db.Column(db.Boolean, default=False)
    score = db.Column(db.Float, default=0.0, nullable=False)
    content = db.relationship('Content', back_populates='progress')
    quiz = db.relationship('Quiz', back_populates='progress', foreign_keys=[quiz_id])
    attempts = db.Column(db.Integer, default=0)
    last_attempt_date = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = {'extend_existing': True}

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    questions = db.relationship('Question', backref='quiz', lazy=True, cascade='all, delete-orphan')
    progress = db.relationship('Progress', back_populates='quiz', foreign_keys=[Progress.quiz_id])

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'))
    text = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON)
    correct_answer = db.Column(db.Integer)
    
    def __repr__(self):
        return f'<Question {self.text}>'

class Discussion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    title = db.Column(db.String(200))
    posts = db.relationship('Post', backref='discussion', lazy=True)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    discussion_id = db.Column(db.Integer, db.ForeignKey('discussion.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    content = db.Column(db.Text)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    rating = db.Column(db.Float)
    comment = db.Column(db.Text)
    date = db.Column(db.DateTime, default=datetime.utcnow)