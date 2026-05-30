# backend/api/middleware/error_handler.py
"""
Centralised Flask error handlers.

Registers handlers for 400, 404, 413, 415, 422, 500 so all errors
return consistent JSON rather than HTML pages.
"""

import logging
from flask import jsonify

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    """Attach all error handlers to the Flask app instance."""

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"success": False, "error": "Bad request.", "detail": str(e)}), 400

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"success": False, "error": "Method not allowed."}), 405

    @app.errorhandler(413)
    def file_too_large(e):
        return jsonify({
            "success": False,
            "error": "File too large. Check MAX_FILE_SIZE_MB in your .env.",
        }), 413

    @app.errorhandler(415)
    def unsupported_media(e):
        return jsonify({
            "success": False,
            "error": "Unsupported file type. Upload a PDF or DOCX.",
        }), 415

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({"success": False, "error": "Unprocessable content.", "detail": str(e)}), 422

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"Internal server error: {e}", exc_info=True)
        return jsonify({"success": False, "error": "Internal server error."}), 500