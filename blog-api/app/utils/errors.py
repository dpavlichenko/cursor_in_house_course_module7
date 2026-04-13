def json_error(message, details=None, status=400):
    """Return (dict, status) for Flask / flask-restx views (avoid nested jsonify)."""
    return {"error": message, "details": details or {}}, status
