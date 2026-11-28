"""Internal API routes. Fleshed out later."""
from flask import Blueprint, jsonify

api_bp = Blueprint("api", __name__)


@api_bp.route("/ping")
def ping():
    return jsonify(pong=True)