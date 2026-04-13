def prd_error(message, code, status=400, errors=None):
    """PRD §8.1 error JSON shape (dict tuple for Flask / flask-restx)."""
    return (
        {
            "status": "error",
            "message": message,
            "code": code,
            "errors": errors or {},
        },
        status,
    )


def prd_validation_errors(message, errors):
    return prd_error(message, "VALIDATION_ERROR", 400, errors)
