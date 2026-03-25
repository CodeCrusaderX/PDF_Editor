"""
ECR PDF Generator
Generates an EPF "Electronic Challan cum Return" PDF
with exact layout matching the original format.

Layout specs (from analysis):
  - A4 Landscape: 842 x 595 points
  - Font: Helvetica Bold (headers), Helvetica 7-10pt (data)
  - Page 1: Summary table (4 cols x 18 rows)
  - Pages 2+: 17-column data table with 2-level merged header
  - Footer: "X / Y EstablishmentID / Month / Date"
"""
import os
import datetime
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


# Layout constants
PAGE_WIDTH = 842
PAGE_HEIGHT = 595

# Margins
LEFT_MARGIN = 20
RIGHT_MARGIN = 822
TOP_MARGIN = 575
BOTTOM_MARGIN = 30

# Column definitions for data table (17 columns)
DATA_COLUMNS = [
    {'key': 'sl_no', 'x': 20, 'width': 34, 'align': 'center'},
    {'key': 'uan', 'x': 54, 'width': 57, 'align': 'center'},
    {'key': 'name_ecr', 'x': 111, 'width': 59, 'align': 'left'},
    {'key': 'name_uan_repo', 'x': 170, 'width': 50, 'align': 'left'},
    {'key': 'gross_wages', 'x': 220, 'width': 40, 'align': 'right'},
    {'key': 'epf_wages', 'x': 260, 'width': 40, 'align': 'right'},
    {'key': 'eps_wages', 'x': 300, 'width': 40, 'align': 'right'},
    {'key': 'edli_wages', 'x': 340, 'width': 40, 'align': 'right'},
    {'key': 'ee_share', 'x': 380, 'width': 50, 'align': 'right'},
    {'key': 'eps_contribution', 'x': 430, 'width': 50, 'align': 'right'},
    {'key': 'er_contribution', 'x': 480, 'width': 50, 'align': 'right'},
    {'key': 'ncp_days', 'x': 530, 'width': 35, 'align': 'center'},
    {'key': 'refunds', 'x': 565, 'width': 50, 'align': 'right'},
    {'key': 'pension_share', 'x': 615, 'width': 50, 'align': 'center'},
    {'key': 'er_pf_share', 'x': 665, 'width': 50, 'align': 'center'},
    {'key': 'ee_share_abry', 'x': 715, 'width': 55, 'align': 'center'},
    {'key': 'posting_location', 'x': 770, 'width': 52, 'align': 'center'},
]

# Data rows per page
ROWS_PER_PAGE = 20
ROW_HEIGHT = 22

# Header Y positions
HEADER_TOP = 550
HEADER_ROW1_Y = 538
HEADER_SEP = 525
HEADER_BOTTOM = 500


def generate_ecr(data, output_path, print_date=None):
    if print_date is None:
        print_date = datetime.datetime.now()
    
    summary = data['summary']
    members = data['members']
    notes = data.get('notes', {})
    
    member_pages = _paginate_members(members)
    total_pages = 1 + len(member_pages)
    
    c = canvas.Canvas(output_path, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    
    # Page 1: Summary
    _draw_summary_page(c, summary)
    _draw_ecr_footer(c, 1, total_pages, summary, print_date)
    
    # Pages 2+: Member Data
    for page_idx, page_members in enumerate(member_pages):
        c.showPage()
        is_last_page = (page_idx == len(member_pages) - 1)
        
        table_bottom = _draw_data_page(c, page_members)
        
        if is_last_page:
            _draw_notes_section(c, notes, table_bottom)
        
        _draw_ecr_footer(c, page_idx + 2, total_pages, summary, print_date)
    
    c.save()
    return output_path


def _paginate_members(members):
    pages = []
    remaining = members[:]
    while remaining:
        pages.append(remaining[:ROWS_PER_PAGE])
        remaining = remaining[ROWS_PER_PAGE:]
    return pages


def _draw_data_page(c, members):
    """Draw header + data rows as one continuous grid table."""
    num_rows = len(members)
    table_bottom = HEADER_BOTTOM - num_rows * ROW_HEIGHT
    
    # ===== ALL HORIZONTAL LINES =====
    c.line(LEFT_MARGIN, HEADER_TOP, RIGHT_MARGIN, HEADER_TOP)
    c.line(LEFT_MARGIN, HEADER_SEP, RIGHT_MARGIN, HEADER_SEP)
    c.line(LEFT_MARGIN, HEADER_BOTTOM, RIGHT_MARGIN, HEADER_BOTTOM)
    
    for idx in range(num_rows + 1):
        y = HEADER_BOTTOM - idx * ROW_HEIGHT
        c.line(LEFT_MARGIN, y, RIGHT_MARGIN, y)
    
    # ===== ALL VERTICAL LINES (continuous from top to bottom) =====
    for col in DATA_COLUMNS:
        c.line(col['x'], HEADER_TOP, col['x'], table_bottom)
    c.line(RIGHT_MARGIN, HEADER_TOP, RIGHT_MARGIN, table_bottom)
    
    # ===== HEADER ROW 1 TEXT =====
    c.setFont('Helvetica-Bold', 8)
    y1 = HEADER_ROW1_Y
    
    groups = [
        ('Sl. No.', 20, 34), ('UAN', 54, 57),
        ('Name as per', 111, 109), ('Wages', 220, 160),
        ('Contribution Remitted', 380, 185), ('Refunds', 565, 50),
        ('PMRPY / ABRY Benefit', 615, 155), ('Posting', 770, 52),
    ]
    for label, x, w in groups:
        c.drawCentredString(x + w/2, y1, label)
    
    c.setFont('Helvetica-Bold', 7)
    c.drawCentredString(796, y1 - 10, "Location of")
    c.drawCentredString(796, y1 - 20, "the member")
    
    # ===== HEADER ROW 2 TEXT =====
    c.setFont('Helvetica-Bold', 7)
    y2 = HEADER_SEP - 12
    
    sub_headers = [
        ('', 20, 34), ('', 54, 57),
        ('ECR', 111, 59), ('UAN\nRepository', 170, 50),
        ('Gross', 220, 40), ('EPF', 260, 40), ('EPS', 300, 40), ('EDLI', 340, 40),
        ('EE', 380, 50), ('EPS', 430, 50), ('ER', 480, 50), ('NCP\nDays', 530, 35),
        ('', 565, 50),
        ('Pension\nShare', 615, 50), ('ER PF\nShare', 665, 50), ('EE Share', 715, 55),
        ('', 770, 52),
    ]
    for label, x, w in sub_headers:
        if '\n' in label:
            parts = label.split('\n')
            c.drawCentredString(x + w/2, y2 + 4, parts[0])
            c.drawCentredString(x + w/2, y2 - 6, parts[1])
        elif label:
            c.drawCentredString(x + w/2, y2, label)
    
    # ===== DATA ROWS =====
    for idx, member in enumerate(members):
        y = HEADER_BOTTOM - idx * ROW_HEIGHT
        
        for col in DATA_COLUMNS:
            key = col['key']
            x = col['x']
            w = col['width']
            align = col['align']
            
            value = member.get(key, '')
            
            # Format numeric values
            if key in ['gross_wages', 'epf_wages', 'eps_wages', 'edli_wages',
                       'ee_share', 'eps_contribution', 'er_contribution']:
                if isinstance(value, (int, float)):
                    value = f"{int(value):,}" if value else '0'
                else:
                    value = str(value)
            elif key == 'ncp_days':
                value = str(int(value)) if value else '0'
            elif key == 'sl_no':
                value = str(value)
            else:
                value = str(value) if value else ''
            
            # Font size for name columns
            if key in ['name_ecr', 'name_uan_repo']:
                if len(value) > 15:
                    c.setFont('Helvetica', 6)
                    if len(value) > 20:
                        parts = value.split(' ', 2)
                        c.drawString(x + 2, y - 8, ' '.join(parts[:2]))
                        if len(parts) > 2:
                            c.drawString(x + 2, y - 16, parts[2])
                        continue
                else:
                    c.setFont('Helvetica', 7)
            else:
                c.setFont('Helvetica', 8)
            
            if align == 'right':
                c.drawRightString(x + w - 3, y - 12, value)
            elif align == 'center':
                c.drawCentredString(x + w/2, y - 12, value)
            else:
                c.drawString(x + 2, y - 12, value)
    
    return table_bottom


def _draw_summary_page(c, summary):
    """Draw Page 1 with establishment summary."""
    c.setFont('Helvetica-Bold', 14)
    c.drawCentredString(PAGE_WIDTH / 2, 560, "EMPLOYEE'S PROVIDENT FUND")
    
    c.setFont('Helvetica-Bold', 11)
    c.drawCentredString(PAGE_WIDTH / 2, 543, "ELECTRONIC CHALLAN CUM RETURN (ECR)")
    
    table_x = LEFT_MARGIN
    table_y = 510
    table_w = RIGHT_MARGIN - LEFT_MARGIN
    row_h = 20
    col_w = table_w / 4
    
    rows_data = _get_summary_rows(summary)
    total_rows = len(rows_data)
    
    # Grid
    for i in range(total_rows + 1):
        y = table_y - i * row_h
        c.line(table_x, y, table_x + table_w, y)
    for j in range(5):
        x = table_x + j * col_w
        c.line(x, table_y, x, table_y - total_rows * row_h)
    
    # Data
    for i, row in enumerate(rows_data):
        y = table_y - i * row_h - 14
        for j, cell in enumerate(row):
            if cell is None:
                continue
            x = table_x + j * col_w + 4
            text = str(cell)
            if j in [0, 2]:
                c.setFont('Helvetica-Bold', 9)
            else:
                c.setFont('Helvetica', 9)
            if len(text) > 30:
                c.setFont('Helvetica', 7)
            c.drawString(x, y, text)
    
    # Contribution details
    y = table_y - 8 * row_h - 14
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "Contribution and Remittance Details (In Rupees) :")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.drawString(table_x + 4, y, "Total EPF Contribution Remitted")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + col_w + 4, y, summary.get('total_epf_contribution', summary.get('Total EPF Contribution Remitted', '0')))
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 2 * col_w + 4, y, "Total EPS Contribution Remitted")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + 3 * col_w + 4, y, summary.get('total_eps_contribution', summary.get('Total EPS Contribution Remitted', '0')))
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "Total EPF-EPS Contribution Remitted")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + col_w + 4, y, summary.get('total_epf_eps_contribution', summary.get('Total EPF-EPS Contribution Remitted', '0')))
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 2 * col_w + 4, y, "Total Refund Advance")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + 3 * col_w + 4, y, summary.get('total_refund_advance', summary.get('Total Refund Advance', '0')))
    
    # PMRPY
    y -= row_h + 5
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "PMRPY Upfront Benefit Details (In Rupees) :")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.drawString(table_x + 4, y, "Total PMRPY Upfront EPF Amount")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + col_w + 4, y, "0")
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 2 * col_w + 4, y, "Total PMRPY Upfront EPS Amount")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + 3 * col_w + 4, y, "0")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "PMRPY benefit remarks")
    c.setFont('Helvetica', 9)
    c.drawString(table_x + col_w + 4, y, summary.get('pmrpy_remarks', summary.get('PMRPY benefit remarks', 'NA')))
    
    # ABRY
    y -= row_h + 5
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "ABRY Upfront Benefit Details (In Rupees) :")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.drawString(table_x + 4, y, "Total ABRY benefit Amount")
    c.setFont('Helvetica', 8)
    c.drawString(table_x + col_w + 4, y, "Employee EPF Share")
    c.drawString(table_x + 2 * col_w + 4, y, "Employer EPS Share")
    c.drawString(table_x + 3 * col_w + 4, y, "Employer EPF Share")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica', 9)
    c.drawString(table_x + col_w + 4, y, "0")
    c.drawString(table_x + 2 * col_w + 4, y, "0")
    c.drawString(table_x + 3 * col_w + 4, y, "0")
    
    y -= row_h
    c.line(table_x, y + 14, table_x + table_w, y + 14)
    c.setFont('Helvetica-Bold', 9)
    c.drawString(table_x + 4, y, "ABRY benefit remarks")
    c.setFont('Helvetica', 7)
    abry_text = summary.get('ABRY benefit remarks',
        summary.get('abry_remarks',
        'Establishment is not eligible for ABRY benefit as eligible employee count [0] is less than required employee count of five from base month.'))
    if len(abry_text) > 80:
        c.drawString(table_x + col_w + 4, y, abry_text[:80])
        c.drawString(table_x + col_w + 4, y - 10, abry_text[80:160])
    else:
        c.drawString(table_x + col_w + 4, y, abry_text)
    
    c.line(table_x, y - 15, table_x + table_w, y - 15)


def _get_summary_rows(summary):
    return [
        ['Name of Establishment', summary.get('establishment_name', summary.get('Name of Establishment', '')), None, None],
        ['Establishment Id', summary.get('establishment_id', summary.get('Establishment Id', '')),
         'LIN', summary.get('lin', summary.get('LIN', ''))],
        ['Wage Month', summary.get('wage_month', summary.get('Wage Month', '')),
         'Return Month', summary.get('return_month', summary.get('Return Month', ''))],
        ['Contribution Rate (%)', summary.get('contribution_rate', summary.get('Contribution Rate (%)', '12')),
         'ECR Type', summary.get('ecr_type', summary.get('ECR Type', 'ECR'))],
        ['Salary Disbursement Date', summary.get('salary_disbursement_date', summary.get('Salary Disbursement Date', '')),
         'Uploaded Date Time', summary.get('uploaded_date', summary.get('Uploaded Date Time', ''))],
        ['Exemption Status', summary.get('exemption_status', summary.get('Exemption Status', '')),
         'TRRN Number', summary.get('trrn_number', summary.get('TRRN Number', ''))],
        ['Remarks', summary.get('remarks', summary.get('Remarks', '')),
         'ECR Id', summary.get('ecr_id', summary.get('ECR Id', ''))],
        ['Total Members', summary.get('total_members', summary.get('Total Members', '')), '', ''],
    ]


def _draw_notes_section(c, notes, y_start):
    y = y_start - 30
    c.setFont('Helvetica-Bold', 8)
    
    if notes.get('has_pmrpy_notes'):
        c.drawString(LEFT_MARGIN, y, "PMRPY Benefit Not Given Remarks :-")
        y -= 15
        pmrpy_reasons = [
            ('EC10001', 'Gross/EPF wages greater than 15,000/-'),
            ('EC10002', 'Mismatch in Due and Remitted values'),
            ('EC10003', 'Benefit already availed for this member'),
            ('EC10004', 'ECR already filed for this member'),
            ('EC10005', 'Mismatch in EPF and EPS wages'),
            ('EC10006', 'Parallel Employment: ECR already filed for this'),
            ('EC10007', 'UAN Deactivated'),
        ]
        c.setFont('Helvetica-Bold', 7)
        c.drawString(LEFT_MARGIN, y, "Reason Code")
        c.drawString(LEFT_MARGIN + 80, y, "Reason Name")
        y -= 10
        c.setFont('Helvetica', 7)
        for code, reason in pmrpy_reasons:
            c.drawString(LEFT_MARGIN, y, code)
            c.drawString(LEFT_MARGIN + 80, y, reason)
            y -= 10
    
    if notes.get('has_abry_notes'):
        y -= 10
        c.setFont('Helvetica-Bold', 8)
        c.drawString(LEFT_MARGIN, y, "ABRY Benefit Not Given Remarks :-")
        y -= 15
        abry_reasons = [
            ('GK10001', 'Aadhaar not seeded'),
            ('GK10002', 'EPS contribution remitted is greatter than due remittance'),
            ('GK10003', 'EPF wages are greatter than or equal to 15,000/-'),
            ('GK10004', 'EPF contribution remitted is greatter than due remittance'),
            ('GK10005', 'Mismatch in EPF and EPS wages'),
            ('GK10006', '(EPF - EPS) diffrence contribution remitted is greatter than due'),
            ('GK10007', 'EPS contribution remitted is greatter than due remittance'),
        ]
        c.setFont('Helvetica-Bold', 7)
        c.drawString(LEFT_MARGIN, y, "Reason Code")
        c.drawString(LEFT_MARGIN + 80, y, "Reason Name")
        y -= 10
        c.setFont('Helvetica', 7)
        for code, reason in abry_reasons:
            c.drawString(LEFT_MARGIN, y, code)
            c.drawString(LEFT_MARGIN + 80, y, reason)
            y -= 10
    
    y -= 10
    c.setFont('Helvetica', 7)
    c.drawString(LEFT_MARGIN, y, "Note:")
    y -= 10
    c.drawString(LEFT_MARGIN, y, "1) UANs are prefixed with Asterisk sign (*) in case AADHAAR is not seeded /unverified")
    y -= 10
    c.drawString(LEFT_MARGIN, y, "2) EPS Contribution Remitted is prefixed with Hash sign (#) when Member's age is more than 58 years.")
    y -= 10
    c.drawString(LEFT_MARGIN + 14, y, 'Please ensure that this is the case of "Deferred Pension".')


def _draw_ecr_footer(c, page_num, total_pages, summary, print_date):
    est_id = summary.get('establishment_id', summary.get('Establishment Id', ''))
    wage_month = summary.get('wage_month', summary.get('Wage Month', ''))
    uploaded = summary.get('uploaded_date', summary.get('Uploaded Date Time', ''))
    
    c.setFont('Helvetica', 8)
    footer_text = f"{page_num} / {total_pages} {est_id} / {wage_month} / {uploaded}"
    c.drawCentredString(PAGE_WIDTH / 2, BOTTOM_MARGIN, footer_text)


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from parsers.ecr_parser import parse_ecr
    
    if len(sys.argv) < 2:
        print("Usage: python ecr_generator.py <input_pdf>")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = input_path.replace('.pdf', '_regenerated.pdf')
    
    data = parse_ecr(input_path)
    generate_ecr(data, output_path)
    print(f"Generated: {output_path}")
    print(f"Members: {len(data['members'])}")
