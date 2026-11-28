"""
Deepstate Tech — Supabase client wrappers.
Phase 0: placeholders. Phase 1 wires real credentials and schema.
"""
from config import Config


def get_admin_client():
    """
    Service-role client for server-side admin operations.
    NEVER expose this client or its key to the browser.
    """
    if not Config.SUPABASE_URL or not Config.SUPABASE_SERVICE_ROLE_KEY:
        return None
    from supabase import create_client
    return create_client(Config.SUPABASE_URL, Config.SUPABASE_SERVICE_ROLE_KEY)


def get_public_client():
    """Anon-key client for read-only public queries (respects RLS)."""
    if not Config.SUPABASE_URL or not Config.SUPABASE_ANON_KEY:
        return None
    from supabase import create_client
    return create_client(Config.SUPABASE_URL, Config.SUPABASE_ANON_KEY)