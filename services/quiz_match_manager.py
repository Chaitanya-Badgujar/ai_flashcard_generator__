import time
import random
import string
import threading
from services.quiz_service import get_match_questions, determine_winner, record_completed_match

# Thread-safe in-memory match manager
class QuizMatchManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.rooms = {} # room_code -> room_dict
        self.quick_queue = [] # list of waiting player dicts
        self.sid_to_room = {} # sid -> room_code

    def _generate_room_code(self):
        while True:
            code = "BATTLE-" + "".join(random.choices(string.digits, k=4))
            if code not in self.rooms:
                return code

    def create_private_room(self, host_info, num_questions=10, category='Mixed'):
        with self.lock:
            room_code = self._generate_room_code()
            db_questions = get_match_questions(count=num_questions, category=category)
            
            questions_payload = []
            for q in db_questions:
                questions_payload.append({
                    'id': q.id,
                    'text': q.question_text,
                    'option_a': q.option_a,
                    'option_b': q.option_b,
                    'option_c': q.option_c,
                    'option_d': q.option_d,
                    'correct': q.correct_option,
                    'explanation': q.explanation,
                    'category': q.category,
                    'difficulty': q.difficulty
                })

            room = {
                'room_code': room_code,
                'mode': 'private',
                'status': 'waiting', # waiting, ready_check, countdown, playing, completed, abandoned
                'num_questions': len(questions_payload),
                'category': category,
                'questions': questions_payload,
                'current_question_index': 0,
                'question_start_time': 0.0,
                'match_start_time': 0.0,
                'question_timeout_seconds': 20,
                'players': {
                    'player_1': {
                        'sid': host_info['sid'],
                        'user_id': host_info.get('user_id'),
                        'name': host_info['name'],
                        'avatar': host_info['name'][0].upper() if host_info['name'] else 'P',
                        'is_ready': False,
                        'connected': True,
                        'score': 0,
                        'total_time': 0.0,
                        'answers': {} # q_idx -> {selected, is_correct, time_taken}
                    },
                    'player_2': None
                },
                'created_at': time.time()
            }

            self.rooms[room_code] = room
            self.sid_to_room[host_info['sid']] = room_code
            return room_code

    def join_private_room(self, room_code, player_info):
        with self.lock:
            room = self.rooms.get(room_code)
            if not room:
                return False, "Room not found. Please verify the room code."
            if room['status'] != 'waiting':
                return False, "This room is no longer open for joining."
            
            p1 = room['players']['player_1']
            # Prevent player from playing against themselves in same browser/account
            if p1['sid'] == player_info['sid']:
                return False, "You cannot join your own room in the same session."
            if player_info.get('user_id') and p1.get('user_id') == player_info.get('user_id'):
                return False, "You cannot join a room against your own authenticated account."

            room['players']['player_2'] = {
                'sid': player_info['sid'],
                'user_id': player_info.get('user_id'),
                'name': player_info['name'],
                'avatar': player_info['name'][0].upper() if player_info['name'] else 'P',
                'is_ready': False,
                'connected': True,
                'score': 0,
                'total_time': 0.0,
                'answers': {}
            }
            room['status'] = 'ready_check'
            self.sid_to_room[player_info['sid']] = room_code
            return True, room

    def join_quick_match(self, player_info, num_questions=10):
        with self.lock:
            # Clean dead sessions from quick_queue
            self.quick_queue = [p for p in self.quick_queue if p['sid'] in self.sid_to_room or True]

            # Look for an eligible opponent in queue
            opponent = None
            for idx, queued_player in enumerate(self.quick_queue):
                if queued_player['sid'] == player_info['sid']:
                    continue
                if player_info.get('user_id') and queued_player.get('user_id') == player_info.get('user_id'):
                    continue
                opponent = self.quick_queue.pop(idx)
                break

            if opponent:
                # Match found! Form a room
                room_code = self._generate_room_code()
                db_questions = get_match_questions(count=num_questions, category='Mixed')
                questions_payload = []
                for q in db_questions:
                    questions_payload.append({
                        'id': q.id,
                        'text': q.question_text,
                        'option_a': q.option_a,
                        'option_b': q.option_b,
                        'option_c': q.option_c,
                        'option_d': q.option_d,
                        'correct': q.correct_option,
                        'explanation': q.explanation,
                        'category': q.category,
                        'difficulty': q.difficulty
                    })

                room = {
                    'room_code': room_code,
                    'mode': 'quick',
                    'status': 'ready_check',
                    'num_questions': len(questions_payload),
                    'category': 'Mixed',
                    'questions': questions_payload,
                    'current_question_index': 0,
                    'question_start_time': 0.0,
                    'match_start_time': 0.0,
                    'question_timeout_seconds': 20,
                    'players': {
                        'player_1': {
                            'sid': opponent['sid'],
                            'user_id': opponent.get('user_id'),
                            'name': opponent['name'],
                            'avatar': opponent['name'][0].upper() if opponent['name'] else 'P',
                            'is_ready': False,
                            'connected': True,
                            'score': 0,
                            'total_time': 0.0,
                            'answers': {}
                        },
                        'player_2': {
                            'sid': player_info['sid'],
                            'user_id': player_info.get('user_id'),
                            'name': player_info['name'],
                            'avatar': player_info['name'][0].upper() if player_info['name'] else 'P',
                            'is_ready': False,
                            'connected': True,
                            'score': 0,
                            'total_time': 0.0,
                            'answers': {}
                        }
                    },
                    'created_at': time.time()
                }

                self.rooms[room_code] = room
                self.sid_to_room[opponent['sid']] = room_code
                self.sid_to_room[player_info['sid']] = room_code
                return True, room_code, 'matched', room
            else:
                # Add to queue
                # Prevent duplicate entries for same sid
                self.quick_queue = [p for p in self.quick_queue if p['sid'] != player_info['sid']]
                self.quick_queue.append(player_info)
                return True, None, 'waiting', None

    def cancel_quick_match(self, sid):
        with self.lock:
            self.quick_queue = [p for p in self.quick_queue if p['sid'] != sid]
            return True

    def get_room_by_sid(self, sid):
        with self.lock:
            code = self.sid_to_room.get(sid)
            return self.rooms.get(code) if code else None

    def get_room(self, room_code):
        with self.lock:
            return self.rooms.get(room_code)

    def set_player_ready(self, room_code, sid):
        with self.lock:
            room = self.rooms.get(room_code)
            if not room:
                return False, False, None
            
            slot = None
            if room['players']['player_1'] and room['players']['player_1']['sid'] == sid:
                slot = 'player_1'
            elif room['players']['player_2'] and room['players']['player_2']['sid'] == sid:
                slot = 'player_2'
                
            if not slot:
                return False, False, None

            room['players'][slot]['is_ready'] = True
            
            p1_ready = room['players']['player_1'] and room['players']['player_1']['is_ready']
            p2_ready = room['players']['player_2'] and room['players']['player_2']['is_ready']
            all_ready = (p1_ready and p2_ready)
            
            if all_ready:
                room['status'] = 'countdown'

            return True, all_ready, slot

    def start_match(self, room_code):
        with self.lock:
            room = self.rooms.get(room_code)
            if not room:
                return None
            room['status'] = 'playing'
            now = time.time()
            room['match_start_time'] = now
            room['question_start_time'] = now
            room['current_question_index'] = 0
            
            first_q = self._sanitize_question(room['questions'][0], 0, room['num_questions'], room['question_timeout_seconds'])
            return first_q

    def _sanitize_question(self, q, index, total, timeout):
        """Prepares question payload for frontend without revealing the correct option."""
        return {
            'question_number': index + 1,
            'total_questions': total,
            'question_text': q['text'],
            'options': {
                'A': q['option_a'],
                'B': q['option_b'],
                'C': q['option_c'],
                'D': q['option_d']
            },
            'category': q['category'],
            'difficulty': q['difficulty'],
            'time_limit': timeout
        }

    def submit_player_answer(self, room_code, sid, question_index, selected_option):
        with self.lock:
            room = self.rooms.get(room_code)
            if not room or room['status'] != 'playing':
                return False, "Match is not in progress.", None

            if question_index != room['current_question_index']:
                return False, "Question is no longer active.", None

            slot = None
            if room['players']['player_1'] and room['players']['player_1']['sid'] == sid:
                slot = 'player_1'
                opp_slot = 'player_2'
            elif room['players']['player_2'] and room['players']['player_2']['sid'] == sid:
                slot = 'player_2'
                opp_slot = 'player_1'

            if not slot:
                return False, "Player not in room.", None

            player = room['players'][slot]
            if question_index in player['answers']:
                return False, "You have already answered this question.", None

            now = time.time()
            # Authoritative elapsed time for this question
            time_taken = min(room['question_timeout_seconds'], max(0.1, now - room['question_start_time']))
            
            current_q = room['questions'][question_index]
            is_correct = (selected_option == current_q['correct'])

            if is_correct:
                player['score'] += 1
            player['total_time'] += time_taken

            player['answers'][question_index] = {
                'selected': selected_option,
                'is_correct': is_correct,
                'time_taken': round(time_taken, 2)
            }

            # Check if both have answered current question
            opp = room['players'][opp_slot]
            both_answered = (opp and (question_index in opp['answers']))

            return True, {
                'slot': slot,
                'opp_slot': opp_slot,
                'is_correct': is_correct,
                'correct_option': current_q['correct'], # reveal after player answered
                'explanation': current_q['explanation'],
                'player_score': player['score'],
                'time_taken': round(time_taken, 2),
                'both_answered': both_answered
            }, room

    def advance_question_or_finish(self, room_code):
        with self.lock:
            room = self.rooms.get(room_code)
            if not room or room['status'] != 'playing':
                return None

            curr_idx = room['current_question_index']
            current_q = room['questions'][curr_idx]

            # Mark unanswered for any player who didn't submit
            for slot in ['player_1', 'player_2']:
                p = room['players'].get(slot)
                if p and curr_idx not in p['answers']:
                    p['answers'][curr_idx] = {
                        'selected': None,
                        'is_correct': False,
                        'time_taken': float(room['question_timeout_seconds'])
                    }
                    p['total_time'] += float(room['question_timeout_seconds'])

            next_idx = curr_idx + 1
            if next_idx < room['num_questions']:
                # Advance to next question
                room['current_question_index'] = next_idx
                now = time.time()
                room['question_start_time'] = now
                next_q = self._sanitize_question(room['questions'][next_idx], next_idx, room['num_questions'], room['question_timeout_seconds'])
                return {
                    'action': 'next_question',
                    'question': next_q
                }
            else:
                # Match complete!
                room['status'] = 'completed'
                p1 = room['players']['player_1']
                p2 = room['players']['player_2']
                
                # Determine winner
                winner_slot = determine_winner(
                    player1_correct=p1['score'],
                    player1_time=p1['total_time'],
                    player2_correct=p2['score'],
                    player2_time=p2['total_time']
                )
                room['winner_slot'] = winner_slot

                # Build review summary
                review = []
                for i, q in enumerate(room['questions']):
                    p1_ans = p1['answers'].get(i, {})
                    p2_ans = p2['answers'].get(i, {})
                    review.append({
                        'question_number': i + 1,
                        'question_text': q['text'],
                        'options': {
                            'A': q['option_a'],
                            'B': q['option_b'],
                            'C': q['option_c'],
                            'D': q['option_d']
                        },
                        'correct_option': q['correct'],
                        'explanation': q['explanation'],
                        'category': q['category'],
                        'player1': {
                            'selected': p1_ans.get('selected'),
                            'is_correct': p1_ans.get('is_correct', False),
                            'time_taken': p1_ans.get('time_taken', 0.0)
                        },
                        'player2': {
                            'selected': p2_ans.get('selected'),
                            'is_correct': p2_ans.get('is_correct', False),
                            'time_taken': p2_ans.get('time_taken', 0.0)
                        }
                    })
                room['review_summary'] = review

                # Save match to DB
                try:
                    record_completed_match(room)
                except Exception as e:
                    print("Error saving match to DB:", e)

                return {
                    'action': 'match_finished',
                    'winner_slot': winner_slot,
                    'player_1': {
                        'name': p1['name'],
                        'avatar': p1['avatar'],
                        'correct': p1['score'],
                        'total_time': round(p1['total_time'], 1),
                        'accuracy': round((p1['score'] / room['num_questions']) * 100, 1)
                    },
                    'player_2': {
                        'name': p2['name'],
                        'avatar': p2['avatar'],
                        'correct': p2['score'],
                        'total_time': round(p2['total_time'], 1),
                        'accuracy': round((p2['score'] / room['num_questions']) * 100, 1)
                    },
                    'total_questions': room['num_questions'],
                    'review': review
                }

    def handle_disconnect(self, sid):
        with self.lock:
            # Remove from quick queue if waiting
            self.quick_queue = [p for p in self.quick_queue if p['sid'] != sid]
            
            room_code = self.sid_to_room.get(sid)
            if not room_code:
                return None
                
            room = self.rooms.get(room_code)
            if not room:
                return None

            for slot in ['player_1', 'player_2']:
                p = room['players'].get(slot)
                if p and p['sid'] == sid:
                    p['connected'] = False
                    return {
                        'room_code': room_code,
                        'slot': slot,
                        'name': p['name'],
                        'status': room['status']
                    }
            return None

# Singleton instance
match_manager = QuizMatchManager()
