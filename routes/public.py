"""Public-facing routes."""
from flask import Blueprint, render_template, abort
from supabase_client import get_public_client

public_bp = Blueprint("public", __name__)


def _client():
    return get_public_client()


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

            # Group services under each division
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