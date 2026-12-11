from flask import render_template, redirect, url_for
from flask_login import login_required, current_user
from models import Deck, Flashcard, StudySession
from routes import dashboard_bp
from extensions import db

@dashboard_bp.route('/dashboard')
@login_required
def index():
    decks = Deck.query.filter_by(user_id=current_user.id).order_by(Deck.updated_at.desc()).all()
    total_decks = len(decks)
    total_cards = sum(len(deck.flashcards) for deck in decks)
    total_sessions = StudySession.query.filter_by(user_id=current_user.id).count()
    
    recent_decks = decks[:5] if decks else []
    
    return render_template('dashboard.html', 
                           total_decks=total_decks,
                           total_cards=total_cards,
                           total_sessions=total_sessions,
                           recent_decks=recent_decks)

@dashboard_bp.route('/profile')
@login_required
def profile():
    decks = Deck.query.filter_by(user_id=current_user.id).all()
    total_decks = len(decks)
    total_cards = sum(len(deck.flashcards) for deck in decks)
    
    sessions = StudySession.query.filter_by(user_id=current_user.id).order_by(StudySession.completed_at.desc()).all()
    total_sessions = len(sessions)
    
    total_known = sum(s.known_count for s in sessions)
    total_practice = sum(s.need_practice_count for s in sessions)
    
    recent_activity = sessions[:5] if sessions else []
    
    return render_template('profile.html',
                           user=current_user,
                           total_decks=total_decks,
                           total_cards=total_cards,
                           total_sessions=total_sessions,
                           total_known=total_known,
                           total_practice=total_practice,
                           recent_activity=recent_activity)
