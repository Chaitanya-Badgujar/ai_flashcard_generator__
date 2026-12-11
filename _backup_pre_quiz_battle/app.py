import os
from flask import Flask, render_template
from config import Config
from extensions import db, bcrypt, login_manager

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Ensure instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)
    
    # Initialize Extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    
    # Register Blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.flashcards import flashcards_bp
    from routes.ranking import ranking_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(flashcards_bp)
    app.register_blueprint(ranking_bp)
    
    @app.route('/')
    def index():
        return render_template('index.html')
        
    def shuffle_items_filter(items):
        import random
        shuffled = list(items)
        random.shuffle(shuffled)
        if len(shuffled) > 1 and all(shuffled[i].correct_order_index == i + 1 for i in range(len(shuffled))):
            shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
        return shuffled
        
    app.jinja_env.filters['shuffle_items'] = shuffle_items_filter
        
    # Create DB tables & seed ranking challenges
    with app.app_context():
        db.create_all()
        from services.ranking_service import seed_ranking_challenges
        seed_ranking_challenges()
        
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
