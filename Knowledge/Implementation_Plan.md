# PDF Editor Tool for ESI & ECR Files

A web-based tool to upload ESI/ECR PDFs, edit data in an interactive table, and download a regenerated PDF with the **exact same layout** as the original.

## Why Web App Over Excel Workflow

| Criteria | Web App | Excel → Script |
|---|---|---|
| Ease of use | Upload → Edit → Download | Run script → Edit Excel → Run script again |
| Cross-platform | Any browser, any device | Needs Python + Excel installed |
| Layout preview | See the table structure live | Blind editing, verify after export |
| Bulk editing | ✅ Find/replace, multi-cell edit | ✅ Excel is great for this too |
| Exact PDF output | Full control over generation | Same |
| **Winner** | ✅ More streamlined workflow | Viable but clunkier |

> [!NOTE]
> **Why device matters**: A web app runs in a browser, so it works identically on Windows/Mac/Phone. A Python script approach would need Python installed, and file paths, fonts, and commands differ across OS. With the web app, you just run `python app.py` and open your browser — same experience everywhere.

## Proposed Architecture

```mermaid
flowchart LR
    A[Upload PDF] --> B[Parser Module]
    B --> C[Detect Type: ESI or ECR]
    C --> D[Extract Structured Data]
    D --> E[Editable Table in Browser]
    E --> F[User Edits Data]
    F --> G[Generator Module]
    G --> H[Download Exact-Layout PDF]
```

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Backend | **Flask** (Python) | Lightweight, easy to run anywhere |
| PDF Parsing | **pdfplumber** | Accurate table & position extraction |
| PDF Generation | **reportlab** | Full control over layout, fonts, positions |
| Frontend | **HTML/CSS/JS** (vanilla) | No build step, works everywhere |
| Font handling | **Tahoma** (ESI) + **Helvetica** (ECR) | Match original PDF fonts exactly |

---

## Proposed Changes

### Project Structure

```
/Users/keshavlakhotia/Python/Experiments/pdf_editor/
├── app.py                    # Flask application (routes, upload, download)
├── requirements.txt          # Python dependencies
├── Knowledge/                # Project documentation and assets
│   ├── Implementation_Plan.md
│   ├── Walkthrough.md
│   └── Task.md
├── parsers/
│   ├── __init__.py
│   ├── esi_parser.py         # Parse ESI PDF → structured data
│   └── ecr_parser.py         # Parse ECR PDF → structured data
├── generators/
│   ├── __init__.py
│   ├── esi_generator.py      # Generate ESI PDF with exact layout
│   └── ecr_generator.py      # Generate ECR PDF with exact layout
├── static/
│   ├── css/
│   │   └── style.css         # Modern dark-theme styling
│   └── js/
│       └── editor.js         # Table editing, validation, interactions
├── templates/
│   ├── index.html            # Upload page
│   └── editor.html           # Editable table page
└── uploads/                  # Temporary uploaded files
```

---

### Parsers

#### [esi_parser.py](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/parsers/esi_parser.py)

Extracts from ESI PDF:
- **Header info**: Employer Code, Employer Name, Month/Year, Contractor Name
- **Employee rows** (179 in sample): S.No, IP Number, Employee Name, Days Worked, Monthly Wages, IsDisable, Reason, IP Contribution
- **Summary totals**: Total Monthly Wages, Total IP Contribution, Total Employer Contribution, Total Contribution, Total Government Contribution

#### [ecr_parser.py](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/parsers/ecr_parser.py)

Extracts from ECR PDF:
- **Page 1 summary**: Establishment name/ID, Wage Month, Contribution Rate, TRRN, ECR ID, Total Members, all contribution totals
- **Member rows** (145 in sample): Sl.No, UAN, Name (ECR), Name (UAN Repository), Gross Wages, EPF Wages, EPS Wages, EDLI Wages, EE Share, EPS Contribution, ER Contribution, NCP Days, Refunds, Pension Share, ER PF Share, EE Share (ABRY), Posting Location
- **Footer notes**: PMRPY/ABRY benefit remarks

---

### Generators

#### [esi_generator.py](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/generators/esi_generator.py)

Regenerates ESI PDF matching this exact layout specification:

| Property | Value |
|---|---|
| Page size | A4 Landscape (841 × 595 pts) |
| Font | Tahoma Bold 10pt (title/headers), Tahoma 8.3pt (data) |
| Title | "Monthly Contribution Details (Contractor-wise) for the month of {Month-Year}" |
| Columns | 7 columns with exact widths from analysis |
| Rows per page | ~19 (page 1), ~21 (subsequent pages) |
| Footer | "Print Date: {date} Page X of Y" |
| Summary | Totals row on last page |

#### [ecr_generator.py](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/generators/ecr_generator.py)

Regenerates ECR PDF matching this exact layout specification:

| Property | Value |
|---|---|
| Page size | A4 Landscape (842 × 595 pts) |
| Font | Helvetica Bold (headers), Helvetica 7-10pt (data) |
| Page 1 | Summary table (4 cols × 18 rows) with all establishment info |
| Pages 2+ | 17-column data table with 2-level merged header |
| Column widths | Exact widths from analysis (34pt to 57pt) |
| Rows per page | ~20-21 members |
| Footer | "{EstablishmentID} / {Month} / {Date}" |
| Last page | PMRPY/ABRY benefit notes and legend |

---

### Web UI

#### [index.html](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/templates/index.html)

Upload page with Drag & drop zone.

#### [editor.html](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/templates/editor.html)

- **Inline editing**: Click any cell to edit
- **Bulk operations**: Find & Replace across all cells
- **Highlighting**: Changed cells highlighted in a different color
- **Auto-recalculation**: Total rows update when individual values change

---

## User Review Required

> [!IMPORTANT]
> **Font files needed**: The ESI PDF uses **Tahoma** font. This font is pre-installed on Windows but may not be available by default on Mac/Linux. I'll bundle the Tahoma `.ttf` files with the project so the tool works everywhere. The ECR PDF uses **Helvetica**, which is built into reportlab.

> [!NOTE]
> **Print Date in footer**: The original PDFs have a "Print Date" field in the footer. When regenerating, I'll use the **current date/time** as the print date.

---

## Verification Plan

### Automated Test (Visual Comparison)

1. **Parse test**:
   ```bash
   cd /Users/keshavlakhotia/Python/Experiments/pdf_editor
   python -c "from parsers.esi_parser import parse_esi; data = parse_esi('../11-Nov23 ESI Cont.pdf'); print(f'ESI rows: {len(data[\"employees\"])}')"
   python -c "from parsers.ecr_parser import parse_ecr; data = parse_ecr('../11-Nov23_ECR.pdf'); print(f'ECR rows: {len(data[\"members\"])}')"
   ```

2. **Round-trip test**: Parse → regenerate without changes → compare layout visually.
3. **Edit test**: Change a few employee names and wages → regenerate → verify changes appear correctly.
