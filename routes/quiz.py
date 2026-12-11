import time
import threading
from flask import render_template, request, jsonify
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room
from routes import quiz_bp
from extensions import socketio
from services.quiz_service import (
    get_user_quiz_stats,
    get_quiz_leaderboard,
    seed_quiz_questions
)
from services.quiz_match_manager import match_manager

@quiz_bp.route('/quiz')
def index():
    user_stats = None
    if current_user.is_authenticated:
        user_stats = get_user_quiz_stats(current_user.id)
        
    leaderboard = get_quiz_leaderboard(limit=8)
    return render_template('quiz.html', user_stats=user_stats, leaderboard=leaderboard)

@quiz_bp.route('/quiz/api/leaderboard')
def get_leaderboard_api():
    leaderboard = get_quiz_leaderboard(limit=10)
    return jsonify({'leaderboard': leaderboard})

# --- Socket.IO Event Handlers ---

def _get_player_info():
    if current_user.is_authenticated:
        return {
            'sid': request.sid,
            'user_id': current_user.id,
            'name': current_user.name
        }
    else:
        # Anonymous guest player
        guest_name = request.args.get('guest_name') or f"Guest_{request.sid[:4].upper()}"
        return {
            'sid': request.sid,
            'user_id': None,
            'name': guest_name
        }

@socketio.on('connect')
def handle_connect():
    pass

@socketio.on('disconnect')
def handle_disconnect():
    info = match_manager.handle_disconnect(request.sid)
    if info:
        emit('player_left', {
            'message': f"{info['name']} disconnected.",
            'slot': info['slot']
        }, to=info['room_code'])

@socketio.on('create_private_room')
def handle_create_room(data):
    try:
        player_info = _get_player_info()
        if data and data.get('custom_name'):
            player_info['name'] = data['custom_name'].strip()[:25] or player_info['name']
            
        num_q = int(data.get('num_questions', 10)) if data else 10
        category = data.get('category', 'Mixed') if data else 'Mixed'
        
        room_code = match_manager.create_private_room(player_info, num_questions=num_q, category=category)
        join_room(room_code)
        
        room = match_manager.get_room(room_code)
        emit('room_created', {
            'room_code': room_code,
            'player_1': room['players']['player_1'],
            'num_questions': room['num_questions'],
            'category': room['category'],
            'your_slot': 'player_1'
        })
    except Exception as e:
        emit('room_create_error', {'message': f'Failed to create room: {str(e)}'})

@socketio.on('join_private_room')
def handle_join_room(data):
    try:
        room_code = (data.get('room_code') or '').strip().upper()
        if not room_code:
            emit('join_error', {'message': 'Please provide a valid room code.'})
            return
            
        player_info = _get_player_info()
        if data.get('custom_name'):
            player_info['name'] = data['custom_name'].strip()[:25] or player_info['name']
            
        success, result = match_manager.join_private_room(room_code, player_info)
        if not success:
            emit('join_error', {'message': result})
            return
            
        join_room(room_code)
        room = result
        
        p1_sid = room['players']['player_1']['sid']
        p2_sid = room['players']['player_2']['sid']
        
        base_payload = {
            'room_code': room_code,
            'status': room['status'],
            'player_1': room['players']['player_1'],
            'player_2': room['players']['player_2'],
            'num_questions': room['num_questions'],
            'category': room['category']
        }
        
        # Explicitly notify both players with their assigned slot
        socketio.emit('match_lobby_update', {**base_payload, 'your_slot': 'player_1'}, to=p1_sid)
        socketio.emit('match_lobby_update', {**base_payload, 'your_slot': 'player_2'}, to=p2_sid)
        socketio.emit('match_lobby_update', base_payload, to=room_code)
    except Exception as e:
        emit('join_error', {'message': f'Error joining room: {str(e)}'})

@socketio.on('quick_match_queue')
def handle_quick_match(data):
    try:
        player_info = _get_player_info()
        if data and data.get('custom_name'):
            player_info['name'] = data['custom_name'].strip()[:25] or player_info['name']
            
        success, room_code, status, room = match_manager.join_quick_match(player_info)
        if status == 'matched':
            p1_sid = room['players']['player_1']['sid']
            p2_sid = room['players']['player_2']['sid']
            
            # Join both sids into the Socket.IO room
            join_room(room_code)
            try:
                join_room(room_code, sid=p1_sid)
            except Exception:
                pass
                
            base_payload = {
                'room_code': room_code,
                'player_1': room['players']['player_1'],
                'player_2': room['players']['player_2'],
                'num_questions': room['num_questions'],
                'category': room['category']
            }
            
            # Send match notification to both players
            socketio.emit('quick_match_found', {**base_payload, 'your_slot': 'player_1'}, to=p1_sid)
            socketio.emit('quick_match_found', {**base_payload, 'your_slot': 'player_2'}, to=p2_sid)
            socketio.emit('quick_match_found', base_payload, to=room_code)
        else:
            emit('queue_waiting', {'message': 'Searching for an online opponent...'})
    except Exception as e:
        emit('quick_match_error', {'message': f'Matchmaking error: {str(e)}'})

@socketio.on('cancel_quick_match')
def handle_cancel_quick():
    match_manager.cancel_quick_match(request.sid)
    emit('queue_cancelled', {'message': 'Matchmaking cancelled.'})

@socketio.on('player_ready')
def handle_player_ready(data):
    room_code = data.get('room_code')
    success, all_ready, slot = match_manager.set_player_ready(room_code, request.sid)
    if not success:
        return
        
    room = match_manager.get_room(room_code)
    emit('player_ready_state', {
        'slot': slot,
        'all_ready': all_ready
    }, to=room_code)
    
    if all_ready:
        # Start synchronized 3-second countdown
        def run_countdown():
            for count in [3, 2, 1]:
                socketio.emit('countdown_tick', {'count': count}, to=room_code)
                time.sleep(1)
            
            # Start match
            first_q = match_manager.start_match(room_code)
            if first_q:
                socketio.emit('round_start', {
                    'question': first_q,
                    'player_1_score': 0,
                    'player_2_score': 0
                }, to=room_code)
                
        threading.Thread(target=run_countdown, daemon=True).start()

@socketio.on('submit_answer')
def handle_submit_answer(data):
    room_code = data.get('room_code')
    q_idx = int(data.get('question_index', 0))
    selected = data.get('selected_option')
    
    success, res, room = match_manager.submit_player_answer(room_code, request.sid, q_idx, selected)
    if not success:
        emit('answer_error', {'message': res})
        return
        
    # Send feedback to answering player
    emit('answer_feedback', {
        'is_correct': res['is_correct'],
        'correct_option': res['correct_option'],
        'explanation': res['explanation'],
        'score': res['player_score'],
        'time_taken': res['time_taken'],
        'waiting_for_opponent': not res['both_answered']
    })
    
    # Notify opponent of answer submission (without revealing selected option)
    emit('opponent_action', {
        'slot': res['slot'],
        'score': res['player_score'],
        'has_answered': True
    }, to=room_code, include_self=False)
    
    # If both players have answered, pause 1.5 seconds then advance question!
    if res['both_answered']:
        emit('both_answered_transition', {'next_in': 1.5}, to=room_code)
        
        def advance_after_delay():
            time.sleep(1.5)
            next_step = match_manager.advance_question_or_finish(room_code)
            if not next_step:
                return
            if next_step['action'] == 'next_question':
                socketio.emit('next_question', {'question': next_step['question']}, to=room_code)
            elif next_step['action'] == 'match_finished':
                socketio.emit('match_finished', next_step, to=room_code)
                
        threading.Thread(target=advance_after_delay, daemon=True).start()

@socketio.on('time_expired')
def handle_time_expired(data):
    room_code = data.get('room_code')
    room = match_manager.get_room(room_code)
    if not room or room['status'] != 'playing':
        return
        
    q_idx = int(data.get('question_index', 0))
    if q_idx != room['current_question_index']:
        return # Already moved to next question
        
    # Advance question due to timeout
    next_step = match_manager.advance_question_or_finish(room_code)
    if not next_step:
        return
    if next_step['action'] == 'next_question':
        emit('next_question', {'question': next_step['question']}, to=room_code)
    elif next_step['action'] == 'match_finished':
        emit('match_finished', next_step, to=room_code)

@socketio.on('leave_match')
def handle_leave(data):
    room_code = data.get('room_code')
    if room_code:
        leave_room(room_code)
        info = match_manager.handle_disconnect(request.sid)
        if info:
            emit('player_left', {
                'message': f"{info['name']} left the match.",
                'slot': info['slot']
            }, to=room_code)
