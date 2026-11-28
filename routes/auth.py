"""Authentication routes. Fleshed out in Phase 4."""
from flask import Blueprint, jsonify

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/status")
def status():
    return jsonify(authenticated=False)