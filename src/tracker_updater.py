from pathlib import Path
import openpyxl
from openpyxl.styles import PatternFill, Font

PRIORITY_FILLS = {
    "URGENT": PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"),
    "HIGH": PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"),
    "MEDIUM": PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid"),
    "LOW": PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid"),
}


class FacilitiesTrackerUpdater:
    """Appends triaged tickets to facilities_tickets.xlsx with auto-incremented IDs."""

    def __init__(self, workbook_path: str = "templates/facilities_tickets.xlsx"):
        self.wb_path = Path(workbook_path)

    def _next_ticket_id(self, ws) -> str:
        max_num = 1000
        for row in ws.iter_rows(min_row=2, max_col=1, values_only=True):
            val = str(row[0] or "")
            if val.startswith("TKT-") and val[4:].isdigit():
                max_num = max(max_num, int(val[4:]))
        return f"TKT-{max_num + 1}"

    def append_ticket(self, ticket: dict) -> str:
        wb = openpyxl.load_workbook(self.wb_path)
        ws = wb["Active_Tickets"]

        ticket_id = self._next_ticket_id(ws)
        row_values = [
            ticket_id,
            ticket["created_at"],
            ticket["source"],
            ticket["sender"],
            ticket["location"],
            ticket["category"],
            ticket["priority"],
            ticket["issue_summary"],
            ticket["assigned_team"],
            ticket["sla_due_by"],
            ticket["status"],
        ]
        ws.append(row_values)

        # Highlight Priority cell (Column 7)
        priority_cell = ws.cell(row=ws.max_row, column=7)
        fill = PRIORITY_FILLS.get(ticket["priority"])
        if fill:
            priority_cell.fill = fill
            priority_cell.font = Font(bold=True)

        wb.save(self.wb_path)
        return ticket_id
