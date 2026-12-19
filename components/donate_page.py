"""Donate Winter Essentials page."""

from __future__ import annotations

import html

import streamlit as st

from components.cards import render_donation_card
from components.theme import render_hero
from config import DONATION_STATUSES, SAMPLE_LOCALITIES, WINTER_ITEMS
from services.matching_service import run_matching
from services.models import build_donation_record, validate_submission
from storage.base import StorageBackend, StorageError


def _render_donation_confirmation(feedback: dict) -> None:
    """Display a clear confirmation and explain what happens next."""
    don_id = html.escape(feedback["donation_id"])
    item = html.escape(feedback["item_type"])
    locality = html.escape(feedback["locality"])
    total = feedback["quantity"]
    allocated = feedback["allocated_qty"]
    remaining = max(0, total - allocated)
    status = feedback["status"]
    alloc_lines = feedback.get("alloc_lines", [])

    st.success(
        f"Thank you! Donation **{don_id}** saved for **{total} × {item}** in **{locality}**."
    )

    if alloc_lines:
        items_html = "".join(f"<li>{html.escape(line)}</li>" for line in alloc_lines)
        match_summary = (
            f"<strong>Auto-Match Result:</strong> {allocated} of {total} unit(s) "
            f"allocated immediately ({remaining} unit(s) still available; status: "
            f"<strong>{html.escape(status)}</strong>)."
            f"<ul style='margin:0.35rem 0 0 1.2rem;'>{items_html}</ul>"
        )
    elif feedback.get("auto_match_ran"):
        match_summary = (
            f"<strong>Auto-Match Result:</strong> No open requests for "
            f"<strong>{item}</strong> in <strong>{locality}</strong> needed items right now. "
            f"All <strong>{total}</strong> unit(s) remain <strong>Available</strong>."
        )
    else:
        match_summary = (
            f"<strong>Auto-Match Skipped:</strong> All <strong>{total}</strong> unit(s) "
            f"are saved as <strong>Available</strong>. You can run matching anytime on "
            f"the <strong>Smart Matching</strong> page."
        )

    st.markdown(
        f"""
        <div class="wc-next-steps">
            {match_summary}
            <div style="margin-top:0.5rem;">
                <strong>What happens next:</strong>
                Keep your Donation ID (<code>{don_id}</code>) for reference. Allocated units
                are reserved exclusively so they can <strong>never be double-allocated</strong>.
                Any remaining available units stay ready for future requests in
                <strong>{locality}</strong>.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_donate_page(storage: StorageBackend) -> None:
    """Render the form to donate winter essentials plus donation listing."""
    render_hero(
        title="Donate Winter Essentials",
        subtitle=(
            "List clean, unused blankets, jackets, sweaters, or warm items. "
            "WarmConnect tracks allocated and remaining quantities so nothing is double-promised."
        ),
        eyebrow="🎁 Share Warmth",
    )

    feedback = st.session_state.pop("donation_last_feedback", None)
    if feedback:
        _render_donation_confirmation(feedback)

    form_version = st.session_state.get("donation_form_version", 0)
    with st.form(f"donation_form_v{form_version}", clear_on_submit=False):
        st.caption("Fields marked with * are required. Contact can be a phone number (7–15 digits) or email.")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input(
                "Donor Name or Group *",
                placeholder="e.g., Rohan Kapoor / Campus Drive",
                max_chars=100,
            )
            locality = st.text_input(
                "Locality / Pickup Area *",
                placeholder="e.g., Dwarka",
                max_chars=100,
                help="Matching checks locality (case-insensitive). Examples: "
                + ", ".join(SAMPLE_LOCALITIES[:5]),
            )
            item_choice = st.selectbox(
                "Item Available *",
                options=WINTER_ITEMS + ["Other (specify below)"],
            )
        with col2:
            contact = st.text_input(
                "Contact (Phone or Email) *",
                placeholder="e.g., +91-98765-43210 or donor@example.org",
                max_chars=100,
            )
            quantity = st.number_input(
                "Quantity Available *",
                min_value=1,
                max_value=10000,
                value=1,
                step=1,
            )
            custom_item = st.text_input(
                "Custom Item Name (only if 'Other' selected)",
                placeholder="e.g., Fleece Blankets",
                max_chars=60,
            )

        description = st.text_area(
            "Additional Notes (optional)",
            placeholder="Condition (new / gently used), sizes, or pickup timing.",
            max_chars=500,
            height=85,
        )

        auto_match = st.checkbox(
            "Check for matching requests immediately after submitting",
            value=True,
        )

        submitted = st.form_submit_button(
            "Submit Donation", type="primary", width="stretch"
        )

    if submitted:
        chosen_item = (
            custom_item.strip()
            if item_choice == "Other (specify below)"
            else item_choice
        )
        is_valid, errors, cleaned = validate_submission(
            name=name,
            contact=contact,
            locality=locality,
            item_type=chosen_item,
            quantity=quantity,
            description=description,
        )

        if not is_valid:
            st.error("Please fix the following before submitting:")
            for err in errors:
                st.markdown(f"- {err}")
        else:
            record = build_donation_record(
                name=cleaned["name"],
                contact=cleaned["contact"],
                locality=cleaned["locality"],
                item_type=cleaned["item_type"],
                quantity=cleaned["quantity"],
                description=cleaned["description"],
                is_demo=False,
            )
            try:
                storage.save_donation(record)
                alloc_lines: list[str] = []
                if auto_match:
                    result = run_matching(storage)
                    for m in result.new_matches:
                        if m["donation_id"] == record["donation_id"]:
                            alloc_lines.append(
                                f"Allocated {m['quantity_allocated']} unit(s) to "
                                f"{m['requester_name']} ({m['request_id']}) — "
                                f"request is now {m['request_status_after']} "
                                f"({m['request_remaining_after']} still needed)."
                            )
                refreshed = storage.get_donation(record["donation_id"]) or record
                st.session_state["donation_last_feedback"] = {
                    "donation_id": record["donation_id"],
                    "item_type": record["item_type"],
                    "locality": record["locality"],
                    "quantity": int(record["quantity_total"]),
                    "allocated_qty": int(refreshed.get("quantity_allocated", 0)),
                    "status": str(refreshed.get("status", "Available")),
                    "auto_match_ran": auto_match,
                    "alloc_lines": alloc_lines,
                }
                st.session_state["donation_form_version"] = form_version + 1
                st.rerun()
            except StorageError as exc:
                st.error(f"Could not save donation: {exc}")

    st.divider()
    st.subheader("All Donations")

    donations = storage.list_donations()
    filter_col1, filter_col2 = st.columns([1, 2])
    with filter_col1:
        status_filter = st.selectbox(
            "Filter by status",
            options=["All"] + DONATION_STATUSES,
            key="don_page_status_filter",
        )
    with filter_col2:
        search = st.text_input(
            "Search donations",
            placeholder="Donation ID, locality, item, or donor name",
            key="don_page_search",
        ).strip().lower()

    filtered = donations
    if status_filter != "All":
        filtered = [d for d in filtered if d.get("status") == status_filter]
    if search:
        filtered = [
            d
            for d in filtered
            if search in str(d.get("donation_id", "")).lower()
            or search in str(d.get("locality", "")).lower()
            or search in str(d.get("item_type", "")).lower()
            or search in str(d.get("name", "")).lower()
        ]

    filtered.sort(key=lambda d: d.get("created_at", ""), reverse=True)
    st.caption(f"Showing **{len(filtered)}** of **{len(donations)}** donation(s).")

    if not filtered:
        st.info("No donations match your current filter.")
    else:
        for don in filtered:
            render_donation_card(don)
