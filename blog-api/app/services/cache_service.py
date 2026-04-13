"""Centralized post list/detail cache keys and invalidation via a monotonic version counter."""

from __future__ import annotations

from flask import current_app

from app.extensions import cache

VERSION_KEY = "blog:posts:cache_version"


def get_posts_cache_version() -> int:
    v = cache.get(VERSION_KEY)
    return int(v) if v is not None else 1


def bump_posts_cache() -> None:
    """Invalidate cached post listings and details by bumping the global version."""
    v = get_posts_cache_version()
    cache.set(VERSION_KEY, v + 1, timeout=None)


def posts_list_cache_key(page: int, category_id: int | None, version: int | None = None) -> str:
    v = version if version is not None else get_posts_cache_version()
    cat = "none" if category_id is None else str(category_id)
    return f"blog:posts:list:v{v}:p{page}:c{cat}"


def posts_detail_cache_key(post_id: int, version: int | None = None) -> str:
    v = version if version is not None else get_posts_cache_version()
    return f"blog:posts:detail:v{v}:id:{post_id}"


def cache_timeout() -> int:
    return int(current_app.config.get("CACHE_DEFAULT_TIMEOUT", 300))
