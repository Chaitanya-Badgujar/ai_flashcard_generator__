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
    ranking_attempts = db.relationship('RankingAttempt', backref='user', lazy=True, cascade='all, delete-orphan')
    ranking_stats = db.relationship('UserRankingStats', backref='user', uselist=False, lazy=True, cascade='all, delete-orphan')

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

class RankingChallenge(db.Model):
    __tablename__ = 'ranking_challenge'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    rule_description = db.Column(db.String(300), nullable=False)
    category = db.Column(db.String(100), default='Computer Science')
    difficulty = db.Column(db.String(20), default='Medium') # Easy, Medium, Hard
    explanation = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('RankingItem', backref='challenge', lazy=True, cascade='all, delete-orphan', order_by='RankingItem.correct_order_index')
    attempts = db.relationship('RankingAttempt', backref='challenge', lazy=True, cascade='all, delete-orphan')

class RankingItem(db.Model):
    __tablename__ = 'ranking_item'
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('ranking_challenge.id'), nullable=False)
    item_text = db.Column(db.String(200), nullable=False)
    correct_order_index = db.Column(db.Integer, nullable=False) # 1 to 5
    hint = db.Column(db.String(250), nullable=True)

class RankingAttempt(db.Model):
    __tablename__ = 'ranking_attempt'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True) # Nullable for guest attempts
    challenge_id = db.Column(db.Integer, db.ForeignKey('ranking_challenge.id'), nullable=False)
    submitted_order = db.Column(db.String(255), nullable=False) # Comma-separated item IDs
    score = db.Column(db.Integer, nullable=False)
    max_score = db.Column(db.Integer, default=100)
    is_daily = db.Column(db.Boolean, default=True)
    completed_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class UserRankingStats(db.Model):
    __tablename__ = 'user_ranking_stats'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    total_score = db.Column(db.Integer, default=0)
    games_played = db.Column(db.Integer, default=0)
    perfect_scores = db.Column(db.Integer, default=0)
    current_streak = db.Column(db.Integer, default=0)
    longest_streak = db.Column(db.Integer, default=0)
    last_played_date = db.Column(db.Date, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
