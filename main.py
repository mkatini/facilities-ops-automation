import argparse
import os
from dotenv import load_dotenv
from src.complaint_agent import ComplaintTriageAgent
from src.email_listener import fetch_unread_emails, get_demo_complaints
from src.notifier import OpsNotifier
from src.tracker_updater import FacilitiesTrackerUpdater
from src.watchdog_alerts import ContractAndPMWatchdog

load_dotenv()


def run_triage(demo: bool = True, dry_run: bool = True):
    agent = ComplaintTriageAgent()
    updater = FacilitiesTrackerUpdater()
    notifier = OpsNotifier()

    inbound = get_demo_complaints() if demo else fetch_unread_emails()
    if not inbound:
        print("No new complaints found.")
        return

    logged_tickets = []
    for item in inbound:
        triaged = agent.evaluate(
            sender=item["sender"],
            subject=item["subject"],
            body=item["body"],
            source=item["source"],
        )
        ticket_id = updater.append_ticket(triaged)
        triaged["ticket_id"] = ticket_id
        logged_tickets.append(triaged)

    report = notifier.format_dispatch_report(logged_tickets)
    recipient = os.getenv("FACILITIES_TEAM_EMAIL", "facilities@example.com")
    notifier.send_email(
        recipient=recipient,
        subject=f"[Facilities Dispatch] {len(logged_tickets)} New Work Orders Triaged",
        body=report,
        dry_run=dry_run,
    )


def run_watchdog(dry_run: bool = True):
    watchdog = ContractAndPMWatchdog()
    notifier = OpsNotifier()
    alerts = watchdog.scan_due_items()

    if not alerts:
        print("All contracts and preventive maintenance schedules are within safe windows.")
        return

    report = notifier.format_watchdog_report(alerts)
    recipient = os.getenv("PROCUREMENT_OWNER_EMAIL", "contracts@example.com")
    notifier.send_email(
        recipient=recipient,
        subject=f"[Ops Watchdog] {len(alerts)} Contracts / Maintenance Services Due",
        body=report,
        dry_run=dry_run,
    )


def main():
    parser = argparse.ArgumentParser(description="Facilities & Admin Operations Automation")
    parser.add_argument("--mode", choices=["triage", "watchdog", "all"], default="all")
    parser.add_argument("--demo", action="store_true", help="Run using built-in sample complaints")
    parser.add_argument("--send-live", action="store_true", help="Send real SMTP emails instead of dry-run preview")
    args = parser.parse_args()

    dry_run = not args.send_live
    if args.mode in ("triage", "all"):
        run_triage(demo=args.demo, dry_run=dry_run)
    if args.mode in ("watchdog", "all"):
        run_watchdog(dry_run=dry_run)


if __name__ == "__main__":
    main()
