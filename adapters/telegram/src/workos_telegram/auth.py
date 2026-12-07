"""Resolve whether a messenger user may run an operation."""

from __future__ import annotations


def is_allowed(user_id: int | None, allowed_user_ids: frozenset[int]) -> bool:
    if user_id is None or not allowed_user_ids:
        return False
    return user_id in allowed_user_ids
