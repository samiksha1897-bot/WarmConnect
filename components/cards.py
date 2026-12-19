"""Reusable KPI cards, status pills, progress bars, and record display helpers."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

STATUS_EXPLANATIONS = {
    "Pending": "No donations matched yet. Waiting for an item + locality match.",
    "Partially Matched": "Some units are allocated, but more are still needed.",
    "Matched": "100% of requested units are allocated and ready for handover.",
    "Fulfilled": "Items have been delivered and marked complete by the admin.",
}


def status_badge_html(status: str) -> str:
    """Return an HTML badge span for a request or donation status."""
    mapping = {
        "Pending": "wc-badge-pending",
        "Partially Matched": "wc-badge-partial",
        "Matched": "wc-badge-matched",
        "Fulfilled": "wc-badge-fulfilled",
        "Available": "wc-badge-available",
        "Partially Allocated": "wc-badge-matched",
        "Fully Allocated": "wc-badge-fully",
    }
    css_class = mapping.get(status, "wc-badge-fully")
    return f'<span class="wc-badge {css_class}">{html.escape(status)}</span>'


def _progress_fill_class(status: str) -> str:
    mapping = {
        "Pending": "wc-fill-pending",
        "Partially Matched": "wc-fill-partial",
        "Matched": "wc-fill-matched",
        "Fulfilled": "wc-fill-fulfilled",
        "Available": "wc-fill-available",
        "Partially Allocated": "wc-fill-matched",
        "Fully Allocated": "wc-fill-fully",
    }
    return mapping.get(status, "wc-fill-matched")


def render_kpi_card(
    label: str,
    value: str | int,
    note: str = "",
    variant: str = "default",
) -> None:
    """Render a styled winter KPI card."""
    variant_class = variant if variant in ("warm", "success", "frost") else ""
    note_html = f'<div class="wc-kpi-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="wc-kpi {variant_class}">
            <div class="wc-kpi-label">{html.escape(label)}</div>
            <div class="wc-kpi-value">{html.escape(str(value))}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_request_card(
    record: dict[str, Any],
    *,
    show_status_help: bool = False,
) -> None:
    """Render a summary card with a visual match progress bar for one request."""
    req_id = html.escape(str(record.get("request_id", "")))
    name = html.escape(str(record.get("name", "")))
    locality = html.escape(str(record.get("locality", "")))
    item = html.escape(str(record.get("item_type", "")))
    desc = html.escape(str(record.get("description", "") or "No extra notes provided."))
    status = str(record.get("status", "Pending"))
    qty_req = max(0, int(record.get("quantity_requested", 0)))
    qty_matched = min(max(0, int(record.get("quantity_matched", 0))), qty_req)
    qty_remaining = max(0, qty_req - qty_matched)
    pct = int(round((qty_matched / qty_req) * 100)) if qty_req > 0 else 0
    if status == "Fulfilled":
        bar_pct = 100
        left_text = f"Delivered / Fulfilled ({qty_matched} of {qty_req} matched)"
        right_text = "Complete"
    else:
        bar_pct = pct
        left_text = f"Progress: {qty_matched} of {qty_req} units matched ({pct}%)"
        right_text = (
            f"{qty_remaining} unit(s) still needed"
            if qty_remaining > 0
            else "All units matched"
        )

    demo_tag = (
        '<span class="wc-badge wc-badge-demo">Demo</span>'
        if record.get("is_demo")
        else ""
    )
    help_line = ""
    if show_status_help:
        meaning = html.escape(STATUS_EXPLANATIONS.get(status, ""))
        if meaning:
            help_line = (
                f'<p style="margin-top:0.45rem; font-size:0.82rem; color:#526C86;">'
                f'<strong>Status meaning:</strong> {meaning}</p>'
            )

    fill_class = _progress_fill_class(status)
    st.markdown(
        f"""
        <div class="wc-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.75rem; flex-wrap:wrap;">
                <div>
                    <h4 style="margin-bottom:0.2rem;">{item} &middot; {name} {demo_tag}</h4>
                    <p style="font-size:0.83rem; color:#5C7691;">
                        <strong>{req_id}</strong> &nbsp;|&nbsp; 📍 {locality}
                    </p>
                </div>
                <div>{status_badge_html(status)}</div>
            </div>
            <div class="wc-progress-wrap">
                <div class="wc-progress-meta">
                    <span>{html.escape(left_text)}</span>
                    <span>{html.escape(right_text)}</span>
                </div>
                <div class="wc-progress-track">
                    <div class="wc-progress-fill {fill_class}" style="width:{bar_pct}%;"></div>
                </div>
            </div>
            <p style="margin-top:0.55rem;">{desc}</p>
            {help_line}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_donation_card(record: dict[str, Any]) -> None:
    """Render a summary card with an allocation progress bar for one donation."""
    don_id = html.escape(str(record.get("donation_id", "")))
    name = html.escape(str(record.get("name", "")))
    locality = html.escape(str(record.get("locality", "")))
    item = html.escape(str(record.get("item_type", "")))
    desc = html.escape(str(record.get("description", "") or "No extra notes provided."))
    status = str(record.get("status", "Available"))
    qty_total = max(0, int(record.get("quantity_total", 0)))
    qty_alloc = min(max(0, int(record.get("quantity_allocated", 0))), qty_total)
    qty_avail = max(0, qty_total - qty_alloc)
    pct_alloc = int(round((qty_alloc / qty_total) * 100)) if qty_total > 0 else 0
    demo_tag = (
        '<span class="wc-badge wc-badge-demo">Demo</span>'
        if record.get("is_demo")
        else ""
    )

    fill_class = _progress_fill_class(status)
    left_text = f"Allocated: {qty_alloc} of {qty_total} units ({pct_alloc}%)"
    right_text = (
        f"{qty_avail} unit(s) available"
        if qty_avail > 0
        else "All units allocated"
    )
    st.markdown(
        f"""
        <div class="wc-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.75rem; flex-wrap:wrap;">
                <div>
                    <h4 style="margin-bottom:0.2rem;">{item} &middot; {name} {demo_tag}</h4>
                    <p style="font-size:0.83rem; color:#5C7691;">
                        <strong>{don_id}</strong> &nbsp;|&nbsp; 📍 {locality}
                    </p>
                </div>
                <div>{status_badge_html(status)}</div>
            </div>
            <div class="wc-progress-wrap">
                <div class="wc-progress-meta">
                    <span>{html.escape(left_text)}</span>
                    <span>{html.escape(right_text)}</span>
                </div>
                <div class="wc-progress-track">
                    <div class="wc-progress-fill {fill_class}" style="width:{pct_alloc}%;"></div>
                </div>
            </div>
            <p style="margin-top:0.55rem;">{desc}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
