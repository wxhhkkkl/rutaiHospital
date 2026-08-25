"""Sensitive-field masking (FR-017). Backend is the single source of truth."""
from typing import Mapping

SENSITIVE_FIELDS = ("phone", "id_card_no", "medical_record_no")


def mask(value: str | None, keep_head: int = 3, keep_tail: int = 4) -> str | None:
    if not value:
        return value
    s = str(value)
    if len(s) <= keep_head + keep_tail:
        return "*" * len(s)
    return s[:keep_head] + "*" * (len(s) - keep_head - keep_tail) + s[-keep_tail:]


def mask_sensitive_fields(data: Mapping, fields: tuple[str, ...] = SENSITIVE_FIELDS) -> dict:
    """Return a shallow copy of `data` with sensitive fields masked."""
    out = dict(data)
    for f in fields:
        if out.get(f) is not None:
            out[f] = mask(out[f])
    return out
