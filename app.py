"""
Deepstate Tech — Flask application factory.
Gunicorn entry point: `gunicorn app:app`.
"""
import os
from flask import Flask, jsonify
from config import get_config


def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(get_config())

    if not app.config.get("SECRET_KEY"):
        if os.environ.get("FLASK_ENV") == "production":
            raise RuntimeError("SECRET_KEY is required in production.")
        app.config["SECRET_KEY"] = "dev-only-insecure-key"

    # Blueprints
    from routes.public import public_bp
    from routes.admin import admin_bp
    from routes.auth import auth_bp
    from routes.api import api_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.route("/healthz")
    def healthz():
        return jsonify(status="ok", phase=0, company="Deepstate Tech")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)