from datetime import date
from pathlib import Path
import altair as alt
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
    page_title="Facilities & Admin Ops Command Center (Pro)",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Executive Theme & Crisp Status Badges ---
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #cbd5e1;
        border-left: 4px solid #1e3a8a;
        border-radius: 10px;
        padding: 14px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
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
    st.caption("Pro Edition • AI Triage, SLA Analytics & Watchdog")
    st.divider()

    agent = ComplaintTriageAgent()
    ai_active = bool(agent.api_key)
    st.markdown(
        f"**Triage Engine:** {'🟢 Gemini 2.5 Flash Active' if ai_active else '🟡 Rule-Based SLA Engine'}"
    )
    if not ai_active:
        st.caption("Add `GEMINI_API_KEY` in `.env` or Streamlit Secrets to enable LLM extraction.")

    st.divider()
    st.subheader("Quick Operations Controls")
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
st.title("Facilities & Admin Operations Command Center")
st.markdown(
    "Automated multi-channel complaint triage, SLA team routing, visual workload analytics, and proactive contract/PM watchdog alerts."
)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Open Work Orders", len(open_tickets), delta=f"{total_tickets} Total Logged")
k2.metric(
    "Urgent / High Open",
    urgent_high_count,
    delta="Immediate Dispatch" if urgent_high_count else "All Clear",
    delta_color="inverse",
)
k3.metric("Resolution Rate", f"{resolution_rate:.0f}%", delta=f"{resolved_tickets} Resolved")
k4.metric("Contracts / PMs Due", len(due_alerts))
k5.metric("Tracked Renewal & PM Spend", f"${upcoming_spend:,.0f}")

st.divider()

# --- Navigation Tabs ---
tab_analytics, tab_intake, tab_tracker, tab_watchdog = st.tabs(
    [
        "📊 1. Executive Analytics & Workload",
        "📨 2. Complaint Intake & AI Triage",
        "📋 3. Work-Order Register & Dispatch",
        "⏰ 4. Contracts & PM Watchdog",
    ]
)

# === TAB 1: EXECUTIVE ANALYTICS & WORKLOAD ===
with tab_analytics:
    c_left, c_right = st.columns([1.2, 1], gap="large")

    with c_left:
        st.subheader("Work Orders by Category & Priority")
        if not tickets_df.empty:
            chart_df = (
                tickets_df.groupby(["Category", "Priority"])
                .size()
                .reset_index(name="Tickets")
            )
            color_scale = alt.Scale(
                domain=["URGENT", "HIGH", "MEDIUM", "LOW"],
                range=["#dc2626", "#f59e0b", "#2563eb", "#16a34a"],
            )
            bar_chart = (
                alt.Chart(chart_df)
                .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
                .encode(
                    y=alt.Y("Category:N", sort="-x", title="Facility Category"),
                    x=alt.X("Tickets:Q", title="Number of Work Orders"),
                    color=alt.Color("Priority:N", scale=color_scale, title="Priority Tier"),
                    tooltip=["Category", "Priority", "Tickets"],
                )
                .properties(height=320)
            )
            st.altair_chart(bar_chart, use_container_width=True)
        else:
            st.info("No work orders logged yet. Process sample complaints or submit a new ticket.")

    with c_right:
        st.subheader("Open Workload by Assigned Team")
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
            st.dataframe(team_summary, use_container_width=True, hide_index=True)
        else:
            st.success("Zero open tickets across all facilities units.")

    st.divider()
    st.subheader("Upcoming Contract & Maintenance Financial Exposure")
    if not contracts_df.empty:
        fin_df = contracts_df.copy()
        fin_df["Est_Cost_USD"] = pd.to_numeric(fin_df["Est_Cost_USD"], errors="coerce").fillna(0)
        fin_chart = (
            alt.Chart(fin_df)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("Asset_or_Vendor:N", sort="-y", title="Asset / Vendor Contract"),
                y=alt.Y("Est_Cost_USD:Q", title="Estimated Cost (USD)"),
                color=alt.Color("Record_Type:N", title="Schedule Type"),
                tooltip=["Item_ID", "Asset_or_Vendor", "Due_Date", "Est_Cost_USD", "Alert_Status"],
            )
            .properties(height=300)
        )
        st.altair_chart(fin_chart, use_container_width=True)

# === TAB 2: COMPLAINT INTAKE & AI TRIAGE ===
with tab_intake:
    col_form, col_preview = st.columns([1.15, 1], gap="large")

    with col_form:
        st.subheader("Submit Inbound Complaint (Email / SMS / WhatsApp)")
        with st.form("complaint_form", clear_on_submit=True):
            c_source, c_sender = st.columns(2)
            source = c_source.selectbox("Channel", ["Email", "SMS Gateway", "WhatsApp", "Walk-In / Front Desk"])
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

# === TAB 3: WORK-ORDER REGISTER & DISPATCH ===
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
        default=["Open", "In Progress", "Resolved"],
    )
    cat_options = sorted(tickets_df["Category"].dropna().unique().tolist()) if not tickets_df.empty else []
    cat_filter = f3.multiselect("Filter by Category", cat_options, default=cat_options)

    filtered_df = (
        tickets_df[
            tickets_df["Priority"].isin(prio_filter)
            & tickets_df["Status"].isin(status_filter)
            & tickets_df["Category"].isin(cat_filter)
        ]
        if not tickets_df.empty
        else tickets_df
    )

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
        st.markdown("**Executive Exports & Dispatch**")
        d1, d2 = st.columns(2)
        d1.download_button(
            label="⬇️ Excel Dashboard (.xlsx)",
            data=TICKETS_PATH.read_bytes(),
            file_name="facilities_tickets_pro.xlsx",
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
            d2.download_button(
                label="📄 Dispatch Brief (.txt)",
                data=digest.encode("utf-8"),
                file_name="facilities_dispatch_report.txt",
                mime="text/plain",
                use_container_width=True,
            )
            with st.expander("Preview Team Dispatch Digest"):
                st.code(digest, language="text")

# === TAB 4: CONTRACTS & PREVENTIVE MAINTENANCE WATCHDOG ===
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