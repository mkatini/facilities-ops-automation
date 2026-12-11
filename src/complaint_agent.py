import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import yaml
from dotenv import load_dotenv

load_dotenv()

TEAM_ROUTING = {
    "Plumbing": "Plumbing & Water Unit",
    "Electrical": "Electrical & Power Unit",
    "HVAC": "HVAC & Mechanical Unit",
    "Security & Access": "Security & Systems Unit",
    "Cleaning & Grounds": "Housekeeping & Grounds",
    "General Admin": "Admin Support Desk",
}


class ComplaintTriageAgent:
    """Evaluates complaint text using Gemini (with deterministic keyword fallback)."""

    def __init__(self, config_path: str = "config/settings.yaml"):
        cfg_file = Path(config_path)
        self.config = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if self.api_key == "your_gemini_api_key_here":
            self.api_key = ""

    def _rule_based_triage(self, subject: str, body: str) -> dict:
        text = f"{subject} {body}".lower()

        # 1. Category detection
        if any(w in text for w in ["pipe", "leak", "water", "toilet", "sink", "drain", "flood", "sewage"]):
            category = "Plumbing"
        elif any(w in text for w in ["power", "electric", "spark", "socket", "breaker", "light", "generator"]):
            category = "Electrical"
        elif any(w in text for w in ["ac ", "air con", "hvac", "cooling", "heating", "ventilation", "chiller"]):
            category = "HVAC"
        elif any(w in text for w in ["lock", "door", "badge", "cctv", "gate", "alarm", "access"]):
            category = "Security & Access"
        elif any(w in text for w in ["clean", "trash", "spill", "pest", "garden", "washroom"]):
            category = "Cleaning & Grounds"
        else:
            category = "General Admin"

        # 2. Priority detection
        urgent_kw = self.config.get("urgent_keywords", [])
        high_kw = self.config.get("high_keywords", [])

        if any(k in text for k in urgent_kw):
            priority = "URGENT"
        elif any(k in text for k in high_kw) or category in {"Plumbing", "Electrical"}:
            priority = "HIGH"
        elif category in {"HVAC", "Security & Access"}:
            priority = "MEDIUM"
        else:
            priority = "LOW"

        summary = subject.strip() if subject.strip() else body.strip()[:90]
        return {
            "location": "Unspecified / See Message",
            "category": category,
            "priority": priority,
            "issue_summary": summary[:120],
        }

    def evaluate(self, sender: str, subject: str, body: str, source: str = "Email") -> dict:
        result = None
        if self.api_key:
            try:
                from google import genai
                client = genai.Client(api_key=self.api_key)
                prompt = (
                    "You are a Facilities & Admin Operations Triage AI. "
                    "Classify the incoming complaint into JSON with exact keys: "
                    '"location", "category", "priority", "issue_summary". '
                    f"Allowed categories: {self.config['categories']}. "
                    'Allowed priorities: ["URGENT", "HIGH", "MEDIUM", "LOW"]. '
                    "Flag safety hazards, active water leaks, flooding, electrical faults, or power outages as URGENT or HIGH. "
                    f"\n\nSubject: {subject}\nBody: {body}"
                )
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                raw = response.text.strip().removeprefix("`json").removesuffix("`").strip()
                result = json.loads(raw)
            except Exception:
                result = None

        if not result:
            result = self._rule_based_triage(subject, body)

        priority = result.get("priority", "MEDIUM").upper()
        if priority not in self.config["sla_hours"]:
            priority = "MEDIUM"

        category = result.get("category", "General Admin")
        sla_hours = int(self.config["sla_hours"][priority])
        now = datetime.now()
        sla_due = (now + timedelta(hours=sla_hours)).strftime("%Y-%m-%d %H:%M")

        return {
            "created_at": now.strftime("%Y-%m-%d %H:%M"),
            "source": source,
            "sender": sender,
            "location": result.get("location", "Unspecified"),
            "category": category,
            "priority": priority,
            "issue_summary": result.get("issue_summary", subject[:100]),
            "assigned_team": TEAM_ROUTING.get(category, "Facilities Operations"),
            "sla_due_by": sla_due,
            "status": "Open",
        }
