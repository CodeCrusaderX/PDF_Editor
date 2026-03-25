# PDF Editor Tool — Walkthrough

## What Was Built

A web-based tool that lets you **upload ESI/ECR PDFs**, **edit data in a table**, and **download a regenerated PDF** with the same layout as the original.

## Project Structure

```
pdf_editor/
├── app.py                      # Flask web server
├── requirements.txt            # Dependencies (flask, pdfplumber, reportlab)
├── Knowledge/                  # Project documentation and assets
│   ├── Implementation_Plan.md
│   ├── Walkthrough.md
│   ├── Task.md
│   ├── esi_editor.webp
│   └── ecr_editor.webp
├── parsers/
│   ├── esi_parser.py           # Parses ESI contribution PDFs
│   └── ecr_parser.py           # Parses ECR/EPF PDFs
├── generators/
│   ├── esi_generator.py        # Generates ESI PDFs with exact layout
│   └── ecr_generator.py        # Generates ECR PDFs with exact layout
├── templates/
│   ├── index.html              # Upload page
│   └── editor.html             # Editable table page  
├── static/
│   ├── css/style.css           # Dark theme styling
│   └── js/editor.js            # Inline editing & Find/Replace logic
└── uploads/                    # Temporary uploaded files
```

## How to Use

```bash
cd pdf_editor
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5050** in your browser.

### Workflow
1. **Upload** your ESI or ECR PDF (drag & drop or click to browse)
2. The tool **auto-detects** the PDF type
3. Data appears in an **editable table** — click any cell to edit
4. Use **Find & Replace** (Ctrl+H) for bulk changes
5. Click **Download PDF** to get the edited file

### Editor Features
| Feature | How |
|---|---|
| Edit a cell | Click on it, type new value, press Enter |
| Navigate cells | Tab/Shift+Tab to move between cells, Enter for next row |
| Bulk replace | Ctrl+H → type find/replace text → Replace All |
| Name-only search | Check "Name columns only" in Find & Replace |
| Track changes | Modified cells highlighted in green |

## Test Results

### ESI Round-Trip Test ✅
- **Parsed**: 179 employees from original PDF
- **Edited**: Changed employee name and wages
- **Generated**: New PDF with all 179 employees
- **Re-parsed**: Verified all 179 employees preserved with edits intact

### ECR Round-Trip Test ✅
- **Parsed**: 145 members from original PDF with all 17 columns
- **Edited**: Changed member name and gross wages
- **Generated**: New PDF with all 145 members
- **Re-parsed**: Verified all 145 members preserved

### Web UI Test ✅

````carousel
![ESI Editor View](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/Knowledge/esi_editor.webp)
<!-- slide -->
![ECR Editor View](file:///Users/keshavlakhotia/Python/Experiments/pdf_editor/Knowledge/ecr_editor.webp)
````

## For Windows

On your Windows laptop:
1. Install Python from [python.org](https://python.org)
2. Copy the `pdf_editor` folder to your Windows machine
3. Open Command Prompt, navigate to the folder
4. Run `pip install -r requirements.txt` then `python app.py`
5. Open browser to http://localhost:5050

> [!TIP]
> On Windows, the Tahoma font (used in ESI originals) will be auto-detected from `C:\Windows\Fonts\tahoma.ttf`, giving you an even closer match to the original layout.

## Known Limitations

- **Font difference on Mac**: ESI originals use Tahoma font; on Mac, Helvetica is used as fallback.
- **Long names in ECR**: Very long employee names (>20 chars) are split across two lines.
- **Print Date**: The footer uses the current date/time as the "Print Date".
