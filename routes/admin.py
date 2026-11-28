"""Admin dashboard routes. Fleshed out in Phase 4+."""
from flask import Blueprint

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
def dashboard():
    return "<p>Admin dashboard — coming in Phase 4+.</p>"