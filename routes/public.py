"""Public-facing routes."""
import secrets
from datetime import datetime
from flask import Blueprint, render_template, abort, request, redirect, url_for, flash
from supabase_client import get_public_client, get_admin_client

public_bp = Blueprint("public", __name__)


def _client():
    return get_public_client()


def _generate_reference():
    """Short unique-ish reference like DS-2026-A3F9B2."""
    year = datetime.utcnow().year
    rand = secrets.token_hex(3).upper()
    return f"DS-{year}-{rand}"


@public_bp.route("/")
def index():
    return render_template("index.html")


@public_bp.route("/services")
def services():
    divisions = []
    client = _client()
    if client:
        try:
            div_resp = client.table("divisions").select(
                "id, name, slug, short_description, description, display_order"
            ).eq("is_active", True).order("display_order").execute()
            divisions = div_resp.data or []

            svc_resp = client.table("services").select(
                "id, division_id, name, slug, short_description, display_order"
            ).eq("is_active", True).order("display_order").execute()

            by_division = {}
            for svc in (svc_resp.data or []):
                by_division.setdefault(svc["division_id"], []).append(svc)

            for div in divisions:
                div["services"] = by_division.get(div["id"], [])
        except Exception as e:
            print(f"[services] Supabase error: {e}")

    return render_template("services.html", divisions=divisions)


@public_bp.route("/projects")
def projects():
    projects = []
    client = _client()
    if client:
        try:
            resp = client.table("projects").select(
                "id, title, slug, short_description, category, cover_image_path, live_url, demo_url, is_featured"
            ).eq("is_published", True).order("created_at", desc=True).execute()
            projects = resp.data or []
        except Exception as e:
            print(f"[projects] Supabase error: {e}")

    return render_template("projects.html", projects=projects)


@public_bp.route("/projects/<slug>")
def project_detail(slug):
    project = None
    client = _client()
    if client:
        try:
            resp = client.table("projects").select("*").eq(
                "slug", slug
            ).eq("is_published", True).execute()
            if resp.data:
                project = resp.data[0]
        except Exception as e:
            print(f"[project_detail] Supabase error: {e}")

    if not project:
        abort(404)

    return render_template("project_detail.html", project=project)


@public_bp.route("/about")
def about():
    return render_template("about.html")


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    divisions = []
    client = _client()
    if client:
        try:
            resp = client.table("divisions").select(
                "id, name, slug"
            ).eq("is_active", True).order("display_order").execute()
            divisions = resp.data or []
        except Exception as e:
            print(f"[contact] divisions error: {e}")

    if request.method == "POST":
        # Pull form data
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip()
        phone = (request.form.get("phone") or "").strip() or None
        business_name = (request.form.get("business_name") or "").strip() or None
        division_id = (request.form.get("division_id") or "").strip() or None
        budget_range = (request.form.get("budget_range") or "").strip() or None
        project_description = (request.form.get("project_description") or "").strip()

        # Validation
        errors = []
        if len(full_name) < 2:
            errors.append("Please provide your full name.")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Please provide a valid email address.")
        if not division_id:
            errors.append("Please select a service division.")
        if len(project_description) < 20:
            errors.append("Please describe your project in at least 20 characters.")

        if errors:
            for e in errors:
                flash(e, "error")
            return redirect(url_for("public.contact"))

        if not client:
            flash("Contact form is temporarily unavailable. Please email hello@deepstatetech.co.ke directly.", "error")
            return redirect(url_for("public.contact"))

        # Insert
                # Insert using admin client (service role) to bypass the PostgREST anon-insert bug
        try:
            admin_client = get_admin_client()
            if not admin_client:
                flash("Contact form is temporarily unavailable. Please email hello@deepstatetech.co.ke directly.", "error")
                return redirect(url_for("public.contact"))

            ref = _generate_reference()
            payload = {
                "reference_number": ref,
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "business_name": business_name,
                "division_id": division_id,
                "budget_range": budget_range,
                "project_description": project_description,
                "status": "new",
            }
            admin_client.table("contact_messages").insert(payload).execute()
            flash(f"Thanks {full_name.split()[0]} — your inquiry ({ref}) has been received. We'll be in touch within 1 business day.", "success")
            return redirect(url_for("public.contact"))
        except Exception as e:
            print(f"[contact] insert error: {e}")
            flash("Something went wrong submitting your message. Please try again or email us directly.", "error")
            return redirect(url_for("public.contact"))

    return render_template("contact.html", divisions=divisions)


@public_bp.route("/privacy")
def privacy():
    return render_template("privacy.html")


@public_bp.route("/terms")
def terms():
    return render_template("terms.html")