import os
from pathlib import Path
import openpyxl
from dotenv import load_dotenv

load_dotenv()


class GoogleSheetsOpsSync:
    """Optional two-way cloud sync between local Excel trackers and Google Sheets."""

    def __init__(
        self,
        tickets_xlsx: str = "templates/facilities_tickets.xlsx",
        contracts_xlsx: str = "templates/contracts_pm_tracker.xlsx",
    ):
        self.tickets_path = Path(tickets_xlsx)
        self.contracts_path = Path(contracts_xlsx)
        self.creds_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
        self.sheet_name = os.getenv("GOOGLE_SHEET_NAME", "Facilities_Ops_Command_Center").strip()

    def is_configured(self) -> bool:
        return bool(self.creds_path) and Path(self.creds_path).exists()

    def _get_spreadsheet(self):
        if not self.is_configured():
            raise RuntimeError(
                "Google Sheets sync not configured. Set GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_SHEET_NAME in .env."
            )
        import gspread

        gc = gspread.service_account(filename=self.creds_path)
        return gc.open(self.sheet_name)

    def push_excel_to_sheets(self) -> dict:
        """Uploads Active_Tickets and Contracts_And_PM rows from Excel to Google Sheets."""
        sh = self._get_spreadsheet()

        wb_t = openpyxl.load_workbook(self.tickets_path, data_only=True)
        ws_t = wb_t["Active_Tickets"]
        ticket_rows = [list(r) for r in ws_t.iter_rows(values_only=True)]

        wb_c = openpyxl.load_workbook(self.contracts_path, data_only=True)
        ws_c = wb_c["Contracts_And_PM"]
        contract_rows = [list(r) for r in ws_c.iter_rows(values_only=True)]

        sheet_t = sh.worksheet("Active_Tickets")
        sheet_t.clear()
        if ticket_rows:
            sheet_t.update(values=ticket_rows, range_name="A1")

        sheet_c = sh.worksheet("Contracts_And_PM")
        sheet_c.clear()
        if contract_rows:
            sheet_c.update(values=contract_rows, range_name="A1")

        return {
            "tickets_synced": max(len(ticket_rows) - 1, 0),
            "contracts_synced": max(len(contract_rows) - 1, 0),
        }