from datetime import date, timedelta
from src.complaint_agent import ComplaintTriageAgent
from src.tracker_updater import FacilitiesTrackerUpdater
from src.watchdog_alerts import ContractAndPMWatchdog
from templates.generate_templates import (
    create_contracts_pm_template,
    create_facilities_tickets_template,
)


def test_urgent_plumbing_classification():
    agent = ComplaintTriageAgent()
    ticket = agent.evaluate(
        sender="staff@company.com",
        subject="Burst pipe in basement",
        body="Water flooding the main corridor near electrical panels.",
        source="Email",
    )
    assert ticket["category"] == "Plumbing"
    assert ticket["priority"] == "URGENT"
    assert ticket["assigned_team"] == "Plumbing & Water Unit"


def test_tracker_append_increments_id(tmp_path):
    wb_path = create_facilities_tickets_template("test_tickets.xlsx")
    temp_wb = tmp_path / "test_tickets.xlsx"
    wb_path.replace(temp_wb)

    updater = FacilitiesTrackerUpdater(str(temp_wb))
    agent = ComplaintTriageAgent()
    ticket = agent.evaluate("ops@company.com", "Broken door lock", "Main gate access issue")
    new_id = updater.append_ticket(ticket)
    assert new_id == "TKT-1001"


def test_watchdog_detects_overdue_and_due_soon(tmp_path):
    wb_path = create_contracts_pm_template("test_contracts.xlsx")
    temp_wb = tmp_path / "test_contracts.xlsx"
    wb_path.replace(temp_wb)

    watchdog = ContractAndPMWatchdog(workbook_path=str(temp_wb))
    alerts = watchdog.scan_due_items(reference_date=date.today())
    assert len(alerts) >= 3
    assert alerts[0]["urgency_badge"].startswith("OVERDUE")
