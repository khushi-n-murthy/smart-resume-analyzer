import os
import logging
from flask import Flask
from flask_cors import CORS

from config import Config
from api.routes import candidate_bp, recruiter_bp, ai_bp
from api.middleware.error_handler import register_error_handlers

# Logging 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    """Application factory — creates and configures the Flask app."""
    app = Flask(__name__)

    # Config 
    app.config["SECRET_KEY"]      = Config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_FILE_SIZE_MB * 1024 * 1024

    # CORS 
    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGIN}})

    # Upload folder 
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    # Blueprints
    app.register_blueprint(candidate_bp)
    app.register_blueprint(recruiter_bp)
    app.register_blueprint(ai_bp)

    # Error handlers
    register_error_handlers(app)

    # CORS fallback for local file:// frontend testing 
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        return response

    logger.info("Smart Resume Analyzer backend started.")
    logger.info(f"CORS origin: {Config.CORS_ORIGIN}")
    logger.info(f"Max upload size: {Config.MAX_FILE_SIZE_MB} MB")

    return app


app = create_app()

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=5000, debug=debug_mode)