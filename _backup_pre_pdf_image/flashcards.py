from flask import render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import Deck, Flashcard, StudySession
from routes import flashcards_bp
from extensions import db
from services.ai_service import generate_flashcards_from_ai
import json

@flashcards_bp.route('/generator', methods=['GET'])
@login_required
def generator_page():
    return render_template('generator.html')

@flashcards_bp.route('/api/generate', methods=['POST'])
@login_required
def generate_api():
    data = request.json
    topic = data.get('topic')
    subject = data.get('subject')
    text = data.get('text')
    difficulty = data.get('difficulty', 'Mixed')
    num_cards = int(data.get('num_cards', 5))
    question_type = data.get('question_type', 'Mixed')
    
    if not topic or not text:
        return jsonify({'error': 'Topic and study material are required.'}), 400
        
    try:
        flashcards_data = generate_flashcards_from_ai(text, topic, difficulty, num_cards, question_type)
        return jsonify({'flashcards': flashcards_data, 'topic': topic, 'subject': subject, 'text': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flashcards_bp.route('/api/save_deck', methods=['POST'])
@login_required
def save_deck():
    data = request.json
    topic = data.get('topic')
    subject = data.get('subject')
    text = data.get('text')
    difficulty = data.get('difficulty')
    flashcards_data = data.get('flashcards')
    
    if not topic or not flashcards_data:
        return jsonify({'error': 'Missing required deck information.'}), 400
        
    new_deck = Deck(
        user_id=current_user.id,
        title=topic,
        subject=subject or 'General',
        source_text=text,
        difficulty=difficulty
    )
    db.session.add(new_deck)
    db.session.flush() # Get new_deck.id
    
    for card in flashcards_data:
        new_card = Flashcard(
            deck_id=new_deck.id,
            question=card.get('question'),
            answer=card.get('answer'),
            difficulty=card.get('difficulty', 'Medium')
        )
        db.session.add(new_card)
        
    db.session.commit()
    
    return jsonify({'success': True, 'deck_id': new_deck.id})

@flashcards_bp.route('/decks')
@login_required
def list_decks():
    decks = Deck.query.filter_by(user_id=current_user.id).order_by(Deck.created_at.desc()).all()
    return render_template('decks.html', decks=decks)

@flashcards_bp.route('/deck/<int:deck_id>')
@login_required
def view_deck(deck_id):
    deck = Deck.query.get_or_404(deck_id)
    if deck.user_id != current_user.id:
        flash("You don't have permission to view this deck.", "danger")
        return redirect(url_for('flashcards.list_decks'))
    return render_template('study.html', deck=deck, mode='view')

@flashcards_bp.route('/deck/<int:deck_id>/study')
@login_required
def study_deck(deck_id):
    deck = Deck.query.get_or_404(deck_id)
    if deck.user_id != current_user.id:
        flash("You don't have permission to view this deck.", "danger")
        return redirect(url_for('flashcards.list_decks'))
    return render_template('study.html', deck=deck, mode='study')

@flashcards_bp.route('/deck/<int:deck_id>/delete', methods=['POST'])
@login_required
def delete_deck(deck_id):
    deck = Deck.query.get_or_404(deck_id)
    if deck.user_id == current_user.id:
        db.session.delete(deck)
        db.session.commit()
        flash('Deck deleted successfully.', 'success')
    return redirect(url_for('flashcards.list_decks'))

@flashcards_bp.route('/api/study_session', methods=['POST'])
@login_required
def save_study_session():
    data = request.json
    deck_id = data.get('deck_id')
    cards_studied = data.get('cards_studied', 0)
    known_count = data.get('known_count', 0)
    need_practice_count = data.get('need_practice_count', 0)
    
    deck = Deck.query.get(deck_id)
    if not deck or deck.user_id != current_user.id:
        return jsonify({'error': 'Invalid deck.'}), 403
        
    session = StudySession(
        user_id=current_user.id,
        deck_id=deck_id,
        cards_studied=cards_studied,
        known_count=known_count,
        need_practice_count=need_practice_count
    )
    db.session.add(session)
    db.session.commit()
    
    return jsonify({'success': True})
