"""Tests for the WarmConnect smart matching engine."""

from __future__ import annotations

from pathlib import Path

from services.demo_data import reset_to_demo_data
from services.matching_service import (
    compute_dashboard_stats,
    find_potential_matches,
    run_matching,
    update_request_status,
)
from services.models import build_donation_record, build_request_record
from storage.json_storage import JSONStorage


def test_exact_match_case_insensitive_locality_and_item(tmp_path: Path):
    store = JSONStorage(tmp_path)
    store.save_request(
        build_request_record(
            name="Shelter A",
            contact="a@example.org",
            locality="Connaught Place",
            item_type="Blankets",
            quantity=5,
            request_id="REQ-1",
            created_at="2026-12-01T08:00:00+00:00",
        )
    )
    store.save_donation(
        build_donation_record(
            name="Donor A",
            contact="d@example.org",
            locality="  connaught   place ",
            item_type="blankets",
            quantity=5,
            donation_id="DON-1",
            created_at="2026-12-01T09:00:00+00:00",
        )
    )

    result = run_matching(store)
    assert result.total_units_matched == 5
    assert result.requests_fully_matched == 1
    assert store.get_request("REQ-1")["status"] == "Matched"
    assert store.get_donation("DON-1")["quantity_available"] == 0
    assert store.get_donation("DON-1")["status"] == "Fully Allocated"


def test_partial_matching_and_followup_completion(tmp_path: Path):
    store = JSONStorage(tmp_path)
    store.save_request(
        build_request_record(
            name="Kitchen",
            contact="k@example.org",
            locality="Lajpat Nagar",
            item_type="Jackets",
            quantity=8,
            request_id="REQ-1",
            created_at="2026-12-01T08:00:00+00:00",
        )
    )
    store.save_donation(
        build_donation_record(
            name="Donor 1",
            contact="d1@example.org",
            locality="Lajpat Nagar",
            item_type="Jackets",
            quantity=5,
            donation_id="DON-1",
            created_at="2026-12-01T09:00:00+00:00",
        )
    )

    first = run_matching(store)
    assert first.total_units_matched == 5
    assert first.requests_partially_matched == 1
    req = store.get_request("REQ-1")
    assert req["quantity_matched"] == 5
    assert req["status"] == "Partially Matched"

    # Second donation covers the remaining 3 with 1 left over.
    store.save_donation(
        build_donation_record(
            name="Donor 2",
            contact="d2@example.org",
            locality="Lajpat Nagar",
            item_type="Jackets",
            quantity=4,
            donation_id="DON-2",
            created_at="2026-12-02T09:00:00+00:00",
        )
    )

    second = run_matching(store)
    assert second.total_units_matched == 3
    assert second.requests_fully_matched == 1
    req_after = store.get_request("REQ-1")
    don2_after = store.get_donation("DON-2")
    assert req_after["quantity_matched"] == 8
    assert req_after["status"] == "Matched"
    assert don2_after["quantity_allocated"] == 3
    assert don2_after["quantity_available"] == 1
    assert don2_after["status"] == "Partially Allocated"


def test_prevents_double_allocation_across_requests_and_reruns(tmp_path: Path):
    store = JSONStorage(tmp_path)
    store.save_request(
        build_request_record(
            name="First Request",
            contact="r1@example.org",
            locality="Rohini",
            item_type="Sweaters",
            quantity=4,
            request_id="REQ-1",
            created_at="2026-12-01T08:00:00+00:00",
        )
    )
    store.save_request(
        build_request_record(
            name="Second Request",
            contact="r2@example.org",
            locality="Rohini",
            item_type="Sweaters",
            quantity=4,
            request_id="REQ-2",
            created_at="2026-12-01T09:00:00+00:00",
        )
    )
    store.save_donation(
        build_donation_record(
            name="Single Donor",
            contact="d@example.org",
            locality="Rohini",
            item_type="Sweaters",
            quantity=5,
            donation_id="DON-1",
            created_at="2026-12-01T10:00:00+00:00",
        )
    )

    run1 = run_matching(store)
    assert run1.total_units_matched == 5
    assert store.get_request("REQ-1")["quantity_matched"] == 4
    assert store.get_request("REQ-1")["status"] == "Matched"
    assert store.get_request("REQ-2")["quantity_matched"] == 1
    assert store.get_request("REQ-2")["status"] == "Partially Matched"
    assert store.get_donation("DON-1")["quantity_allocated"] == 5
    assert store.get_donation("DON-1")["quantity_available"] == 0

    # Re-running must allocate ZERO additional units.
    run2 = run_matching(store)
    assert run2.total_units_matched == 0
    assert run2.new_matches == []
    assert len(store.list_matches()) == 2


def test_different_locality_or_item_does_not_match(tmp_path: Path):
    store = JSONStorage(tmp_path)
    store.save_request(
        build_request_record(
            name="Dwarka Group",
            contact="d@example.org",
            locality="Dwarka",
            item_type="Shawls",
            quantity=4,
            request_id="REQ-1",
        )
    )
    store.save_donation(
        build_donation_record(
            name="Wrong Locality",
            contact="l@example.org",
            locality="Rohini",
            item_type="Shawls",
            quantity=4,
            donation_id="DON-1",
        )
    )
    store.save_donation(
        build_donation_record(
            name="Wrong Item",
            contact="i@example.org",
            locality="Dwarka",
            item_type="Gloves",
            quantity=4,
            donation_id="DON-2",
        )
    )

    result = run_matching(store)
    assert result.total_units_matched == 0
    assert store.get_request("REQ-1")["status"] == "Pending"


def test_demo_dataset_consistency_and_matching(tmp_path: Path):
    store = JSONStorage(tmp_path)
    reset_to_demo_data(store)

    previews = find_potential_matches(store.list_requests(), store.list_donations())
    # Demo data is crafted with 2 pending matches: 3 Jackets (Lajpat Nagar) & 7 Sweaters (Rohini)
    assert len(previews) == 2
    assert sum(p["suggested_qty"] for p in previews) == 10

    result = run_matching(store)
    assert result.total_units_matched == 10
    assert store.get_request("REQ-DEMO-102")["status"] == "Matched"
    assert store.get_request("REQ-DEMO-103")["status"] == "Partially Matched"
    assert store.get_request("REQ-DEMO-103")["quantity_matched"] == 7
    assert store.get_donation("DON-DEMO-205")["quantity_available"] == 1

    ok, _ = update_request_status(store, "REQ-DEMO-104", "Fulfilled")
    assert ok is True
    stats = compute_dashboard_stats(
        store.list_requests(), store.list_donations(), store.list_matches()
    )
    assert stats["fulfilled_requests"] == 2
    assert stats["total_items_allocated"] == stats["total_items_matched"]
