"""WarmConnect – A Winter Help Network (Streamlit entry point)."""

from __future__ import annotations

import streamlit as st

from components.admin_page import render_admin_page
from components.donate_page import render_donate_page
from components.home_page import render_home_page
from components.matching_page import render_matching_page
from components.request_page import render_request_page
from components.theme import apply_winter_theme, render_backend_banner
from config import APP_NAME, APP_TAGLINE, get_config
from storage import get_storage_backend

PAGES = [
    "Home Dashboard",
    "Request Essentials",
    "Donate Essentials",
    "Smart Matching",
    "Admin Dashboard",
]

st.set_page_config(
    page_title=f"{APP_NAME} – {APP_TAGLINE}",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    apply_winter_theme()

    config = get_config()
    storage = get_storage_backend(config, allow_fallback=True)
    status = storage.get_status()

    # Initialize navigation state cleanly and apply any queued redirect
    # BEFORE the sidebar radio widget is created (keeps radio + buttons 100% synced).
    if "sidebar_nav" not in st.session_state:
        st.session_state["sidebar_nav"] = PAGES[0]
    pending_nav = st.session_state.pop("pending_nav", None)
    if pending_nav in PAGES:
        st.session_state["sidebar_nav"] = pending_nav

    def navigate_to(page_name: str) -> None:
        if page_name in PAGES:
            st.session_state["pending_nav"] = page_name
            st.rerun()

    with st.sidebar:
        st.markdown(f"## ❄️ {APP_NAME}")
        st.caption(APP_TAGLINE)
        st.divider()

        page = st.radio(
            "Navigation",
            options=PAGES,
            key="sidebar_nav",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Data Storage**")
        if status.is_fallback:
            st.markdown("🟡 Local JSON (Fallback)")
            st.caption("AWS is not connected.")
        elif status.active_backend == "dynamodb":
            st.markdown("🟢 AWS DynamoDB")
            st.caption(f"Region: {status.region}")
        else:
            st.markdown("🔵 Local JSON Storage")
            st.caption("Runs offline — no AWS connected.")

        st.divider()
        st.caption("Winter Hacks / Bharat Build Tour")

    # Show honest storage status cleanly at the top of the page.
    render_backend_banner(status)
    st.write("")

    if page == "Home Dashboard":
        render_home_page(storage, navigate_to)
    elif page == "Request Essentials":
        render_request_page(storage)
    elif page == "Donate Essentials":
        render_donate_page(storage)
    elif page == "Smart Matching":
        render_matching_page(storage)
    elif page == "Admin Dashboard":
        render_admin_page(storage)


if __name__ == "__main__":
    main()
