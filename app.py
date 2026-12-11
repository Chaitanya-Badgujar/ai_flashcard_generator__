
import os
os.environ.setdefault('DISABLE_SQLALCHEMY_CEXT', '1')

from flask import Flask, render_template
from config import Config
from extensions import db, bcrypt, login_manager, socketio


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize Extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(app)

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.flashcards import flashcards_bp
    from routes.quiz import quiz_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(flashcards_bp)
    app.register_blueprint(quiz_bp)

    @app.route('/')
    def index():
        return render_template('index.html')

    # Create DB tables & seed quiz questions
    with app.app_context():
        db.create_all()
        from services.quiz_service import seed_quiz_questions
        seed_quiz_questions()

    return app


# Create Flask application for Render / Gunicorn
app = create_app()


if __name__ == '__main__':
    socketio.run(app, debug=True, allow_unsafe_werkzeug=True)
