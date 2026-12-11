from datetime import datetime
from pathlib import Path
import openpyxl
import yaml


class ContractAndPMWatchdog:
    """Scans contracts_pm_tracker.xlsx for due or overdue contracts and PM services."""

    def __init__(
        self,
        workbook_path: str = "templates/contracts_pm_tracker.xlsx",
        config_path: str = "config/settings.yaml",
    ):
        self.wb_path = Path(workbook_path)
        self.config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))

    def scan_due_items(self, reference_date=None) -> list[dict]:
        today = reference_date or datetime.now().date()
        windows = sorted(self.config["watchdog"]["alert_windows_days"], reverse=True)
        max_window = max(windows) if windows else 30
        include_overdue = self.config["watchdog"].get("include_overdue", True)

        wb = openpyxl.load_workbook(self.wb_path)
        ws = wb["Contracts_And_PM"]
        alerts = []

        for row_idx in range(2, ws.max_row + 1):
            item_id = ws.cell(row=row_idx, column=1).value
            record_type = ws.cell(row=row_idx, column=2).value
            asset_or_vendor = ws.cell(row=row_idx, column=3).value
            category = ws.cell(row=row_idx, column=4).value
            location = ws.cell(row=row_idx, column=5).value
            owner_email = ws.cell(row=row_idx, column=6).value
            due_raw = ws.cell(row=row_idx, column=7).value

            if not due_raw:
                continue
            due_date = (
                due_raw.date()
                if hasattr(due_raw, "date")
                else datetime.strptime(str(due_raw)[:10], "%Y-%m-%d").date()
            )
            days_left = (due_date - today).days

            status_label = None
            if days_left < 0 and include_overdue:
                status_label = f"OVERDUE ({abs(days_left)}d)"
            elif 0 <= days_left <= max_window:
                status_label = f"DUE IN {days_left}D"

            if status_label:
                ws.cell(row=row_idx, column=10).value = f"Alert Sent ({status_label})"
                alerts.append({
                    "item_id": item_id,
                    "record_type": record_type,
                    "asset_or_vendor": asset_or_vendor,
                    "category": category,
                    "location": location,
                    "owner_email": owner_email,
                    "due_date": due_date.isoformat(),
                    "days_left": days_left,
                    "urgency_badge": status_label,
                })

        wb.save(self.wb_path)
        alerts.sort(key=lambda x: x["days_left"])
        return alerts
