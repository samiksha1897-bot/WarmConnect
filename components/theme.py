"""Winter-inspired visual theme, hero banner, and backend badge for WarmConnect."""

from __future__ import annotations

import html

import streamlit as st

from storage.base import StorageStatus


def apply_winter_theme() -> None:
    """Inject clean, responsive winter-inspired CSS styling."""
    st.markdown(
        """
        <style>
            /* Global canvas & typography */
            .stApp {
                background: linear-gradient(180deg, #EEF5FB 0%, #F7FAFD 48%, #FFFFFF 100%);
                color: #162B40;
                font-family: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
            }

            /* Main container spacing */
            .block-container {
                padding-top: 1.5rem;
                padding-bottom: 2.8rem;
                max-width: 1180px;
            }

            h2, h3 {
                color: #14304B !important;
                letter-spacing: -0.01em;
            }

            /* Sidebar styling */
            section[data-testid="stSidebar"] {
                background: linear-gradient(180deg, #132C44 0%, #1E4466 100%);
                border-right: 1px solid rgba(255, 255, 255, 0.12);
            }
            section[data-testid="stSidebar"] * {
                color: #F0F6FC !important;
            }
            section[data-testid="stSidebar"] .stRadio [role="radiogroup"] {
                gap: 0.25rem;
            }
            section[data-testid="stSidebar"] .stRadio label {
                padding: 0.5rem 0.72rem;
                border-radius: 10px;
                transition: background 0.15s ease;
                border: 1px solid transparent;
            }
            section[data-testid="stSidebar"] .stRadio label:hover {
                background: rgba(255, 255, 255, 0.11);
            }
            section[data-testid="stSidebar"] hr {
                border-color: rgba(255, 255, 255, 0.18) !important;
            }

            /* Hero banner */
            .wc-hero {
                background: linear-gradient(135deg, #142F4A 0%, #204F76 58%, #3477A1 100%);
                color: #FFFFFF;
                padding: 1.85rem 2.15rem;
                border-radius: 18px;
                box-shadow: 0 10px 26px rgba(20, 47, 74, 0.14);
                margin-bottom: 1.25rem;
                border: 1px solid rgba(255, 255, 255, 0.12);
            }
            .wc-hero-eyebrow {
                display: inline-block;
                background: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.28);
                color: #FFF7ED;
                font-size: 0.75rem;
                font-weight: 600;
                letter-spacing: 0.05em;
                text-transform: uppercase;
                padding: 0.26rem 0.75rem;
                border-radius: 999px;
                margin-bottom: 0.65rem;
            }
            .wc-hero h1 {
                margin: 0;
                font-size: 2.05rem;
                font-weight: 700;
                line-height: 1.2;
                color: #FFFFFF;
            }
            .wc-hero p {
                margin: 0.5rem 0 0 0;
                font-size: 1rem;
                line-height: 1.55;
                color: #E6F1F8;
                max-width: 740px;
            }

            /* KPI metric cards */
            .wc-kpi {
                background: #FFFFFF;
                border: 1px solid #D7E5F2;
                border-top: 4px solid #2C699A;
                border-radius: 15px;
                padding: 1.1rem 1.2rem;
                box-shadow: 0 4px 14px rgba(20, 47, 74, 0.05);
                height: 100%;
            }
            .wc-kpi.warm { border-top-color: #D97706; }
            .wc-kpi.success { border-top-color: #0F766E; }
            .wc-kpi.frost { border-top-color: #0284C7; }
            .wc-kpi-label {
                font-size: 0.78rem;
                font-weight: 700;
                color: #4A6580;
                text-transform: uppercase;
                letter-spacing: 0.045em;
                margin-bottom: 0.35rem;
            }
            .wc-kpi-value {
                font-size: 2.05rem;
                font-weight: 700;
                color: #132A42;
                line-height: 1.12;
            }
            .wc-kpi-note {
                font-size: 0.82rem;
                color: #56708B;
                margin-top: 0.35rem;
                line-height: 1.38;
            }

            /* Section & record cards */
            .wc-card {
                background: #FFFFFF;
                border: 1px solid #DAE7F3;
                border-radius: 15px;
                padding: 1.15rem 1.3rem;
                box-shadow: 0 3px 12px rgba(20, 47, 74, 0.04);
                margin-bottom: 0.85rem;
            }
            .wc-card h4 {
                margin: 0 0 0.35rem 0;
                color: #15314E;
                font-size: 1.02rem;
                font-weight: 650;
            }
            .wc-card p {
                margin: 0;
                color: #46607B;
                font-size: 0.91rem;
                line-height: 1.48;
            }

            /* Progress bar inside cards */
            .wc-progress-wrap {
                margin-top: 0.65rem;
            }
            .wc-progress-meta {
                display: flex;
                justify-content: space-between;
                font-size: 0.8rem;
                color: #496581;
                margin-bottom: 0.25rem;
                font-weight: 600;
            }
            .wc-progress-track {
                width: 100%;
                height: 8px;
                background: #E6EFF7;
                border-radius: 999px;
                overflow: hidden;
            }
            .wc-progress-fill {
                height: 100%;
                border-radius: 999px;
                transition: width 0.25s ease;
            }
            .wc-fill-pending { background: #F59E0B; }
            .wc-fill-partial { background: #EA580C; }
            .wc-fill-matched { background: #0284C7; }
            .wc-fill-fulfilled { background: #16A34A; }
            .wc-fill-available { background: #0F766E; }
            .wc-fill-fully { background: #64748B; }

            /* Status legend cards */
            .wc-legend-card {
                background: #FFFFFF;
                border: 1px solid #DCE8F3;
                border-radius: 13px;
                padding: 0.95rem 1.05rem;
                height: 100%;
                box-shadow: 0 2px 8px rgba(20, 47, 74, 0.03);
            }
            .wc-legend-card p {
                margin: 0.45rem 0 0 0;
                font-size: 0.84rem;
                color: #4B6580;
                line-height: 1.45;
            }

            /* Next-steps confirmation box */
            .wc-next-steps {
                background: #F0F9FF;
                border: 1px solid #BAE6FD;
                border-left: 4px solid #0284C7;
                border-radius: 12px;
                padding: 0.9rem 1.1rem;
                color: #0C4A6E;
                font-size: 0.9rem;
                line-height: 1.5;
                margin-top: 0.65rem;
                margin-bottom: 0.9rem;
            }

            /* Matching highlight box */
            .wc-match-box {
                background: #F0FDF4;
                border: 1px solid #BBF7D0;
                border-left: 4px solid #16A34A;
                border-radius: 12px;
                padding: 0.95rem 1.15rem;
                color: #14532D;
                font-size: 0.9rem;
                line-height: 1.5;
                margin-bottom: 0.9rem;
            }

            /* Backend status pills */
            .wc-backend-pill {
                display: inline-flex;
                align-items: center;
                gap: 0.4rem;
                padding: 0.3rem 0.8rem;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 600;
                border: 1px solid transparent;
            }
            .wc-backend-json {
                background: #E8F1F8;
                color: #1B4965;
                border-color: #BDD4E7;
            }
            .wc-backend-dynamo {
                background: #E6F7F2;
                color: #0F5C4D;
                border-color: #A7E3D2;
            }

            /* Status badges */
            .wc-badge {
                display: inline-block;
                padding: 0.22rem 0.64rem;
                border-radius: 999px;
                font-size: 0.75rem;
                font-weight: 600;
                white-space: nowrap;
            }
            .wc-badge-pending { background: #FEF3C7; color: #92400E; }
            .wc-badge-partial { background: #FFEDD5; color: #9A3412; }
            .wc-badge-matched { background: #E0F2FE; color: #075985; }
            .wc-badge-fulfilled { background: #DCFCE7; color: #166534; }
            .wc-badge-available { background: #DCFCE7; color: #166534; }
            .wc-badge-fully { background: #E2E8F0; color: #334155; }
            .wc-badge-demo {
                background: #F1F5F9;
                color: #475569;
                border: 1px solid #CBD5E1;
                margin-left: 0.35rem;
            }

            /* Step circles */
            .wc-step-num {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                width: 28px;
                height: 28px;
                border-radius: 50%;
                background: #1D4E78;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 0.84rem;
                margin-bottom: 0.45rem;
            }

            /* Demo notice banner */
            .wc-demo-banner {
                background: #FFFBEB;
                border: 1px solid #FDE68A;
                border-left: 4px solid #D97706;
                border-radius: 10px;
                padding: 0.68rem 1rem;
                color: #78350F;
                font-size: 0.86rem;
                margin-bottom: 1rem;
            }

            /* Buttons */
            div.stButton > button,
            div.stFormSubmitButton > button,
            div.stDownloadButton > button {
                border-radius: 10px;
                font-weight: 600;
            }
            div.stButton > button[kind="primary"],
            div.stFormSubmitButton > button[kind="primary"] {
                background: linear-gradient(135deg, #1E4E79 0%, #2C699A 100%);
                border: none;
                box-shadow: 0 3px 10px rgba(30, 78, 121, 0.22);
            }
            div.stButton > button[kind="primary"]:hover,
            div.stFormSubmitButton > button[kind="primary"]:hover {
                background: linear-gradient(135deg, #163A5B 0%, #235780 100%);
            }

            /* Form container */
            div[data-testid="stForm"] {
                background: #FFFFFF;
                border: 1px solid #D7E5F2;
                border-radius: 16px;
                padding: 1.35rem 1.5rem;
                box-shadow: 0 4px 16px rgba(20, 47, 74, 0.05);
            }

            /* Tabs spacing */
            button[data-baseweb="tab"] {
                font-weight: 600;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(
    title: str,
    subtitle: str,
    eyebrow: str = "WarmConnect • Winter Help Network",
) -> None:
    """Render a consistent winter-themed header banner."""
    st.markdown(
        f"""
        <div class="wc-hero">
            <div class="wc-hero-eyebrow">{html.escape(eyebrow)}</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_backend_banner(status: StorageStatus) -> None:
    """Show the honest active storage backend badge."""
    safe_label = html.escape(status.label)
    safe_details = html.escape(status.details)

    if status.is_fallback:
        st.warning(
            f"**AWS DynamoDB is NOT connected.** Using **Local JSON Storage** instead.\n\n"
            f"**Reason:** {status.details}",
            icon="⚠️",
        )
        return

    if status.active_backend == "dynamodb":
        st.markdown(
            f'<div class="wc-backend-pill wc-backend-dynamo">☁️ {safe_label} — {safe_details}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="wc-backend-pill wc-backend-json">💾 {safe_label} — {safe_details}</div>',
            unsafe_allow_html=True,
        )


def render_demo_notice() -> None:
    """Display a short notice stating that sample records are fictional."""
    st.markdown(
        """
        <div class="wc-demo-banner">
            <strong>Demo Data:</strong> Entries marked <em>(Demo)</em> are fictional
            sample records stored locally in <code>data/*.json</code>.
        </div>
        """,
        unsafe_allow_html=True,
    )
