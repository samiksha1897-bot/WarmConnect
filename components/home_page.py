"""Home dashboard page for WarmConnect."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.cards import (
    STATUS_EXPLANATIONS,
    render_kpi_card,
    render_request_card,
    status_badge_html,
)
from components.theme import render_demo_notice, render_hero
from services.matching_service import compute_dashboard_stats, find_potential_matches
from storage.base import StorageBackend


def render_home_page(storage: StorageBackend, navigate_to) -> None:
    """Render the WarmConnect landing dashboard."""
    render_hero(
        title="WarmConnect — A Winter Help Network",
        subtitle=(
            "Connecting people who need blankets, jackets, sweaters, and warm essentials "
            "with community donors in the same locality."
        ),
        eyebrow="❄️ Winter Relief • Local Community Platform",
    )

    requests = storage.list_requests()
    donations = storage.list_donations()
    matches = storage.list_matches()
    stats = compute_dashboard_stats(requests, donations, matches)
    pending_previews = find_potential_matches(requests, donations)
    ready_units = sum(p["suggested_qty"] for p in pending_previews)

    if any(r.get("is_demo") for r in requests) or any(
        d.get("is_demo") for d in donations
    ):
        render_demo_notice()

    # Core KPI cards with plain-language subtext
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi_card(
            label="Total Requests",
            value=stats["total_requests"],
            note=f"{stats['total_items_requested']} winter items requested in total",
            variant="default",
        )
    with col2:
        render_kpi_card(
            label="Open Donations",
            value=stats["active_donations"],
            note=f"{stats['total_items_available']} unallocated units ready to give",
            variant="frost",
        )
    with col3:
        render_kpi_card(
            label="Requests Fulfilled",
            value=stats["fulfilled_requests"],
            note=f"Plus {stats['matched_requests']} matched & awaiting handover",
            variant="success",
        )
    with col4:
        render_kpi_card(
            label="Ready to Match",
            value=len(pending_previews),
            note=f"{ready_units} unit(s) can be paired right now",
            variant="warm",
        )

    st.write("")

    # Quick action buttons
    st.subheader("Quick Actions")
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        if st.button("🧣 Request Essentials", width="stretch", type="primary"):
            navigate_to("Request Essentials")
    with a2:
        if st.button("🎁 Donate Essentials", width="stretch"):
            navigate_to("Donate Essentials")
    with a3:
        if st.button("🔄 Smart Matching", width="stretch"):
            navigate_to("Smart Matching")
    with a4:
        if st.button("🛠️ Admin Dashboard", width="stretch"):
            navigate_to("Admin Dashboard")

    st.write("")

    # Plain-language guide to the 4 request statuses
    st.subheader("Understanding Request Statuses")
    l1, l2, l3, l4 = st.columns(4)
    for col, status_name, count_key in (
        (l1, "Pending", "pending_requests"),
        (l2, "Partially Matched", "partially_matched_requests"),
        (l3, "Matched", "matched_requests"),
        (l4, "Fulfilled", "fulfilled_requests"),
    ):
        with col:
            st.markdown(
                f"""
                <div class="wc-legend-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        {status_badge_html(status_name)}
                        <strong style="color:#132A42; font-size:1.05rem;">{stats[count_key]}</strong>
                    </div>
                    <p>{STATUS_EXPLANATIONS[status_name]}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")

    # Summary chart + recent requests
    left, right = st.columns([1.05, 1.35])
    with left:
        st.subheader("Request Status Breakdown")
        status_df = pd.DataFrame(
            {
                "Status": ["Pending", "Partially Matched", "Matched", "Fulfilled"],
                "Requests": [
                    stats["pending_requests"],
                    stats["partially_matched_requests"],
                    stats["matched_requests"],
                    stats["fulfilled_requests"],
                ],
            }
        ).set_index("Status")
        st.bar_chart(status_df, color="#2C699A", height=250)

        st.markdown(
            f"""
            <div class="wc-card" style="padding:0.9rem 1.1rem;">
                <p style="font-size:0.86rem;">
                    <strong>Item Units Summary:</strong><br/>
                    • Requested: <strong>{stats['total_items_requested']}</strong> units
                    (<strong>{stats['total_items_matched']}</strong> matched so far)<br/>
                    • Donated: <strong>{stats['total_items_donated']}</strong> units
                    (<strong>{stats['total_items_allocated']}</strong> allocated,
                    <strong>{stats['total_items_available']}</strong> still available)
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.subheader("Recent Requests")
        if not requests:
            st.info("No requests yet. Use Quick Actions above to add one.")
        else:
            recent = sorted(
                requests, key=lambda r: r.get("created_at", ""), reverse=True
            )[:3]
            for req in recent:
                render_request_card(req)

    st.write("")

    # Concise 3-step overview
    st.subheader("How WarmConnect Works")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(
            """
            <div class="wc-card">
                <div class="wc-step-num">1</div>
                <h4>Post Need or Donation</h4>
                <p>Shelters or individuals submit needed items; donors list clean unused clothing with quantities.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s2:
        st.markdown(
            """
            <div class="wc-card">
                <div class="wc-step-num">2</div>
                <h4>Match by Item &amp; Locality</h4>
                <p>Smart matching pairs oldest open needs first, handles partial stock, and prevents double allocation.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with s3:
        st.markdown(
            """
            <div class="wc-card">
                <div class="wc-step-num">3</div>
                <h4>Track Until Fulfilled</h4>
                <p>Monitor progress bars and update statuses from <em>Pending</em> to <em>Fulfilled</em> once handed over.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
