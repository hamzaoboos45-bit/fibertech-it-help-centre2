import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(
    os.path.join(BASE_DIR, ".env"),
    override=True
)

from flask import Flask, jsonify, request

from .config import Config
from .extensions import db, migrate
from .routes import api
from . import models
from .seed.seed_data import seed

def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(api)

    # =========================================================
    # CORS
    # =========================================================

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin")

        allowed_origins = {
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://169.254.154.117:3000",
            "https://fibertech-it-help-centre.vercel.app",
            "https://fibertech-it-help-centre-frontend-f.vercel.app",
            "https://fibertech-it-help-centre-frontend.vercel.app",
        }

        is_vercel_preview = (
            origin is not None
            and origin.startswith(
                "https://fibertech-it-help-centre-frontend-"
            )
            and origin.endswith(".vercel.app")
        )

        if origin in allowed_origins or is_vercel_preview:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Headers"] = (
                "Content-Type, Accept, Authorization"
            )
            response.headers["Access-Control-Allow-Methods"] = (
                "GET, POST, PATCH, DELETE, OPTIONS"
            )

        return response

    # =========================================================
    # API ERROR HANDLERS
    # =========================================================

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "error": "Bad request"
        }), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Resource not found"
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "error": "Method not allowed"
        }), 405

    @app.errorhandler(409)
    def conflict(error):
        return jsonify({
            "error": "Conflict"
        }), 409

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            "error": "Internal server error"
        }), 500

    # =========================================================
    # SEED COMMAND
    # =========================================================

    @app.cli.command("seed")
    def seed_command():
        seed()

    return app