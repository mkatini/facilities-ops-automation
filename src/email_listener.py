import email
import imaplib
import os
from dotenv import load_dotenv

load_dotenv()


def get_demo_complaints() -> list[dict]:
    """Sample inbound emails/SMS messages for offline testing and product demos."""
    return [
        {
            "source": "Email",
            "sender": "j.mwangi@company.com",
            "subject": "URGENT: Burst pipe flooding 3rd Floor Server Corridor",
            "body": "Water is leaking rapidly from the ceiling near the 3rd floor server room door. Needs immediate plumber.",
        },
        {
            "source": "SMS Gateway",
            "sender": "+254700112233",
            "subject": "Sparking power socket in West Wing Finance Office",
            "body": "Desk outlet near window sparked when plugging in kettle and tripped the floor breaker.",
        },
        {
            "source": "Email",
            "sender": "operations@company.com",
            "subject": "Boardroom B air conditioning warm",
            "body": "The AC unit in Boardroom B is blowing warm air ahead of tomorrow's client briefing.",
        },
        {
            "source": "Email",
            "sender": "hr@company.com",
            "subject": "Request extra ergonomic chair for new hire",
            "body": "Please arrange one spare ergonomic office chair for Desk 14 on the 2nd floor next week.",
        },
    ]


def fetch_unread_emails() -> list[dict]:
    """Connects to IMAP inbox and fetches unseen complaint emails."""
    user = os.getenv("EMAIL_USER", "")
    password = os.getenv("EMAIL_PASSWORD", "")
    server = os.getenv("IMAP_SERVER", "imap.gmail.com")
    port = int(os.getenv("IMAP_PORT", 993))

    if not user or password in {"", "your_app_password_here"}:
        raise RuntimeError("IMAP credentials not configured in .env. Run with --demo or configure .env.")

    messages = []
    with imaplib.IMAP4_SSL(server, port) as mail:
        mail.login(user, password)
        mail.select("INBOX")
        _, data = mail.search(None, "UNSEEN")
        for num in data[0].split():
            _, msg_data = mail.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])
            subject = str(msg.get("Subject", "Facilities Complaint"))
            sender = str(msg.get("From", "unknown@sender.com"))
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode(errors="ignore")
                        break
            else:
                body = msg.get_payload(decode=True).decode(errors="ignore")
            messages.append({"source": "Email", "sender": sender, "subject": subject, "body": body})
    return messages
