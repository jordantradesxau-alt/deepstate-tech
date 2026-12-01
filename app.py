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

    @app.route("/db-test")
    def db_test():
        from supabase_client import get_public_client
        client = get_public_client()
        if client is None:
            return jsonify(ok=False, error="Supabase client not configured"), 500
        try:
            resp = client.table("divisions").select("name, slug").order("display_order").execute()
            return jsonify(ok=True, count=len(resp.data), divisions=resp.data)
        except Exception as e:
            return jsonify(ok=False, error=str(e)), 500

    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template("404.html"), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)