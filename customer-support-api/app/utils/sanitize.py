import bleach


def sanitize_comment_text(text: str) -> str:
    """Strip HTML / scripts from user content (NFR-009, NFR-016)."""
    if not text:
        return ""
    return bleach.clean(text, tags=[], strip=True)
