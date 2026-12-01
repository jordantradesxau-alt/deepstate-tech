"""Admin dashboard routes."""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from routes.auth import login_required, _current_admin
from supabase_client import get_admin_client

admin_bp = Blueprint("admin", __name__)


# ── Helpers ───────────────────────────────────────────────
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


def _slugify(text):
    text = (text or "").lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-") or "item"


def _split_csv(value):
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _slug_exists(table, slug, exclude_id=None):
    client = get_admin_client()
    if not client:
        return False
    try:
        q = client.table(table).select("id").eq("slug", slug)
        if exclude_id:
            q = q.neq("id", exclude_id)
        return bool(q.execute().data)
    except Exception as e:
        print(f"[admin.slug_exists.{table}] {e}")
        return False


def _get_by_id(table, row_id):
    client = get_admin_client()
    if not client:
        return None
    try:
        resp = client.table(table).select("*").eq("id", row_id).execute()
        return resp.data[0] if resp.data else None
    except Exception as e:
        print(f"[admin.get_by_id.{table}] {e}")
        return None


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
    return render_template(
        "admin/dashboard.html",
        admin=admin,
        stats=stats,
        recent_inquiries=_recent("contact_messages", limit=5),
        recent_projects=_recent("projects", limit=5),
    )


# ═══════════════════════════════════════════════════════════
# PROJECTS
# ═══════════════════════════════════════════════════════════
PROJECT_CATEGORIES = [
    "Websites", "Business Systems", "Web Applications",
    "E-commerce", "Dashboards", "Automation", "Demonstrations",
]
PROJECT_TYPES = ["client", "demonstration", "concept"]


def _project_payload(form):
    title = (form.get("title") or "").strip()
    slug = (form.get("slug") or "").strip() or _slugify(title)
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


@admin_bp.route("/projects")
@login_required
def projects():
    client = get_admin_client()
    rows = []
    if client:
        try:
            rows = (client.table("projects").select(
                "id, title, slug, category, is_published, is_featured, created_at"
            ).order("created_at", desc=True).execute().data) or []
        except Exception as e:
            print(f"[admin.projects] {e}")
            flash("Could not load projects.", "error")
    return render_template("admin/projects.html", projects=rows)


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
def project_new():
    client = get_admin_client()
    if request.method == "POST":
        data = _project_payload(request.form)
        errors = []
        if not data["title"]:
            errors.append("Title is required.")
        if not data["short_description"]:
            errors.append("Short description is required.")
        if not data["category"]:
            errors.append("Category is required.")
        if not errors and _slug_exists("projects", data["slug"]):
            errors.append(f"Slug '{data['slug']}' already exists.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "admin/project_form.html",
                project=data, is_edit=False,
                categories=PROJECT_CATEGORIES, types=PROJECT_TYPES,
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
            print(f"[admin.project_new] {e}")
            flash("Could not save project.", "error")
    return render_template(
        "admin/project_form.html",
        project={}, is_edit=False,
        categories=PROJECT_CATEGORIES, types=PROJECT_TYPES,
    )


@admin_bp.route("/projects/<project_id>/edit", methods=["GET", "POST"])
@login_required
def project_edit(project_id):
    client = get_admin_client()
    existing = _get_by_id("projects", project_id)
    if not existing:
        flash("Project not found.", "error")
        return redirect(url_for("admin.projects"))
    if request.method == "POST":
        data = _project_payload(request.form)
        errors = []
        if not data["title"]:
            errors.append("Title is required.")
        if not data["short_description"]:
            errors.append("Short description is required.")
        if not data["category"]:
            errors.append("Category is required.")
        if not errors and _slug_exists("projects", data["slug"], exclude_id=project_id):
            errors.append(f"Slug '{data['slug']}' already used.")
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
            print(f"[admin.project_edit] {e}")
            flash("Could not update project.", "error")
    return render_template(
        "admin/project_form.html",
        project=existing, is_edit=True,
        categories=PROJECT_CATEGORIES, types=PROJECT_TYPES,
    )


@admin_bp.route("/projects/<project_id>/delete", methods=["POST"])
@login_required
def project_delete(project_id):
    client = get_admin_client()
    try:
        client.table("projects").delete().eq("id", project_id).execute()
        flash("Project deleted.", "success")
    except Exception as e:
        print(f"[admin.project_delete] {e}")
        flash("Could not delete project.", "error")
    return redirect(url_for("admin.projects"))


# ═══════════════════════════════════════════════════════════
# DIVISIONS
# ═══════════════════════════════════════════════════════════
@admin_bp.route("/divisions")
@login_required
def divisions():
    client = get_admin_client()
    rows = []
    if client:
        try:
            rows = (client.table("divisions").select("*").order(
                "display_order"
            ).execute().data) or []
        except Exception as e:
            print(f"[admin.divisions] {e}")
            flash("Could not load divisions.", "error")
    return render_template("admin/divisions.html", divisions=rows)


@admin_bp.route("/divisions/new", methods=["GET", "POST"])
@login_required
def division_new():
    client = get_admin_client()
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        slug = (request.form.get("slug") or "").strip() or _slugify(name)
        data = {
            "name": name,
            "slug": slug,
            "short_description": (request.form.get("short_description") or "").strip(),
            "description": (request.form.get("description") or "").strip(),
            "icon": (request.form.get("icon") or "").strip() or None,
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "display_order": int(request.form.get("display_order") or 0),
            "is_active": request.form.get("is_active") == "on",
        }
        errors = []
        if not name:
            errors.append("Name is required.")
        if not data["short_description"]:
            errors.append("Short description is required.")
        if not errors and _slug_exists("divisions", slug):
            errors.append(f"Slug '{slug}' already exists.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("admin/division_form.html", division=data, is_edit=False)
        try:
            client.table("divisions").insert(data).execute()
            flash(f"Division '{name}' created.", "success")
            return redirect(url_for("admin.divisions"))
        except Exception as e:
            print(f"[admin.division_new] {e}")
            flash("Could not save division.", "error")
    return render_template("admin/division_form.html", division={}, is_edit=False)


@admin_bp.route("/divisions/<division_id>/edit", methods=["GET", "POST"])
@login_required
def division_edit(division_id):
    client = get_admin_client()
    existing = _get_by_id("divisions", division_id)
    if not existing:
        flash("Division not found.", "error")
        return redirect(url_for("admin.divisions"))
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        slug = (request.form.get("slug") or "").strip() or _slugify(name)
        data = {
            "name": name,
            "slug": slug,
            "short_description": (request.form.get("short_description") or "").strip(),
            "description": (request.form.get("description") or "").strip(),
            "icon": (request.form.get("icon") or "").strip() or None,
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "display_order": int(request.form.get("display_order") or 0),
            "is_active": request.form.get("is_active") == "on",
        }
        errors = []
        if not name:
            errors.append("Name is required.")
        if not errors and _slug_exists("divisions", slug, exclude_id=division_id):
            errors.append(f"Slug '{slug}' already used.")
        if errors:
            for e in errors:
                flash(e, "error")
            data["id"] = division_id
            return render_template("admin/division_form.html", division=data, is_edit=True)
        try:
            client.table("divisions").update(data).eq("id", division_id).execute()
            flash(f"Division '{name}' updated.", "success")
            return redirect(url_for("admin.divisions"))
        except Exception as e:
            print(f"[admin.division_edit] {e}")
            flash("Could not update division.", "error")
    return render_template("admin/division_form.html", division=existing, is_edit=True)


@admin_bp.route("/divisions/<division_id>/delete", methods=["POST"])
@login_required
def division_delete(division_id):
    try:
        get_admin_client().table("divisions").delete().eq("id", division_id).execute()
        flash("Division deleted.", "success")
    except Exception as e:
        print(f"[admin.division_delete] {e}")
        flash("Could not delete division (it may have services attached).", "error")
    return redirect(url_for("admin.divisions"))


# ═══════════════════════════════════════════════════════════
# SERVICES
# ═══════════════════════════════════════════════════════════
@admin_bp.route("/services")
@login_required
def services():
    client = get_admin_client()
    rows = []
    divs = []
    if client:
        try:
            rows = (client.table("services").select(
                "id, name, slug, short_description, division_id, display_order, is_active"
            ).order("display_order").execute().data) or []
            divs = (client.table("divisions").select("id, name").order("display_order").execute().data) or []
        except Exception as e:
            print(f"[admin.services] {e}")
            flash("Could not load services.", "error")
    div_map = {d["id"]: d["name"] for d in divs}
    return render_template("admin/services.html", services=rows, division_map=div_map)


@admin_bp.route("/services/new", methods=["GET", "POST"])
@login_required
def service_new():
    client = get_admin_client()
    divs = (client.table("divisions").select("id, name").order("display_order").execute().data) or [] if client else []

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        slug = (request.form.get("slug") or "").strip() or _slugify(name)
        data = {
            "name": name,
            "slug": slug,
            "division_id": (request.form.get("division_id") or "").strip(),
            "short_description": (request.form.get("short_description") or "").strip(),
            "description": (request.form.get("description") or "").strip() or None,
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "display_order": int(request.form.get("display_order") or 0),
            "is_active": request.form.get("is_active") == "on",
        }
        errors = []
        if not name:
            errors.append("Name is required.")
        if not data["division_id"]:
            errors.append("Division is required.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("admin/service_form.html", service=data, divisions=divs, is_edit=False)
        try:
            client.table("services").insert(data).execute()
            flash(f"Service '{name}' created.", "success")
            return redirect(url_for("admin.services"))
        except Exception as e:
            print(f"[admin.service_new] {e}")
            flash("Could not save service (duplicate slug in this division?).", "error")
    return render_template("admin/service_form.html", service={}, divisions=divs, is_edit=False)


@admin_bp.route("/services/<service_id>/edit", methods=["GET", "POST"])
@login_required
def service_edit(service_id):
    client = get_admin_client()
    existing = _get_by_id("services", service_id)
    if not existing:
        flash("Service not found.", "error")
        return redirect(url_for("admin.services"))
    divs = (client.table("divisions").select("id, name").order("display_order").execute().data) or [] if client else []

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        slug = (request.form.get("slug") or "").strip() or _slugify(name)
        data = {
            "name": name,
            "slug": slug,
            "division_id": (request.form.get("division_id") or "").strip(),
            "short_description": (request.form.get("short_description") or "").strip(),
            "description": (request.form.get("description") or "").strip() or None,
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "display_order": int(request.form.get("display_order") or 0),
            "is_active": request.form.get("is_active") == "on",
        }
        try:
            client.table("services").update(data).eq("id", service_id).execute()
            flash(f"Service '{name}' updated.", "success")
            return redirect(url_for("admin.services"))
        except Exception as e:
            print(f"[admin.service_edit] {e}")
            flash("Could not update service.", "error")
    return render_template("admin/service_form.html", service=existing, divisions=divs, is_edit=True)


@admin_bp.route("/services/<service_id>/delete", methods=["POST"])
@login_required
def service_delete(service_id):
    try:
        get_admin_client().table("services").delete().eq("id", service_id).execute()
        flash("Service deleted.", "success")
    except Exception as e:
        print(f"[admin.service_delete] {e}")
        flash("Could not delete service.", "error")
    return redirect(url_for("admin.services"))


# ═══════════════════════════════════════════════════════════
# TESTIMONIALS
# ═══════════════════════════════════════════════════════════
@admin_bp.route("/testimonials")
@login_required
def testimonials():
    client = get_admin_client()
    rows = []
    if client:
        try:
            rows = (client.table("testimonials").select(
                "id, customer_name, company_name, review_text, rating, is_published, created_at"
            ).order("created_at", desc=True).execute().data) or []
        except Exception as e:
            print(f"[admin.testimonials] {e}")
            flash("Could not load testimonials.", "error")
    return render_template("admin/testimonials.html", testimonials=rows)


@admin_bp.route("/testimonials/new", methods=["GET", "POST"])
@login_required
def testimonial_new():
    client = get_admin_client()
    if request.method == "POST":
        rating_raw = (request.form.get("rating") or "").strip()
        data = {
            "customer_name": (request.form.get("customer_name") or "").strip(),
            "company_name": (request.form.get("company_name") or "").strip() or None,
            "review_text": (request.form.get("review_text") or "").strip(),
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "rating": int(rating_raw) if rating_raw else None,
            "is_published": request.form.get("is_published") == "on",
        }
        errors = []
        if not data["customer_name"]:
            errors.append("Customer name is required.")
        if not data["review_text"]:
            errors.append("Review text is required.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("admin/testimonial_form.html", testimonial=data, is_edit=False)
        try:
            client.table("testimonials").insert(data).execute()
            flash("Testimonial created.", "success")
            return redirect(url_for("admin.testimonials"))
        except Exception as e:
            print(f"[admin.testimonial_new] {e}")
            flash("Could not save testimonial.", "error")
    return render_template("admin/testimonial_form.html", testimonial={}, is_edit=False)


@admin_bp.route("/testimonials/<testimonial_id>/edit", methods=["GET", "POST"])
@login_required
def testimonial_edit(testimonial_id):
    client = get_admin_client()
    existing = _get_by_id("testimonials", testimonial_id)
    if not existing:
        flash("Testimonial not found.", "error")
        return redirect(url_for("admin.testimonials"))
    if request.method == "POST":
        rating_raw = (request.form.get("rating") or "").strip()
        data = {
            "customer_name": (request.form.get("customer_name") or "").strip(),
            "company_name": (request.form.get("company_name") or "").strip() or None,
            "review_text": (request.form.get("review_text") or "").strip(),
            "image_path": (request.form.get("image_path") or "").strip() or None,
            "rating": int(rating_raw) if rating_raw else None,
            "is_published": request.form.get("is_published") == "on",
        }
        try:
            client.table("testimonials").update(data).eq("id", testimonial_id).execute()
            flash("Testimonial updated.", "success")
            return redirect(url_for("admin.testimonials"))
        except Exception as e:
            print(f"[admin.testimonial_edit] {e}")
            flash("Could not update testimonial.", "error")
    return render_template("admin/testimonial_form.html", testimonial=existing, is_edit=True)


@admin_bp.route("/testimonials/<testimonial_id>/delete", methods=["POST"])
@login_required
def testimonial_delete(testimonial_id):
    try:
        get_admin_client().table("testimonials").delete().eq("id", testimonial_id).execute()
        flash("Testimonial deleted.", "success")
    except Exception as e:
        print(f"[admin.testimonial_delete] {e}")
        flash("Could not delete testimonial.", "error")
    return redirect(url_for("admin.testimonials"))


# ═══════════════════════════════════════════════════════════
# SITE SETTINGS
# ═══════════════════════════════════════════════════════════
SETTING_KEYS = [
    "company_name", "tagline", "intro",
    "contact_email", "whatsapp", "phone",
    "social_linkedin", "social_twitter", "social_instagram",
    "footer_description",
    "homepage_headline", "homepage_intro",
    "seo_title", "seo_description",
]


@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    client = get_admin_client()
    if request.method == "POST":
        for key in SETTING_KEYS:
            value = (request.form.get(key) or "").strip()
            try:
                # upsert: try update, if no row insert
                existing = client.table("site_settings").select("id").eq(
                    "setting_key", key
                ).execute()
                if existing.data:
                    client.table("site_settings").update(
                        {"setting_value": value}
                    ).eq("setting_key", key).execute()
                else:
                    client.table("site_settings").insert({
                        "setting_key": key, "setting_value": value
                    }).execute()
            except Exception as e:
                print(f"[admin.settings] error on {key}: {e}")
        flash("Settings saved.", "success")
        return redirect(url_for("admin.settings"))

    current = {}
    if client:
        try:
            rows = (client.table("site_settings").select(
                "setting_key, setting_value"
            ).execute().data) or []
            current = {r["setting_key"]: r["setting_value"] for r in rows}
        except Exception as e:
            print(f"[admin.settings] load error: {e}")
    return render_template("admin/settings.html", settings=current, keys=SETTING_KEYS)