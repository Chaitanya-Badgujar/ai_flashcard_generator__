import unittest
import os
import sys

# Ensure project root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from extensions import db
from models import User, QuizQuestion, QuizMatch, UserQuizStats
from services.quiz_service import determine_winner, seed_quiz_questions, get_match_questions
from services.quiz_match_manager import QuizMatchManager

class TestQuizBattle(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        self.app_context.pop()

    def test_winner_determination_primary_rule(self):
        """
        Example 1 from requirements:
        Player A: 8 correct, 95 seconds
        Player B: 7 correct, 75 seconds
        Winner: Player A (8 correct beats 7 correct, even though Player B was faster).
        """
        winner = determine_winner(
            player1_correct=8, player1_time=95.0,
            player2_correct=7, player2_time=75.0
        )
        self.assertEqual(winner, 'player_1')

    def test_winner_determination_tiebreaker(self):
        """
        Example 2 from requirements:
        Player A: 8 correct, 90 seconds
        Player B: 8 correct, 82 seconds
        Winner: Player B (Both have 8 correct, but Player B took less time).
        """
        winner = determine_winner(
            player1_correct=8, player1_time=90.0,
            player2_correct=8, player2_time=82.0
        )
        self.assertEqual(winner, 'player_2')

    def test_winner_determination_draw(self):
        """
        Example 3 from requirements:
        Player A: 6 correct, 80 seconds
        Player B: 6 correct, 80 seconds
        Result: Draw (both score and time are equal within precision).
        """
        winner = determine_winner(
            player1_correct=6, player1_time=80.0,
            player2_correct=6, player2_time=80.0
        )
        self.assertEqual(winner, 'draw')

    def test_question_bank_seeded(self):
        """Verify the question bank is populated with valid options and correct answers."""
        seed_quiz_questions()
        questions = QuizQuestion.query.all()
        self.assertGreaterEqual(len(questions), 35)
        for q in questions:
            self.assertIn(q.correct_option, ['A', 'B', 'C', 'D'])
            self.assertTrue(len(q.option_a) > 0)
            self.assertTrue(len(q.option_b) > 0)
            self.assertTrue(len(q.option_c) > 0)
            self.assertTrue(len(q.option_d) > 0)

    def test_match_manager_private_room(self):
        """Verify private room creation, room code generation, and opponent joining."""
        manager = QuizMatchManager()
        host = {'sid': 'sid_host_1', 'user_id': 101, 'name': 'Host Alice'}
        code = manager.create_private_room(host, num_questions=5)
        self.assertTrue(code.startswith("BATTLE-"))

        # Cannot join own room
        success_self, msg = manager.join_private_room(code, host)
        self.assertFalse(success_self)

        # Second player joins successfully
        guest = {'sid': 'sid_guest_2', 'user_id': 102, 'name': 'Guest Bob'}
        success_guest, room = manager.join_private_room(code, guest)
        self.assertTrue(success_guest)
        self.assertEqual(room['status'], 'ready_check')

    def test_match_manager_quick_match(self):
        """Verify quick match queue matches two distinct online players."""
        manager = QuizMatchManager()
        p1 = {'sid': 'sid_qm_1', 'user_id': 201, 'name': 'Player One'}
        p2 = {'sid': 'sid_qm_2', 'user_id': 202, 'name': 'Player Two'}

        # P1 enters queue
        success1, code1, status1, _ = manager.join_quick_match(p1)
        self.assertTrue(success1)
        self.assertEqual(status1, 'waiting')

        # P2 enters queue -> matches with P1!
        success2, code2, status2, room = manager.join_quick_match(p2)
        self.assertTrue(success2)
        self.assertEqual(status2, 'matched')
        self.assertIsNotNone(code2)
        self.assertEqual(room['players']['player_1']['sid'], 'sid_qm_1')
        self.assertEqual(room['players']['player_2']['sid'], 'sid_qm_2')

    def test_routes_regression(self):
        """Verify all original application routes and new /quiz route return 200 OK."""
        routes = ['/', '/login', '/register', '/quiz']
        for r in routes:
            resp = self.client.get(r)
            self.assertEqual(resp.status_code, 200, f"Route {r} failed with {resp.status_code}")

if __name__ == '__main__':
    unittest.main()
