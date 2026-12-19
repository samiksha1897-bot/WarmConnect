"""Request Winter Essentials page."""

from __future__ import annotations

import html

import streamlit as st

from components.cards import render_request_card
from components.theme import render_hero
from config import REQUEST_STATUSES, SAMPLE_LOCALITIES, WINTER_ITEMS
from services.matching_service import run_matching
from services.models import build_request_record, validate_submission
from storage.base import StorageBackend, StorageError


def _render_request_confirmation(feedback: dict) -> None:
    """Display a clear confirmation and explain what happens next."""
    req_id = html.escape(feedback["request_id"])
    item = html.escape(feedback["item_type"])
    locality = html.escape(feedback["locality"])
    qty = feedback["quantity"]
    matched_qty = feedback["matched_qty"]
    status = feedback["status"]
    remaining = max(0, qty - matched_qty)
    alloc_lines = feedback.get("alloc_lines", [])

    st.success(
        f"Request **{req_id}** saved for **{qty} × {item}** in **{locality}**."
    )

    if alloc_lines:
        items_html = "".join(f"<li>{html.escape(line)}</li>" for line in alloc_lines)
        match_summary = (
            f"<strong>Auto-Match Result:</strong> {matched_qty} of {qty} unit(s) "
            f"matched immediately (status: <strong>{html.escape(status)}</strong>, "
            f"{remaining} unit(s) still needed).<ul style='margin:0.35rem 0 0 1.2rem;'>{items_html}</ul>"
        )
    elif feedback.get("auto_match_ran"):
        match_summary = (
            f"<strong>Auto-Match Result:</strong> No available donations for "
            f"<strong>{item}</strong> in <strong>{locality}</strong> were found right now, "
            f"so your request is saved as <strong>Pending</strong>."
        )
    else:
        match_summary = (
            "<strong>Auto-Match Skipped:</strong> Your request is saved as "
            "<strong>Pending</strong>. You can match it anytime on the "
            "<strong>Smart Matching</strong> page."
        )

    st.markdown(
        f"""
        <div class="wc-next-steps">
            {match_summary}
            <div style="margin-top:0.5rem;">
                <strong>What happens next:</strong>
                Keep your Request ID (<code>{req_id}</code>) to track progress under
                <strong>Smart Matching → Track Requests</strong>. When matching donations
                arrive in <strong>{locality}</strong>, units are allocated automatically or
                by an organizer until marked <strong>Fulfilled</strong>.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_request_page(storage: StorageBackend) -> None:
    """Render the form to request winter essentials plus request listing."""
    render_hero(
        title="Request Winter Essentials",
        subtitle=(
            "Submit what blankets, jackets, sweaters, or warm items you need. "
            "Matching works by item type and locality, and saves partial progress automatically."
        ),
        eyebrow="🧣 Submit a Request",
    )

    feedback = st.session_state.pop("request_last_feedback", None)
    if feedback:
        _render_request_confirmation(feedback)

    # Dynamic form key lets us preserve user inputs on validation errors
    # and clear all fields cleanly ONLY after a successful submission.
    form_version = st.session_state.get("request_form_version", 0)
    with st.form(f"request_form_v{form_version}", clear_on_submit=False):
        st.caption("Fields marked with * are required. Contact can be a phone number (7–15 digits) or email.")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input(
                "Name or Organization *",
                placeholder="e.g., Asha Shelter Home",
                max_chars=100,
            )
            locality = st.text_input(
                "Locality / Area *",
                placeholder="e.g., Connaught Place",
                max_chars=100,
                help="Matching checks locality (case-insensitive). Examples: "
                + ", ".join(SAMPLE_LOCALITIES[:5]),
            )
            item_choice = st.selectbox(
                "Required Item *",
                options=WINTER_ITEMS + ["Other (specify below)"],
            )
        with col2:
            contact = st.text_input(
                "Contact (Phone or Email) *",
                placeholder="e.g., +91-98765-43210 or name@example.org",
                max_chars=100,
            )
            quantity = st.number_input(
                "Quantity Needed *",
                min_value=1,
                max_value=10000,
                value=1,
                step=1,
            )
            custom_item = st.text_input(
                "Custom Item Name (only if 'Other' selected)",
                placeholder="e.g., Ear Muffs",
                max_chars=60,
            )

        description = st.text_area(
            "Additional Notes (optional)",
            placeholder="Sizes, urgency, or pickup details.",
            max_chars=500,
            height=85,
        )

        auto_match = st.checkbox(
            "Check for matching donations immediately after submitting",
            value=True,
        )

        submitted = st.form_submit_button(
            "Submit Request", type="primary", width="stretch"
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
            record = build_request_record(
                name=cleaned["name"],
                contact=cleaned["contact"],
                locality=cleaned["locality"],
                item_type=cleaned["item_type"],
                quantity=cleaned["quantity"],
                description=cleaned["description"],
                is_demo=False,
            )
            try:
                storage.save_request(record)
                alloc_lines: list[str] = []
                if auto_match:
                    result = run_matching(storage)
                    for m in result.new_matches:
                        if m["request_id"] == record["request_id"]:
                            alloc_lines.append(
                                f"Matched {m['quantity_allocated']} unit(s) from "
                                f"{m['donor_name']} ({m['donation_id']}); "
                                f"{m['donation_remaining_after']} unit(s) left in that donation."
                            )
                refreshed = storage.get_request(record["request_id"]) or record
                st.session_state["request_last_feedback"] = {
                    "request_id": record["request_id"],
                    "item_type": record["item_type"],
                    "locality": record["locality"],
                    "quantity": int(record["quantity_requested"]),
                    "matched_qty": int(refreshed.get("quantity_matched", 0)),
                    "status": str(refreshed.get("status", "Pending")),
                    "auto_match_ran": auto_match,
                    "alloc_lines": alloc_lines,
                }
                st.session_state["request_form_version"] = form_version + 1
                st.rerun()
            except StorageError as exc:
                st.error(f"Could not save request: {exc}")

    st.divider()
    st.subheader("All Requests")

    requests = storage.list_requests()
    filter_col1, filter_col2 = st.columns([1, 2])
    with filter_col1:
        status_filter = st.selectbox(
            "Filter by status",
            options=["All"] + REQUEST_STATUSES,
            key="req_page_status_filter",
        )
    with filter_col2:
        search = st.text_input(
            "Search requests",
            placeholder="Request ID, locality, item, or name",
            key="req_page_search",
        ).strip().lower()

    filtered = requests
    if status_filter != "All":
        filtered = [r for r in filtered if r.get("status") == status_filter]
    if search:
        filtered = [
            r
            for r in filtered
            if search in str(r.get("request_id", "")).lower()
            or search in str(r.get("locality", "")).lower()
            or search in str(r.get("item_type", "")).lower()
            or search in str(r.get("name", "")).lower()
        ]

    filtered.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    st.caption(f"Showing **{len(filtered)}** of **{len(requests)}** request(s).")

    if not filtered:
        st.info("No requests match your current filter.")
    else:
        for req in filtered:
            render_request_card(req)
