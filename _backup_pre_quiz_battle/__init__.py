from flask import Blueprint

auth_bp = Blueprint('auth', __name__)
dashboard_bp = Blueprint('dashboard', __name__)
flashcards_bp = Blueprint('flashcards', __name__)
ranking_bp = Blueprint('ranking', __name__)

from . import auth, dashboard, flashcards, ranking
