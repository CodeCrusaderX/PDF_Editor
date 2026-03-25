"""
PDF Editor Web Application
Flask app that allows uploading ESI/ECR PDFs, editing data in a table,
and downloading regenerated PDFs with the exact same layout.
"""
import os
import json
import uuid
import datetime
from flask import Flask, render_template, request, redirect, url_for, session, send_file, jsonify, flash

from parsers.esi_parser import parse_esi
from parsers.ecr_parser import parse_ecr
from generators.esi_generator import generate_esi
from generators.ecr_generator import generate_ecr

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# In-memory store for parsed data (keyed by session id)
data_store = {}


def _detect_pdf_type(pdf_path):
    """Detect whether a PDF is ESI or ECR format."""
    import pdfplumber
    pdf = pdfplumber.open(pdf_path)
    first_page_text = pdf.pages[0].extract_text()
    pdf.close()
    
    if 'ELECTRONIC CHALLAN CUM RETURN' in first_page_text or 'ECR' in first_page_text.upper()[:200]:
        return 'ecr'
    elif 'Monthly Contribution Details' in first_page_text or 'Contractor-wise' in first_page_text:
        return 'esi'
    else:
        return None


@app.route('/')
def index():
    """Upload page."""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    """Handle PDF upload, parse it, and redirect to editor."""
    if 'pdf_file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('index'))
    
    file = request.files['pdf_file']
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('index'))
    
    if not file.filename.lower().endswith('.pdf'):
        flash('Please upload a PDF file', 'error')
        return redirect(url_for('index'))
    
    # Save uploaded file
    file_id = str(uuid.uuid4())
    filename = f"{file_id}.pdf"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Detect PDF type
    pdf_type = _detect_pdf_type(filepath)
    if not pdf_type:
        os.remove(filepath)
        flash('Could not detect PDF type. Only ESI and ECR PDFs are supported.', 'error')
        return redirect(url_for('index'))
    
    # Parse PDF
    try:
        if pdf_type == 'esi':
            data = parse_esi(filepath)
        else:
            data = parse_ecr(filepath)
    except Exception as e:
        os.remove(filepath)
        flash(f'Error parsing PDF: {str(e)}', 'error')
        return redirect(url_for('index'))
    
    # Store parsed data
    data_store[file_id] = {
        'type': pdf_type,
        'data': data,
        'original_filename': file.filename,
        'filepath': filepath
    }
    
    return redirect(url_for('editor', file_id=file_id))


@app.route('/editor/<file_id>')
def editor(file_id):
    """Show editable table for parsed PDF data."""
    if file_id not in data_store:
        flash('Session expired. Please upload the file again.', 'error')
        return redirect(url_for('index'))
    
    stored = data_store[file_id]
    pdf_type = stored['type']
    data = stored['data']
    original_filename = stored['original_filename']
    
    return render_template('editor.html',
                           file_id=file_id,
                           pdf_type=pdf_type,
                           data=data,
                           data_json=json.dumps(data, default=str),
                           original_filename=original_filename)


@app.route('/download', methods=['POST'])
def download():
    """Generate PDF from edited data and send as download."""
    file_id = request.form.get('file_id')
    
    if file_id not in data_store:
        flash('Session expired. Please upload the file again.', 'error')
        return redirect(url_for('index'))
    
    stored = data_store[file_id]
    pdf_type = stored['type']
    
    # Get edited data from form
    edited_data_json = request.form.get('edited_data')
    if not edited_data_json:
        flash('No data received', 'error')
        return redirect(url_for('editor', file_id=file_id))
    
    try:
        edited_data = json.loads(edited_data_json)
    except json.JSONDecodeError:
        flash('Invalid data format', 'error')
        return redirect(url_for('editor', file_id=file_id))
    
    # Generate PDF
    output_filename = f"{file_id}_edited.pdf"
    output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
    
    try:
        if pdf_type == 'esi':
            generate_esi(edited_data, output_path)
        else:
            generate_ecr(edited_data, output_path)
    except Exception as e:
        flash(f'Error generating PDF: {str(e)}', 'error')
        return redirect(url_for('editor', file_id=file_id))
    
    # Create download filename
    original = stored['original_filename']
    download_name = original.replace('.pdf', '_edited.pdf').replace('.PDF', '_edited.PDF')
    
    return send_file(output_path, as_attachment=True, download_name=download_name)


@app.route('/api/data/<file_id>')
def get_data(file_id):
    """API endpoint to get parsed data as JSON."""
    if file_id not in data_store:
        return jsonify({'error': 'Not found'}), 404
    
    stored = data_store[file_id]
    return jsonify({
        'type': stored['type'],
        'data': stored['data'],
        'original_filename': stored['original_filename']
    })


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  PDF Editor Tool for ESI & ECR Files")
    print("=" * 60)
    print(f"  Open in browser: http://localhost:5050")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5050)
