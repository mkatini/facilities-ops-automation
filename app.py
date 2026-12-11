from datetime import date, datetime
from pathlib import Path
import openpyxl
import pandas as pd
import streamlit as st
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
    page_title="Facilities & Admin Ops Command Center",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom Styling for Crisp Status Badges & Clean Cards ---
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px 18px;
    }
    .badge-urgent { background:#fee2e2; color:#991b1b; padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.8rem; }
    .badge-high { background:#fef3c7; color:#92400e; padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.8rem; }
    .badge-medium { background:#dbeafe; color:#1e40af; padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.8rem; }
    .badge-low { background:#dcfce7; color:#166534; padding:3px 10px; border-radius:12px; font-weight:700; font-size:0.8rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

TICKETS_PATH = Path("templates/facilities_tickets.xlsx")
CONTRACTS_PATH = Path("templates/contracts_pm_tracker.xlsx")

# Ensure starter workbooks exist on first launch (e.g., Streamlit Cloud)
if not TICKETS_PATH.exists():
    create_facilities_tickets_template()
if not CONTRACTS_PATH.exists():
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
    st.title("🏢 Ops Command Center")
    st.caption("Agentic Facilities Triage & Contract Watchdog")
    st.divider()

    agent = ComplaintTriageAgent()
    ai_active = bool(agent.api_key)
    st.markdown(
        f"**Triage Engine:** {'🟢 Gemini 2.5 Flash Active' if ai_active else '🟡 Rule-Based SLA Engine'}"
    )
    if not ai_active:
        st.caption("Add `GEMINI_API_KEY` in `.env` or Streamlit Secrets to enable LLM extraction.")

    st.divider()
    st.subheader("Quick Demo Actions")
    if st.button("📥 Process Sample Inbox (4 Complaints)", use_container_width=True):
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

    if st.button("🔄 Reset Starter Templates", use_container_width=True):
        create_facilities_tickets_template()
        create_contracts_pm_template()
        st.toast("Reset both Excel templates to clean starter state.", icon="🧹")
        st.rerun()

# --- Load Current Operational Data ---
tickets_df = load_tickets_df()
contracts_df = load_contracts_df()

open_tickets = tickets_df[tickets_df["Status"] != "Resolved"] if not tickets_df.empty else tickets_df
urgent_high_count = (
    open_tickets[open_tickets["Priority"].isin(["URGENT", "HIGH"])].shape[0]
    if not open_tickets.empty
    else 0
)

watchdog = ContractAndPMWatchdog(str(CONTRACTS_PATH))
due_alerts = watchdog.scan_due_items(reference_date=date.today())
contracts_df = load_contracts_df()  # Reload after watchdog status update

upcoming_spend = (
    pd.to_numeric(contracts_df["Est_Cost_USD"], errors="coerce").fillna(0).sum()
    if not contracts_df.empty
    else 0
)

# --- Main Header & KPI Strip ---
st.title("Facilities & Admin Operations Command Center")
st.markdown(
    "Automated complaint classification, SLA dispatch routing, and proactive contract & preventive maintenance tracking."
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Open Work Orders", len(open_tickets))
k2.metric("Urgent / High Priority", urgent_high_count, delta="Immediate Action" if urgent_high_count else "Clear", delta_color="inverse")
k3.metric("Contracts / PMs Due", len(due_alerts))
k4.metric("Tracked Renewal & PM Budget", f"${upcoming_spend:,.0f}")

st.divider()

# --- Navigation Tabs ---
tab_intake, tab_tracker, tab_watchdog = st.tabs(
    [
        "📨 1. Complaint Intake & AI Triage",
        "📋 2. Work-Order Tracker & Dispatch",
        "⏰ 3. Contracts & Maintenance Watchdog",
    ]
)

# === TAB 1: COMPLAINT INTAKE & AI TRIAGE ===
with tab_intake:
    col_form, col_preview = st.columns([1.15, 1], gap="large")

    with col_form:
        st.subheader("Submit Inbound Complaint (Email / SMS)")
        with st.form("complaint_form", clear_on_submit=True):
            c_source, c_sender = st.columns(2)
            source = c_source.selectbox("Channel", ["Email", "SMS Gateway", "Walk-In / Front Desk", "WhatsApp"])
            sender = c_sender.text_input("Sender Email or Phone", value="staff.member@company.com")
            subject = st.text_input(
                "Subject / Short Headline",
                placeholder="e.g., Water leak under 2nd floor pantry sink",
            )
            body = st.text_area(
                "Complaint Details & Location",
                height=130,
                placeholder="Describe the issue, floor/room location, and any safety impact...",
            )
            submitted = st.form_submit_button("Evaluate & Log Work Order", type="primary", use_container_width=True)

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
        st.subheader("Latest Triage Assessment")
        last = st.session_state.get("last_triaged")
        if last:
            prio = last["priority"]
            badge_cls = f"badge-{prio.lower()}"
            st.markdown(
                f"**Ticket ID:** `{last['ticket_id']}` &nbsp; <span class='{badge_cls}'>{prio}</span>",
                unsafe_allow_html=True,
            )
            st.markdown(f"- **Category:** {last['category']}")
            st.markdown(f"- **Assigned Unit:** {last['assigned_team']}")
            st.markdown(f"- **Detected Location:** {last['location']}")
            st.markdown(f"- **SLA Target Deadline:** `{last['sla_due_by']}`")
            st.markdown(f"- **Summary:** {last['issue_summary']}")

            notifier = OpsNotifier()
            dispatch_txt = notifier.format_dispatch_report([last])
            with st.expander("Preview Facilities Dispatch Email", expanded=True):
                st.code(dispatch_txt, language="text")
        else:
            st.info(
                "Submit a complaint on the left—or click **Process Sample Inbox** in the sidebar—to inspect live AI classification, SLA assignment, and dispatch formatting."
            )

# === TAB 2: WORK-ORDER TRACKER & DISPATCH ===
with tab_tracker:
    st.subheader("Live Facilities Work-Order Register")

    f1, f2, f3 = st.columns(3)
    prio_filter = f1.multiselect(
        "Filter by Priority",
        ["URGENT", "HIGH", "MEDIUM", "LOW"],
        default=["URGENT", "HIGH", "MEDIUM", "LOW"],
    )
    status_filter = f2.multiselect(
        "Filter by Status",
        ["Open", "In Progress", "Resolved"],
        default=["Open", "In Progress"],
    )
    cat_options = sorted(tickets_df["Category"].dropna().unique().tolist()) if not tickets_df.empty else []
    cat_filter = f3.multiselect("Filter by Category", cat_options, default=cat_options)

    filtered_df = tickets_df[
        tickets_df["Priority"].isin(prio_filter)
        & tickets_df["Status"].isin(status_filter)
        & tickets_df["Category"].isin(cat_filter)
    ] if not tickets_df.empty else tickets_df

    st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    col_act1, col_act2 = st.columns([1.2, 1], gap="large")
    with col_act1:
        st.markdown("**Quick Status Update**")
        if not tickets_df.empty:
            u1, u2, u3 = st.columns([1.2, 1.2, 1])
            sel_ticket = u1.selectbox("Select Ticket ID", tickets_df["Ticket_ID"].tolist())
            new_stat = u2.selectbox("New Status", ["Open", "In Progress", "Resolved"])
            if u3.button("Update Status", use_container_width=True):
                update_ticket_status(sel_ticket, new_stat)
                st.toast(f"Updated {sel_ticket} -> {new_stat}", icon="✅")
                st.rerun()

    with col_act2:
        st.markdown("**Export & Dispatch**")
        d1, d2 = st.columns(2)
        d1.download_button(
            label="⬇️ Download Tickets (.xlsx)",
            data=TICKETS_PATH.read_bytes(),
            file_name="facilities_tickets.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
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
            with st.expander("Generate Team Dispatch Digest"):
                st.code(digest, language="text")

# === TAB 3: CONTRACTS & PREVENTIVE MAINTENANCE WATCHDOG ===
with tab_watchdog:
    w_left, w_right = st.columns([1.4, 1], gap="large")

    with w_left:
        st.subheader("Contracts & Preventive Maintenance Schedule")
        st.dataframe(contracts_df, use_container_width=True, hide_index=True)

        st.download_button(
            label="⬇️ Download Contracts & PM Tracker (.xlsx)",
            data=CONTRACTS_PATH.read_bytes(),
            file_name="contracts_pm_tracker.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        if due_alerts:
            notifier = OpsNotifier()
            alert_digest = notifier.format_watchdog_report(due_alerts)
            with st.expander("Preview Automated Watchdog Alert Digest", expanded=True):
                st.code(alert_digest, language="text")

    with w_right:
        st.subheader("Add Contract or Service Schedule")
        with st.form("add_contract_form", clear_on_submit=True):
            item_id = st.text_input("Record ID", value=f"PM-{103 + len(contracts_df)}")
            rec_type = st.selectbox("Record Type", ["Preventive Maintenance", "Vendor Contract"])
            asset_vendor = st.text_input("Asset or Vendor Name", placeholder="e.g., Fire Suppression Annual Inspection")
            category = st.selectbox(
                "Category",
                ["HVAC", "Electrical", "Plumbing", "Vertical Transport", "Fire & Safety", "Cleaning & Grounds", "General Admin"],
            )
            location = st.text_input("Facility / Location", value="Main Building")
            owner_email = st.text_input("Responsible Owner Email", value="facilities@example.com")
            due_dt = st.date_input("Next Due Date", value=date.today())
            freq = st.selectbox("Frequency", ["Monthly", "Quarterly", "Semi-Annual", "Annual"])
            est_cost = st.number_input("Estimated Cost ($)", min_value=0, value=500, step=50)
            add_btn = st.form_submit_button("Add to Watchdog Schedule", type="primary", use_container_width=True)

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