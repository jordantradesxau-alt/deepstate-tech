"""Admin dashboard routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from routes.auth import login_required, _current_admin
from supabase_client import get_admin_client
import re
from datetime import datetime

admin_bp = Blueprint("admin", __name__)


def _count(table, filters=None):
    client = get_admin_client()
    if not client:
        return 0
    try:
        q = client.table(table).select("id", count="exact")
        if filters:
            for col, val in filters.items():
                q = q.eq(col, val)
        resp = q.execute()
        return resp.count or 0
    except Exception as e:
        print(f"[admin] count error on {table}: {e}")
        return 0


def _recent(table, order_col="created_at", limit=5):
    client = get_admin_client()
    if not client:
        return []
    try:
        resp = client.table(table).select("*").order(
            order_col, desc=True
        ).limit(limit).execute()
        return resp.data or []
    except Exception as e:
        print(f"[admin] recent error on {table}: {e}")
        return []


# ── Dashboard ─────────────────────────────────────────────
@admin_bp.route("/")
@login_required
def dashboard():
    admin = _current_admin()
    stats = {
        "projects_total": _count("projects"),
        "projects_published": _count("projects", {"is_published": True}),
        "services_total": _count("services"),
        "divisions_total": _count("divisions"),
        "divisions_active": _count("divisions", {"is_active": True}),
        "inquiries_total": _count("contact_messages"),
        "inquiries_new": _count("contact_messages", {"status": "new"}),
    }
    recent_inquiries = _recent("contact_messages", limit=5)
    recent_projects = _recent("projects", limit=5)
    return render_template(
        "admin/dashboard.html",
        admin=admin,
        stats=stats,
        recent_inquiries=recent_inquiries,
        recent_projects=recent_projects,
    )


# ── Projects list ─────────────────────────────────────────
@admin_bp.route("/projects")
@login_required
def projects():
    client = get_admin_client()
    rows = []
    if client:
        try:
            resp = client.table("projects").select(
                "id, title, slug, category, is_published, is_featured, created_at"
            ).order("created_at", desc=True).execute()
            rows = resp.data or []
        except Exception as e:
            print(f"[admin.projects] list error: {e}")
            flash("Could not load projects.", "error")
    return render_template("admin/projects.html", projects=rows)

# ── Projects form ─────────────────────────────────────────

PROJECT_CATEGORIES = [
    "Websites",
    "Business Systems",
    "Web Applications",
    "E-commerce",
    "Dashboards",
    "Automation",
    "Demonstrations",
]

PROJECT_TYPES = ["client", "demonstration", "concept"]


def _slugify(text):
    text = (text or "").lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-") or "project"


def _split_csv(value):
    """Turn 'a, b, c' into ['a', 'b', 'c'], filtering empties."""
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _form_payload(form):
    """Extract project fields from a submitted form."""
    title = (form.get("title") or "").strip()
    slug_input = (form.get("slug") or "").strip()
    slug = slug_input or _slugify(title)
    return {
        "title": title,
        "slug": slug,
        "short_description": (form.get("short_description") or "").strip(),
        "full_description": (form.get("full_description") or "").strip() or None,
        "problem_statement": (form.get("problem_statement") or "").strip() or None,
        "solution": (form.get("solution") or "").strip() or None,
        "features": _split_csv(form.get("features")),
        "category": (form.get("category") or "").strip(),
        "technologies": _split_csv(form.get("technologies")),
        "cover_image_path": (form.get("cover_image_path") or "").strip() or None,
        "live_url": (form.get("live_url") or "").strip() or None,
        "demo_url": (form.get("demo_url") or "").strip() or None,
        "github_url": (form.get("github_url") or "").strip() or None,
        "is_featured": form.get("is_featured") == "on",
        "is_published": form.get("is_published") == "on",
        "project_type": (form.get("project_type") or "client").strip(),
    }


def _validate_project(data):
    errors = []
    if not data["title"]:
        errors.append("Title is required.")
    if not data["slug"]:
        errors.append("Slug is required.")
    if not data["short_description"]:
        errors.append("Short description is required.")
    if not data["category"]:
        errors.append("Category is required.")
    if data["project_type"] not in PROJECT_TYPES:
        errors.append("Invalid project type.")
    return errors


def _slug_exists(slug, exclude_id=None):
    client = get_admin_client()
    if not client:
        return False
    try:
        q = client.table("projects").select("id").eq("slug", slug)
        if exclude_id:
            q = q.neq("id", exclude_id)
        resp = q.execute()
        return bool(resp.data)
    except Exception as e:
        print(f"[admin.slug_exists] {e}")
        return False


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
def project_new():
    client = get_admin_client()

    if request.method == "POST":
        data = _form_payload(request.form)
        errors = _validate_project(data)

        if not errors and _slug_exists(data["slug"]):
            errors.append(f"Slug '{data['slug']}' already exists. Choose a different one.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "admin/project_form.html",
                project=data,
                is_edit=False,
                categories=PROJECT_CATEGORIES,
                types=PROJECT_TYPES,
            )

        if not client:
            flash("Database unavailable.", "error")
            return render_template(
                "admin/project_form.html",
                project=data, is_edit=False,
                categories=PROJECT_CATEGORIES, types=PROJECT_TYPES,
            )

        try:
            client.table("projects").insert(data).execute()
            flash(f"Project '{data['title']}' created.", "success")
            return redirect(url_for("admin.projects"))
        except Exception as e:
            print(f"[admin.project_new] insert error: {e}")
            flash("Could not save project. Check the terminal for details.", "error")

    return render_template(
        "admin/project_form.html",
        project={},
        is_edit=False,
        categories=PROJECT_CATEGORIES,
        types=PROJECT_TYPES,
    )


@admin_bp.route("/projects/<project_id>/edit", methods=["GET", "POST"])
@login_required
def project_edit(project_id):
    client = get_admin_client()
    if not client:
        flash("Database unavailable.", "error")
        return redirect(url_for("admin.projects"))

    # Load existing
    try:
        resp = client.table("projects").select("*").eq("id", project_id).execute()
        if not resp.data:
            flash("Project not found.", "error")
            return redirect(url_for("admin.projects"))
        existing = resp.data[0]
    except Exception as e:
        print(f"[admin.project_edit] load error: {e}")
        flash("Could not load project.", "error")
        return redirect(url_for("admin.projects"))

    if request.method == "POST":
        data = _form_payload(request.form)
        errors = _validate_project(data)

        if not errors and _slug_exists(data["slug"], exclude_id=project_id):
            errors.append(f"Slug '{data['slug']}' already used by another project.")

        if errors:
            for e in errors:
                flash(e, "error")
            data["id"] = project_id
            return render_template(
                "admin/project_form.html",
                project=data, is_edit=True,
                categories=PROJECT_CATEGORIES, types=PROJECT_TYPES,
            )

        try:
            client.table("projects").update(data).eq("id", project_id).execute()
            flash(f"Project '{data['title']}' updated.", "success")
            return redirect(url_for("admin.projects"))
        except Exception as e:
            print(f"[admin.project_edit] update error: {e}")
            flash("Could not update project. Check the terminal.", "error")

    return render_template(
        "admin/project_form.html",
        project=existing,
        is_edit=True,
        categories=PROJECT_CATEGORIES,
        types=PROJECT_TYPES,
    )