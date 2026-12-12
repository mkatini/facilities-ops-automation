from datetime import datetime, timedelta
from pathlib import Path
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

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


def _build_management_dashboard(wb: openpyxl.Workbook):
    ws = wb.create_sheet(title="Management_Dashboard")
    ws.views.sheetView[0].showGridLines = True

    # Title Banner
    ws.merge_cells("B2:H3")
    title_cell = ws["B2"]
    title_cell.value = "FACILITIES & ADMIN OPERATIONS — EXECUTIVE SLA & WORK-ORDER DASHBOARD"
    title_cell.font = Font(color="FFFFFF", bold=True, size=13)
    title_cell.fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    thin_border = Border(
        left=Side(style="thin", color="D9E1F2"),
        right=Side(style="thin", color="D9E1F2"),
        top=Side(style="thin", color="D9E1F2"),
        bottom=Side(style="thin", color="D9E1F2"),
    )

    # KPI Summary Cards (Rows 5-6)
    kpis = [
        ("B", "Total Logged Tickets", '=COUNTA(Active_Tickets!A2:A5000)'),
        ("D", "Open / Active Tickets", '=COUNTIF(Active_Tickets!K2:K5000, "<>Resolved")'),
        ("F", "Urgent & High Open", '=COUNTIFS(Active_Tickets!G2:G5000, "URGENT", Active_Tickets!K2:K5000, "<>Resolved")+COUNTIFS(Active_Tickets!G2:G5000, "HIGH", Active_Tickets!K2:K5000, "<>Resolved")'),
        ("H", "Resolved Tickets", '=COUNTIF(Active_Tickets!K2:K5000, "Resolved")'),
    ]
    for col_letter, label, formula in kpis:
        lbl_cell = ws[f"{col_letter}5"]
        val_cell = ws[f"{col_letter}6"]
        lbl_cell.value = label
        lbl_cell.font = Font(bold=True, size=10, color="1F4E78")
        lbl_cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        lbl_cell.alignment = Alignment(horizontal="center")
        lbl_cell.border = thin_border

        val_cell.value = formula
        val_cell.font = Font(bold=True, size=16, color="0F243E")
        val_cell.alignment = Alignment(horizontal="center")
        val_cell.border = thin_border

    # Table 1: Breakdown by Priority (B9:D13)
    ws["B8"] = "Work Orders by Priority"
    ws["B8"].font = Font(bold=True, size=11, color="1F4E78")
    ws["B9"], ws["C9"], ws["D9"] = "Priority", "Total Tickets", "Open Tickets"
    for c in ("B9", "C9", "D9"):
        ws[c].font = Font(bold=True, color="FFFFFF")
        ws[c].fill = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")

    priorities = ["URGENT", "HIGH", "MEDIUM", "LOW"]
    for idx, prio in enumerate(priorities, start=10):
        ws[f"B{idx}"] = prio
        ws[f"C{idx}"] = f'=COUNTIF(Active_Tickets!$G$2:$G$5000, B{idx})'
        ws[f"D{idx}"] = f'=COUNTIFS(Active_Tickets!$G$2:$G$5000, B{idx}, Active_Tickets!$K$2:$K$5000, "<>Resolved")'

    # Table 2: Breakdown by Category (B16:D22)
    ws["B15"] = "Work Orders by Category"
    ws["B15"].font = Font(bold=True, size=11, color="1F4E78")
    ws["B16"], ws["C16"], ws["D16"] = "Category", "Total Tickets", "Open Tickets"
    for c in ("B16", "C16", "D16"):
        ws[c].font = Font(bold=True, color="FFFFFF")
        ws[c].fill = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")

    categories = [
        "Plumbing",
        "Electrical",
        "HVAC",
        "Security & Access",
        "Cleaning & Grounds",
        "General Admin",
    ]
    for idx, cat in enumerate(categories, start=17):
        ws[f"B{idx}"] = cat
        ws[f"C{idx}"] = f'=COUNTIF(Active_Tickets!$F$2:$F$5000, B{idx})'
        ws[f"D{idx}"] = f'=COUNTIFS(Active_Tickets!$F$2:$F$5000, B{idx}, Active_Tickets!$K$2:$K$5000, "<>Resolved")'

    # Chart 1: Tickets by Priority
    chart_prio = BarChart()
    chart_prio.title = "Work Orders by Priority Tier"
    chart_prio.y_axis.title = "Tickets"
    data_ref1 = Reference(ws, min_col=3, max_col=4, min_row=9, max_row=13)
    cats_ref1 = Reference(ws, min_col=2, min_row=10, max_row=13)
    chart_prio.add_data(data_ref1, titles_from_data=True)
    chart_prio.set_categories(cats_ref1)
    chart_prio.width = 14
    chart_prio.height = 7
    ws.add_chart(chart_prio, "F8")

    # Chart 2: Tickets by Category
    chart_cat = BarChart()
    chart_cat.title = "Work Orders by Facility Category"
    chart_cat.y_axis.title = "Tickets"
    data_ref2 = Reference(ws, min_col=3, max_col=4, min_row=16, max_row=22)
    cats_ref2 = Reference(ws, min_col=2, min_row=17, max_row=22)
    chart_cat.add_data(data_ref2, titles_from_data=True)
    chart_cat.set_categories(cats_ref2)
    chart_cat.width = 14
    chart_cat.height = 8
    ws.add_chart(chart_cat, "F23")

    for col_letter, width in [("A", 4), ("B", 24), ("C", 16), ("D", 22), ("E", 4), ("F", 22), ("G", 16), ("H", 22)]:
        ws.column_dimensions[col_letter].width = width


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

    _build_management_dashboard(wb)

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
