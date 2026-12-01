"""Admin authentication routes."""
from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    session, flash
)
from supabase_client import get_public_client, get_admin_client

auth_bp = Blueprint("auth", __name__)


def _find_admin_by_auth_id(auth_user_id):
    client = get_admin_client()
    if not client:
        return None
    try:
        resp = client.table("admin_users").select(
            "id, auth_user_id, display_name, email, is_active"
        ).eq("auth_user_id", auth_user_id).eq("is_active", True).execute()
        if resp.data:
            return resp.data[0]
    except Exception as e:
        print(f"[auth] admin lookup error: {e}")
    return None


def _current_admin():
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    client = get_admin_client()
    if not client:
        return None
    try:
        resp = client.table("admin_users").select(
            "id, display_name, email, is_active"
        ).eq("id", admin_id).eq("is_active", True).execute()
        if resp.data:
            return resp.data[0]
    except Exception as e:
        print(f"[auth] current admin error: {e}")
    return None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not _current_admin():
            session.pop("admin_id", None)
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if _current_admin():
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("admin/login.html")

        client = get_public_client()
        if not client:
            flash("Authentication service unavailable.", "error")
            return render_template("admin/login.html")

        try:
            auth_resp = client.auth.sign_in_with_password({
                "email": email,
                "password": password,
            })
            auth_user_id = auth_resp.user.id
        except Exception as e:
            print(f"[auth] login failure: {e}")
            flash("Invalid email or password.", "error")
            return render_template("admin/login.html")

        admin = _find_admin_by_auth_id(auth_user_id)
        if not admin:
            flash("Your account is not authorised for admin access.", "error")
            return render_template("admin/login.html")

        session.permanent = True
        session["admin_id"] = admin["id"]
        session["admin_name"] = admin["display_name"]

        next_url = request.args.get("next")
        if next_url and next_url.startswith("/admin"):
            return redirect(next_url)
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))