from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data_raw"
PROCESSED_DIR = ROOT / "data_processed"
WORKBOOK_DIR = ROOT / "workbook"
ASSETS_DIR = ROOT / "assets"

OUTPUT_FILE = WORKBOOK_DIR / "CRM_Event_Marketing_Data_Hygiene_System.xlsx"

BLUE = "17375E"
ACCENT = "2F75B5"
LIGHT_BLUE = "D9EAF7"
LIGHT_GRAY = "F3F6FA"
GREEN = "C6EFCE"
YELLOW = "FFF2CC"
RED = "F4CCCC"
WHITE = "FFFFFF"


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str).fillna("")


def safe_sheet_name(name: str) -> str:
    return name[:31]


def add_dataframe(ws, df: pd.DataFrame, table_name: str | None = None, freeze: bool = True) -> None:
    rows = [list(df.columns)] + df.astype(object).where(pd.notna(df), "").values.tolist()
    for row in rows:
        ws.append(row)
    if freeze:
        ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    style_header(ws, 1, 1, max(1, len(df.columns)))
    auto_width(ws)
    ws.sheet_view.showGridLines = False
    if table_name and len(df) > 0 and len(df.columns) > 0:
        ref = f"A1:{ws.cell(row=len(df) + 1, column=len(df.columns)).coordinate}"
        table = Table(displayName=table_name, ref=ref)
        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        ws.add_table(table)


def style_header(ws, row: int, col_start: int, col_end: int) -> None:
    fill = PatternFill("solid", fgColor=BLUE)
    font = Font(color=WHITE, bold=True)
    for col in range(col_start, col_end + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="thin", color="A6A6A6"))


def auto_width(ws, max_width: int = 42) -> None:
    for col in ws.columns:
        letter = col[0].column_letter
        width = 10
        for cell in col[:250]:
            value = "" if cell.value is None else str(cell.value)
            width = max(width, min(max_width, len(value) + 2))
        ws.column_dimensions[letter].width = width


def add_status_conditional_formats(ws, df: pd.DataFrame) -> None:
    headers = {cell.value: cell.column_letter for cell in ws[1]}
    max_row = len(df) + 1
    if "contactability_status" in headers:
        col = headers["contactability_status"]
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            FormulaRule(formula=[f'ISNUMBER(SEARCH("Not Contactable",{col}2))'], fill=PatternFill("solid", fgColor=RED)),
        )
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            FormulaRule(formula=[f'ISNUMBER(SEARCH("Needs Manual Review",{col}2))'], fill=PatternFill("solid", fgColor=YELLOW)),
        )
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            FormulaRule(formula=[f'ISNUMBER(SEARCH("Contactable",{col}2))'], fill=PatternFill("solid", fgColor=GREEN)),
        )
    for field in ["email_valid_flag", "phone_valid_flag"]:
        if field in headers:
            col = headers[field]
            ws.conditional_formatting.add(
                f"{col}2:{col}{max_row}",
                CellIsRule(operator="equal", formula=['"Invalid"'], fill=PatternFill("solid", fgColor=RED)),
            )
            ws.conditional_formatting.add(
                f"{col}2:{col}{max_row}",
                CellIsRule(operator="equal", formula=['"Valid"'], fill=PatternFill("solid", fgColor=GREEN)),
            )
    if "call_priority" in headers:
        col = headers["call_priority"]
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            CellIsRule(operator="equal", formula=['"High Priority"'], fill=PatternFill("solid", fgColor=GREEN)),
        )
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            CellIsRule(operator="equal", formula=['"Manual Review"'], fill=PatternFill("solid", fgColor=YELLOW)),
        )
    if "keep_or_remove" in headers:
        col = headers["keep_or_remove"]
        ws.conditional_formatting.add(
            f"{col}2:{col}{max_row}",
            CellIsRule(operator="equal", formula=['"Remove"'], fill=PatternFill("solid", fgColor=RED)),
        )


def add_validation(ws, field: str, values: list[str], max_row: int) -> None:
    headers = {cell.value: cell.column_letter for cell in ws[1]}
    if field not in headers:
        return
    col = headers[field]
    dv = DataValidation(type="list", formula1=f'"{",".join(values)}"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col}2:{col}{max_row}")


def add_readme_sheet(wb: Workbook, metrics: dict) -> None:
    ws = wb.active
    ws.title = "README"
    ws.sheet_view.showGridLines = False
    ws["A1"] = "CRM & Event Marketing Data Hygiene System"
    ws["A1"].font = Font(size=20, bold=True, color=BLUE)
    ws["A2"] = "Excel-based CRM cleanup, event follow-up, referral tracking, and testimonial formatting workflow."
    ws["A2"].font = Font(size=11, color="404040")
    sections = [
        ("Business problem", "Messy CRM exports create duplicate outreach, invalid contact attempts, weak segmentation, and missed event follow-up."),
        ("Workflow", "Synthetic raw exports are cleaned, standardized, deduplicated, segmented, and summarized into operational trackers."),
        ("Main outputs", "Cleaned master database, duplicate logic table, invalid contact audit, segmented call lists, event tracker, referral tracker, testimonial formatting sheet, and dashboard."),
        ("Portfolio framing", "Built an Excel-based CRM data hygiene and event marketing workflow to clean duplicate records, validate contact fields, segment lead lists, and prepare post-event follow-up datasets for marketing and sales teams."),
    ]
    row = 4
    for title, body in sections:
        ws[f"A{row}"] = title
        ws[f"A{row}"].font = Font(bold=True, color=BLUE, size=13)
        ws[f"A{row + 1}"] = body
        ws[f"A{row + 1}"].alignment = Alignment(wrap_text=True, vertical="top")
        row += 3
    ws[f"A{row}"] = "Key metrics"
    ws[f"A{row}"].font = Font(bold=True, color=BLUE, size=13)
    row += 1
    for key, value in metrics.items():
        ws[f"A{row}"] = key.replace("_", " ").title()
        ws[f"B{row}"] = value
        row += 1
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 80


def add_segment_sheet(wb: Workbook, location: pd.DataFrame, partner: pd.DataFrame, tier: pd.DataFrame) -> None:
    ws = wb.create_sheet("Segmented_Call_Lists")
    ws.sheet_view.showGridLines = False
    row = 1
    for title, df in [
        ("By Location", location.head(300)),
        ("By Partner Status", partner.head(300)),
        ("By Production Tier", tier.head(300)),
    ]:
        ws.cell(row=row, column=1, value=title).font = Font(bold=True, size=14, color=BLUE)
        row += 1
        for cidx, col in enumerate(df.columns, start=1):
            ws.cell(row=row, column=cidx, value=col)
        style_header(ws, row, 1, len(df.columns))
        row += 1
        for record in df.values.tolist():
            for cidx, value in enumerate(record, start=1):
                ws.cell(row=row, column=cidx, value=value)
            row += 1
        row += 2
    ws.freeze_panes = "A3"
    auto_width(ws)


def add_formula_documentation(wb: Workbook) -> None:
    ws = wb.create_sheet("Formula_Documentation")
    ws.sheet_view.showGridLines = False
    rows = [
        ("Email Cleaning", "=LOWER(TRIM([@email]))", "Lowercase and trim raw email values."),
        (
            "Email Validation",
            '=IF(AND(ISNUMBER(SEARCH("@",[@clean_email])),ISNUMBER(SEARCH(".",[@clean_email]))),"Valid","Invalid")',
            "Excel-compatible validation check for @ and dot.",
        ),
        ("Phone Cleaning", "Power Query/Python: remove non-numeric characters, then convert 09 or 639 mobile values to +63 format.", "Documented transformation logic."),
        ("Duplicate Flag", '=IF(COUNTIF([clean_email],[@clean_email])>1,"Duplicate Email","Unique")', "Flags duplicate normalized emails."),
        ("XLOOKUP", '=XLOOKUP([@clean_city],Location_Lookup[city],Location_Lookup[region],"Unknown")', "Enriches city to region."),
        ("VLOOKUP", '=VLOOKUP([@clean_city],Location_Lookup,2,FALSE)', "Equivalent lookup for older workbooks."),
        ("INDEX-MATCH", '=INDEX(Location_Lookup[region],MATCH([@clean_city],Location_Lookup[city],0))', "Equivalent INDEX-MATCH pattern."),
        (
            "Follow-Up Priority",
            '=IF(AND([@email_valid_flag]<>"Valid",[@phone_valid_flag]<>"Valid"),"Manual Review",IF(OR([@production_tier]="Top Producer",[@attended_flag]="Yes",[@sms_response]="Interested"),"High",IF(OR([@production_tier]="Mid Producer",[@registration_status]="No Show"),"Medium","Low")))',
            "Assigns High, Medium, Low, or Manual Review.",
        ),
    ]
    ws.append(["Formula Area", "Example", "Purpose"])
    style_header(ws, 1, 1, 3)
    for row in rows:
        ws.append(list(row))
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 96
    ws.column_dimensions["C"].width = 48


def add_cleaning_log(wb: Workbook) -> None:
    ws = wb.create_sheet("Cleaning_Log")
    ws.sheet_view.showGridLines = False
    rows = [
        ("Step", "Action", "Output"),
        (1, "Imported raw CRM, event registration, and referral/testimonial exports.", "Raw source sheets loaded."),
        (2, "Trimmed text and standardized name capitalization.", "Clean name fields created."),
        (3, "Lowercased and validated emails.", "Email flags and issue types created."),
        (4, "Normalized Philippine mobile formats into +63 where possible.", "Phone flags and issue types created."),
        (5, "Mapped city, province, and region values.", "Clean location fields created."),
        (6, "Standardized partner status, production tier, event attendance, and SMS responses.", "Clean categorical fields created."),
        (7, "Grouped duplicate candidates by email, phone, and name-city.", "Duplicate resolution table created."),
        (8, "Kept best record by completeness, updated date, event data, partner status, and testimonial/referral data.", "Cleaned master database created."),
        (9, "Segmented contacts into location, partner status, and production tier call lists.", "Segmented follow-up sheets and CSVs created."),
        (10, "Built event, referral, testimonial, and dashboard outputs.", "Final operations workbook created."),
    ]
    for row in rows:
        ws.append(row)
    style_header(ws, 1, 1, 3)
    auto_width(ws, max_width=72)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


def add_dashboard(wb: Workbook, metrics: dict, summaries: dict[str, pd.DataFrame]) -> None:
    ws = wb.create_sheet("Pivot_Dashboard")
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Pivot Dashboard"
    ws["A1"].font = Font(size=20, bold=True, color=BLUE)
    kpis = [
        ("Total Raw CRM Records", metrics["raw_crm_records"]),
        ("Total Cleaned Unique Contacts", metrics["cleaned_unique_contacts"]),
        ("Duplicate Records Removed", metrics["duplicates_removed"]),
        ("Invalid Emails", metrics["invalid_emails"]),
        ("Invalid Phone Numbers", metrics["invalid_phones"]),
        ("Contactable Leads", metrics["contactable_leads"]),
        ("Event Registrants", metrics["event_registrations"]),
        ("Event Attendees", metrics["event_attendees"]),
        ("Referrals Collected", metrics["referrals_prepared"]),
        ("Testimonials Approved", metrics["testimonials_approved"]),
    ]
    row = 3
    col = 1
    for idx, (label, value) in enumerate(kpis):
        r = row + (idx // 5) * 3
        c = col + (idx % 5) * 3
        ws.cell(r, c, label)
        ws.cell(r + 1, c, value)
        ws.cell(r, c).fill = PatternFill("solid", fgColor=BLUE)
        ws.cell(r, c).font = Font(color=WHITE, bold=True)
        ws.cell(r + 1, c).fill = PatternFill("solid", fgColor=LIGHT_BLUE)
        ws.cell(r + 1, c).font = Font(size=16, bold=True, color=BLUE)
        ws.cell(r, c).alignment = Alignment(horizontal="center", wrap_text=True)
        ws.cell(r + 1, c).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + 1)
        ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
    start_row = 11
    positions = [
        ("Contacts by Region", "contacts_by_region", start_row, 1),
        ("Contacts by Partner Status", "contacts_by_partner_status", start_row, 5),
        ("Contacts by Production Tier", "contacts_by_production_tier", start_row, 9),
        ("Follow-Up Priority by Sales Rep", "follow_up_priority_by_sales_rep", start_row + 16, 1),
        ("Invalid Contact Issues by Issue Type", "invalid_contact_issues", start_row + 16, 6),
        ("Referrals by Status", "referrals_by_status", start_row + 16, 11),
        ("Testimonials by Theme", "testimonials_by_theme", start_row + 31, 1),
        ("Event Attendance by City", "event_attendance_by_city", start_row + 31, 6),
    ]
    table_ranges = {}
    for title, key, r, c in positions:
        df = summaries[key].head(12)
        ws.cell(r, c, title)
        ws.cell(r, c).font = Font(bold=True, color=BLUE, size=12)
        for cidx, name in enumerate(df.columns, start=c):
            ws.cell(r + 1, cidx, name)
        style_header(ws, r + 1, c, c + len(df.columns) - 1)
        for ridx, values in enumerate(df.values.tolist(), start=r + 2):
            for cidx, value in enumerate(values, start=c):
                ws.cell(ridx, cidx, value)
        table_ranges[key] = (r + 1, c, r + 1 + len(df), c + len(df.columns) - 1)
    auto_width(ws, max_width=28)

    prod_range = table_ranges["contacts_by_production_tier"]
    chart = BarChart()
    chart.title = "Contacts by Production Tier"
    chart.y_axis.title = "Contacts"
    chart.x_axis.title = "Production Tier"
    chart.add_data(Reference(ws, min_col=prod_range[3], min_row=prod_range[0], max_row=prod_range[2]), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=prod_range[1], min_row=prod_range[0] + 1, max_row=prod_range[2]))
    chart.height = 7
    chart.width = 12
    ws.add_chart(chart, "N11")

    partner_range = table_ranges["contacts_by_partner_status"]
    donut = DoughnutChart()
    donut.title = "Partner Mix"
    donut.add_data(Reference(ws, min_col=partner_range[3], min_row=partner_range[0], max_row=partner_range[2]), titles_from_data=True)
    donut.set_categories(Reference(ws, min_col=partner_range[1], min_row=partner_range[0] + 1, max_row=partner_range[2]))
    donut.height = 7
    donut.width = 10
    ws.add_chart(donut, "N26")


def add_placeholder_assets() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    placeholders = {
        "dashboard_screenshot_placeholder.png": "Dashboard Screenshot Placeholder",
        "raw_data_preview_placeholder.png": "Raw Data Preview Placeholder",
        "cleaned_database_preview_placeholder.png": "Cleaned Database Preview Placeholder",
        "testimonial_mockup_placeholder.png": "Testimonial Mockup Placeholder",
    }
    for filename, title in placeholders.items():
        img = Image.new("RGB", (1200, 675), "#F3F6FA")
        draw = ImageDraw.Draw(img)
        draw.rectangle((40, 40, 1160, 635), outline="#17375E", width=6)
        draw.rectangle((40, 40, 1160, 130), fill="#17375E")
        draw.text((70, 70), title, fill="white")
        draw.text((70, 180), "Replace this file with a real project screenshot before publishing the portfolio.", fill="#17375E")
        draw.text((70, 230), "Suggested style: dark blue, white, light gray, clean sans-serif.", fill="#404040")
        img.save(ASSETS_DIR / filename)


def build_workbook() -> None:
    WORKBOOK_DIR.mkdir(parents=True, exist_ok=True)
    metrics = json.loads((PROCESSED_DIR / "project_metrics.json").read_text(encoding="utf-8"))
    raw_crm = read_csv(RAW_DIR / "raw_messy_crm_export.csv")
    raw_events = read_csv(RAW_DIR / "raw_event_registration_export.csv")
    raw_refs = read_csv(RAW_DIR / "raw_referral_testimonial_export.csv")
    master = read_csv(PROCESSED_DIR / "cleaned_master_contact_database.csv")
    duplicate = read_csv(PROCESSED_DIR / "duplicate_resolution_table.csv")
    audit = read_csv(PROCESSED_DIR / "invalid_contact_audit_table.csv")
    location = read_csv(PROCESSED_DIR / "segmented_call_list_location.csv")
    partner = read_csv(PROCESSED_DIR / "segmented_call_list_partner_status.csv")
    tier = read_csv(PROCESSED_DIR / "segmented_call_list_production_tier.csv")
    events = read_csv(PROCESSED_DIR / "final_event_registration_tracker.csv")
    referrals = read_csv(PROCESSED_DIR / "final_post_event_referral_tracker.csv")
    testimonials = read_csv(PROCESSED_DIR / "formatted_testimonial_extracts.csv")
    summaries = {
        path.stem.replace("summary_", ""): read_csv(path)
        for path in PROCESSED_DIR.glob("summary_*.csv")
    }

    wb = Workbook()
    add_readme_sheet(wb, metrics)
    sheet_data = [
        ("Raw_CRM_Export", raw_crm, "RawCRM"),
        ("Raw_Event_Registrations", raw_events, "RawEvents"),
        ("Raw_Referral_Testimonials", raw_refs, "RawRefs"),
        ("Cleaned_Master_Database", master, "CleanedMaster"),
        ("Duplicate_Removal_Logic", duplicate, "DuplicateLogic"),
        ("Invalid_Contact_Audit", audit, "InvalidAudit"),
        ("Event_Registration_Tracker", events, "EventTracker"),
        ("Post_Event_Referral_Tracker", referrals, "ReferralTracker"),
        ("Testimonial_Formatting", testimonials, "TestimonialFormatting"),
    ]
    for sheet_name, df, table_name in sheet_data:
        ws = wb.create_sheet(sheet_name)
        add_dataframe(ws, df, table_name)
        add_status_conditional_formats(ws, df)
        if sheet_name == "Cleaned_Master_Database":
            add_validation(ws, "clean_partner_status", ["Partner", "Non-Partner", "Prospect", "Unknown"], len(df) + 1)
            add_validation(
                ws,
                "clean_production_tier",
                ["Top Producer", "Mid Producer", "Emerging Producer", "New / Low Production", "Unknown"],
                len(df) + 1,
            )
        if sheet_name == "Event_Registration_Tracker":
            add_validation(
                ws,
                "follow_up_status",
                ["Not Started", "Contacted", "Needs Second Follow-Up", "Converted", "Not Interested", "Invalid Contact"],
                len(df) + 1,
            )
        if sheet_name == "Post_Event_Referral_Tracker":
            add_validation(
                ws,
                "follow_up_status",
                ["Not Started", "Contacted", "Qualified", "Converted", "Not Qualified", "Invalid Contact", "No Consent"],
                len(df) + 1,
            )
    add_segment_sheet(wb, location, partner, tier)
    add_dashboard(wb, metrics, summaries)
    add_cleaning_log(wb)
    add_formula_documentation(wb)
    wb.save(OUTPUT_FILE)
    add_placeholder_assets()


def verify_workbook() -> None:
    wb = load_workbook(OUTPUT_FILE, data_only=False)
    required = {
        "README",
        "Raw_CRM_Export",
        "Raw_Event_Registrations",
        "Raw_Referral_Testimonials",
        "Cleaned_Master_Database",
        "Duplicate_Removal_Logic",
        "Invalid_Contact_Audit",
        "Segmented_Call_Lists",
        "Event_Registration_Tracker",
        "Post_Event_Referral_Tracker",
        "Testimonial_Formatting",
        "Pivot_Dashboard",
        "Cleaning_Log",
        "Formula_Documentation",
    }
    missing = sorted(required - set(wb.sheetnames))
    if missing:
        raise RuntimeError(f"Workbook missing sheets: {missing}")
    if wb["Cleaned_Master_Database"].max_row < 1000:
        raise RuntimeError("Cleaned master database row count is unexpectedly low.")
    if wb["Pivot_Dashboard"].max_row < 20:
        raise RuntimeError("Dashboard sheet is unexpectedly sparse.")
    print(f"Workbook verified: {OUTPUT_FILE}")


def main() -> None:
    build_workbook()
    verify_workbook()


if __name__ == "__main__":
    main()
