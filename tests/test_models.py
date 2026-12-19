"""Tests for input validation, normalization, and status calculations."""

from __future__ import annotations

from services.models import (
    compute_donation_status,
    compute_request_status,
    normalize_text,
    validate_submission,
)


def test_valid_submission_with_phone():
    ok, errors, cleaned = validate_submission(
        name="  Asha   Shelter ",
        contact="+91-98765-43210",
        locality=" Connaught   Place ",
        item_type="Blankets",
        quantity=5,
        description="Heavy woollen blankets",
    )
    assert ok is True
    assert errors == []
    assert cleaned["name"] == "Asha Shelter"
    assert cleaned["locality"] == "Connaught Place"
    assert cleaned["quantity"] == 5


def test_valid_submission_with_email():
    ok, errors, cleaned = validate_submission(
        name="Donor Name",
        contact="donor@example.org",
        locality="Rohini",
        item_type="Sweaters",
        quantity=3,
    )
    assert ok is True
    assert errors == []
    assert cleaned["contact"] == "donor@example.org"


def test_invalid_submission_catches_all_errors():
    ok, errors, _ = validate_submission(
        name="A",
        contact="invalid-contact",
        locality="",
        item_type="   ",
        quantity=0,
        description="x" * 550,
    )
    assert ok is False
    assert len(errors) == 6


def test_invalid_quantity_types():
    for bad_qty in (-3, 0, 2.5, "abc", True, 50_000):
        ok, errors, _ = validate_submission(
            name="Valid Name",
            contact="valid@example.com",
            locality="Dwarka",
            item_type="Shawls",
            quantity=bad_qty,
        )
        assert ok is False
        assert any("Quantity" in e for e in errors)


def test_normalize_text():
    assert normalize_text("  Connaught   PLACE ") == "connaught place"


def test_status_computation_preserves_fulfilled():
    assert compute_request_status(10, 0, "Pending") == "Pending"
    assert compute_request_status(10, 4, "Pending") == "Partially Matched"
    assert compute_request_status(10, 10, "Partially Matched") == "Matched"
    assert compute_request_status(10, 10, "Fulfilled") == "Fulfilled"
    assert compute_request_status(10, 6, "Fulfilled") == "Fulfilled"


def test_donation_status_computation():
    assert compute_donation_status(10, 0) == "Available"
    assert compute_donation_status(10, 3) == "Partially Allocated"
    assert compute_donation_status(10, 10) == "Fully Allocated"
