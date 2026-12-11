from flask import render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import Deck, Flashcard, StudySession
from routes import flashcards_bp
from extensions import db
from werkzeug.utils import secure_filename
from services.ai_service import (
    generate_flashcards_from_ai,
    generate_flashcards_from_pdf,
    generate_flashcards_from_image,
    AIServiceError
)
import json

def _format_error_response(e):
    if isinstance(e, AIServiceError):
        return jsonify(e.to_dict()), e.status_code
    status = 400 if isinstance(e, ValueError) else 500
    return jsonify({
        'error': str(e),
        'error_type': 'invalid_input' if status == 400 else 'general_error',
        'status_code': status
    }), status

@flashcards_bp.route('/generator', methods=['GET'])
@login_required
def generator_page():
    return render_template('generator.html')

@flashcards_bp.route('/api/generate', methods=['POST'])
@login_required
def generate_api():
    # 1. Handle JSON payload (legacy & text mode via JSON)
    if request.is_json:
        data = request.get_json() or {}
        topic = (data.get('topic') or '').strip()
        subject = (data.get('subject') or '').strip()
        text = (data.get('text') or '').strip()
        difficulty = data.get('difficulty', 'Mixed')
        num_cards = int(data.get('num_cards', 5))
        question_type = data.get('question_type', 'Mixed')
        
        if not topic or not text:
            return jsonify({
                'error': 'Topic and study material are required.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        try:
            flashcards_data = generate_flashcards_from_ai(text, topic, difficulty, num_cards, question_type)
            return jsonify({
                'flashcards': flashcards_data,
                'topic': topic,
                'subject': subject or 'General',
                'text': text,
                'input_type': 'text'
            })
        except Exception as e:
            return _format_error_response(e)

    # 2. Handle Multipart Form-Data (Text, PDF, or Image uploads)
    input_type = request.form.get('input_type', 'text')
    topic = (request.form.get('topic') or '').strip()
    subject = (request.form.get('subject') or '').strip()
    difficulty = request.form.get('difficulty', 'Mixed')
    try:
        num_cards = int(request.form.get('num_cards', 5))
    except ValueError:
        num_cards = 5
    question_type = request.form.get('question_type', 'Mixed')

    if input_type == 'text':
        text = (request.form.get('text') or '').strip()
        if not topic or not text:
            return jsonify({
                'error': 'Topic and study material are required.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        try:
            flashcards_data = generate_flashcards_from_ai(text, topic, difficulty, num_cards, question_type)
            return jsonify({
                'flashcards': flashcards_data,
                'topic': topic,
                'subject': subject or 'General',
                'text': text,
                'input_type': 'text'
            })
        except Exception as e:
            return _format_error_response(e)

    elif input_type == 'pdf':
        if 'file' not in request.files:
            return jsonify({
                'error': 'No PDF file was uploaded. Please select a PDF file.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        file = request.files['file']
        if not file or not file.filename:
            return jsonify({
                'error': 'No PDF file was selected. Please choose a file to upload.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        filename = secure_filename(file.filename) or 'document.pdf'
        if not filename.lower().endswith('.pdf'):
            return jsonify({
                'error': 'Invalid file type. Only PDF documents (.pdf) are supported in PDF mode.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        try:
            pdf_bytes = file.read()
            if not pdf_bytes or len(pdf_bytes) == 0:
                return jsonify({
                    'error': 'The uploaded PDF file is empty (0 bytes).',
                    'error_type': 'invalid_input',
                    'status_code': 400
                }), 400
                
            result = generate_flashcards_from_pdf(
                pdf_bytes=pdf_bytes,
                filename=filename,
                topic=topic,
                difficulty=difficulty,
                num_cards=num_cards
            )
            return jsonify({
                'flashcards': result['flashcards'],
                'topic': result['topic'],
                'subject': subject or 'PDF Document',
                'text': result['source_text'],
                'input_type': 'pdf',
                'filename': filename,
                'stats': result['stats']
            })
        except Exception as e:
            return _format_error_response(e)

    elif input_type == 'image':
        if 'file' not in request.files:
            return jsonify({
                'error': 'No image file was uploaded. Please select an image.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        file = request.files['file']
        if not file or not file.filename:
            return jsonify({
                'error': 'No image was selected. Please choose an image to upload.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        filename = secure_filename(file.filename) or 'notes.jpg'
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
        if ext not in ['jpg', 'jpeg', 'png', 'webp']:
            return jsonify({
                'error': 'Unsupported image format. Allowed formats: JPG, JPEG, PNG, and WEBP.',
                'error_type': 'invalid_input',
                'status_code': 400
            }), 400
            
        try:
            image_bytes = file.read()
            if not image_bytes or len(image_bytes) == 0:
                return jsonify({
                    'error': 'The uploaded image file is empty (0 bytes).',
                    'error_type': 'invalid_input',
                    'status_code': 400
                }), 400
                
            result = generate_flashcards_from_image(
                image_bytes=image_bytes,
                filename=filename,
                topic=topic,
                difficulty=difficulty,
                num_cards=num_cards
            )
            return jsonify({
                'flashcards': result['flashcards'],
                'topic': result['topic'],
                'subject': subject or 'Notes Image',
                'text': result['source_text'],
                'input_type': 'image',
                'filename': filename,
                'stats': result['stats']
            })
        except Exception as e:
            return _format_error_response(e)

    else:
        return jsonify({'error': f'Invalid input type: {input_type}'}), 400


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
