"""Validation, record construction, and status helpers for WarmConnect."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from config import REQUEST_STATUSES

MAX_QUANTITY = 10_000
MAX_NAME_LENGTH = 100
MAX_LOCALITY_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 500
MAX_CONTACT_LENGTH = 100

_PHONE_PATTERN = re.compile(r"^[\d\s+\-()]{7,20}$")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def utc_now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalize_text(value: str) -> str:
    """Normalize locality or item text for reliable case-insensitive matching."""
    return " ".join(str(value or "").strip().lower().split())


def generate_id(prefix: str) -> str:
    """Generate a readable unique ID such as REQ-A1B2C3D4."""
    short = uuid.uuid4().hex[:8].upper()
    return f"{prefix}-{short}"


def is_valid_contact(contact: str) -> bool:
    """Accept either a valid email address or a phone number."""
    cleaned = str(contact or "").strip()
    if not cleaned or len(cleaned) > MAX_CONTACT_LENGTH:
        return False
    if _EMAIL_PATTERN.match(cleaned):
        return True
    digits = re.sub(r"\D", "", cleaned)
    return bool(_PHONE_PATTERN.match(cleaned)) and 7 <= len(digits) <= 15


def validate_submission(
    *,
    name: str,
    contact: str,
    locality: str,
    item_type: str,
    quantity: Any,
    description: str = "",
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate a request or donation form submission.

    Returns:
        (is_valid, errors, cleaned_fields)
    """
    errors: list[str] = []

    clean_name = " ".join(str(name or "").strip().split())
    clean_contact = str(contact or "").strip()
    clean_locality = " ".join(str(locality or "").strip().split())
    clean_item = " ".join(str(item_type or "").strip().split())
    clean_desc = str(description or "").strip()

    if len(clean_name) < 2:
        errors.append("Please enter a name (at least 2 characters).")
    elif len(clean_name) > MAX_NAME_LENGTH:
        errors.append(f"Name must be under {MAX_NAME_LENGTH} characters.")

    if not clean_contact:
        errors.append("Please enter contact information (phone number or email).")
    elif not is_valid_contact(clean_contact):
        errors.append("Contact must be a valid phone number (7–15 digits) or email address.")

    if len(clean_locality) < 2:
        errors.append("Please enter a locality or neighbourhood (at least 2 characters).")
    elif len(clean_locality) > MAX_LOCALITY_LENGTH:
        errors.append(f"Locality must be under {MAX_LOCALITY_LENGTH} characters.")

    if not clean_item:
        errors.append("Please choose or enter a winter essential item.")

    clean_qty = 0
    if isinstance(quantity, bool):
        errors.append("Quantity must be a whole number greater than 0.")
    else:
        try:
            qty_float = float(quantity)
            if not qty_float.is_integer():
                errors.append("Quantity must be a whole number.")
            else:
                clean_qty = int(qty_float)
                if clean_qty < 1:
                    errors.append("Quantity must be at least 1.")
                elif clean_qty > MAX_QUANTITY:
                    errors.append(f"Quantity cannot exceed {MAX_QUANTITY:,}.")
        except (TypeError, ValueError):
            errors.append("Quantity must be a valid whole number.")

    if len(clean_desc) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"Description must be under {MAX_DESCRIPTION_LENGTH} characters.")

    cleaned = {
        "name": clean_name,
        "contact": clean_contact,
        "locality": clean_locality,
        "item_type": clean_item,
        "quantity": clean_qty,
        "description": clean_desc,
    }
    return len(errors) == 0, errors, cleaned


def compute_request_status(
    quantity_requested: int,
    quantity_matched: int,
    current_status: str = "Pending",
) -> str:
    """Calculate the right request status without overwriting manual Fulfilled."""
    if current_status == "Fulfilled":
        return "Fulfilled"
    if quantity_matched <= 0:
        return "Pending"
    if quantity_matched < quantity_requested:
        return "Partially Matched"
    return "Matched"


def compute_donation_status(quantity_total: int, quantity_allocated: int) -> str:
    """Calculate donation allocation status from quantities."""
    if quantity_allocated <= 0:
        return "Available"
    if quantity_allocated < quantity_total:
        return "Partially Allocated"
    return "Fully Allocated"


def build_request_record(
    *,
    name: str,
    contact: str,
    locality: str,
    item_type: str,
    quantity: int,
    description: str = "",
    request_id: str | None = None,
    is_demo: bool = False,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Create a normalized request dictionary ready for storage."""
    now = created_at or utc_now_iso()
    return {
        "request_id": request_id or generate_id("REQ"),
        "name": name,
        "contact": contact,
        "locality": locality,
        "item_type": item_type,
        "quantity_requested": int(quantity),
        "quantity_matched": 0,
        "description": description,
        "status": "Pending",
        "allocations": [],
        "is_demo": bool(is_demo),
        "created_at": now,
        "updated_at": now,
    }


def build_donation_record(
    *,
    name: str,
    contact: str,
    locality: str,
    item_type: str,
    quantity: int,
    description: str = "",
    donation_id: str | None = None,
    is_demo: bool = False,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Create a normalized donation dictionary ready for storage."""
    now = created_at or utc_now_iso()
    qty = int(quantity)
    return {
        "donation_id": donation_id or generate_id("DON"),
        "name": name,
        "contact": contact,
        "locality": locality,
        "item_type": item_type,
        "quantity_total": qty,
        "quantity_allocated": 0,
        "quantity_available": qty,
        "description": description,
        "status": "Available",
        "allocations": [],
        "is_demo": bool(is_demo),
        "created_at": now,
        "updated_at": now,
    }


def validate_request_status(status: str) -> bool:
    """Return True if the provided status is allowed for requests."""
    return status in REQUEST_STATUSES
