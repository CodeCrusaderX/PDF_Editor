"""
ESI PDF Parser
Parses "Monthly Contribution Details (Contractor-wise)" PDF files
and extracts structured data including header info, employee rows, and summary totals.
"""
import pdfplumber
import re


def parse_esi(pdf_path):
    """
    Parse an ESI Monthly Contribution PDF file.
    
    Returns a dict with:
        - header: {employer_code, employer_name, month_year, contractor_name}
        - employees: list of dicts with keys:
            s_no, ip_number, employee_name, days_worked, monthly_wages,
            is_disable, reason, ip_contribution
        - summary: {total_monthly_wages, total_ip_contribution, 
                     total_employer_contribution, total_contribution,
                     total_government_contribution}
    """
    pdf = pdfplumber.open(pdf_path)
    
    result = {
        'header': {},
        'employees': [],
        'summary': {}
    }
    
    # --- Parse header from first page ---
    first_page = pdf.pages[0]
    first_text = first_page.extract_text()
    
    # Extract month/year from title
    month_match = re.search(r'for the month of\s+(\S+)', first_text)
    if month_match:
        result['header']['month_year'] = month_match.group(1)
    
    # Extract employer code and name
    code_match = re.search(r'Employer\s+Code\s*:(\S+)', first_text)
    if code_match:
        result['header']['employer_code'] = code_match.group(1)
    
    name_match = re.search(r'Employer\s+Name\s*:(.+?)(?:\n|$)', first_text)
    if name_match:
        result['header']['employer_name'] = name_match.group(1).strip()
    
    # Extract contractor name (from "Name : XXX-" pattern)
    contractor_match = re.search(r'Name\s*:\s*(.+?)-', first_text)
    if contractor_match:
        result['header']['contractor_name'] = contractor_match.group(1).strip()
    
    # --- Parse employee rows from all pages ---
    for page in pdf.pages:
        words = page.extract_words(x_tolerance=3, y_tolerance=3)
        
        # Group words by Y position (rows)
        row_groups = {}
        for w in words:
            y_key = round(w['top'] / 12)  # ~12pt grouping for row detection
            if y_key not in row_groups:
                row_groups[y_key] = []
            row_groups[y_key].append(w)
        
        # Sort each row by X position
        for y_key in row_groups:
            row_groups[y_key].sort(key=lambda w: w['x0'])
        
        # Process each row group
        for y_key in sorted(row_groups.keys()):
            row_words = row_groups[y_key]
            row_text = ' '.join(w['text'] for w in row_words)
            
            # Skip header/title/footer rows
            if any(skip in row_text for skip in [
                'Monthly Contribution', 'Employer Code', 'Employer Name',
                'Employee IP', 'S.No', 'Number', 'Days', 'Worked',
                'IsDisable', 'Reason', 'Contribution', 'Print Date',
                'Page ', 'Name :', 'Total', 'TotalIp', 'TotalEmployer',
                'TotalContribution', 'TotalGovernment', 'TotalMonthlyWages',
                'End of Report'
            ]):
                continue
            
            # Try to parse as an employee row
            # Pattern: contribution wages days_worked ... name ... ip_number s_no
            # Data layout (left to right): S.No, IP_Number, Name, Days, Wages, IsDisable, Reason, Contribution
            employee = _parse_esi_row(row_words)
            if employee:
                result['employees'].append(employee)
    
    # --- Parse summary from last page ---
    last_page = pdf.pages[-1]
    last_text = last_page.extract_text()
    
    # Extract totals
    wages_match = re.search(r'Total\s*MonthlyWages\s*:\s*([\d,]+\.?\d*)', last_text)
    if wages_match:
        result['summary']['total_monthly_wages'] = wages_match.group(1).replace(',', '')
    
    ip_match = re.search(r'Total\s*IP\s*Contribution\s*:\s*([\d,]+\.?\d*)', last_text)
    if ip_match:
        result['summary']['total_ip_contribution'] = ip_match.group(1).replace(',', '')
    
    # Parse the structured totals table
    totals_pattern = re.search(
        r'([\d,]+\.?\d*)\s+([\d,]+\.?\d*)\s+([\d,]+\.?\d*)\s+([\d,]+\.?\d*)\s+([\d,]+\.?\d*)',
        last_text.split('TotalMonthlyWages')[-1] if 'TotalMonthlyWages' in last_text else ''
    )
    if totals_pattern:
        result['summary']['total_ip_contribution'] = totals_pattern.group(1).replace(',', '')
        result['summary']['total_employer_contribution'] = totals_pattern.group(2).replace(',', '')
        result['summary']['total_contribution'] = totals_pattern.group(3).replace(',', '')
        result['summary']['total_government_contribution'] = totals_pattern.group(4).replace(',', '')
        result['summary']['total_monthly_wages'] = totals_pattern.group(5).replace(',', '')
    
    pdf.close()
    return result


def _parse_esi_row(row_words):
    """
    Parse a single ESI employee row from word positions.
    
    Column positions (approximate x ranges from analysis):
      S.No:            x0 ~ 26
      IP Number:       x0 ~ 62
      Employee Name:   x0 ~ 146
      Days Worked:     x0 ~ 380
      Monthly Wages:   x0 ~ 454-518
      IsDisable:       x0 ~ 524
      Reason:          x0 ~ 578
      IP Contribution: x0 ~ 645
    """
    if not row_words:
        return None
    
    # Check if this looks like a data row by checking for numeric values
    # at expected positions
    s_no = ''
    ip_number = ''
    employee_name_parts = []
    days_worked = ''
    monthly_wages = ''
    is_disable = ''
    reason = ''
    ip_contribution = ''
    
    for w in row_words:
        x = w['x0']
        text = w['text'].strip()
        
        if x < 55:
            # S.No column
            s_no = text
        elif x < 140:
            # IP Number column
            ip_number = text
        elif x < 375:
            # Employee Name column (can span wide)
            employee_name_parts.append(text)
        elif x < 450:
            # Days Worked column
            days_worked = text
        elif x < 522:
            # Monthly Wages column
            monthly_wages = text
        elif x < 575:
            # IsDisable column
            is_disable = text
        elif x < 640:
            # Reason column
            reason = text
        else:
            # IP Contribution column
            ip_contribution = text
    
    employee_name = ' '.join(employee_name_parts)
    
    # Validate: must have a numeric S.No and an IP number
    if not s_no or not s_no.replace('.', '').isdigit():
        return None
    if not ip_number or not ip_number.isdigit():
        return None
    
    # Handle "No Work" case - "No" lands in IsDisable col, "Work" in Reason col
    if is_disable == 'No' and reason == 'Work':
        is_disable = 'No Work'
        reason = ''
    elif is_disable == '-':
        is_disable = '-'
    
    return {
        's_no': int(float(s_no)),
        'ip_number': ip_number,
        'employee_name': employee_name,
        'days_worked': int(float(days_worked)) if days_worked and days_worked.replace('.', '').isdigit() else 0,
        'monthly_wages': float(monthly_wages) if monthly_wages and monthly_wages.replace(',', '').replace('.', '').isdigit() else 0.0,
        'is_disable': is_disable,
        'reason': reason,
        'ip_contribution': float(ip_contribution) if ip_contribution and ip_contribution.replace(',', '').replace('.', '').isdigit() else 0.0
    }


if __name__ == '__main__':
    import sys
    import json
    
    if len(sys.argv) < 2:
        print("Usage: python esi_parser.py <pdf_path>")
        sys.exit(1)
    
    data = parse_esi(sys.argv[1])
    print(f"Header: {json.dumps(data['header'], indent=2)}")
    print(f"Employees: {len(data['employees'])}")
    for emp in data['employees'][:3]:
        print(f"  {json.dumps(emp)}")
    print(f"  ...")
    print(f"Summary: {json.dumps(data['summary'], indent=2)}")
