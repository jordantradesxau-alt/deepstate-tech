"""Server-side form validators. Fleshed out in Phase 3+."""


def is_valid_email(value: str) -> bool:
    if not value or "@" not in value:
        return False
    local, _, domain = value.partition("@")
    return bool(local) and "." in domain