from datetime import datetime, timedelta
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

TEMPLATES_DIR = Path(__file__).resolve().parent


def style_header(ws, headers: list[str], fill_hex: str = "1F4E78"):
    ws.append(headers)
    header_fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = max(len(text) + 6, 16)


def create_facilities_tickets_template(filename: str = "facilities_tickets.xlsx") -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Active_Tickets"

    headers = [
        "Ticket_ID",
        "Created_At",
        "Source",
        "Sender",
        "Location",
        "Category",
        "Priority",
        "Issue_Summary",
        "Assigned_Team",
        "SLA_Due_By",
        "Status",
    ]
    style_header(ws, headers, fill_hex="1F4E78")

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    due_sample = (datetime.now() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M")
    ws.append([
        "TKT-1000",
        now,
        "Email",
        "reception@company.com",
        "Ground Floor Lobby",
        "General Admin",
        "LOW",
        "Replacement visitor badge printer ribbon requested",
        "Admin Support",
        due_sample,
        "Open",
    ])

    out_path = TEMPLATES_DIR / filename
    wb.save(out_path)
    return out_path


def create_contracts_pm_template(filename: str = "contracts_pm_tracker.xlsx") -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Contracts_And_PM"

    headers = [
        "Item_ID",
        "Record_Type",
        "Asset_or_Vendor",
        "Category",
        "Location",
        "Owner_Email",
        "Due_Date",
        "Frequency",
        "Est_Cost_USD",
        "Alert_Status",
    ]
    style_header(ws, headers, fill_hex="2E75B6")

    today = datetime.now().date()
    sample_rows = [
        [
            "CNT-001",
            "Vendor Contract",
            "Apex Elevator Maintenance Ltd",
            "Vertical Transport",
            "Main Tower",
            "facilities@example.com",
            (today + timedelta(days=12)).isoformat(),
            "Annual",
            4800,
            "Pending Check",
        ],
        [
            "PM-101",
            "Preventive Maintenance",
            "Backup Diesel Generator (500kVA)",
            "Electrical",
            "Basement Plant Room",
            "facilities@example.com",
            (today + timedelta(days=5)).isoformat(),
            "Quarterly",
            650,
            "Pending Check",
        ],
        [
            "CNT-002",
            "Vendor Contract",
            "CleanSpace Janitorial Services",
            "Cleaning & Grounds",
            "All Floors",
            "contracts@example.com",
            (today + timedelta(days=45)).isoformat(),
            "Annual",
            12000,
            "Pending Check",
        ],
        [
            "PM-102",
            "Preventive Maintenance",
            "Central Chiller HVAC Unit #2",
            "HVAC",
            "Roof Mechanical Deck",
            "facilities@example.com",
            (today - timedelta(days=2)).isoformat(),
            "Semi-Annual",
            900,
            "Pending Check",
        ],
    ]
    for row in sample_rows:
        ws.append(row)

    out_path = TEMPLATES_DIR / filename
    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    p1 = create_facilities_tickets_template()
    p2 = create_contracts_pm_template()
    print(f"Generated: {p1}")
    print(f"Generated: {p2}")
