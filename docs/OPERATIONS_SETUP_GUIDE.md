# Operations Manager Setup & Deployment Guide

Welcome to the **Facilities & Admin Operations Automation Suite**. This guide walks you through setting up automated complaint triage, Excel SLA dashboards, contract/preventive maintenance alerts, and optional SMS/WhatsApp & Google Sheets integrations.

---

## 1. Quick Launch (Web Command Center)
1. Open your terminal (Anaconda Prompt or Command Prompt) inside the project folder.
2. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Launch the visual dashboard:
   ```bash
   streamlit run app.py
   ```
4. Use the sidebar buttons to process sample complaints or reset your clean Excel workbooks (`templates/facilities_tickets.xlsx` and `templates/contracts_pm_tracker.xlsx`).

---

## 2. Customizing Your SLAs, Categories & Alert Windows
Open `config/settings.yaml` in any text editor to tailor the system to your building or portfolio:
* **`sla_hours`:** Adjust target response deadlines (`URGENT: 2`, `HIGH: 8`, `MEDIUM: 24`, `LOW: 72`).
* **`categories`:** Add or rename facility departments (`Plumbing`, `Electrical`, `HVAC`, `Security & Access`, `Cleaning & Grounds`, `General Admin`).
* **`urgent_keywords` & `high_keywords`:** Add site-specific emergency terms (`generator`, `chiller`, `server room`, `lift`).
* **`watchdog.alert_windows_days`:** Set advance warning thresholds for expiring vendor contracts and preventive maintenance schedules (default: `60, 30, 14, 7, 1` days).

---

## 3. Connecting Live Email & AI Triage
1. Duplicate `.env.example` and rename the copy to `.env`.
2. Fill in your credentials:
   * **`GEMINI_API_KEY`:** Optional key from Google AI Studio for intelligent context extraction (if left blank, the built-in rule-based SLA engine handles triage automatically).
   * **`EMAIL_USER` & `EMAIL_PASSWORD`:** Dedicated admin inbox with an IMAP/SMTP App Password.
   * **`FACILITIES_TEAM_EMAIL` & `PROCUREMENT_OWNER_EMAIL`:** Recipient addresses for urgent dispatch digests and contract renewal alerts.

---

## 4. Automating Background Runs (Windows Task Scheduler)
1. Open **Windows Task Scheduler** -> click **Create Basic Task**.
2. Set the trigger to **Daily** (repeat every **15 minutes** under Advanced Trigger Settings).
3. Choose **Start a program** and browse to `scripts\run_scheduled_ops.bat`.

---

## 5. Optional Pro Integrations (SMS/WhatsApp & Google Sheets)
* **Live SMS / WhatsApp Hotline (`src/sms_webhook.py`):** Start the webhook server with:
  ```bash
  uvicorn src.sms_webhook:app --host 0.0.0.0 --port 8000
  ```
  Point your **Africa's Talking** (`/webhook/africastalking`), **Twilio** (`/webhook/twilio`), or **WhatsApp Cloud API** (`/webhook/generic`) callback URL to your server to auto-log text complaints 24/7.
* **Google Sheets Mobile Sync (`src/gsheets_sync.py`):** Share a Google Sheet named `Facilities_Ops_Command_Center` (with tabs `Active_Tickets` and `Contracts_And_PM`) with your Google Service Account email, add `GOOGLE_SERVICE_ACCOUNT_JSON` to `.env`, and run `GoogleSheetsOpsSync().push_excel_to_sheets()`.
