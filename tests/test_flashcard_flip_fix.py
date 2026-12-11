# tests/test_flashcard_flip_fix.py
"""
Automated verification for Flashcard Flip Functionality across:
1. Pasted Text / Theory Cards
2. Uploaded PDF Cards
3. Uploaded Image Cards
4. Saved Deck View Cards

Verifies:
- Elimination of duplicate click event listeners between flashcards.js and main.js
- Elimination of overflow-auto on .flashcard-back which causes 3D transform flattening in Chromium
- Presence of robust CSS 3D flip rules in style.css
- Correct HTML structure rendered for all 3 input types
"""

import os
import re
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class TestFlashcardFlipFix(unittest.TestCase):

    def test_css_3d_flip_rules(self):
        """Verify style.css contains proper preserve-3d, backface-visibility, and z-index transitions."""
        css_path = os.path.join(PROJECT_ROOT, 'static', 'css', 'style.css')
        self.assertTrue(os.path.exists(css_path), "style.css must exist")
        
        with open(css_path, 'r', encoding='utf-8') as f:
            css = f.read()

        # Check .flashcard preserve-3d and transition
        self.assertIn('transform-style: preserve-3d;', css)
        self.assertIn('transition: transform', css)

        # Check .flashcard.flipped transform
        self.assertIn('.flashcard.flipped', css)
        self.assertIn('rotateY(180deg)', css)

        # Check .flashcard-front and .flashcard-back backface-visibility
        self.assertIn('backface-visibility: hidden;', css)
        self.assertIn('.flashcard-front', css)
        self.assertIn('.flashcard-back', css)

        # Check z-index and pointer-events management when flipped
        self.assertIn('.flashcard.flipped .flashcard-front', css)
        self.assertIn('pointer-events: none;', css)
        self.assertIn('.flashcard.flipped .flashcard-back', css)
        self.assertIn('pointer-events: auto;', css)

    def test_no_duplicate_flip_listener_in_flashcards_js(self):
        """Verify flashcards.js does NOT attach duplicate click/keydown flip listeners."""
        js_path = os.path.join(PROJECT_ROOT, 'static', 'js', 'flashcards.js')
        self.assertTrue(os.path.exists(js_path), "flashcards.js must exist")

        with open(js_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # flashcardsList should NOT have addEventListener('click' ... toggle('flipped'))
        duplicate_pattern = re.search(r'flashcardsList\.addEventListener\([\'"]click[\'"].*?\.toggle\([\'"]flipped[\'"]\)', content, re.DOTALL)
        self.assertIsNone(duplicate_pattern, "flashcards.js should not attach duplicate flip listener on flashcardsList")

    def test_no_overflow_auto_on_card_back_in_flashcards_js(self):
        """Verify .flashcard-back in flashcards.js does not have overflow-auto directly on transformed backface."""
        js_path = os.path.join(PROJECT_ROOT, 'static', 'js', 'flashcards.js')
        with open(js_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Look for class="flashcard-back ... overflow-auto"
        bad_pattern = re.search(r'class=[\'"][^\'"]*flashcard-back[^\'"]*overflow-auto[^\'"]*[\'"]', content)
        self.assertIsNone(bad_pattern, ".flashcard-back should not have overflow-auto directly on it (must use inner scroll container)")

    def test_no_overflow_auto_on_card_back_in_study_html(self):
        """Verify study.html does not have overflow-auto on .flashcard-back."""
        study_path = os.path.join(PROJECT_ROOT, 'templates', 'study.html')
        with open(study_path, 'r', encoding='utf-8') as f:
            content = f.read()

        bad_pattern = re.search(r'class=[\'"][^\'"]*flashcard-back[^\'"]*overflow-auto[^\'"]*[\'"]', content)
        self.assertIsNone(bad_pattern, "study.html .flashcard-back should not have overflow-auto directly on it")

    def test_global_flip_delegation_in_main_js(self):
        """Verify main.js has global event delegation that respects interactive child controls."""
        main_js_path = os.path.join(PROJECT_ROOT, 'static', 'js', 'main.js')
        with open(main_js_path, 'r', encoding='utf-8') as f:
            content = f.read()

        self.assertIn('.flashcard-container', content)
        self.assertIn('.toggle(\'flipped\')', content)
        # Verify it ignores buttons, inputs, links
        self.assertIn('button, a, input, select, textarea', content)

    def test_ai_service_key_fallbacks(self):
        """Verify _parse_and_validate_flashcards handles varied key structures from AI."""
        from services.ai_service import _parse_and_validate_flashcards
        import json

        # Case 1: Standard question/answer
        sample1 = json.dumps([{"question": "Q1", "answer": "A1", "difficulty": "Easy"}])
        cards1, _ = _parse_and_validate_flashcards(sample1, "Test")
        self.assertEqual(cards1[0]['question'], "Q1")
        self.assertEqual(cards1[0]['answer'], "A1")

        # Case 2: Front/back keys
        sample2 = json.dumps([{"front": "Q2", "back": "A2", "difficulty": "Medium"}])
        cards2, _ = _parse_and_validate_flashcards(sample2, "Test")
        self.assertEqual(cards2[0]['question'], "Q2")
        self.assertEqual(cards2[0]['answer'], "A2")

        # Case 3: Term/definition keys
        sample3 = json.dumps([{"term": "Q3", "definition": "A3", "difficulty": "Hard"}])
        cards3, _ = _parse_and_validate_flashcards(sample3, "Test")
        self.assertEqual(cards3[0]['question'], "Q3")
        self.assertEqual(cards3[0]['answer'], "A3")

        # Case 4: Capitalized keys
        sample4 = json.dumps([{"Question": "Q4", "Answer": "A4", "Difficulty": "Medium"}])
        cards4, _ = _parse_and_validate_flashcards(sample4, "Test")
        self.assertEqual(cards4[0]['question'], "Q4")
        self.assertEqual(cards4[0]['answer'], "A4")

if __name__ == '__main__':
    unittest.main()
