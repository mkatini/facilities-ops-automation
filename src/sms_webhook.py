from fastapi import FastAPI, Form, Response
from pydantic import BaseModel
from src.complaint_agent import ComplaintTriageAgent
from src.tracker_updater import FacilitiesTrackerUpdater
from html import escape
from fastapi import FastAPI, Form, Response

app = FastAPI(
    title="Facilities Ops SMS & WhatsApp Intake Webhook",
    description="Receives inbound SMS/WhatsApp facility complaints from Africa's Talking, Twilio, or custom gateways.",
    version="1.0.0",
)

agent = ComplaintTriageAgent()
updater = FacilitiesTrackerUpdater()


class GenericComplaintPayload(BaseModel):
    sender: str
    channel: str = "WhatsApp"
    subject: str = ""
    message: str


def _process_inbound_message(sender: str, text: str, channel: str, subject: str = "") -> dict:
    headline = subject.strip() if subject.strip() else text.strip()[:70]
    triaged = agent.evaluate(
        sender=sender,
        subject=headline,
        body=text,
        source=channel,
    )
    ticket_id = updater.append_ticket(triaged)
    triaged["ticket_id"] = ticket_id
    return triaged


@app.get("/health")
def health_check():
    return {"status": "online", "service": "facilities-ops-webhook"}


@app.post("/webhook/generic")
def receive_generic_webhook(payload: GenericComplaintPayload):
    """JSON webhook for WhatsApp Cloud API, Zapier, Make, or custom mobile forms."""
    ticket = _process_inbound_message(
        sender=payload.sender,
        text=payload.message,
        channel=payload.channel,
        subject=payload.subject,
    )
    return {
        "status": "logged",
        "ticket_id": ticket["ticket_id"],
        "category": ticket["category"],
        "priority": ticket["priority"],
        "assigned_team": ticket["assigned_team"],
        "sla_due_by": ticket["sla_due_by"],
    }


@app.post("/webhook/africastalking")
def receive_africastalking_sms(
    from_: str = Form(..., alias="from"),
    text: str = Form(...),
    to: str = Form(default=""),
):
    """Form-encoded webhook compatible with Africa's Talking Inbound SMS API."""
    ticket = _process_inbound_message(sender=from_, text=text, channel="SMS (Africa's Talking)")
    return {
        "status": "received",
        "ticket_id": ticket["ticket_id"],
        "priority": ticket["priority"],
        "assigned_team": ticket["assigned_team"],
        "sla_due_by": ticket["sla_due_by"],
    }


@app.post("/webhook/twilio")
def receive_twilio_sms_or_whatsapp(
    From: str = Form(...),
    Body: str = Form(...),
):
    """Form-encoded webhook compatible with Twilio SMS & WhatsApp Sandbox/Production."""
    channel = "WhatsApp (Twilio)" if From.lower().startswith("whatsapp:") else "SMS (Twilio)"
    ticket = _process_inbound_message(sender=From, text=Body, channel=channel)
    reply_msg = escape(
        f"Facilities Ops: Logged {ticket['ticket_id']} [{ticket['priority']} - {ticket['category']}]. "
        f"Assigned to {ticket['assigned_team']}. Target SLA: {ticket['sla_due_by']}."
    )
    twiml = f'<?xml version="1.0" encoding="UTF-8"?><Response><Message>{reply_msg}</Message></Response>'
    return Response(content=twiml, media_type="application/xml")