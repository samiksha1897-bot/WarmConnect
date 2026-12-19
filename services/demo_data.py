"""Realistic, clearly-labeled FICTIONAL demo data for WarmConnect.

All names, phone numbers, and emails below are invented placeholder records
marked with `is_demo: True` so judges and viewers know they are sample data.
"""

from __future__ import annotations

from typing import Any

from storage.base import StorageBackend


def get_demo_dataset() -> tuple[
    list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]
]:
    """Return consistent fictional (requests, donations, matches)."""

    requests: list[dict[str, Any]] = [
        {
            "request_id": "REQ-DEMO-101",
            "name": "Asha Shelter Home (Demo)",
            "contact": "demo.asha@example.org",
            "locality": "Connaught Place",
            "item_type": "Blankets",
            "quantity_requested": 10,
            "quantity_matched": 10,
            "description": "Heavy woollen blankets for night shelter residents. [Fictional demo record]",
            "status": "Fulfilled",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-001",
                    "donation_id": "DON-DEMO-201",
                    "donor_name": "Rohan Kapoor (Demo)",
                    "donor_locality": "Connaught Place",
                    "item_type": "Blankets",
                    "quantity_allocated": 10,
                    "matched_at": "2026-12-10T10:15:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-10T08:00:00+00:00",
            "updated_at": "2026-12-11T14:30:00+00:00",
        },
        {
            "request_id": "REQ-DEMO-102",
            "name": "Sunrise Community Kitchen (Demo)",
            "contact": "+91-90000-00102",
            "locality": "Lajpat Nagar",
            "item_type": "Jackets",
            "quantity_requested": 8,
            "quantity_matched": 5,
            "description": "Adult winter jackets (M/L/XL) for outdoor workers. [Fictional demo record]",
            "status": "Partially Matched",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-002",
                    "donation_id": "DON-DEMO-202",
                    "donor_name": "Meera Nair (Demo)",
                    "donor_locality": "Lajpat Nagar",
                    "item_type": "Jackets",
                    "quantity_allocated": 5,
                    "matched_at": "2026-12-12T11:20:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-12T09:10:00+00:00",
            "updated_at": "2026-12-12T11:20:00+00:00",
        },
        {
            "request_id": "REQ-DEMO-103",
            "name": "Vidya Night School (Demo)",
            "contact": "demo.vidya@example.org",
            "locality": "Rohini",
            "item_type": "Sweaters",
            "quantity_requested": 12,
            "quantity_matched": 0,
            "description": "Warm sweaters for school children aged 8–14. [Fictional demo record]",
            "status": "Pending",
            "allocations": [],
            "is_demo": True,
            "created_at": "2026-12-14T10:00:00+00:00",
            "updated_at": "2026-12-14T10:00:00+00:00",
        },
        {
            "request_id": "REQ-DEMO-104",
            "name": "Karol Bagh Relief Point (Demo)",
            "contact": "+91-90000-00104",
            "locality": "Karol Bagh",
            "item_type": "Woollen Socks",
            "quantity_requested": 20,
            "quantity_matched": 20,
            "description": "Clean pairs of thick woollen socks. [Fictional demo record]",
            "status": "Matched",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-003",
                    "donation_id": "DON-DEMO-203",
                    "donor_name": "Campus Kindness Club (Demo)",
                    "donor_locality": "Karol Bagh",
                    "item_type": "Woollen Socks",
                    "quantity_allocated": 20,
                    "matched_at": "2026-12-15T15:05:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-15T12:00:00+00:00",
            "updated_at": "2026-12-15T15:05:00+00:00",
        },
        {
            "request_id": "REQ-DEMO-105",
            "name": "Dwarka Elder Care Drive (Demo)",
            "contact": "demo.dwarka@example.org",
            "locality": "Dwarka",
            "item_type": "Shawls",
            "quantity_requested": 6,
            "quantity_matched": 0,
            "description": "Soft warm shawls for senior citizens. [Fictional demo record]",
            "status": "Pending",
            "allocations": [],
            "is_demo": True,
            "created_at": "2026-12-17T07:45:00+00:00",
            "updated_at": "2026-12-17T07:45:00+00:00",
        },
    ]

    donations: list[dict[str, Any]] = [
        {
            "donation_id": "DON-DEMO-201",
            "name": "Rohan Kapoor (Demo)",
            "contact": "+91-90000-00201",
            "locality": "Connaught Place",
            "item_type": "Blankets",
            "quantity_total": 10,
            "quantity_allocated": 10,
            "quantity_available": 0,
            "description": "Freshly laundered double-layer blankets. [Fictional demo record]",
            "status": "Fully Allocated",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-001",
                    "request_id": "REQ-DEMO-101",
                    "requester_name": "Asha Shelter Home (Demo)",
                    "requester_locality": "Connaught Place",
                    "item_type": "Blankets",
                    "quantity_allocated": 10,
                    "matched_at": "2026-12-10T10:15:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-10T09:00:00+00:00",
            "updated_at": "2026-12-10T10:15:00+00:00",
        },
        {
            "donation_id": "DON-DEMO-202",
            "name": "Meera Nair (Demo)",
            "contact": "demo.meera@example.org",
            "locality": "Lajpat Nagar",
            "item_type": "Jackets",
            "quantity_total": 5,
            "quantity_allocated": 5,
            "quantity_available": 0,
            "description": "Gently used padded winter jackets. [Fictional demo record]",
            "status": "Fully Allocated",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-002",
                    "request_id": "REQ-DEMO-102",
                    "requester_name": "Sunrise Community Kitchen (Demo)",
                    "requester_locality": "Lajpat Nagar",
                    "item_type": "Jackets",
                    "quantity_allocated": 5,
                    "matched_at": "2026-12-12T11:20:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-12T10:30:00+00:00",
            "updated_at": "2026-12-12T11:20:00+00:00",
        },
        {
            "donation_id": "DON-DEMO-203",
            "name": "Campus Kindness Club (Demo)",
            "contact": "demo.club@example.org",
            "locality": "Karol Bagh",
            "item_type": "Woollen Socks",
            "quantity_total": 25,
            "quantity_allocated": 20,
            "quantity_available": 5,
            "description": "Brand-new woollen sock pairs from college drive. [Fictional demo record]",
            "status": "Partially Allocated",
            "allocations": [
                {
                    "match_id": "MAT-DEMO-003",
                    "request_id": "REQ-DEMO-104",
                    "requester_name": "Karol Bagh Relief Point (Demo)",
                    "requester_locality": "Karol Bagh",
                    "item_type": "Woollen Socks",
                    "quantity_allocated": 20,
                    "matched_at": "2026-12-15T15:05:00+00:00",
                }
            ],
            "is_demo": True,
            "created_at": "2026-12-15T13:30:00+00:00",
            "updated_at": "2026-12-15T15:05:00+00:00",
        },
        {
            "donation_id": "DON-DEMO-204",
            "name": "Vikram Deshmukh (Demo)",
            "contact": "+91-90000-00204",
            "locality": "Rohini",
            "item_type": "Sweaters",
            "quantity_total": 7,
            "quantity_allocated": 0,
            "quantity_available": 7,
            "description": "Clean knitted sweaters ready to match! [Fictional demo record]",
            "status": "Available",
            "allocations": [],
            "is_demo": True,
            "created_at": "2026-12-16T08:15:00+00:00",
            "updated_at": "2026-12-16T08:15:00+00:00",
        },
        {
            "donation_id": "DON-DEMO-205",
            "name": "Ananya Verma (Demo)",
            "contact": "demo.ananya@example.org",
            "locality": "Lajpat Nagar",
            "item_type": "Jackets",
            "quantity_total": 4,
            "quantity_allocated": 0,
            "quantity_available": 4,
            "description": "Warm hooded jackets, ideal to finish open request. [Fictional demo record]",
            "status": "Available",
            "allocations": [],
            "is_demo": True,
            "created_at": "2026-12-18T11:00:00+00:00",
            "updated_at": "2026-12-18T11:00:00+00:00",
        },
        {
            "donation_id": "DON-DEMO-206",
            "name": "Green Park Volunteers (Demo)",
            "contact": "+91-90000-00206",
            "locality": "Connaught Place",
            "item_type": "Blankets",
            "quantity_total": 12,
            "quantity_allocated": 0,
            "quantity_available": 12,
            "description": "Extra fleece blankets available for evening pickup. [Fictional demo record]",
            "status": "Available",
            "allocations": [],
            "is_demo": True,
            "created_at": "2026-12-18T16:40:00+00:00",
            "updated_at": "2026-12-18T16:40:00+00:00",
        },
    ]

    matches: list[dict[str, Any]] = [
        {
            "match_id": "MAT-DEMO-001",
            "request_id": "REQ-DEMO-101",
            "donation_id": "DON-DEMO-201",
            "requester_name": "Asha Shelter Home (Demo)",
            "requester_locality": "Connaught Place",
            "donor_name": "Rohan Kapoor (Demo)",
            "donor_locality": "Connaught Place",
            "item_type": "Blankets",
            "quantity_allocated": 10,
            "matched_at": "2026-12-10T10:15:00+00:00",
            "is_demo": True,
        },
        {
            "match_id": "MAT-DEMO-002",
            "request_id": "REQ-DEMO-102",
            "donation_id": "DON-DEMO-202",
            "requester_name": "Sunrise Community Kitchen (Demo)",
            "requester_locality": "Lajpat Nagar",
            "donor_name": "Meera Nair (Demo)",
            "donor_locality": "Lajpat Nagar",
            "item_type": "Jackets",
            "quantity_allocated": 5,
            "matched_at": "2026-12-12T11:20:00+00:00",
            "is_demo": True,
        },
        {
            "match_id": "MAT-DEMO-003",
            "request_id": "REQ-DEMO-104",
            "donation_id": "DON-DEMO-203",
            "requester_name": "Karol Bagh Relief Point (Demo)",
            "requester_locality": "Karol Bagh",
            "donor_name": "Campus Kindness Club (Demo)",
            "donor_locality": "Karol Bagh",
            "item_type": "Woollen Socks",
            "quantity_allocated": 20,
            "matched_at": "2026-12-15T15:05:00+00:00",
            "is_demo": True,
        },
    ]

    return requests, donations, matches


def reset_to_demo_data(storage: StorageBackend) -> None:
    """Replace all records in storage with the fictional demo dataset."""
    requests, donations, matches = get_demo_dataset()
    storage.replace_all(requests, donations, matches)
