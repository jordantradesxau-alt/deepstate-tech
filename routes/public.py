"""Public-facing routes. Fleshed out in Phase 3."""
from flask import Blueprint

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    return "<h1>Deepstate Tech — Phase 0</h1><p>Public site coming in Phase 3.</p>"