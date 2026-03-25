"""
ESI PDF Generator
Generates an ESI "Monthly Contribution Details (Contractor-wise)" PDF
with exact layout matching the original format.

Layout specs (from analysis):
  - A4 Landscape: 841 x 595 points
  - Font: Tahoma Bold 10pt (title/headers), Tahoma 8.3pt (data)
  - Fallback: Helvetica when Tahoma is unavailable
  - 7 columns with specific X positions
  - ~19 data rows on page 1, ~21 on subsequent pages
  - Footer with "Print Date" and page numbers
"""
import os
import datetime
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# Layout constants
PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)  # 841 x 595

# Try to register Tahoma, fall back to Helvetica
FONT_REGULAR = 'Helvetica'
FONT_BOLD = 'Helvetica-Bold'

def _try_register_tahoma():
    """Try to register Tahoma font from common locations."""
    global FONT_REGULAR, FONT_BOLD
    
    tahoma_paths = [
        # Windows paths
        'C:/Windows/Fonts/tahoma.ttf',
        'C:/Windows/Fonts/tahomabd.ttf',
        # Project bundled fonts
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'tahoma.ttf'),
        os.path.join(os.path.dirname(__file__), '..', 'fonts', 'tahomabd.ttf'),
        # Mac paths  
        '/Library/Fonts/Tahoma.ttf',
        '/Library/Fonts/Tahoma Bold.ttf',
    ]
    
    regular_path = None
    bold_path = None
    
    for path in tahoma_paths:
        if os.path.exists(path):
            if 'bold' in path.lower() or 'tahomabd' in path.lower():
                bold_path = path
            else:
                regular_path = path
    
    if regular_path:
        try:
            pdfmetrics.registerFont(TTFont('Tahoma', regular_path))
            FONT_REGULAR = 'Tahoma'
        except Exception:
            pass
    
    if bold_path:
        try:
            pdfmetrics.registerFont(TTFont('Tahoma-Bold', bold_path))
            FONT_BOLD = 'Tahoma-Bold'
        except Exception:
            pass

_try_register_tahoma()


# Column definitions: (label, x_start, width, alignment)
# Based on analysis: S.No, IP Number, Name, Days Worked, Monthly Wages, IsDisable, Reason, IP Contribution
COLUMNS = [
    {'key': 's_no', 'label': 'S.No', 'x': 26, 'width': 30, 'align': 'center'},
    {'key': 'ip_number', 'label': 'Employee IP\nNumber', 'x': 62, 'width': 75, 'align': 'left'},
    {'key': 'employee_name', 'label': 'Employee Name', 'x': 146, 'width': 230, 'align': 'left'},
    {'key': 'days_worked', 'label': 'Days\nWorked', 'x': 380, 'width': 45, 'align': 'right'},
    {'key': 'monthly_wages', 'label': 'Monthly Wages', 'x': 454, 'width': 65, 'align': 'right'},
    {'key': 'is_disable', 'label': 'IsDisable', 'x': 524, 'width': 45, 'align': 'center'},
    {'key': 'reason', 'label': 'Reason', 'x': 578, 'width': 35, 'align': 'center'},
    {'key': 'ip_contribution', 'label': 'IP\nContribution', 'x': 640, 'width': 65, 'align': 'right'},
]

# Vertical positions
TITLE_Y = 545
EMPLOYER_Y = 522
CONTRACTOR_Y = 500
HEADER_Y = 467
DATA_START_Y = 448
ROW_HEIGHT = 21
FOOTER_Y = 30

# Rows per page  
ROWS_PAGE_1 = 18
ROWS_SUBSEQUENT = 20


def generate_esi(data, output_path, print_date=None):
    """
    Generate an ESI PDF from structured data.
    
    Args:
        data: dict from esi_parser.parse_esi()
        output_path: path for the output PDF
        print_date: optional datetime for footer (defaults to now)
    """
    if print_date is None:
        print_date = datetime.datetime.now()
    
    header = data['header']
    employees = data['employees']
    summary = data.get('summary', {})
    
    # Calculate pagination
    pages = _paginate_employees(employees)
    total_pages = len(pages)
    
    c = canvas.Canvas(output_path, pagesize=landscape(A4))
    
    for page_idx, page_employees in enumerate(pages):
        if page_idx > 0:
            c.showPage()
        
        is_last_page = (page_idx == total_pages - 1)
        
        # Draw page content
        _draw_title(c, header)
        _draw_employer_info(c, header)
        _draw_contractor_name(c, header)
        _draw_column_headers(c)
        _draw_employee_rows(c, page_employees)
        
        # Draw summary on last page
        if is_last_page:
            last_row_y = DATA_START_Y - len(page_employees) * ROW_HEIGHT
            _draw_summary(c, summary, last_row_y)
        
        _draw_footer(c, page_idx + 1, total_pages, print_date)
    
    c.save()
    return output_path


def _paginate_employees(employees):
    """Split employees into pages."""
    pages = []
    remaining = employees[:]
    
    # First page
    first_page = remaining[:ROWS_PAGE_1]
    pages.append(first_page)
    remaining = remaining[ROWS_PAGE_1:]
    
    # Subsequent pages
    while remaining:
        page = remaining[:ROWS_SUBSEQUENT]
        pages.append(page)
        remaining = remaining[ROWS_SUBSEQUENT:]
    
    return pages


def _draw_title(c, header):
    """Draw the title line."""
    month_year = header.get('month_year', 'Nov-2023')
    title = f"Monthly Contribution Details  (Contractor-wise) for the month of {month_year}"
    
    c.setFont(FONT_BOLD, 10)
    c.drawCentredString(PAGE_WIDTH / 2, TITLE_Y, title)


def _draw_employer_info(c, header):
    """Draw employer code and name."""
    employer_code = header.get('employer_code', '')
    employer_name = header.get('employer_name', '')
    
    c.setFont(FONT_BOLD, 8.3)
    c.drawString(26, EMPLOYER_Y, f"Employer Code :{employer_code}")
    c.drawString(350, EMPLOYER_Y, f"Employer Name :{employer_name}")


def _draw_contractor_name(c, header):
    """Draw contractor name with box."""
    contractor_name = header.get('contractor_name', '')
    
    # Draw box around contractor name
    box_x = 20.7
    box_y = CONTRACTOR_Y - 8
    box_w = 683
    box_h = 20
    c.rect(box_x, box_y, box_w, box_h)
    
    c.setFont(FONT_BOLD, 8.3)
    c.drawString(26, CONTRACTOR_Y, f"Name : {contractor_name}-")


def _draw_column_headers(c, y=None):
    """Draw column headers."""
    if y is None:
        y = HEADER_Y
    
    c.setFont(FONT_BOLD, 8.3)
    
    # Draw header separator line
    c.line(20.7, y + 20, 703.7, y + 20)
    c.line(20.7, y - 5, 703.7, y - 5)
    
    for col in COLUMNS:
        label = col['label']
        x = col['x']
        
        if '\n' in label:
            # Multi-line header
            parts = label.split('\n')
            c.drawString(x, y + 8, parts[0])
            c.drawString(x, y - 4, parts[1])
        else:
            c.drawString(x, y + 2, label)


def _draw_employee_rows(c, employees):
    """Draw employee data rows."""
    c.setFont(FONT_REGULAR, 8.3)
    
    for idx, emp in enumerate(employees):
        y = DATA_START_Y - idx * ROW_HEIGHT
        
        for col in COLUMNS:
            key = col['key']
            x = col['x']
            align = col['align']
            width = col['width']
            
            value = emp.get(key, '')
            
            # Format values
            if key == 'monthly_wages':
                value = f"{float(value):.2f}" if value else "0.00"
            elif key == 'ip_contribution':
                value = f"{float(value):.2f}" if value else "0.00"
            elif key == 'days_worked':
                value = str(int(value)) if value else "0"
            elif key == 's_no':
                value = str(value)
            elif key == 'is_disable':
                if value == 'No Work':
                    # Split across is_disable and reason columns
                    c.drawString(x, y, "No")
                    reason_x = COLUMNS[6]['x']  # reason column
                    c.drawString(reason_x, y, "Work")
                    continue
                else:
                    value = str(value)
            else:
                value = str(value)
            
            # Draw with appropriate alignment
            if align == 'right':
                c.drawRightString(x + width, y, value)
            elif align == 'center':
                c.drawCentredString(x + width / 2, y, value)
            else:
                c.drawString(x, y, value)


def _draw_summary(c, summary, y_start):
    """Draw the summary totals section."""
    y = y_start - 30
    
    c.setFont(FONT_BOLD, 8.3)
    
    total_wages = summary.get('total_monthly_wages', '0')
    total_ip = summary.get('total_ip_contribution', '0')
    total_employer = summary.get('total_employer_contribution', '0')
    total_contribution = summary.get('total_contribution', '0')
    total_govt = summary.get('total_government_contribution', '0')
    
    # Format numbers
    def fmt(v):
        try:
            return f"{float(v):,.2f}"
        except (ValueError, TypeError):
            return str(v)
    
    c.drawString(380, y, f"Total MonthlyWages :")
    c.drawRightString(519, y, fmt(total_wages))
    c.drawString(530, y, f"Total IP Contribution :")
    c.drawRightString(705, y, fmt(total_ip))
    
    y -= 25
    # Headers row
    c.setFont(FONT_BOLD, 7)
    labels = ['TotalIpContibution', 'TotalEmployer\nContribution', 'TotalContribution', 
              'TotalGovernment\nContribution', 'TotalMonthlyWages']
    x_positions = [26, 140, 280, 400, 540]
    
    for label, x in zip(labels, x_positions):
        if '\n' in label:
            parts = label.split('\n')
            c.drawString(x, y + 6, parts[0])
            c.drawString(x, y - 4, parts[1])
        else:
            c.drawString(x, y, label)
    
    y -= 18
    c.setFont(FONT_REGULAR, 8.3)
    values = [fmt(total_ip), fmt(total_employer), fmt(total_contribution), 
              fmt(total_govt), fmt(total_wages)]
    
    for val, x in zip(values, x_positions):
        c.drawRightString(x + 100, y, val)
    
    y -= 20
    c.setFont(FONT_BOLD, 8.3)
    c.drawCentredString(PAGE_WIDTH / 2, y, "-- End of Report --")


def _draw_footer(c, page_num, total_pages, print_date):
    """Draw footer with print date and page number."""
    c.setFont(FONT_REGULAR, 8.3)
    
    date_str = print_date.strftime("%d-%b-%Y %I:%M:%S %p")
    
    # Draw footer line
    c.line(20.7, FOOTER_Y + 15, 703.7, FOOTER_Y + 15)
    
    c.drawString(26, FOOTER_Y, f"Print Date: {date_str}")
    c.drawRightString(700, FOOTER_Y, f"Page {page_num} of {total_pages}")


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from parsers.esi_parser import parse_esi
    
    if len(sys.argv) < 2:
        print("Usage: python esi_generator.py <input_pdf>")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = input_path.replace('.pdf', '_regenerated.pdf')
    
    data = parse_esi(input_path)
    generate_esi(data, output_path)
    print(f"Generated: {output_path}")
    print(f"Employees: {len(data['employees'])}")
