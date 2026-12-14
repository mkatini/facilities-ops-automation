import json
import os
import re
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
    "General Admin": "Admin Support",
}

LOCATION_PATTERNS = [
    # e.g., "3rd-floor server corridor", "2nd floor pantry", "Floor 4 West Wing"
    r"\b(?:ground|basement|\d+(?:st|nd|rd|th))[\s-]+floor(?:\s+[a-z0-9&/-]+){0,3}",
    r"\bfloor\s+\d+(?:\s+[a-z0-9&/-]+){0,3}",
    # e.g., "Room 204", "Suite 12B", "Block B", "Wing A", "Building 2"
    r"\b(?:room|rm|suite|block|wing|building|bldg|zone|bay|gate|level)\s+[a-z0-9-]+\b",
    # Named facility spaces
    r"\b(?:server room|boardroom|conference room|meeting room|reception|lobby|pantry|kitchen|cafeteria|restroom|washroom|stairwell|corridor|hallway|parking(?:\s+(?:lot|deck|garage))?|rooftop|roof|guardhouse|main entrance)\b",
]


class ComplaintTriageAgent:
    """Evaluates complaint text using Gemini (with deterministic keyword fallback)."""

    def __init__(self, config_path: str = "config/settings.yaml"):
        cfg_file = Path(config_path)
        self.config = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if self.api_key == "your_gemini_api_key_here":
            self.api_key = ""

    @staticmethod
    def _extract_location(subject: str, body: str) -> str:
        combined = f"{subject} . {body}"
        matches = []
        for pattern in LOCATION_PATTERNS:
            for m in re.finditer(pattern, combined, flags=re.IGNORECASE):
                phrase = re.sub(r"\s+", " ", m.group(0)).strip(" .,;:-")
                if phrase and phrase.lower() not in {x.lower() for x in matches}:
                    matches.append(phrase)

        if not matches:
            return "Unspecified"

        # Prefer the most descriptive location phrase (e.g., "3rd-floor server corridor" over "corridor")
        best = max(matches, key=len)
        return " ".join(w if w.isupper() else w.capitalize() for w in best.split())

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
            "location": self._extract_location(subject, body),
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
                    "Extract the specific building, floor, room, or area for location. "
                    "Flag safety hazards, active water leaks, flooding, electrical faults, or power outages as URGENT or HIGH. "
                    f"\n\nSubject: {subject}\nBody: {body}"
                )
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
                raw = response.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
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

        location = str(result.get("location", "")).strip()
        if not location or location.lower() in {"unspecified", "unknown", "n/a", "none"}:
            location = self._extract_location(subject, body)

        return {
            "created_at": now.strftime("%Y-%m-%d %H:%M"),
            "source": source,
            "sender": sender,
            "location": location,
            "category": category,
            "priority": priority,
            "issue_summary": result.get("issue_summary", subject[:100]),
            "assigned_team": TEAM_ROUTING.get(category, "Facilities Operations"),
            "sla_due_by": sla_due,
            "status": "Open",
        }