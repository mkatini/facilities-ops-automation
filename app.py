from datetime import date
from pathlib import Path
import zipfile
import altair as alt
import openpyxl
import pandas as pd
import streamlit as st
import ui
from src.complaint_agent import ComplaintTriageAgent
from src.email_listener import get_demo_complaints
from src.notifier import OpsNotifier
from src.tracker_updater import FacilitiesTrackerUpdater
from src.watchdog_alerts import ContractAndPMWatchdog
from templates.generate_templates import (
    create_contracts_pm_template,
    create_facilities_tickets_template,
)

st.set_page_config(
    page_title="Facilities & Admin Ops Command Center (Pro)",
    page_icon=":material/apartment:",
    layout="wide",
    initial_sidebar_state="auto",
)

ui.apply_styles()

TICKETS_PATH = Path("templates/facilities_tickets.xlsx")
CONTRACTS_PATH = Path("templates/contracts_pm_tracker.xlsx")

if not TICKETS_PATH.exists() or not zipfile.is_zipfile(TICKETS_PATH):
    create_facilities_tickets_template()
if not CONTRACTS_PATH.exists() or not zipfile.is_zipfile(CONTRACTS_PATH):
    create_contracts_pm_template()


def load_tickets_df() -> pd.DataFrame:
    wb = openpyxl.load_workbook(TICKETS_PATH, data_only=True)
    ws = wb["Active_Tickets"]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) <= 1:
        return pd.DataFrame(columns=rows[0])
    return pd.DataFrame(rows[1:], columns=rows[0])


def load_contracts_df() -> pd.DataFrame:
    wb = openpyxl.load_workbook(CONTRACTS_PATH, data_only=True)
    ws = wb["Contracts_And_PM"]
    rows = list(ws.iter_rows(values_only=True))
    if len(rows) <= 1:
        return pd.DataFrame(columns=rows[0])
    return pd.DataFrame(rows[1:], columns=rows[0])


def update_ticket_status(ticket_id: str, new_status: str):
    wb = openpyxl.load_workbook(TICKETS_PATH)
    ws = wb["Active_Tickets"]
    for row_idx in range(2, ws.max_row + 1):
        if str(ws.cell(row=row_idx, column=1).value) == ticket_id:
            ws.cell(row=row_idx, column=11).value = new_status
            break
    wb.save(TICKETS_PATH)


def append_contract_item(record: list):
    wb = openpyxl.load_workbook(CONTRACTS_PATH)
    ws = wb["Contracts_And_PM"]
    ws.append(record)
    wb.save(CONTRACTS_PATH)


# --- Sidebar Controls ---
with st.sidebar:
    agent = ComplaintTriageAgent()
    ai_active = bool(agent.api_key)
    ui.sidebar_brand("Gemini 2.5 Flash triage" if ai_active else "Rule-based triage", ai_active)
    if not ai_active:
        st.caption("Add `GEMINI_API_KEY` in `.env` or Streamlit Secrets to enable LLM extraction.")

    st.divider()
    st.subheader("Demo controls")
    if st.button("Process sample inbox", icon=":material/inbox:", width="stretch"):
        updater = FacilitiesTrackerUpdater(str(TICKETS_PATH))
        for item in get_demo_complaints():
            triaged = agent.evaluate(
                sender=item["sender"],
                subject=item["subject"],
                body=item["body"],
                source=item["source"],
            )
            updater.append_ticket(triaged)
        st.toast("4 sample complaints triaged and logged!", icon="✅")
        st.rerun()

    if st.button("Reset starter data", icon=":material/restart_alt:", width="stretch"):
        create_facilities_tickets_template()
        create_contracts_pm_template()
        st.toast("Reset both Excel workbooks to clean starter state.", icon="🧹")
        st.rerun()

# --- Load Current Operational Data ---
tickets_df = load_tickets_df()
watchdog = ContractAndPMWatchdog(str(CONTRACTS_PATH))
due_alerts = watchdog.scan_due_items(reference_date=date.today())
contracts_df = load_contracts_df()

total_tickets = len(tickets_df)
resolved_tickets = (tickets_df["Status"] == "Resolved").sum() if not tickets_df.empty else 0
open_tickets = tickets_df[tickets_df["Status"] != "Resolved"] if not tickets_df.empty else tickets_df
urgent_high_count = (
    open_tickets[open_tickets["Priority"].isin(["URGENT", "HIGH"])].shape[0]
    if not open_tickets.empty
    else 0
)
resolution_rate = (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0.0

upcoming_spend = (
    pd.to_numeric(contracts_df["Est_Cost_USD"], errors="coerce").fillna(0).sum()
    if not contracts_df.empty
    else 0
)

# --- Main Header & Executive KPI Strip ---
ui.masthead(
    "Facilities and admin operations",
    "Complaint triage, work-order dispatch and contract renewals in one place.",
)
ui.summary_band([
    ("Open work orders", len(open_tickets), f"{total_tickets} logged in total", False),
    ("Urgent or high, open", urgent_high_count,
     "Needs dispatch" if urgent_high_count else "All clear", bool(urgent_high_count)),
    ("Resolution rate", f"{resolution_rate:.0f}%", f"{resolved_tickets} resolved", False),
    ("Contracts and PMs due", len(due_alerts),
     "Needs review" if due_alerts else "All clear", bool(due_alerts)),
    ("Renewal and PM spend", f"${upcoming_spend:,.0f}", "Tracked estimate", False),
])

# --- Navigation Tabs ---
tab_analytics, tab_intake, tab_tracker, tab_watchdog = st.tabs(
    ["Overview", "New complaint", "Work orders", "Contracts and maintenance"]
)

# === TAB 1: EXECUTIVE ANALYTICS & WORKLOAD ===
with tab_analytics:
    c_left, c_right = st.columns([1.2, 1], gap="large")

    with c_left:
        st.subheader("Work orders by category and priority")
        if not tickets_df.empty:
            chart_df = (
                tickets_df.groupby(["Category", "Priority"])
                .size()
                .reset_index(name="Tickets")
            )
            color_scale = alt.Scale(
                domain=ui.PRIORITIES,
                range=ui.PRIORITY_COLORS,
            )
            bar_chart = (
                alt.Chart(chart_df)
                .mark_bar(size=20)
                .encode(
                    y=alt.Y("Category:N", sort="-x", title=None),
                    x=alt.X("Tickets:Q", title="Work orders", axis=alt.Axis(tickMinStep=1)),
                    color=alt.Color("Priority:N", scale=color_scale, title=None),
                    tooltip=["Category", "Priority", "Tickets"],
                )
                .properties(height=320)
            )
            st.altair_chart(ui.style_chart(bar_chart), width="stretch", theme=None)
        else:
            st.info("No work orders logged yet. Process sample complaints or submit a new ticket.")

    with c_right:
        st.subheader("Open workload by team")
        if not open_tickets.empty:
            team_summary = (
                open_tickets.groupby("Assigned_Team")
                .agg(
                    Open_Tickets=("Ticket_ID", "count"),
                    Urgent_High=("Priority", lambda s: s.isin(["URGENT", "HIGH"]).sum()),
                )
                .reset_index()
                .sort_values(by=["Urgent_High", "Open_Tickets"], ascending=False)
            )
            st.dataframe(
                team_summary,
                width="stretch",
                hide_index=True,
                column_config={
                    "Assigned_Team": "Team",
                    "Open_Tickets": "Open",
                    "Urgent_High": "Urgent or high",
                },
            )
        else:
            st.success("Zero open tickets across all facilities units.")

    st.subheader("Upcoming contract and maintenance costs")
    if not contracts_df.empty:
        fin_df = contracts_df.copy()
        fin_df["Est_Cost_USD"] = pd.to_numeric(fin_df["Est_Cost_USD"], errors="coerce").fillna(0)
        fin_chart = (
            alt.Chart(fin_df)
            .mark_bar(size=20)
            .encode(
                y=alt.Y("Asset_or_Vendor:N", sort="-x", title=None),
                x=alt.X("Est_Cost_USD:Q", title="Estimated cost (USD)"),
                color=alt.Color("Record_Type:N", scale=alt.Scale(range=[ui.NAVY, ui.TEAL])),
                tooltip=["Item_ID", "Asset_or_Vendor", "Due_Date", "Est_Cost_USD", "Alert_Status"],
            )
            .properties(height=alt.Step(34))
        )
        st.altair_chart(ui.style_chart(fin_chart), width="stretch", theme=None)

# === TAB 2: COMPLAINT INTAKE & AI TRIAGE ===
with tab_intake:
    col_form, col_preview = st.columns([1.15, 1], gap="large")

    with col_form:
        st.subheader("Log a complaint")
        with st.form("complaint_form", clear_on_submit=True):
            c_source, c_sender = st.columns(2)
            source = c_source.selectbox("Channel", ["Email", "SMS Gateway", "WhatsApp", "Walk-In / Front Desk"])
            sender = c_sender.text_input("Sender email or phone", value="staff.member@company.com")
            subject = st.text_input(
                "Subject",
                placeholder="e.g., Water leak under 2nd floor pantry sink",
            )
            body = st.text_area(
                "Details and location",
                height=130,
                placeholder="Describe the issue, floor/room location, and any safety impact...",
            )
            submitted = st.form_submit_button("Log work order", type="primary", width="stretch")

        if submitted:
            if not subject.strip() and not body.strip():
                st.warning("Please enter a subject or complaint description before submitting.")
            else:
                triaged = agent.evaluate(sender=sender, subject=subject, body=body, source=source)
                updater = FacilitiesTrackerUpdater(str(TICKETS_PATH))
                new_id = updater.append_ticket(triaged)
                triaged["ticket_id"] = new_id
                st.session_state["last_triaged"] = triaged
                st.rerun()

    with col_preview:
        st.subheader("Latest triage result")
        last = st.session_state.get("last_triaged")
        if last:
            ui.ticket_card(last)

            notifier = OpsNotifier()
            dispatch_txt = notifier.format_dispatch_report([last])
            with st.expander("Preview dispatch email"):
                st.code(dispatch_txt, language="text")
        else:
            st.info(
                "Log a complaint to see its priority, team, deadline and dispatch email here."
            )

# === TAB 3: WORK-ORDER REGISTER & DISPATCH ===
with tab_tracker:
    st.subheader("Work-order register")

    f1, f2, f3 = st.columns(3)
    prio_filter = f1.multiselect(
        "Priority",
        ["URGENT", "HIGH", "MEDIUM", "LOW"],
        default=["URGENT", "HIGH", "MEDIUM", "LOW"],
    )
    status_filter = f2.multiselect(
        "Status",
        ["Open", "In Progress", "Resolved"],
        default=["Open", "In Progress", "Resolved"],
    )
    cat_options = sorted(tickets_df["Category"].dropna().unique().tolist()) if not tickets_df.empty else []
    cat_filter = f3.multiselect("Category", cat_options, default=cat_options)

    filtered_df = (
        tickets_df[
            tickets_df["Priority"].isin(prio_filter)
            & tickets_df["Status"].isin(status_filter)
            & tickets_df["Category"].isin(cat_filter)
        ]
        if not tickets_df.empty
        else tickets_df
    )

    st.dataframe(filtered_df, width="stretch", hide_index=True, column_config=ui.column_labels(filtered_df))

    col_act1, col_act2 = st.columns([1.2, 1], gap="large")
    with col_act1:
        st.markdown("**Update a status**")
        if not tickets_df.empty:
            u1, u2, u3 = st.columns([1.2, 1.2, 1], vertical_alignment="bottom")
            sel_ticket = u1.selectbox("Ticket", tickets_df["Ticket_ID"].tolist())
            new_stat = u2.selectbox("New status", ["Open", "In Progress", "Resolved"])
            if u3.button("Update status", type="primary", width="stretch"):
                update_ticket_status(sel_ticket, new_stat)
                st.toast(f"Updated {sel_ticket} -> {new_stat}", icon="✅")
                st.rerun()

    with col_act2:
        st.markdown("**Export**")
        d1, d2 = st.columns(2)
        d1.download_button(
            label="Excel dashboard",
            icon=":material/download:",
            data=TICKETS_PATH.read_bytes(),
            file_name="facilities_tickets_pro.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
        if not filtered_df.empty:
            notifier = OpsNotifier()
            records = [
                {
                    "ticket_id": r["Ticket_ID"],
                    "priority": r["Priority"],
                    "category": r["Category"],
                    "assigned_team": r["Assigned_Team"],
                    "location": r["Location"],
                    "issue_summary": r["Issue_Summary"],
                    "sla_due_by": r["SLA_Due_By"],
                    "source": r["Source"],
                    "sender": r["Sender"],
                }
                for _, r in filtered_df.iterrows()
            ]
            digest = notifier.format_dispatch_report(records)
            d2.download_button(
                label="Dispatch brief",
                icon=":material/description:",
                data=digest.encode("utf-8"),
                file_name="facilities_dispatch_report.txt",
                mime="text/plain",
                width="stretch",
            )
            with st.expander("Preview dispatch digest"):
                st.code(digest, language="text")

# === TAB 4: CONTRACTS & PREVENTIVE MAINTENANCE WATCHDOG ===
with tab_watchdog:
    w_left, w_right = st.columns([1.4, 1], gap="large")

    with w_left:
        st.subheader("Maintenance and contract schedule")
        st.dataframe(contracts_df, width="stretch", hide_index=True, column_config=ui.column_labels(contracts_df))

        st.download_button(
            label="Download tracker",
            icon=":material/download:",
            data=CONTRACTS_PATH.read_bytes(),
            file_name="contracts_pm_tracker.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        if due_alerts:
            notifier = OpsNotifier()
            alert_digest = notifier.format_watchdog_report(due_alerts)
            with st.expander("Preview alert digest"):
                st.code(alert_digest, language="text")

    with w_right:
        st.subheader("Add a schedule")
        with st.form("add_contract_form", clear_on_submit=True):
            item_id = st.text_input("Record ID", value=f"PM-{103 + len(contracts_df)}")
            rec_type = st.selectbox("Record type", ["Preventive Maintenance", "Vendor Contract"])
            asset_vendor = st.text_input("Asset or vendor name", placeholder="e.g., Fire Suppression Annual Inspection")
            category = st.selectbox(
                "Category",
                ["HVAC", "Electrical", "Plumbing", "Vertical Transport", "Fire & Safety", "Cleaning & Grounds", "General Admin"],
            )
            location = st.text_input("Facility or location", value="Main Building")
            owner_email = st.text_input("Owner email", value="facilities@example.com")
            due_dt = st.date_input("Next due date", value=date.today())
            freq = st.selectbox("Frequency", ["Monthly", "Quarterly", "Semi-Annual", "Annual"])
            est_cost = st.number_input("Estimated cost (USD)", min_value=0, value=500, step=50)
            add_btn = st.form_submit_button("Add to schedule", type="primary", width="stretch")

        if add_btn:
            if not asset_vendor.strip():
                st.warning("Please enter an asset or vendor name.")
            else:
                append_contract_item(
                    [
                        item_id,
                        rec_type,
                        asset_vendor,
                        category,
                        location,
                        owner_email,
                        due_dt.isoformat(),
                        freq,
                        est_cost,
                        "Pending Check",
                    ]
                )
                st.toast(f"Added {item_id} to watchdog schedule!", icon="📅")
                st.rerun()