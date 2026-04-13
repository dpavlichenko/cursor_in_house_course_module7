def paginated_response(pagination, item_serializer):
    """Build { items, page, per_page, total } from a SQLAlchemy pagination object."""
    return {
        "items": [item_serializer(i) for i in pagination.items],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
    }
