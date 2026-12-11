import os
import json
import re
import PIL
import PIL.Image
import PIL.PngImagePlugin
import PIL.JpegImagePlugin
import google.generativeai as genai
from flask import current_app

from services.pdf_service import extract_pdf_content
from services.image_service import validate_image_bytes

class AIServiceError(Exception):
    """Structured exception representing an AI provider error with user-facing metadata."""
    def __init__(self, message: str, error_type: str = "ai_error", status_code: int = 500, retry_after: int = None, details: str = None, model: str = None):
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.status_code = status_code
        self.retry_after = retry_after
        self.details = details
        self.model = model

    def to_dict(self):
        payload = {
            'error': self.message,
            'error_type': self.error_type,
            'status_code': self.status_code
        }
        if self.retry_after is not None:
            payload['retry_after'] = self.retry_after
        if self.details:
            payload['details'] = self.details
        if self.model:
            payload['model'] = self.model
        return payload

def _get_configured_model():
    """Initializes and returns the configured Gemini GenerativeModel and its active model name."""
    api_key = current_app.config.get('GEMINI_API_KEY')
    model_name = current_app.config.get('GEMINI_MODEL') or 'gemini-3.5-flash-lite'
    
    if not api_key:
        raise AIServiceError(
            message="Gemini API Key is not configured. Please add your GEMINI_API_KEY to the .env file.",
            error_type="api_key_invalid",
            status_code=401,
            details="Open the .env file in the project root directory and set GEMINI_API_KEY=your_key_here",
            model=model_name
        )
        
    try:
        genai.configure(api_key=api_key)
        return genai.GenerativeModel(model_name), model_name
    except Exception as e:
        _handle_ai_exception(e, model_name)

def _clean_json_response(raw_text: str) -> str:
    """Removes markdown fences and extracts JSON payload."""
    text = raw_text.strip()
    if text.startswith('```json'):
        text = text[7:]
    elif text.startswith('```'):
        text = text[3:]
    if text.endswith('```'):
        text = text[:-3]
    return text.strip()

def _parse_and_validate_flashcards(response_text: str, default_topic: str = '') -> tuple[list[dict], str]:
    """
    Parses JSON from model response, handles dict vs list envelopes,
    checks for unreadable error messages, and validates card schema.
    """
    cleaned = _clean_json_response(response_text)
    
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Fallback regex search for JSON array or object
        match = re.search(r'\[\s*\{.*\}\s*\]', cleaned, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                raise ValueError("Failed to parse the AI response as valid JSON flashcards.")
        else:
            raise ValueError("Failed to parse the AI response. The response was not in a valid JSON format.")
            
    resolved_topic = default_topic
    
    # Check if model returned an error object (e.g. unreadable image or blurry document)
    if isinstance(data, dict):
        if 'error' in data:
            raise ValueError(data['error'])
        if 'topic' in data and not resolved_topic:
            resolved_topic = str(data['topic']).strip()
        if 'flashcards' in data and isinstance(data['flashcards'], list):
            cards_list = data['flashcards']
        else:
            cards_list = [data]
    elif isinstance(data, list):
        cards_list = data
    else:
        raise ValueError("AI returned an unrecognized response format.")
        
    if not cards_list or len(cards_list) == 0:
        raise ValueError("AI did not generate any flashcards from the provided material. The source content may be too short, empty, or unreadable.")
        
    validated_cards = []
    seen_questions = set()
    
    for item in cards_list:
        if not isinstance(item, dict):
            continue
        q = str(
            item.get('question')
            or item.get('Question')
            or item.get('front')
            or item.get('Front')
            or item.get('term')
            or item.get('prompt')
            or ''
        ).strip()
        a = str(
            item.get('answer')
            or item.get('Answer')
            or item.get('back')
            or item.get('Back')
            or item.get('definition')
            or item.get('explanation')
            or ''
        ).strip()
        diff = str(item.get('difficulty') or item.get('Difficulty') or 'Medium').strip().capitalize()
        if diff not in ['Easy', 'Medium', 'Hard']:
            diff = 'Medium'
            
        if not q or not a:
            continue
            
        # Deduplication
        norm_q = re.sub(r'[^\w\s]', '', q.lower()).strip()
        if norm_q in seen_questions:
            continue
        seen_questions.add(norm_q)
        
        card_obj = {
            'question': q,
            'answer': a,
            'difficulty': diff
        }
        if 'source' in item:
            card_obj['source'] = str(item['source']).strip()
            
        validated_cards.append(card_obj)
        
    if not validated_cards:
        raise ValueError("Could not extract valid question-and-answer pairs from the AI response.")
        
    return validated_cards, resolved_topic

def _handle_ai_exception(e: Exception, model_name: str = None):
    """
    Maps low-level API exceptions to structured, user-friendly AIServiceError.
    Differentiates between:
    - 429 Rate limit / Quota exhausted (with retry-after and reset hints)
    - 401 Missing or invalid API key
    - 404 Model not found or deprecated
    - 503 Service unavailable or timeout
    - 400 Invalid input / Unreadable document
    """
    if isinstance(e, AIServiceError):
        raise e
        
    error_str = str(e)
    error_lower = error_str.lower()
    
    # 1. Quota Exhausted / Rate Limit (HTTP 429)
    if 'resourceexhausted' in error_lower or 'quota' in error_lower or '429' in error_str or 'rate limit' in error_lower:
        retry_match = re.search(r'retry in\s+((?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?)', error_str, re.I)
        retry_seconds = None
        retry_human = None
        if retry_match:
            retry_human = retry_match.group(1).strip()
            hours = int(retry_match.group(2) or 0)
            mins = int(retry_match.group(3) or 0)
            secs = float(retry_match.group(4) or 0)
            retry_seconds = int(hours * 3600 + mins * 60 + secs)
            
        is_daily_limit = 'free_tier_requests' in error_lower or 'per day' in error_lower or 'limit: 20' in error_lower
        
        if is_daily_limit:
            msg = f"Gemini API Free Tier daily request limit reached for model '{model_name or 'configured'}'. The daily quota on this model has been exhausted."
            details = (
                f"Google Gemini Free Tier allows 20 requests per day for this model. "
                + (f"Quota resets in approximately {retry_human}. " if retry_human else "")
                + "To continue generating immediately, you can switch to 'gemini-3.5-flash-lite' in your .env file (which has separate free quota) or link a billing account in Google Cloud Console."
            )
        else:
            msg = "Gemini API rate limit exceeded. Too many requests were sent in a short period."
            details = (
                f"Please wait a moment before sending another request."
                + (f" Recommended wait time: {retry_human}." if retry_human else "")
            )
            
        raise AIServiceError(
            message=msg,
            error_type="rate_limit_exceeded",
            status_code=429,
            retry_after=retry_seconds,
            details=details,
            model=model_name
        )
        
    # 2. Invalid or Missing API Key (HTTP 401)
    elif 'api key not valid' in error_lower or 'api_key_invalid' in error_lower or 'unauthenticated' in error_lower or 'permissiondenied' in error_lower or 'unauthorized' in error_lower:
        raise AIServiceError(
            message="Invalid or unauthorized Gemini API Key.",
            error_type="api_key_invalid",
            status_code=401,
            details="Please check the GEMINI_API_KEY value in your .env file. Ensure your Google AI Studio key is active and unrestricted.",
            model=model_name
        )
        
    # 3. Model Not Found or Unsupported (HTTP 404)
    elif 'not found' in error_lower or 'is not supported' in error_lower or 'no longer available' in error_lower:
        raise AIServiceError(
            message=f"Configured Gemini model '{model_name or 'unknown'}' was not found or is no longer supported.",
            error_type="model_not_found",
            status_code=404,
            details="Please update the GEMINI_MODEL setting in your .env file to a supported model such as 'gemini-3.5-flash-lite'.",
            model=model_name
        )
        
    # 4. Service Unavailable / Network Timeout (HTTP 503)
    elif 'timeout' in error_lower or 'deadlineexceeded' in error_lower or '503' in error_str or 'serviceunavailable' in error_lower or 'connection' in error_lower:
        raise AIServiceError(
            message="Gemini API service is temporarily unavailable or timed out.",
            error_type="service_unavailable",
            status_code=503,
            retry_after=5,
            details="The request to Google's API server timed out. Please try your request again in a few moments.",
            model=model_name
        )
        
    # 5. Bad / Invalid Input (HTTP 400)
    elif isinstance(e, ValueError):
        raise AIServiceError(
            message=str(e),
            error_type="invalid_input",
            status_code=400,
            details="The provided input or file content could not be processed into flashcards.",
            model=model_name
        )
        
    # 6. General Provider Error (HTTP 500)
    else:
        raise AIServiceError(
            message=f"An unexpected error occurred during AI flashcard generation: {error_str}",
            error_type="ai_general_error",
            status_code=500,
            details="Check the backend server terminal logs for additional details.",
            model=model_name
        )


# 1. Text-based generation (Original feature preserved and extended)
def generate_flashcards_from_ai(text, topic, difficulty='Mixed', num_cards=5, question_type='Mixed'):
    """
    Generates flashcards from user-pasted text/notes.
    Preserves original signature and behavior.
    """
    model, model_name = _get_configured_model()
    
    prompt = f"""
    You are an expert AI tutor. Generate a set of {num_cards} distinct flashcards based on the following study material.
    Topic: {topic}
    Target Difficulty: {difficulty}
    Question Types: {question_type}
    
    Study Material:
    {text}
    
    Instructions:
    1. Only use the provided study material. Never invent facts not supported by the material.
    2. Generate {num_cards} distinct questions covering different concepts. Avoid duplicate or repetitive cards.
    3. Ensure questions are clear and concise.
    4. Provide correct, informative answers.
    5. Return the result STRICTLY as a JSON array of objects. Do not include markdown formatting like ```json. 
    Each object must have the following keys:
    - "question": The flashcard question.
    - "answer": The flashcard answer.
    - "difficulty": "Easy", "Medium", or "Hard".
    """
    
    try:
        response = model.generate_content(prompt)
        cards, _ = _parse_and_validate_flashcards(response.text, default_topic=topic)
        return cards
    except Exception as e:
        if isinstance(e, AIServiceError):
            raise
        if isinstance(e, ValueError):
            raise AIServiceError(str(e), error_type="invalid_input", status_code=400, model=model_name)
        _handle_ai_exception(e, model_name)


# 2. PDF Document Generation
def generate_flashcards_from_pdf(pdf_bytes: bytes, filename: str, topic: str = '', difficulty: str = 'Mixed', num_cards: int = 5):
    """
    Extracts content from a PDF document (text-based or scanned) and generates flashcards.
    Returns:
        dict: {
            'flashcards': list[dict],
            'topic': str,
            'source_text': str,
            'stats': dict
        }
    """
    model, model_name = _get_configured_model()
    pdf_info = extract_pdf_content(pdf_bytes, filename)
    
    is_scanned = pdf_info['is_scanned']
    page_count = pdf_info['page_count']
    extracted_text = pdf_info['text']
    
    if not is_scanned:
        # Text-based multi-page PDF processing
        prompt = f"""
        You are an expert AI tutor. Generate {num_cards} high-quality, distinct flashcards based on the following multi-page PDF document '{filename}'.
        {f'Topic / Focus: {topic}' if topic else 'Identify the overarching topic from the document title and content.'}
        Target Difficulty: {difficulty}
        Total Document Pages: {page_count}
        
        Document Extracted Content:
        {extracted_text}
        
        Strict Instructions:
        1. Ground all flashcards exclusively on the provided document content. Never fabricate facts or external knowledge.
        2. Distribute questions across the whole document (covering different pages and sections, not just page 1).
        3. Avoid duplicate or near-duplicate questions.
        4. Provide clear questions on the front and accurate, concise answers on the back.
        5. Return the result STRICTLY as a JSON object with:
           - "topic": The overall document subject/topic (use "{topic}" if specified, else infer from document).
           - "flashcards": Array of {num_cards} objects, each with "question", "answer", and "difficulty" ("Easy", "Medium", or "Hard").
        Do not wrap in markdown syntax.
        """
        try:
            response = model.generate_content(prompt)
            cards, resolved_topic = _parse_and_validate_flashcards(response.text, default_topic=topic or filename)
            
            # Source text snippet for saving deck
            preview_source = f"[Document: {filename} ({page_count} pages)]\n\n" + extracted_text[:3000]
            if len(extracted_text) > 3000:
                preview_source += "\n\n[...additional pages analyzed...]"
                
            return {
                'flashcards': cards,
                'topic': resolved_topic or topic or filename.rsplit('.', 1)[0],
                'source_text': preview_source,
                'stats': {
                    'page_count': page_count,
                    'is_scanned': False,
                    'char_count': pdf_info['char_count'],
                    'filename': filename
                }
            }
        except Exception as e:
            if isinstance(e, AIServiceError):
                raise
            if isinstance(e, ValueError):
                raise AIServiceError(str(e), error_type="invalid_input", status_code=400, model=model_name)
            _handle_ai_exception(e, model_name)
            
    else:
        # Scanned / Image-based PDF: send binary document to Gemini vision/OCR
        prompt = f"""
        You are an expert AI tutor with vision and OCR capabilities. The attached PDF document '{filename}' contains {page_count} scanned or image-based pages.
        {f'Specified Topic: {topic}' if topic else 'Infer the study topic directly from the scanned material.'}
        Target Difficulty: {difficulty}
        Requested Flashcards: {num_cards}
        
        Strict Instructions:
        1. Perform OCR and visual comprehension across the pages of this document. Read visible printed text, handwritten notes, formulas, diagrams, and definitions.
        2. If the document is blank, corrupted, completely illegible, or unrelated to study material, return JSON: {{"error": "The uploaded scanned PDF is blurry, blank, or illegible. Please provide a clearer document."}}
        3. Otherwise, generate {num_cards} distinct flashcards grounded strictly in the visible document content.
        4. Return strictly a JSON object:
           - "topic": Inferred or specified topic title.
           - "flashcards": Array of flashcard objects with "question", "answer", and "difficulty".
        """
        try:
            pdf_part = {'mime_type': 'application/pdf', 'data': pdf_bytes}
            response = model.generate_content([prompt, pdf_part])
            cards, resolved_topic = _parse_and_validate_flashcards(response.text, default_topic=topic or filename)
            
            return {
                'flashcards': cards,
                'topic': resolved_topic or topic or filename.rsplit('.', 1)[0],
                'source_text': f"[Scanned PDF Document: {filename} ({page_count} pages)]\nContent extracted using AI Vision OCR.",
                'stats': {
                    'page_count': page_count,
                    'is_scanned': True,
                    'char_count': 0,
                    'filename': filename
                }
            }
        except Exception as e:
            if isinstance(e, AIServiceError):
                raise
            if isinstance(e, ValueError):
                raise AIServiceError(str(e), error_type="invalid_input", status_code=400, model=model_name)
            _handle_ai_exception(e, model_name)


# 3. Image Understanding Generation
def generate_flashcards_from_image(image_bytes: bytes, filename: str, topic: str = '', difficulty: str = 'Mixed', num_cards: int = 5):
    """
    Analyzes an uploaded image (notes, textbook page, diagram, formula sheet) using Gemini vision
    and generates grounded flashcards.
    Returns:
        dict: {
            'flashcards': list[dict],
            'topic': str,
            'source_text': str,
            'stats': dict
        }
    """
    model, model_name = _get_configured_model()
    img_meta = validate_image_bytes(image_bytes, filename)
    mime_type = img_meta['mime_type']
    
    prompt = f"""
    You are an expert AI tutor with advanced vision and OCR capabilities. The attached image '{filename}' contains study notes, a textbook page, handwritten notes, a scientific formula sheet, or an educational diagram.
    {f'Topic / Focus: {topic}' if topic else 'Identify and infer the specific subject or topic directly from the visible image content.'}
    Target Difficulty: {difficulty}
    Requested Card Count: {num_cards}
    
    Strict Instructions:
    1. Read and transcribe all visible text, mathematical formulas, definitions, tables, and processes depicted in the image.
    2. If the image is blurry, corrupted, unreadable, completely blank, or does not contain educational or study content, return JSON: {{"error": "The uploaded image is blurry, unreadable, or does not contain readable study notes. Please upload a clearer image."}}
    3. Generate exactly {num_cards} distinct flashcards covering the key terms, definitions, relationships, and concepts visible in the image.
    4. Never invent or hallucinate information not visible in or reasonably inferred from the image.
    5. Return the result STRICTLY as a JSON object:
       - "topic": Inferred or specified topic title.
       - "flashcards": Array of {num_cards} objects, each with "question", "answer", and "difficulty" ("Easy", "Medium", or "Hard").
    Do not wrap in markdown syntax.
    """
    
    try:
        image_part = {'mime_type': mime_type, 'data': image_bytes}
        response = model.generate_content([prompt, image_part])
        cards, resolved_topic = _parse_and_validate_flashcards(response.text, default_topic=topic or filename)
        
        return {
            'flashcards': cards,
            'topic': resolved_topic or topic or filename.rsplit('.', 1)[0],
            'source_text': f"[Image Notes: {filename} ({img_meta['width']}x{img_meta['height']} {img_meta['format']})]\nContent analyzed via AI Vision.",
            'stats': {
                'dimensions': f"{img_meta['width']}x{img_meta['height']}",
                'format': img_meta['format'],
                'size_kb': round(img_meta['size_bytes'] / 1024, 1),
                'filename': filename
            }
        }
    except Exception as e:
        if isinstance(e, AIServiceError):
            raise
        if isinstance(e, ValueError):
            raise AIServiceError(str(e), error_type="invalid_input", status_code=400, model=model_name)
        _handle_ai_exception(e, model_name)
