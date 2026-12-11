# tests/test_gemini_error_handling.py
"""
Automated test suite verifying Gemini Error Handling and Quota Management:
1. Structured AIServiceError creation and dict serialization
2. Exception mapping for 429 (Quota/Rate Limit), 401 (Invalid Key), 404 (Model Not Found), 503 (Timeout)
3. API route response formatting and HTTP status codes
4. Active model verification (gemini-3.5-flash-lite)
5. Real live generation test
"""

import os
import unittest
from dotenv import load_dotenv

from app import create_app
from extensions import db
from models import User
from services.ai_service import (
    AIServiceError,
    _handle_ai_exception,
    _get_configured_model,
    generate_flashcards_from_ai
)

load_dotenv('.env')

class TestGeminiErrorHandling(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            test_user = User.query.filter_by(email='tester_err@smartcards.ai').first()
            if not test_user:
                test_user = User(
                    name='ErrTester',
                    email='tester_err@smartcards.ai',
                    password_hash='dummyhash'
                )
                db.session.add(test_user)
                db.session.commit()
            cls.user_id = test_user.id

    def login_client(self):
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(self.user_id)
            sess['_fresh'] = True

    # 1. AIServiceError Serialization
    def test_ai_service_error_serialization(self):
        err = AIServiceError(
            message="Rate limit exceeded",
            error_type="rate_limit_exceeded",
            status_code=429,
            retry_after=60,
            details="Please wait 60 seconds",
            model="gemini-3.5-flash-lite"
        )
        d = err.to_dict()
        self.assertEqual(d['error'], "Rate limit exceeded")
        self.assertEqual(d['error_type'], "rate_limit_exceeded")
        self.assertEqual(d['status_code'], 429)
        self.assertEqual(d['retry_after'], 60)
        self.assertEqual(d['details'], "Please wait 60 seconds")
        self.assertEqual(d['model'], "gemini-3.5-flash-lite")

    # 2. 429 Quota Exceeded Exception Mapping
    def test_handle_ai_exception_429_quota(self):
        raw_err = Exception(
            "429 You exceeded your current quota. Quota exceeded for metric: "
            "generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, "
            "model: gemini-3.6-flash. Please retry in 5h10m15s."
        )
        with self.assertRaises(AIServiceError) as ctx:
            _handle_ai_exception(raw_err, model_name="gemini-3.5-flash")
        
        e = ctx.exception
        self.assertEqual(e.status_code, 429)
        self.assertEqual(e.error_type, "rate_limit_exceeded")
        self.assertIn("Free Tier daily request limit reached", e.message)
        self.assertIn("gemini-3.5-flash", e.message)
        self.assertIn("gemini-3.5-flash-lite", e.details)
        self.assertIsNotNone(e.retry_after)
        self.assertGreater(e.retry_after, 0)

    # 3. 401 Invalid API Key Mapping
    def test_handle_ai_exception_401_invalid_key(self):
        raw_err = Exception("API key not valid. Please pass a valid API key.")
        with self.assertRaises(AIServiceError) as ctx:
            _handle_ai_exception(raw_err, model_name="gemini-3.5-flash-lite")

        e = ctx.exception
        self.assertEqual(e.status_code, 401)
        self.assertEqual(e.error_type, "api_key_invalid")
        self.assertIn("GEMINI_API_KEY", e.details)

    # 4. 404 Model Not Found Mapping
    def test_handle_ai_exception_404_model_not_found(self):
        raw_err = Exception("404 models/gemini-unknown-model is not found for API version v1beta")
        with self.assertRaises(AIServiceError) as ctx:
            _handle_ai_exception(raw_err, model_name="gemini-unknown-model")

        e = ctx.exception
        self.assertEqual(e.status_code, 404)
        self.assertEqual(e.error_type, "model_not_found")
        self.assertIn("gemini-unknown-model", e.message)

    # 5. 503 Timeout Mapping
    def test_handle_ai_exception_503_timeout(self):
        raw_err = Exception("DeadlineExceeded: 503 The request timed out")
        with self.assertRaises(AIServiceError) as ctx:
            _handle_ai_exception(raw_err, model_name="gemini-3.5-flash-lite")

        e = ctx.exception
        self.assertEqual(e.status_code, 503)
        self.assertEqual(e.error_type, "service_unavailable")

    # 6. Route Validation Status Codes (400 on empty input)
    def test_route_returns_structured_400_on_missing_input(self):
        self.login_client()
        resp = self.client.post('/api/generate', json={
            'topic': '',
            'text': ''
        })
        self.assertEqual(resp.status_code, 400)
        data = resp.get_json()
        self.assertEqual(data['error_type'], 'invalid_input')
        self.assertIn("Topic and study material are required", data['error'])

    # 7. Model Initialization uses gemini-3.5-flash-lite
    def test_configured_model_name(self):
        with self.app.app_context():
            model, model_name = _get_configured_model()
            self.assertEqual(model_name, "gemini-3.5-flash-lite")
            self.assertIsNotNone(model)

    # 8. Real Live API Request Generates Flashcards
    def test_live_flashcard_generation(self):
        with self.app.app_context():
            cards = generate_flashcards_from_ai(
                text="The speed of light in vacuum is approximately 299,792,458 meters per second. It is denoted by 'c'.",
                topic="Speed of Light",
                difficulty="Easy",
                num_cards=1
            )
            self.assertIsInstance(cards, list)
            self.assertGreaterEqual(len(cards), 1)
            card = cards[0]
            self.assertIn('question', card)
            self.assertIn('answer', card)
            print("  [Pass] Live generation confirmed on model 'gemini-3.5-flash-lite':", card['question'])

if __name__ == '__main__':
    unittest.main()
