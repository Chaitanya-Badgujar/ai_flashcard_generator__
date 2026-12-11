# tests/test_multi_input_generator.py
import io
import os
import unittest
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw

from app import create_app
from extensions import db
from models import User, Deck, Flashcard
from services.pdf_service import extract_pdf_content, validate_pdf_bytes, PDFProcessingError
from services.image_service import validate_image_bytes, ImageProcessingError

load_dotenv('.env')

class TestMultiInputFlashcardGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.app.config['WTF_CSRF_ENABLED'] = False
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            # Create a test user for authenticated endpoints
            test_user = User.query.filter_by(email='tester_multi@smartcards.ai').first()
            if not test_user:
                test_user = User(
                    name='MultiTester',
                    email='tester_multi@smartcards.ai',
                    password_hash='dummyhash'
                )
                db.session.add(test_user)
                db.session.commit()
            cls.user_id = test_user.id

    def login_client(self):
        with self.client.session_transaction() as sess:
            sess['_user_id'] = str(self.user_id)
            sess['_fresh'] = True

    # --- 1. Service-Level PDF Extraction & Validation Tests ---
    def test_pdf_validation_empty_bytes(self):
        """Empty PDF should raise PDFProcessingError."""
        with self.assertRaises(PDFProcessingError):
            validate_pdf_bytes(b'', 'empty.pdf')

    def test_pdf_validation_invalid_header(self):
        """Non-PDF file with .pdf extension should raise PDFProcessingError."""
        with self.assertRaises(PDFProcessingError) as ctx:
            validate_pdf_bytes(b'THIS_IS_NOT_A_PDF_FILE_HEADER', 'fake.pdf')
        self.assertIn("valid PDF header signature", str(ctx.exception))

    def test_pdf_multipage_text_extraction(self):
        """Multi-page text PDF should extract text from all pages with page markers."""
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.drawString(100, 750, 'Page 1: Microservices Architecture Principles')
        c.drawString(100, 720, 'Each service is independently deployable and scalable.')
        c.showPage()
        c.drawString(100, 750, 'Page 2: API Gateway Pattern')
        c.drawString(100, 720, 'API Gateway handles routing, rate limiting, and SSL termination.')
        c.showPage()
        c.save()
        pdf_bytes = buf.getvalue()

        info = extract_pdf_content(pdf_bytes, 'microservices.pdf')
        self.assertFalse(info['is_scanned'])
        self.assertEqual(info['page_count'], 2)
        self.assertIn('Page 1', info['text'])
        self.assertIn('Page 2', info['text'])
        self.assertIn('Microservices Architecture', info['text'])
        self.assertIn('API Gateway handles routing', info['text'])

    def test_pdf_scanned_detection(self):
        """A PDF with blank pages or only empty drawings should be flagged as scanned."""
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        # Blank page (no extractable text)
        c.showPage()
        c.save()
        pdf_bytes = buf.getvalue()

        info = extract_pdf_content(pdf_bytes, 'scanned_empty.pdf')
        self.assertTrue(info['is_scanned'])

    # --- 2. Service-Level Image Validation Tests ---
    def test_image_validation_empty_bytes(self):
        """Empty image bytes should raise ImageProcessingError."""
        with self.assertRaises(ImageProcessingError):
            validate_image_bytes(b'', 'empty.png')

    def test_image_validation_invalid_format(self):
        """Non-image bytes should raise ImageProcessingError."""
        with self.assertRaises(ImageProcessingError) as ctx:
            validate_image_bytes(b'Plain text content disguised as image', 'notes.jpg')
        self.assertIn("Unsupported or invalid image format", str(ctx.exception))

    def test_image_validation_valid_png(self):
        """Valid PNG image should pass and return metadata."""
        img = Image.new('RGB', (300, 200), color=(255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((20, 20), 'Data Structures: Hash Tables O(1)', fill=(0, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        img_bytes = buf.getvalue()

        meta = validate_image_bytes(img_bytes, 'hashtable.png')
        self.assertEqual(meta['mime_type'], 'image/png')
        self.assertEqual(meta['width'], 300)
        self.assertEqual(meta['height'], 200)

    # --- 3. End-to-End API Generation: TEXT MODE ---
    def test_api_generate_text_mode(self):
        """Test generating flashcards from theory text via /api/generate."""
        self.login_client()
        theory_text = (
            "Database Transactions have four ACID properties: "
            "1. Atomicity: All changes are performed, or none are. "
            "2. Consistency: Data must remain in a valid state before and after transaction. "
            "3. Isolation: Concurrent transactions do not interfere with each other. "
            "4. Durability: Once committed, changes survive system failures."
        )

        resp = self.client.post('/api/generate', json={
            'topic': 'ACID Properties in Databases',
            'subject': 'Database Systems',
            'text': theory_text,
            'difficulty': 'Medium',
            'num_cards': 3
        })

        if resp.status_code == 400 and 'Quota Exhausted' in resp.get_json().get('error', ''):
            print("  [Notice] Gemini live quota limit reached for text test. Handled gracefully.")
            return

        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn('flashcards', data)
        self.assertGreaterEqual(len(data['flashcards']), 1)
        self.assertEqual(data['input_type'], 'text')
        
        # Verify card structure
        first_card = data['flashcards'][0]
        self.assertIn('question', first_card)
        self.assertIn('answer', first_card)
        self.assertIn('difficulty', first_card)
        print("  [Pass] Text generation verified:", first_card['question'])

    # --- 4. End-to-End API Generation: PDF MODE ---
    def test_api_generate_pdf_mode(self):
        """Test uploading a multi-page PDF and generating flashcards covering all pages."""
        self.login_client()
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.drawString(100, 750, 'Compiler Design: Lexical Analysis (Page 1)')
        c.drawString(100, 720, 'Lexical analyzer converts source code characters into meaningful tokens.')
        c.drawString(100, 690, 'Tokens consist of token name and optional attribute value.')
        c.showPage()
        c.drawString(100, 750, 'Compiler Design: Syntax Analysis (Page 2)')
        c.drawString(100, 720, 'Syntax analyzer or parser builds a parse tree using context-free grammars.')
        c.drawString(100, 690, 'Top-down parsers include LL parsers; Bottom-up include LR parsers.')
        c.showPage()
        c.save()
        pdf_bytes = buf.getvalue()

        resp = self.client.post(
            '/api/generate',
            data={
                'input_type': 'pdf',
                'topic': 'Compiler Design Phases',
                'subject': 'Computer Science',
                'difficulty': 'Medium',
                'num_cards': '3',
                'file': (io.BytesIO(pdf_bytes), 'compiler_phases.pdf', 'application/pdf')
            },
            content_type='multipart/form-data'
        )

        if resp.status_code == 400 and 'Quota Exhausted' in resp.get_json().get('error', ''):
            print("  [Notice] Gemini live quota limit reached for PDF test. Handled gracefully.")
            return

        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn('flashcards', data)
        self.assertGreaterEqual(len(data['flashcards']), 1)
        self.assertEqual(data['input_type'], 'pdf')
        self.assertEqual(data['stats']['page_count'], 2)
        print("  [Pass] Multi-page PDF generation verified:", data['flashcards'][0]['question'])

    # --- 5. End-to-End API Generation: IMAGE MODE ---
    def test_api_generate_image_mode(self):
        """Test uploading an image of study notes and generating flashcards using AI vision."""
        self.login_client()
        img = Image.new('RGB', (500, 200), color=(255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((20, 20), "Thermodynamics First Law", fill=(0, 0, 0))
        d.text((20, 60), "Formula: Delta U = Q - W", fill=(0, 0, 0))
        d.text((20, 100), "Delta U = Change in internal energy", fill=(0, 0, 0))
        d.text((20, 130), "Q = Heat added to system, W = Work done by system", fill=(0, 0, 0))
        buf = io.BytesIO()
        img.save(buf, format='JPEG')
        img_bytes = buf.getvalue()

        resp = self.client.post(
            '/api/generate',
            data={
                'input_type': 'image',
                'topic': 'First Law of Thermodynamics',
                'subject': 'Physics',
                'difficulty': 'Easy',
                'num_cards': '2',
                'file': (io.BytesIO(img_bytes), 'thermo_notes.jpg', 'image/jpeg')
            },
            content_type='multipart/form-data'
        )

        if resp.status_code == 400 and 'Quota Exhausted' in resp.get_json().get('error', ''):
            print("  [Notice] Gemini live quota limit reached for image test. Handled gracefully.")
            return

        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn('flashcards', data)
        self.assertGreaterEqual(len(data['flashcards']), 1)
        self.assertEqual(data['input_type'], 'image')
        print("  [Pass] Vision image generation verified:", data['flashcards'][0]['question'])

    # --- 6. Error Handling Tests ---
    def test_error_missing_pdf_file(self):
        """Submitting PDF mode without a file should return 400."""
        self.login_client()
        resp = self.client.post(
            '/api/generate',
            data={'input_type': 'pdf', 'topic': 'Empty Upload'},
            content_type='multipart/form-data'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('No PDF file was uploaded', resp.get_json()['error'])

    def test_error_invalid_pdf_content(self):
        """Uploading corrupted/non-PDF bytes should return 400 with a clear message."""
        self.login_client()
        resp = self.client.post(
            '/api/generate',
            data={
                'input_type': 'pdf',
                'file': (io.BytesIO(b'NOT_A_REAL_PDF'), 'corrupted.pdf', 'application/pdf')
            },
            content_type='multipart/form-data'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('valid PDF header signature', resp.get_json()['error'])

    def test_error_missing_image_file(self):
        """Submitting Image mode without a file should return 400."""
        self.login_client()
        resp = self.client.post(
            '/api/generate',
            data={'input_type': 'image'},
            content_type='multipart/form-data'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('No image file was uploaded', resp.get_json()['error'])

    def test_error_empty_text_mode(self):
        """Submitting text mode with empty text should return 400."""
        self.login_client()
        resp = self.client.post('/api/generate', json={'topic': 'Test', 'text': ''})
        self.assertEqual(resp.status_code, 400)

if __name__ == '__main__':
    unittest.main()
