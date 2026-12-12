## Facilities \& Admin Operations Automation Suite

## Live Demo: https://facilities-ops-automation.streamlit.app/
> 🌐 **Live Interactive Demo:** [Try the Streamlit Command Center]([YOUR_STREAMLIT_APP_URL](https://facilities-ops-automation.streamlit.app/)  
> 🚀 **Pro Edition & Operations Setup Kit ($39):** [Get the Complete v2.0.0 Bundle on Gumroad](https://tinykat.gumroad.com/l/facilities-ops-automation?_gl=1*1pqul2v*_ga*NDQ4OTU1MzY4LjE3OTUwMzEyNzY.*_ga_6LJN6D94N6*czE3OTcxMTcxMjMkbzQkZzEkdDE3OTcxMTc3NDMkajYwJGwwJGgw) — includes multi-tab Executive Excel KPI & SLA
> Dashboards, SMS/WhatsApp FastAPI webhooks, Google Sheets sync, and the Operations Manager Setup Guide.

An agentic Python \& Excel operations workflow that automatically triages incoming facilities complaints (Email / SMS), updates work-order trackers with SLA deadlines, and monitors vendor contracts and preventive maintenance schedules before renewals or service dates lapse.



---



## Key Capabilities



### 1. Agentic Complaint Triage \& Dispatch (`--mode triage`)

\* \*\*Multi-Channel Ingestion:\*\* Polls unread admin emails via IMAP (`src/email\_listener.py`) or processes forwarded SMS gateway payloads.

\* \*\*AI + Rule-Based Classification (`src/complaint\_agent.py`):\*\* Uses \*\*Google Gemini (`gemini-2.5-flash`)\*\* structured evaluation—with an automatic deterministic keyword fallback for offline environments—to classify issues (`Plumbing`, `Electrical`, `HVAC`, `Security \& Access`, `Cleaning \& Grounds`, `General Admin`), assign urgency (`URGENT`, `HIGH`, `MEDIUM`, `LOW`), route to the responsible unit, and calculate SLA deadlines.

\* \*\*Live Tracker Auto-Update (`src/tracker\_updater.py`):\*\* Appends color-coded work orders (`TKT-1001+`) directly into `templates/facilities\_tickets.xlsx`.

\* \*\*Prioritized Dispatch Digest (`src/notifier.py`):\*\* Sends an escalation report ordered by urgency so facilities teams deploy technicians to critical hazards first.



### 2. Contract \& Preventive Maintenance Watchdog (`--mode watchdog`)

\* \*\*Proactive Schedule Scanning (`src/watchdog\_alerts.py`):\*\* Audits `templates/contracts\_pm\_tracker.xlsx` against configurable warning windows (`60, 30, 14, 7, 1` days) and flags overdue equipment servicing or expiring vendor contracts.

\* \*\*Automated Owner Alerts:\*\* Dispatches consolidated action alerts to contract owners and facilities leads and stamps `Alert\_Status` inside the workbook.



---



## Project Structure



\* `config/settings.yaml` — SLA rules, priority keywords, alert windows \& team emails

\* `templates/generate\_templates.py` — Script to build clean Excel starter templates

\* `templates/facilities\_tickets.xlsx` — Auto-updated complaint \& work-order tracker

\* `templates/contracts\_pm\_tracker.xlsx` — Contract renewal \& preventive maintenance schedule

\* `src/email\_listener.py` — Fetches unread complaint emails (IMAP) + demo complaints

\* `src/complaint\_agent.py` — AI/rule-based agent classifying category, urgency \& SLA

\* `src/tracker\_updater.py` — Appends \& color-codes work orders in Excel

\* `src/watchdog\_alerts.py` — Scans due contracts \& PM services and flags alerts

\* `src/notifier.py` — Formats \& sends dispatch reports and due-date alerts

\* `tests/test\_triage\_and\_alerts.py` — Pytest suite verifying classification \& alert logic

\* `main.py` — CLI entry point (`--demo`, `--mode triage | watchdog | all`)

\* `.env.example` — Template for IMAP/SMTP \& Gemini API keys

\* `LICENSE` — MIT License

\* `pyproject.toml` — Pytest path configuration

\* `requirements.txt` — Python dependencies



---



## Quick Start



1\. \*\*Clone \& Install Dependencies:\*\*

&#x20;  `git clone \[https://github.com/mkatini/facilities-ops-automation.git](https://github.com/mkatini/facilities-ops-automation.git) \&\& cd facilities-ops-automation \&\& pip install -r requirements.txt`



2\. \*\*Generate Clean Excel Starter Templates:\*\*

&#x20;  `python templates/generate\_templates.py`



3\. \*\*Run Offline End-to-End Demo (Safe Dry-Run Preview):\*\*

&#x20;  `python main.py --demo`



4\. \*\*Configure Live Email \& Gemini API (Optional):\*\*

&#x20;  Copy `.env.example` to `.env`, add your `GEMINI\_API\_KEY` and IMAP/SMTP credentials, and run:

&#x20;  `python main.py --mode all --send-live`



5\. \*\*Run Automated Tests:\*\*

&#x20;  `python -m pytest`



---



## Core Edition vs. Commercial Pro Bundle



| Feature | Free Open-Source Core (This Repo) | Commercial Pro Edition |

| :--- | :---: | :---: |

| AI + Keyword Complaint Triage \& SLA Routing | Yes | Yes |

| Auto-Updating Excel Work-Order \& PM Trackers | Yes | Yes |

| IMAP Email Ingestion \& SMTP Dispatch Reports | Yes | Yes |

| Executive Excel KPI \& SLA Aging Dashboard (Charts) | — | Included |

| Two-Way Google Sheets Cloud Sync (`gspread`) | — | Included |

| Twilio / Africa's Talking Live SMS \& WhatsApp Webhooks | — | Included |

| Windows Task Scheduler / Cron One-Click Deployment | — | Included |



\*Interested in custom deployment for your facility or property management team? Open an issue or reach out via GitHub.\*



\---



## License

Released under the \[MIT License](LICENSE).

