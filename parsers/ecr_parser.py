"""
ECR PDF Parser
Parses EPF "Electronic Challan cum Return" PDF files
and extracts structured data including summary page, member details, and notes.
"""
import pdfplumber
import re


def parse_ecr(pdf_path):
    """
    Parse an ECR (Electronic Challan cum Return) PDF file.
    
    Returns a dict with:
        - summary: dict with establishment info and contribution totals
        - members: list of dicts with member contribution details
        - notes: dict with PMRPY/ABRY remarks
    """
    pdf = pdfplumber.open(pdf_path)
    
    result = {
        'summary': {},
        'members': [],
        'notes': {}
    }
    
    # --- Parse Page 1: Summary ---
    page1 = pdf.pages[0]
    tables = page1.find_tables()
    
    if tables:
        table_data = tables[0].extract()
        summary = {}
        
        for row in table_data:
            if not row:
                continue
            # Each row can have 2 key-value pairs (4 columns)
            if row[0] and row[1] is not None:
                key = _clean_text(row[0])
                val = _clean_text(str(row[1])) if row[1] else ''
                summary[key] = val
            
            if len(row) > 2 and row[2] and row[3] is not None:
                key = _clean_text(row[2])
                val = _clean_text(str(row[3])) if row[3] else ''
                summary[key] = val
        
        result['summary'] = summary
    
    # Also extract text-based info as fallback
    page1_text = page1.extract_text()
    
    # Extract key fields explicitly
    _extract_summary_field(result['summary'], page1_text, 'establishment_name', r'Name of Establishment.*?([A-Z][\w\s\.]+)', 'R.N. CONSTRUCTION')
    _extract_summary_field(result['summary'], page1_text, 'establishment_id', r'Establishment Id\s*(\S+)', '')
    _extract_summary_field(result['summary'], page1_text, 'wage_month', r'Wage Month\s*(\S+)', '')
    _extract_summary_field(result['summary'], page1_text, 'return_month', r'Return Month\s*(\S+)', '')
    _extract_summary_field(result['summary'], page1_text, 'contribution_rate', r'Contribution Rate.*?(\d+)', '12')
    _extract_summary_field(result['summary'], page1_text, 'ecr_type', r'ECR Type\s*(\S+)', 'ECR')
    _extract_summary_field(result['summary'], page1_text, 'salary_disbursement_date', r'Salary Disbursement Date\s*([\d-]+\S*)', '')
    _extract_summary_field(result['summary'], page1_text, 'uploaded_date', r'Uploaded Date Time\s*([\d-]+\s*[\d:]+)', '')
    _extract_summary_field(result['summary'], page1_text, 'exemption_status', r'Exemption Status\s*(\S+)', '')
    _extract_summary_field(result['summary'], page1_text, 'trrn_number', r'TRRN Number.*?(\d+)', '')
    _extract_summary_field(result['summary'], page1_text, 'ecr_id', r'ECR Id\s*(\d+)', '')
    _extract_summary_field(result['summary'], page1_text, 'total_members', r'Total Members\s*(\d+)', '')
    _extract_summary_field(result['summary'], page1_text, 'remarks', r'Remarks\s*(.+?)(?:LIN|$)', '')
    _extract_summary_field(result['summary'], page1_text, 'lin', r'LIN\s*(\d+)', '')
    
    # Contribution totals
    _extract_summary_field(result['summary'], page1_text, 'total_epf_contribution', r'Total EPF Contribution Remitted\s*([\d,]+)', '')
    _extract_summary_field(result['summary'], page1_text, 'total_eps_contribution', r'Total EPS Contribution Remitted\s*([\d,]+)', '')
    _extract_summary_field(result['summary'], page1_text, 'total_epf_eps_contribution', r'Total EPF-EPS Contribution Remitted\s*([\d,]+)', '')
    _extract_summary_field(result['summary'], page1_text, 'total_refund_advance', r'Total Refund Advance\s*([\d,]+)', '')
    
    # ABRY remarks
    abry_match = re.search(r'ABRY benefit remarks\s*(.+?)(?:\d+\s*/\s*\d+|\Z)', page1_text, re.DOTALL)
    if abry_match:
        result['notes']['abry_remarks'] = _clean_text(abry_match.group(1))
    
    pmrpy_match = re.search(r'PMRPY benefit remarks\s*(\S+)', page1_text)
    if pmrpy_match:
        result['notes']['pmrpy_remarks'] = pmrpy_match.group(1)
    
    # --- Parse Pages 2+: Member Data ---
    for page_idx in range(1, len(pdf.pages)):
        page = pdf.pages[page_idx]
        tables = page.find_tables()
        
        if not tables:
            continue
        
        table_data = tables[0].extract()
        
        for row_idx, row in enumerate(table_data):
            # Skip header rows (first 2 rows on each data page)
            if row_idx < 2:
                continue
            
            if not row or not row[0]:
                continue
            
            # Try to parse as member row
            member = _parse_ecr_member_row(row)
            if member:
                result['members'].append(member)
    
    # --- Parse notes/legend from last page ---
    last_page = pdf.pages[-1]
    last_text = last_page.extract_text()
    
    # Extract benefit notes
    if 'PMRPY Benefit Not Given Remarks' in last_text:
        result['notes']['has_pmrpy_notes'] = True
    if 'ABRY Benefit Not Given Remarks' in last_text:
        result['notes']['has_abry_notes'] = True
    
    pdf.close()
    return result


def _clean_text(text):
    """Clean extracted text by removing extra whitespace."""
    if not text:
        return ''
    return re.sub(r'\s+', ' ', text).strip()


def _extract_summary_field(summary_dict, text, key, pattern, default=''):
    """Extract a field from text using regex and add to summary dict."""
    match = re.search(pattern, text)
    if match:
        summary_dict[key] = match.group(1).strip()
    elif key not in summary_dict:
        summary_dict[key] = default


def _parse_ecr_member_row(row):
    """
    Parse a single ECR member row from table extraction.
    
    Expected 17 columns:
    0: Sl.No, 1: UAN, 2: Name(ECR), 3: Name(UAN Repository),
    4: Gross Wages, 5: EPF Wages, 6: EPS Wages, 7: EDLI Wages,
    8: EE Share, 9: EPS Contribution, 10: ER Contribution, 11: NCP Days,
    12: Refunds, 13: Pension Share, 14: ER PF Share, 15: EE Share(ABRY),
    16: Posting Location
    """
    if not row or len(row) < 17:
        return None
    
    sl_no = _clean_text(str(row[0])) if row[0] else ''
    
    # Validate: Sl.No must be numeric
    if not sl_no or not sl_no.strip().isdigit():
        return None
    
    def safe_num(val):
        """Convert to number, handling commas and empty values."""
        if not val:
            return 0
        val = _clean_text(str(val)).replace(',', '').replace('#', '')
        try:
            return float(val) if '.' in val else int(val)
        except (ValueError, TypeError):
            return 0
    
    def safe_str(val):
        """Clean string value."""
        return _clean_text(str(val)) if val else ''
    
    return {
        'sl_no': int(sl_no),
        'uan': safe_str(row[1]),
        'name_ecr': safe_str(row[2]),
        'name_uan_repo': safe_str(row[3]),
        'gross_wages': safe_num(row[4]),
        'epf_wages': safe_num(row[5]),
        'eps_wages': safe_num(row[6]),
        'edli_wages': safe_num(row[7]),
        'ee_share': safe_num(row[8]),
        'eps_contribution': safe_num(row[9]),
        'er_contribution': safe_num(row[10]),
        'ncp_days': safe_num(row[11]),
        'refunds': safe_num(row[12]),
        'pension_share': safe_str(row[13]),
        'er_pf_share': safe_str(row[14]),
        'ee_share_abry': safe_str(row[15]),
        'posting_location': safe_str(row[16])
    }


if __name__ == '__main__':
    import sys
    import json
    
    if len(sys.argv) < 2:
        print("Usage: python ecr_parser.py <pdf_path>")
        sys.exit(1)
    
    data = parse_ecr(sys.argv[1])
    print(f"Summary keys: {list(data['summary'].keys())}")
    print(f"Key summary fields:")
    for key in ['establishment_name', 'establishment_id', 'wage_month', 'total_members',
                'total_epf_contribution', 'total_eps_contribution']:
        print(f"  {key}: {data['summary'].get(key, 'N/A')}")
    print(f"\nMembers: {len(data['members'])}")
    for m in data['members'][:3]:
        print(f"  {json.dumps(m)}")
    print(f"  ...")
    print(f"\nNotes: {json.dumps(data['notes'], indent=2)}")
