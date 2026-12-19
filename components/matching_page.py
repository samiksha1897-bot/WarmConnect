"""Smart Matching & Request Tracking page."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from components.cards import render_kpi_card, render_request_card
from components.theme import render_hero
from config import REQUEST_STATUSES
from services.matching_service import (
    compute_dashboard_stats,
    find_potential_matches,
    run_matching,
)
from storage.base import StorageBackend, StorageError


def _render_latest_match_report(report: dict) -> None:
    """Explain the latest matching run in clear, simple language."""
    matches = report.get("matches", [])
    total_units = report.get("total_units", 0)
    full_count = report.get("full_count", 0)
    partial_count = report.get("partial_count", 0)

    bullets = []
    for m in matches:
        req_rem = m.get("request_remaining_after", "?")
        don_rem = m.get("donation_remaining_after", "?")
        req_status = m.get("request_status_after", "")
        bullets.append(
            f"<li>Allocated <strong>{m['quantity_allocated']} {html.escape(m['item_type'])}</strong> "
            f"in <strong>{html.escape(m['requester_locality'])}</strong> from "
            f"<strong>{html.escape(m['donor_name'])}</strong> (<code>{html.escape(m['donation_id'])}</code>) "
            f"to <strong>{html.escape(m['requester_name'])}</strong> (<code>{html.escape(m['request_id'])}</code>). "
            f"Request is now <strong>{html.escape(req_status)}</strong> "
            f"({req_rem} still needed); donation has <strong>{don_rem}</strong> unit(s) left.</li>"
        )

    st.markdown(
        f"""
        <div class="wc-match-box">
            <strong>Matching Completed — {total_units} unit(s) allocated across {len(matches)} match(es).</strong><br/>
            <span>{full_count} request(s) became <strong>Matched</strong> and
            {partial_count} became <strong>Partially Matched</strong>.</span>
            <ul style="margin:0.45rem 0 0 1.2rem;">{''.join(bullets)}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_matching_page(storage: StorageBackend) -> None:
    """Render smart matching controls, preview, tracking progress, and history."""
    render_hero(
        title="Smart Matching & Tracking",
        subtitle=(
            "Match open requests with available donations in the same locality. "
            "Every allocation updates remaining quantities and prevents duplicates."
        ),
        eyebrow="🔄 Matching Engine & Progress",
    )

    last_report = st.session_state.pop("matching_last_report", None)
    if last_report:
        _render_latest_match_report(last_report)

    no_match_notice = st.session_state.pop("matching_no_new_msg", None)
    if no_match_notice:
        st.info(no_match_notice)

    requests = storage.list_requests()
    donations = storage.list_donations()
    matches = storage.list_matches()
    stats = compute_dashboard_stats(requests, donations, matches)
    previews = find_potential_matches(requests, donations)

    # Status summary cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Pending", stats["pending_requests"], "0% matched yet", "warm")
    with c2:
        render_kpi_card(
            "Partially Matched",
            stats["partially_matched_requests"],
            "More units needed",
            "warm",
        )
    with c3:
        render_kpi_card("Matched", stats["matched_requests"], "Ready for handover", "frost")
    with c4:
        render_kpi_card("Fulfilled", stats["fulfilled_requests"], "Completed deliveries", "success")

    st.write("")

    # Preview + action column
    col_left, col_right = st.columns([1.75, 1])
    with col_left:
        st.subheader("Matches Ready to Run")
        if previews:
            st.caption(
                f"**{len(previews)}** pairing(s) ready — allocating "
                f"**{sum(p['suggested_qty'] for p in previews)}** unit(s)."
            )
            preview_rows = [
                {
                    "Request": f"{p['request_id']} ({p['requester']})",
                    "Donation": f"{p['donation_id']} ({p['donor']})",
                    "Item": p["item_type"],
                    "Locality": p["locality"],
                    "Allocate": p["suggested_qty"],
                    "Req Left After": p["request_remaining_after"],
                    "Donor Left After": p["donation_remaining_after"],
                    "Result": p["match_type"],
                }
                for p in previews
            ]
            st.dataframe(
                pd.DataFrame(preview_rows),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info(
                "No unmatched request and donation pairs currently share the same item "
                "and locality. Add a matching donation or request to create a new match."
            )

    with col_right:
        st.subheader("Run Matching")
        st.markdown(
            """
            <div class="wc-card">
                <p><strong>How Matching Works:</strong><br/>
                1. Pairs same <strong>item</strong> and <strong>locality</strong>.<br/>
                2. Serves oldest open request first (FIFO).<br/>
                3. Supports partial matching when stock is low.<br/>
                4. Never allocates the same donation twice.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            "⚡ Run Smart Matching",
            type="primary",
            width="stretch",
        ):
            try:
                result = run_matching(storage)
                if result.new_matches:
                    st.session_state["matching_last_report"] = {
                        "matches": result.new_matches,
                        "total_units": result.total_units_matched,
                        "full_count": result.requests_fully_matched,
                        "partial_count": result.requests_partially_matched,
                    }
                    st.rerun()
                else:
                    open_reqs = sum(
                        1
                        for r in storage.list_requests()
                        if r.get("status") in ("Pending", "Partially Matched")
                    )
                    st.session_state["matching_no_new_msg"] = (
                        f"No new matches created — all eligible items are already allocated "
                        f"(zero duplicates created). {open_reqs} open request(s) currently "
                        f"have no available donation with the same item and locality."
                    )
                    st.rerun()
            except StorageError as exc:
                st.error(f"Matching failed: {exc}")

    st.divider()

    tab_track, tab_history = st.tabs(["📍 Track Requests", "📋 Allocation History"])

    with tab_track:
        lookup_col1, lookup_col2 = st.columns([1, 2])
        with lookup_col1:
            selected_status = st.selectbox(
                "Filter by status",
                options=["All"] + REQUEST_STATUSES,
                key="track_status_filter",
            )
        with lookup_col2:
            lookup_query = st.text_input(
                "Search requests",
                placeholder="Request ID, name, item, or locality",
                key="track_lookup",
            ).strip().lower()

        tracked = storage.list_requests()
        if selected_status != "All":
            tracked = [r for r in tracked if r.get("status") == selected_status]
        if lookup_query:
            tracked = [
                r
                for r in tracked
                if lookup_query in str(r.get("request_id", "")).lower()
                or lookup_query in str(r.get("name", "")).lower()
                or lookup_query in str(r.get("item_type", "")).lower()
                or lookup_query in str(r.get("locality", "")).lower()
            ]

        st.caption(f"Tracking **{len(tracked)}** request(s).")
        if not tracked:
            st.info("No requests match your current filter.")
        else:
            for req in sorted(tracked, key=lambda r: r.get("updated_at", ""), reverse=True):
                render_request_card(req, show_status_help=True)
                allocs = req.get("allocations", [])
                if allocs:
                    with st.expander(
                        f"Allocation details for {req['request_id']} ({len(allocs)} match)"
                    ):
                        alloc_rows = [
                            {
                                "Match ID": a.get("match_id"),
                                "Donation ID": a.get("donation_id"),
                                "Donor": a.get("donor_name"),
                                "Locality": a.get("donor_locality"),
                                "Item": a.get("item_type"),
                                "Allocated Qty": a.get("quantity_allocated"),
                                "Matched (UTC)": str(a.get("matched_at", ""))[:19].replace("T", " "),
                            }
                            for a in allocs
                        ]
                        st.dataframe(
                            pd.DataFrame(alloc_rows),
                            width="stretch",
                            hide_index=True,
                        )

    with tab_history:
        fresh_matches = storage.list_matches()
        if not fresh_matches:
            st.info("No allocations recorded yet.")
        else:
            history_rows = [
                {
                    "Match ID": m.get("match_id"),
                    "Request": f"{m.get('request_id')} ({m.get('requester_name', '')})",
                    "Donation": f"{m.get('donation_id')} ({m.get('donor_name', '')})",
                    "Item": m.get("item_type"),
                    "Locality": m.get("requester_locality"),
                    "Allocated Qty": m.get("quantity_allocated"),
                    "Req Left After": m.get("request_remaining_after"),
                    "Donor Left After": m.get("donation_remaining_after"),
                    "Matched (UTC)": str(m.get("matched_at", ""))[:19].replace("T", " "),
                }
                for m in sorted(
                    fresh_matches,
                    key=lambda x: x.get("matched_at", ""),
                    reverse=True,
                )
            ]
            history_df = pd.DataFrame(history_rows)
            for col_name in ("Req Left After", "Donor Left After"):
                history_df[col_name] = pd.to_numeric(
                    history_df[col_name], errors="coerce"
                ).astype("Int64")
            st.dataframe(
                history_df,
                width="stretch",
                hide_index=True,
            )
