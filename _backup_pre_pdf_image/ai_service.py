import os
import json
import google.generativeai as genai
from flask import current_app

def generate_flashcards_from_ai(text, topic, difficulty='Mixed', num_cards=5, question_type='Mixed'):
    api_key = current_app.config.get('GEMINI_API_KEY')
    model_name = current_app.config.get('GEMINI_MODEL', 'gemini-3.5-flash')
    
    if not api_key:
        raise ValueError("Gemini API Key is not configured. Please add a valid API key to the .env file.")
        
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(model_name)
    except Exception as e:
         raise ValueError(f"Failed to initialize Gemini API: {str(e)}")
    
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
        # We use standard generate_content
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Try to parse the JSON
        if response_text.startswith('```json'):
            response_text = response_text[7:-3].strip()
        elif response_text.startswith('```'):
            response_text = response_text[3:-3].strip()
            
        flashcards = json.loads(response_text)
        
        if not isinstance(flashcards, list) or len(flashcards) == 0:
            raise ValueError("AI returned an invalid format or empty list.")
            
        return flashcards
        
    except json.JSONDecodeError:
        raise ValueError("Failed to parse the AI response. The response was not in a valid JSON format.")
    except Exception as e:
        error_msg = str(e).lower()
        if 'api key not valid' in error_msg or 'api_key' in error_msg or 'unauthorized' in error_msg:
            raise ValueError("Invalid Gemini API Key. Please verify your API key in the .env file.")
        elif 'quota' in error_msg or 'exhausted' in error_msg or 'rate limit' in error_msg or '429' in error_msg:
             raise ValueError("Gemini API Rate Limit Exceeded or Quota Exhausted. Please check your Google Cloud Console.")
        elif 'timeout' in error_msg or '503' in error_msg:
             raise ValueError("The request to Gemini API timed out or server is unavailable. Please try again.")
        raise ValueError(f"An unexpected error occurred during AI generation: {str(e)}")
