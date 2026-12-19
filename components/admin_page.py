"""Admin Dashboard page for WarmConnect."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.cards import render_kpi_card
from components.theme import render_demo_notice, render_hero
from config import DONATION_STATUSES, REQUEST_STATUSES
from services.demo_data import reset_to_demo_data
from services.matching_service import (
    compute_dashboard_stats,
    find_potential_matches,
    run_matching,
    update_request_status,
)
from storage.base import StorageBackend, StorageError


def render_admin_page(storage: StorageBackend) -> None:
    """Render the admin overview, filtered tables, exports, status updates, and data tools."""
    render_hero(
        title="Admin Dashboard",
        subtitle=(
            "Review all requests, donations, allocated vs. available stock, "
            "matching history, and update request statuses."
        ),
        eyebrow="🛠️ Operations & Oversight",
    )

    flash_msg = st.session_state.pop("admin_flash_msg", None)
    if flash_msg:
        st.success(flash_msg)

    flash_info = st.session_state.pop("admin_flash_info", None)
    if flash_info:
        st.info(flash_info)

    requests = storage.list_requests()
    donations = storage.list_donations()
    matches = storage.list_matches()
    stats = compute_dashboard_stats(requests, donations, matches)
    previews = find_potential_matches(requests, donations)

    if any(r.get("is_demo") for r in requests) or any(
        d.get("is_demo") for d in donations
    ):
        render_demo_notice()

    # Primary KPI row
    fulfillment_pct = (
        int(round((stats["fulfilled_requests"] / stats["total_requests"]) * 100))
        if stats["total_requests"] > 0
        else 0
    )
    open_requests = stats["pending_requests"] + stats["partially_matched_requests"]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Total Requests",
            stats["total_requests"],
            f"{open_requests} open • {fulfillment_pct}% fulfilled",
        )
    with c2:
        render_kpi_card(
            "Units Requested",
            stats["total_items_requested"],
            f"{stats['total_items_matched']} matched • {max(0, stats['total_items_requested'] - stats['total_items_matched'])} remaining",
            "warm",
        )
    with c3:
        render_kpi_card(
            "Units Allocated",
            stats["total_items_allocated"],
            f"Across {stats['total_matches']} match record(s)",
            "frost",
        )
    with c4:
        render_kpi_card(
            "Units Available",
            stats["total_items_available"],
            f"{stats['active_donations']} donation(s) still open",
            "success",
        )

    st.write("")

    # Charts side by side
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.subheader("Donation Stock by Item")
        if donations:
            item_rows: dict[str, dict[str, int]] = {}
            for d in donations:
                item = str(d.get("item_type", "Unknown"))
                bucket = item_rows.setdefault(item, {"Allocated": 0, "Available": 0})
                total = max(0, int(d.get("quantity_total", 0)))
                alloc = min(max(0, int(d.get("quantity_allocated", 0))), total)
                bucket["Allocated"] += alloc
                bucket["Available"] += total - alloc
            chart_df = pd.DataFrame.from_dict(item_rows, orient="index")
            st.bar_chart(chart_df, color=["#1E4E79", "#38BDF8"], height=240)
        else:
            st.info("No donation records yet.")

    with chart_right:
        st.subheader("Request Status Summary")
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
        st.bar_chart(status_df, color="#0F766E", height=240)

    st.write("")

    tab_req, tab_don, tab_mat, tab_manage = st.tabs(
        ["📥 Requests", "📦 Donations", "🔗 Matching", "⚙️ Manage Data"]
    )

    with tab_req:
        if not requests:
            st.info("No requests found.")
        else:
            rf1, rf2 = st.columns([1, 2])
            with rf1:
                req_status_filter = st.selectbox(
                    "Filter status",
                    options=["All"] + REQUEST_STATUSES,
                    key="admin_req_status_filter",
                )
            with rf2:
                req_search = st.text_input(
                    "Search requests",
                    placeholder="ID, name, locality, or item",
                    key="admin_req_search",
                ).strip().lower()

            filtered_reqs = requests
            if req_status_filter != "All":
                filtered_reqs = [
                    r for r in filtered_reqs if r.get("status") == req_status_filter
                ]
            if req_search:
                filtered_reqs = [
                    r
                    for r in filtered_reqs
                    if req_search in str(r.get("request_id", "")).lower()
                    or req_search in str(r.get("name", "")).lower()
                    or req_search in str(r.get("locality", "")).lower()
                    or req_search in str(r.get("item_type", "")).lower()
                ]

            req_rows = []
            for r in filtered_reqs:
                qty_req = int(r.get("quantity_requested", 0))
                qty_match = int(r.get("quantity_matched", 0))
                pct = int(round((qty_match / qty_req) * 100)) if qty_req > 0 else 0
                req_rows.append(
                    {
                        "Request ID": r.get("request_id"),
                        "Name": r.get("name"),
                        "Contact": r.get("contact"),
                        "Locality": r.get("locality"),
                        "Item": r.get("item_type"),
                        "Requested": qty_req,
                        "Matched": qty_match,
                        "Remaining": max(0, qty_req - qty_match),
                        "Progress": "100%" if r.get("status") == "Fulfilled" else f"{pct}%",
                        "Status": r.get("status"),
                        "Demo?": "Yes" if r.get("is_demo") else "No",
                        "Updated (UTC)": str(r.get("updated_at", ""))[:19].replace("T", " "),
                    }
                )
            req_df = pd.DataFrame(req_rows)
            if req_rows:
                st.dataframe(req_df, width="stretch", hide_index=True)
                st.download_button(
                    "⬇️ Export Requests CSV",
                    data=req_df.to_csv(index=False).encode("utf-8"),
                    file_name="warmconnect_requests.csv",
                    mime="text/csv",
                )
            else:
                st.info("No requests match your current filter.")

            st.divider()
            st.markdown("#### Update Request Status")
            req_options = {
                f"{r['request_id']} — {r['name']} ({r['item_type']}, {r['locality']}) [{r['status']}]": r["request_id"]
                for r in requests
            }
            u_col1, u_col2, u_col3 = st.columns([2.3, 1.2, 1])
            with u_col1:
                selected_label = st.selectbox(
                    "Select request", list(req_options.keys()), key="admin_req_select"
                )
                selected_req_id = req_options[selected_label]
            current_req = next(r for r in requests if r["request_id"] == selected_req_id)
            with u_col2:
                default_idx = (
                    REQUEST_STATUSES.index(current_req["status"])
                    if current_req.get("status") in REQUEST_STATUSES
                    else 0
                )
                new_status = st.selectbox(
                    "New status", REQUEST_STATUSES, index=default_idx, key="admin_status_select"
                )
            with u_col3:
                st.write("")
                st.write("")
                if st.button("Update Status", type="primary", width="stretch"):
                    try:
                        ok, msg = update_request_status(storage, selected_req_id, new_status)
                        if ok:
                            st.session_state["admin_flash_msg"] = msg
                            st.rerun()
                        else:
                            st.error(msg)
                    except StorageError as exc:
                        st.error(f"Could not update status: {exc}")

    with tab_don:
        if not donations:
            st.info("No donations found.")
        else:
            df1, df2 = st.columns([1, 2])
            with df1:
                don_status_filter = st.selectbox(
                    "Filter status",
                    options=["All"] + DONATION_STATUSES,
                    key="admin_don_status_filter",
                )
            with df2:
                don_search = st.text_input(
                    "Search donations",
                    placeholder="ID, donor, locality, or item",
                    key="admin_don_search",
                ).strip().lower()

            filtered_dons = donations
            if don_status_filter != "All":
                filtered_dons = [
                    d for d in filtered_dons if d.get("status") == don_status_filter
                ]
            if don_search:
                filtered_dons = [
                    d
                    for d in filtered_dons
                    if don_search in str(d.get("donation_id", "")).lower()
                    or don_search in str(d.get("name", "")).lower()
                    or don_search in str(d.get("locality", "")).lower()
                    or don_search in str(d.get("item_type", "")).lower()
                ]

            don_rows = []
            for d in filtered_dons:
                qty_total = int(d.get("quantity_total", 0))
                qty_alloc = min(max(0, int(d.get("quantity_allocated", 0))), qty_total)
                don_rows.append(
                    {
                        "Donation ID": d.get("donation_id"),
                        "Donor": d.get("name"),
                        "Contact": d.get("contact"),
                        "Locality": d.get("locality"),
                        "Item": d.get("item_type"),
                        "Total": qty_total,
                        "Allocated": qty_alloc,
                        "Available": max(0, qty_total - qty_alloc),
                        "Status": d.get("status"),
                        "Demo?": "Yes" if d.get("is_demo") else "No",
                        "Updated (UTC)": str(d.get("updated_at", ""))[:19].replace("T", " "),
                    }
                )
            don_df = pd.DataFrame(don_rows)
            if don_rows:
                st.dataframe(don_df, width="stretch", hide_index=True)
                st.download_button(
                    "⬇️ Export Donations CSV",
                    data=don_df.to_csv(index=False).encode("utf-8"),
                    file_name="warmconnect_donations.csv",
                    mime="text/csv",
                )
            else:
                st.info("No donations match your current filter.")

    with tab_mat:
        m_left, m_right = st.columns([2, 1])
        with m_left:
            st.markdown(
                f"**{len(matches)}** recorded match(es) • "
                f"**{len(previews)}** eligible pairing(s) ready to run."
            )
        with m_right:
            if st.button(
                "⚡ Run Smart Matching Now",
                type="primary",
                width="stretch",
                key="admin_run_match",
            ):
                try:
                    result = run_matching(storage)
                    if result.new_matches:
                        st.session_state["admin_flash_msg"] = (
                            f"Matched {result.total_units_matched} unit(s) across "
                            f"{len(result.new_matches)} new allocation(s)."
                        )
                    else:
                        st.session_state["admin_flash_info"] = (
                            "No new eligible matches found — all matching donations are "
                            "already allocated (zero duplicates created)."
                        )
                    st.rerun()
                except StorageError as exc:
                    st.error(f"Matching failed: {exc}")

        if not matches:
            st.info("No matching records yet.")
        else:
            match_rows = [
                {
                    "Match ID": m.get("match_id"),
                    "Request ID": m.get("request_id"),
                    "Requester": m.get("requester_name"),
                    "Donation ID": m.get("donation_id"),
                    "Donor": m.get("donor_name"),
                    "Item": m.get("item_type"),
                    "Locality": m.get("requester_locality"),
                    "Allocated Qty": m.get("quantity_allocated"),
                    "Req Left After": m.get("request_remaining_after"),
                    "Donor Left After": m.get("donation_remaining_after"),
                    "Matched (UTC)": str(m.get("matched_at", ""))[:19].replace("T", " "),
                    "Demo?": "Yes" if m.get("is_demo") else "No",
                }
                for m in sorted(
                    matches,
                    key=lambda x: x.get("matched_at", ""),
                    reverse=True,
                )
            ]
            match_df = pd.DataFrame(match_rows)
            for col_name in ("Req Left After", "Donor Left After"):
                match_df[col_name] = pd.to_numeric(
                    match_df[col_name], errors="coerce"
                ).astype("Int64")
            st.dataframe(match_df, width="stretch", hide_index=True)
            st.download_button(
                "⬇️ Export Match History CSV",
                data=match_df.to_csv(index=False).encode("utf-8"),
                file_name="warmconnect_matches.csv",
                mime="text/csv",
            )

    with tab_manage:
        st.markdown("#### Storage Status")
        status = storage.get_status()
        st.write(
            f"- **Active backend:** `{status.active_backend}` — {status.label}\n"
            f"- **Details:** {status.details}"
        )

        st.divider()
        st.markdown("#### Delete Individual Record")
        st.caption(
            "Useful for removing a single test entry without resetting the whole dataset. "
            "Records that already have allocations are protected from accidental deletion."
        )
        unallocated_reqs = [r for r in requests if int(r.get("quantity_matched", 0)) == 0]
        unallocated_dons = [d for d in donations if int(d.get("quantity_allocated", 0)) == 0]

        del_col1, del_col2 = st.columns(2)
        with del_col1:
            if unallocated_reqs:
                req_del_map = {
                    f"{r['request_id']} — {r['name']} ({r['item_type']})": r["request_id"]
                    for r in unallocated_reqs
                }
                chosen_req = st.selectbox(
                    "Unmatched request to delete",
                    options=list(req_del_map.keys()),
                    key="admin_del_req_sel",
                )
                confirm_del_req = st.checkbox(
                    "Confirm deleting this request", key="confirm_del_req"
                )
                if st.button(
                    "Delete Selected Request",
                    disabled=not confirm_del_req,
                    key="admin_del_req_btn",
                ):
                    target_id = req_del_map[chosen_req]
                    if storage.delete_request(target_id):
                        st.session_state["admin_flash_msg"] = f"Deleted request {target_id}."
                        st.rerun()
            else:
                st.caption("No unmatched requests available to delete.")

        with del_col2:
            if unallocated_dons:
                don_del_map = {
                    f"{d['donation_id']} — {d['name']} ({d['item_type']})": d["donation_id"]
                    for d in unallocated_dons
                }
                chosen_don = st.selectbox(
                    "Unallocated donation to delete",
                    options=list(don_del_map.keys()),
                    key="admin_del_don_sel",
                )
                confirm_del_don = st.checkbox(
                    "Confirm deleting this donation", key="confirm_del_don"
                )
                if st.button(
                    "Delete Selected Donation",
                    disabled=not confirm_del_don,
                    key="admin_del_don_btn",
                ):
                    target_id = don_del_map[chosen_don]
                    if storage.delete_donation(target_id):
                        st.session_state["admin_flash_msg"] = f"Deleted donation {target_id}."
                        st.rerun()
            else:
                st.caption("No unallocated donations available to delete.")

        st.divider()
        st.markdown("#### Reset to Fictional Demo Data")
        st.caption(
            "Restores the original fictional sample dataset in `data/*.json` before a demo."
        )
        confirm_reset = st.checkbox(
            "Yes, replace all current records with the fictional demo dataset.",
            key="confirm_demo_reset",
        )
        if st.button(
            "Load / Reset Fictional Demo Data",
            disabled=not confirm_reset,
        ):
            try:
                reset_to_demo_data(storage)
                st.session_state["admin_flash_msg"] = (
                    "Fictional demo dataset restored successfully."
                )
                st.rerun()
            except StorageError as exc:
                st.error(f"Failed to reset demo data: {exc}")
