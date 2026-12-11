from datetime import datetime
from flask_login import UserMixin
from extensions import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    decks = db.relationship('Deck', backref='author', lazy=True, cascade='all, delete-orphan')
    study_sessions = db.relationship('StudySession', backref='user', lazy=True, cascade='all, delete-orphan')
    quiz_stats = db.relationship('UserQuizStats', backref='user', uselist=False, lazy=True, cascade='all, delete-orphan')

class Deck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    source_text = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), default='Mixed')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    flashcards = db.relationship('Flashcard', backref='deck', lazy=True, cascade='all, delete-orphan')
    sessions = db.relationship('StudySession', backref='deck', lazy=True, cascade='all, delete-orphan')

class Flashcard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey('deck.id'), nullable=False)
    question = db.Column(db.String(500), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class StudySession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    deck_id = db.Column(db.Integer, db.ForeignKey('deck.id'), nullable=False)
    cards_studied = db.Column(db.Integer, default=0)
    known_count = db.Column(db.Integer, default=0)
    need_practice_count = db.Column(db.Integer, default=0)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

class QuizQuestion(db.Model):
    __tablename__ = 'quiz_question'
    id = db.Column(db.Integer, primary_key=True)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(300), nullable=False)
    option_b = db.Column(db.String(300), nullable=False)
    option_c = db.Column(db.String(300), nullable=False)
    option_d = db.Column(db.String(300), nullable=False)
    correct_option = db.Column(db.String(5), nullable=False) # 'A', 'B', 'C', or 'D'
    explanation = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(100), default='Computer Science')
    difficulty = db.Column(db.String(20), default='Medium') # Easy, Medium, Hard
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class QuizMatch(db.Model):
    __tablename__ = 'quiz_match'
    id = db.Column(db.Integer, primary_key=True)
    room_code = db.Column(db.String(30), unique=True, nullable=False)
    player1_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    player2_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    player1_name = db.Column(db.String(100), nullable=False)
    player2_name = db.Column(db.String(100), nullable=True)
    player1_correct = db.Column(db.Integer, default=0)
    player2_correct = db.Column(db.Integer, default=0)
    player1_total_time = db.Column(db.Float, default=0.0) # In seconds
    player2_total_time = db.Column(db.Float, default=0.0) # In seconds
    winner_id = db.Column(db.Integer, nullable=True) # None for draw / guest
    winner_name = db.Column(db.String(100), nullable=True) # Player name or 'Draw'
    status = db.Column(db.String(20), default='completed') # completed, abandoned
    num_questions = db.Column(db.Integer, default=10)
    category = db.Column(db.String(100), default='Mixed')
    questions_summary = db.Column(db.Text, nullable=True) # JSON summary of questions & review
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

class UserQuizStats(db.Model):
    __tablename__ = 'user_quiz_stats'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    matches_played = db.Column(db.Integer, default=0)
    matches_won = db.Column(db.Integer, default=0)
    matches_lost = db.Column(db.Integer, default=0)
    matches_drawn = db.Column(db.Integer, default=0)
    total_correct = db.Column(db.Integer, default=0)
    total_questions = db.Column(db.Integer, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

