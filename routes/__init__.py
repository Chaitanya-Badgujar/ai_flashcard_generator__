from flask import Blueprint

auth_bp = Blueprint('auth', __name__)
dashboard_bp = Blueprint('dashboard', __name__)
flashcards_bp = Blueprint('flashcards', __name__)
quiz_bp = Blueprint('quiz', __name__)

from . import auth, dashboard, flashcards, quiz
