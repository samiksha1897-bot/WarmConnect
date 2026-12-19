"""Smart matching algorithm and summary helpers for WarmConnect.

Matching Rules (simple, deterministic, and easy to explain in a demo):
1. Only open requests (`Pending` or `Partially Matched`) with remaining need > 0
   are considered. Requests are processed oldest-first (FIFO) for fairness.
2. A donation matches a request when BOTH match (case-insensitive):
     - `item_type`
     - `locality`
   and the donation has `quantity_available > 0`.
3. Partial matching is supported: if a donation has fewer items than requested,
   all available units are allocated and the request stays `Partially Matched`
   until another donation in the same locality covers the rest.
4. Double-allocation prevention: every allocation checks `quantity_available`
   from current persisted state, updates `quantity_allocated` and
   `quantity_available` immediately, and rejects any zero/negative allocation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from services.models import (
    compute_donation_status,
    compute_request_status,
    generate_id,
    normalize_text,
    utc_now_iso,
    validate_request_status,
)
from storage.base import StorageBackend


@dataclass
class MatchRunResult:
    """Summary returned after running the smart matching algorithm."""

    new_matches: list[dict[str, Any]] = field(default_factory=list)
    total_units_matched: int = 0
    requests_updated: int = 0
    donations_updated: int = 0
    requests_fully_matched: int = 0
    requests_partially_matched: int = 0


def _remaining_request_qty(request: dict[str, Any]) -> int:
    requested = max(0, int(request.get("quantity_requested", 0)))
    matched = max(0, int(request.get("quantity_matched", 0)))
    return max(0, requested - matched)


def _available_donation_qty(donation: dict[str, Any]) -> int:
    """Recompute available quantity safely from total - allocated."""
    total = max(0, int(donation.get("quantity_total", 0)))
    allocated = max(0, int(donation.get("quantity_allocated", 0)))
    # Clamp allocated so we never expose negative availability or double allocate.
    allocated = min(allocated, total)
    return max(0, total - allocated)


def _sort_key_request(record: dict[str, Any]) -> tuple[str, str]:
    return (str(record.get("created_at", "")), str(record.get("request_id", "")))


def _sort_key_donation(record: dict[str, Any]) -> tuple[str, str]:
    return (str(record.get("created_at", "")), str(record.get("donation_id", "")))


def run_matching(storage: StorageBackend) -> MatchRunResult:
    """Execute smart matching against the active storage backend.

    Safe to call repeatedly (idempotent): already-allocated donation quantities
    and already-matched/fulfilled requests are never allocated twice.
    """
    requests = sorted(storage.list_requests(), key=_sort_key_request)
    donations = sorted(storage.list_donations(), key=_sort_key_donation)

    result = MatchRunResult()
    modified_request_ids: set[str] = set()
    modified_donation_ids: set[str] = set()
    now = utc_now_iso()

    # Keep a fresh map of donation available quantities so the same unit
    # cannot be allocated to two requests within the same run.
    for don in donations:
        total = max(0, int(don.get("quantity_total", 0)))
        allocated = min(max(0, int(don.get("quantity_allocated", 0))), total)
        don["quantity_total"] = total
        don["quantity_allocated"] = allocated
        don["quantity_available"] = total - allocated
        don["status"] = compute_donation_status(total, allocated)
        don.setdefault("allocations", [])

    for req in requests:
        if req.get("status") == "Fulfilled":
            continue

        remaining = _remaining_request_qty(req)
        if remaining <= 0:
            continue

        req.setdefault("allocations", [])
        req_item = normalize_text(req.get("item_type", ""))
        req_locality = normalize_text(req.get("locality", ""))

        for don in donations:
            if remaining <= 0:
                break

            avail = _available_donation_qty(don)
            if avail <= 0:
                continue

            if normalize_text(don.get("item_type", "")) != req_item:
                continue
            if normalize_text(don.get("locality", "")) != req_locality:
                continue

            qty_to_allocate = min(remaining, avail)
            if qty_to_allocate <= 0:
                continue

            # Update donation quantities first so it cannot be reused.
            don["quantity_allocated"] = int(don["quantity_allocated"]) + qty_to_allocate
            don["quantity_available"] = int(don["quantity_total"]) - int(
                don["quantity_allocated"]
            )
            don["status"] = compute_donation_status(
                don["quantity_total"], don["quantity_allocated"]
            )
            don["updated_at"] = now

            # Update request quantities and status.
            req["quantity_matched"] = int(req.get("quantity_matched", 0)) + qty_to_allocate
            req["status"] = compute_request_status(
                int(req["quantity_requested"]),
                int(req["quantity_matched"]),
                str(req.get("status", "Pending")),
            )
            req["updated_at"] = now

            match_id = generate_id("MAT")
            is_demo = bool(req.get("is_demo", False) or don.get("is_demo", False))

            req_alloc_entry = {
                "match_id": match_id,
                "donation_id": don["donation_id"],
                "donor_name": don.get("name", ""),
                "donor_locality": don.get("locality", ""),
                "item_type": req.get("item_type", ""),
                "quantity_allocated": qty_to_allocate,
                "matched_at": now,
            }
            don_alloc_entry = {
                "match_id": match_id,
                "request_id": req["request_id"],
                "requester_name": req.get("name", ""),
                "requester_locality": req.get("locality", ""),
                "item_type": req.get("item_type", ""),
                "quantity_allocated": qty_to_allocate,
                "matched_at": now,
            }
            match_record = {
                "match_id": match_id,
                "request_id": req["request_id"],
                "donation_id": don["donation_id"],
                "requester_name": req.get("name", ""),
                "requester_locality": req.get("locality", ""),
                "donor_name": don.get("name", ""),
                "donor_locality": don.get("locality", ""),
                "item_type": req.get("item_type", ""),
                "quantity_allocated": qty_to_allocate,
                "request_remaining_after": max(
                    0, int(req["quantity_requested"]) - int(req["quantity_matched"])
                ),
                "donation_remaining_after": int(don["quantity_available"]),
                "request_status_after": str(req["status"]),
                "donation_status_after": str(don["status"]),
                "matched_at": now,
                "is_demo": is_demo,
            }

            req["allocations"].append(req_alloc_entry)
            don["allocations"].append(don_alloc_entry)

            # Persist updated records immediately so state stays consistent.
            storage.save_donation(don)
            storage.save_request(req)
            storage.record_match(match_record)

            modified_request_ids.add(req["request_id"])
            modified_donation_ids.add(don["donation_id"])
            result.new_matches.append(match_record)
            result.total_units_matched += qty_to_allocate
            remaining -= qty_to_allocate

    result.requests_updated = len(modified_request_ids)
    result.donations_updated = len(modified_donation_ids)

    req_by_id = {r["request_id"]: r for r in requests}
    for req_id in modified_request_ids:
        status = req_by_id[req_id].get("status")
        if status == "Matched":
            result.requests_fully_matched += 1
        elif status == "Partially Matched":
            result.requests_partially_matched += 1

    return result


def update_request_status(
    storage: StorageBackend, request_id: str, new_status: str
) -> tuple[bool, str]:
    """Update a request's status safely from the Admin dashboard."""
    if not validate_request_status(new_status):
        return False, f"Invalid status '{new_status}'."

    req = storage.get_request(request_id)
    if not req:
        return False, f"Request {request_id} was not found."

    req["status"] = new_status
    req["updated_at"] = utc_now_iso()
    storage.save_request(req)
    return True, f"Updated {request_id} status to '{new_status}'."


def find_potential_matches(
    requests: list[dict[str, Any]],
    donations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Preview open request/donation pairings without modifying storage."""
    previews: list[dict[str, Any]] = []
    # Copy remaining quantities locally so preview never mutates source records.
    remaining_by_don = {
        d["donation_id"]: _available_donation_qty(d) for d in donations
    }

    for req in sorted(requests, key=_sort_key_request):
        if req.get("status") == "Fulfilled":
            continue
        needed = _remaining_request_qty(req)
        if needed <= 0:
            continue

        req_item = normalize_text(req.get("item_type", ""))
        req_loc = normalize_text(req.get("locality", ""))

        for don in sorted(donations, key=_sort_key_donation):
            if needed <= 0:
                break
            avail = remaining_by_don.get(don["donation_id"], 0)
            if avail <= 0:
                continue
            if normalize_text(don.get("item_type", "")) != req_item:
                continue
            if normalize_text(don.get("locality", "")) != req_loc:
                continue

            can_allocate = min(needed, avail)
            req_remaining_after = max(0, needed - can_allocate)
            don_remaining_after = max(0, avail - can_allocate)
            previews.append(
                {
                    "request_id": req["request_id"],
                    "requester": req.get("name", ""),
                    "donation_id": don["donation_id"],
                    "donor": don.get("name", ""),
                    "item_type": req.get("item_type", ""),
                    "locality": req.get("locality", ""),
                    "request_needed_before": needed,
                    "donation_available_before": avail,
                    "suggested_qty": can_allocate,
                    "request_remaining_after": req_remaining_after,
                    "donation_remaining_after": don_remaining_after,
                    "match_type": "Full" if req_remaining_after == 0 else "Partial",
                }
            )
            remaining_by_don[don["donation_id"]] -= can_allocate
            needed -= can_allocate

    return previews


def compute_dashboard_stats(
    requests: list[dict[str, Any]],
    donations: list[dict[str, Any]],
    matches: list[dict[str, Any]] | None = None,
) -> dict[str, int]:
    """Compute aggregate statistics for Home and Admin dashboards."""
    total_requests = len(requests)
    total_donations = len(donations)

    pending_requests = sum(1 for r in requests if r.get("status") == "Pending")
    partially_matched_requests = sum(
        1 for r in requests if r.get("status") == "Partially Matched"
    )
    matched_requests = sum(1 for r in requests if r.get("status") == "Matched")
    fulfilled_requests = sum(1 for r in requests if r.get("status") == "Fulfilled")

    total_items_requested = sum(
        max(0, int(r.get("quantity_requested", 0))) for r in requests
    )
    total_items_matched = sum(
        max(0, int(r.get("quantity_matched", 0))) for r in requests
    )
    total_items_donated = sum(
        max(0, int(d.get("quantity_total", 0))) for d in donations
    )
    total_items_allocated = sum(
        max(0, int(d.get("quantity_allocated", 0))) for d in donations
    )
    total_items_available = sum(_available_donation_qty(d) for d in donations)
    active_donations = sum(1 for d in donations if _available_donation_qty(d) > 0)

    return {
        "total_requests": total_requests,
        "total_donations": total_donations,
        "active_donations": active_donations,
        "pending_requests": pending_requests,
        "partially_matched_requests": partially_matched_requests,
        "matched_requests": matched_requests,
        "fulfilled_requests": fulfilled_requests,
        "total_items_requested": total_items_requested,
        "total_items_matched": total_items_matched,
        "total_items_donated": total_items_donated,
        "total_items_allocated": total_items_allocated,
        "total_items_available": total_items_available,
        "total_matches": len(matches) if matches is not None else 0,
    }
