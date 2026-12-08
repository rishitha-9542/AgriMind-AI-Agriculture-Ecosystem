"""Pagination helper for standardized list API responses."""

from flask import request


def get_pagination_params(default_per_page: int = 20, max_per_page: int = 100) -> tuple[int, int]:
    """Parse and clamp page and per_page query arguments."""
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page
    per_page = max(1, min(per_page, max_per_page))
    return page, per_page


def paginate_query(query, serializer, page: int, per_page: int, max_per_page: int = 100) -> dict:
    """Execute SQLAlchemy pagination with enforced upper bound and return items + meta block."""
    safe_page = max(1, int(page))
    safe_per_page = max(1, min(int(per_page), max_per_page))
    pagination = query.paginate(page=safe_page, per_page=safe_per_page, error_out=False)
    return {
        "items": [serializer(item) for item in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    }
