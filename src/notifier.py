import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

PRIORITY_RANK = {"URGENT": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


class OpsNotifier:
    """Formats prioritized facilities dispatch reports and contract/PM due alerts."""

    def format_dispatch_report(self, tickets: list[dict]) -> str:
        sorted_tickets = sorted(tickets, key=lambda t: PRIORITY_RANK.get(t["priority"], 9))
        lines = [
            "=== FACILITIES & ADMIN OPERATIONS DISPATCH REPORT ===",
            f"Total New Tickets Logged: {len(sorted_tickets)}",
            "-" * 55,
        ]
        for t in sorted_tickets:
            lines.append(
                f"[{t['priority']}] {t['ticket_id']} | {t['category']} -> {t['assigned_team']}\n"
                f"  Location : {t['location']}\n"
                f"  Summary  : {t['issue_summary']}\n"
                f"  SLA Due  : {t['sla_due_by']} (Source: {t['source']} | {t['sender']})\n"
            )
        return "\n".join(lines)

    def format_watchdog_report(self, alerts: list[dict]) -> str:
        lines = [
            "=== CONTRACTS & PREVENTIVE MAINTENANCE WATCHDOG ALERTS ===",
            f"Items Requiring Action: {len(alerts)}",
            "-" * 55,
        ]
        for a in alerts:
            lines.append(
                f"[{a['urgency_badge']}] {a['item_id']} ({a['record_type']})\n"
                f"  Asset/Vendor : {a['asset_or_vendor']} ({a['category']})\n"
                f"  Location     : {a['location']}\n"
                f"  Due Date     : {a['due_date']} | Owner: {a['owner_email']}\n"
            )
        return "\n".join(lines)

    def send_email(self, recipient: str, subject: str, body: str, dry_run: bool = True):
        if dry_run:
            print(f"\n[DRY-RUN EMAIL -> {recipient}] Subject: {subject}\n{body}")
            return

        user = os.getenv("EMAIL_USER", "")
        password = os.getenv("EMAIL_PASSWORD", "")
        server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        port = int(os.getenv("SMTP_PORT", 587))

        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = recipient

        with smtplib.SMTP(server, port) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)
