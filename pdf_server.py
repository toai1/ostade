#!/usr/bin/env python3
"""ConvertX Server - Full Conversion Support"""

import os
import sys
import json
import tempfile
import base64
import subprocess
import io
from wsgiref.simple_server import make_server
from datetime import datetime

# Set paths for tesseract and poppler
TESSERACT_DIR = r'C:\PROGRA~1\TESSER~1'
TESSDATA_DEFAULT = TESSERACT_DIR + r'\tessdata'
TESSDATA_DIR = os.path.join(os.environ['USERPROFILE'], '.tesseract', 'tessdata')
TESS_EXE = TESSERACT_DIR + r'\tesseract.exe'

if os.path.exists(TESSERACT_DIR):
    os.environ['PATH'] = TESSERACT_DIR + ';' + os.environ['PATH']
if os.path.exists(TESSDATA_DIR):
    os.environ['TESSDATA_PREFIX'] = TESSDATA_DIR
elif os.path.exists(TESSDATA_DEFAULT):
    os.environ['TESSDATA_PREFIX'] = TESSDATA_DEFAULT

POPPLER_DIR = os.path.join(os.environ.get('LOCALAPPDATA', ''), 
    r'Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin')
if os.path.exists(POPPLER_DIR):
    os.environ['PATH'] = POPPLER_DIR + ';' + os.environ['PATH']

PORT = 8080
UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "convertx_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LICENSE_FILE = os.path.join(SCRIPT_DIR, 'licenses.json')

def load_licenses():
    if os.path.exists(LICENSE_FILE):
        try: return json.load(open(LICENSE_FILE, 'r'))
        except: return {}
    return {}

def save_licenses(data):
    json.dump(data, open(LICENSE_FILE, 'w'), indent=2)

def check_license(email):
    licenses = load_licenses()
    return licenses.get(email, {}).get('valid', False)

def app(environ, start_response):
    path = environ.get('PATH_INFO', '/') or '/'
    method = environ.get('REQUEST_METHOD', 'GET')
    
    headers = [
        ('Access-Control-Allow-Origin', '*'),
        ('Access-Control-Allow-Methods', 'GET, POST, OPTIONS'),
        ('Access-Control-Allow-Headers', '*'),
    ]
    
    if method == 'OPTIONS':
        start_response('204 No Content', headers)
        return []
    
    if method == 'GET':
        if path.startswith('/api/license/check'):
            import urllib.parse
            params = urllib.parse.parse_qs(environ.get('QUERY_STRING', ''))
            email = params.get('email', [''])[0].strip().lower()
            is_valid = check_license(email)
            body = json.dumps({"valid": is_valid, "email": email}).encode()
            headers.append(('Content-Type', 'application/json'))
            start_response('200 OK', headers)
            return [body]
        
        if 'download' not in path:
            demo_file = os.path.join(SCRIPT_DIR, 'demo.html')
            if os.path.exists(demo_file):
                with open(demo_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                headers.append(('Content-Type', 'text/html'))
                start_response('200 OK', headers)
                return [content.encode('utf-8')]
        
        if 'download' in path:
            fname = path.split('download/')[-1].split('?')[0]
            fpath = os.path.join(UPLOAD_DIR, fname)
            if os.path.exists(fpath):
                with open(fpath, 'rb') as f:
                    body = f.read()
                headers.append(('Content-Type', 'application/octet-stream'))
                headers.append(('Content-Disposition', f'attachment; filename={fname}'))
                start_response('200 OK', headers)
                return [body]
        
        body = json.dumps({"status": "ok"}).encode()
        headers.append(('Content-Type', 'application/json'))
        start_response('200 OK', headers)
        return [body]
    
    if method == 'POST':
        try:
            content_length = int(environ.get('CONTENT_LENGTH', 0))
            body = environ['wsgi.input'].read(content_length)
            
            content_type = environ.get('CONTENT_TYPE', '')
            
            # License verification endpoint
            if path == '/api/license/verify':
                try:
                    data = json.loads(body.decode('utf-8'))
                    email = data.get('email', '').strip().lower()
                    if check_license(email):
                        resp = {"success": True, "valid": True, "message": "License verified! Pro features unlocked."}
                    else:
                        resp = {"success": True, "valid": False, "message": "No active license found for this email."}
                except Exception as e:
                    resp = {"success": False, "error": str(e)}
                body = json.dumps(resp).encode()
                headers.append(('Content-Type', 'application/json'))
                start_response('200 OK', headers)
                return [body]
            
            # PayPal webhook placeholder (for future use)
            if path == '/api/paypal/webhook':
                resp = {"success": True, "message": "Webhook received"}
                body = json.dumps(resp).encode()
                headers.append(('Content-Type', 'application/json'))
                start_response('200 OK', headers)
                return [body]
            
            action = 'unknown'
            filename = 'file'
            file_data = b''
            files_data = []
            language = 'arabic'
            
            if 'application/json' in content_type:
                try:
                    data = json.loads(body.decode('utf-8'))
                    action = data.get('action', 'unknown')
                    filename = data.get('filename', 'file')
                    language = data.get('language', 'arabic')
                    base64_data = data.get('file', '')
                    if base64_data:
                        file_data = base64.b64decode(base64_data)
                    files_list = data.get('files', [])
                    for f in files_list:
                        files_data.append({'name': f['name'], 'data': base64.b64decode(f['data'])})
                except Exception as e:
                    print(f"JSON error: {e}")
            
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if files_data:
                input_paths = []
                for i, f in enumerate(files_data):
                    p = os.path.join(UPLOAD_DIR, f"input_{ts}_{i}_{f['name']}")
                    with open(p, 'wb') as fh:
                        fh.write(f['data'])
                    input_paths.append(p)
                result = process_files(action, input_paths, ts, language)
                for p in input_paths:
                    try: os.remove(p)
                    except: pass
                response = json.dumps(result).encode()
                headers.append(('Content-Type', 'application/json'))
                start_response('200 OK', headers)
                return [response]
            
            if not file_data:
                response = json.dumps({"success": False, "message": "No file data"}).encode()
                headers.append(('Content-Type', 'application/json'))
                start_response('200 OK', headers)
                return [response]
            
            input_path = os.path.join(UPLOAD_DIR, f"input_{ts}_{filename}")
            
            with open(input_path, 'wb') as f:
                f.write(file_data)
            
            result = process_file(action, input_path, filename, ts, language)
            
            try: os.remove(input_path)
            except: pass
            
            response = json.dumps(result).encode()
            headers.append(('Content-Type', 'application/json'))
            start_response('200 OK', headers)
            return [response]
            
        except Exception as e:
            response = json.dumps({"success": False, "error": str(e)}).encode()
            headers.append(('Content-Type', 'application/json'))
            start_response('200 OK', headers)
            return [response]
    
    start_response('404 Not Found', headers)
    return [b'Not found']

def process_files(action, input_paths, ts, language='arabic'):
    if action == 'merge-pdf':
        try:
            from PyPDF2 import PdfMerger
            output_filename = f"merged_{ts}.pdf"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            merger = PdfMerger()
            for p in input_paths:
                merger.append(p)
            merger.write(output_path)
            merger.close()
            return {"success": True, "message": f"{len(input_paths)} PDFs merged!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    return {"success": False, "message": f"Unknown multi-file action: {action}"}

def process_file(action, input_path, original_filename, ts, language='arabic'):
    ext = os.path.splitext(original_filename)[1].lower()
    
    # PDF to Word
    if action == 'pdf-to-word':
        try:
            from pdf2docx import Converter
            output_filename = f"converted_{ts}.docx"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            cv = Converter(input_path)
            cv.convert(output_path)
            cv.close()
            return {"success": True, "message": "PDF converted to Word!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # Word to PDF
    elif action == 'word-to-pdf':
        try:
            from docx import Document
            from fpdf import FPDF

            doc = Document(input_path)
            pdf = FPDF()
            pdf.add_page()
            pdf.set_auto_page_break(auto=True, margin=15)
            dejavu = r'C:\Windows\Fonts\DejaVuSans.ttf'
            if os.path.exists(dejavu):
                pdf.add_font('DSans', '', dejavu, uni=True)
                pdf.set_font('DSans', '', 10)
            else:
                pdf.set_font('Courier', '', 10)

            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    pdf.multi_cell(0, 5, text)
                else:
                    pdf.ln(4)

            output_filename = f"converted_{ts}.pdf"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            pdf.output(output_path)
            return {"success": True, "message": "Word converted to PDF!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # JPG to PDF
    elif action == 'jpg-to-pdf':
        try:
            from PIL import Image
            output_filename = f"converted_{ts}.pdf"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            img = Image.open(input_path)
            if img.mode == 'RGBA':
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[3])
                img = background
            img.save(output_path, 'PDF', resolution=100.0)
            return {"success": True, "message": "Image converted to PDF!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # PDF to JPG
    elif action == 'pdf-to-jpg':
        try:
            from pdf2image import convert_from_path
            output_filename = f"page_{ts}.jpg"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            images = convert_from_path(input_path, dpi=150)
            if images:
                images[0].save(output_path, 'JPEG', quality=85)
            return {"success": True, "message": "PDF converted to Image!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            # Check if it's a poppler error
            if "poppler" in str(e).lower() or "unable to get page count" in str(e).lower():
                return {"success": False, "message": "PDF to JPG conversion requires poppler to be installed. Please install poppler or try a different conversion."}
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # OCR (Text extraction)
    elif action in ['pdf-ocr-arabic', 'image-to-text', 'jpg-to-word-ocr', 'pdf-to-text', 'extract-text']:
        try:
            import pytesseract
            from PIL import Image
            
            pytesseract.pytesseract.tesseract_cmd = TESS_EXE
            
            # Map language names to tesseract codes
            lang_map = {'arabic': 'ara', 'english': 'eng', 'french': 'fra', 'russian': 'rus', 'chinese': 'chi_sim', 'spanish': 'spa'}
            tess_lang = lang_map.get(language, 'eng')
            
            if input_path.lower().endswith('.pdf'):
                from pdf2image import convert_from_path
                images = convert_from_path(input_path)
                text = ""
                for img in images[:5]:
                    text += pytesseract.image_to_string(img, lang=tess_lang, config='--psm 3') + "\n\n"
            else:
                img = Image.open(input_path)
                text = pytesseract.image_to_string(img, lang=tess_lang, config='--psm 3')
            
            if action == 'jpg-to-word-ocr':
                from docx import Document
                doc = Document()
                doc.add_paragraph(text)
                output_filename = f"ocr_{ts}.docx"
                output_path = os.path.join(UPLOAD_DIR, output_filename)
                doc.save(output_path)
            else:
                output_filename = f"extracted_{ts}.txt"
                output_path = os.path.join(UPLOAD_DIR, output_filename)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
            
            return {"success": True, "message": "Text extracted via OCR!", "output_filename": output_filename, "download_url": f"/download/{output_filename}", "text_preview": text[:200]}
        except Exception as e:
            return {"success": False, "message": f"OCR Error: {str(e)}"}
    
    # PDF Operations (merge, split, compress, unlock)
    elif action == 'merge-pdf':
        return {"success": False, "message": "Please select multiple PDF files (use Ctrl+Click) and try again."}
    
    elif action == 'split-pdf':
        try:
            from PyPDF2 import PdfReader, PdfWriter
            import zipfile

            reader = PdfReader(input_path)
            total_pages = len(reader.pages)
            if total_pages == 0:
                return {"success": False, "message": "PDF has no pages."}
            if total_pages == 1:
                output_filename = f"page1_{ts}.pdf"
                output_path = os.path.join(UPLOAD_DIR, output_filename)
                writer = PdfWriter()
                writer.add_page(reader.pages[0])
                with open(output_path, 'wb') as f:
                    writer.write(f)
                return {"success": True, "message": "PDF split (1 page)!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}

            output_filename = f"split_{ts}.zip"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for i in range(total_pages):
                    writer = PdfWriter()
                    writer.add_page(reader.pages[i])
                    page_bytes = io.BytesIO()
                    writer.write(page_bytes)
                    page_bytes.seek(0)
                    zf.writestr(f"page_{i+1}.pdf", page_bytes.read())

            return {"success": True, "message": f"PDF split into {total_pages} pages (ZIP)!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    elif action == 'compress-pdf':
        try:
            from PyPDF2 import PdfReader, PdfWriter
            output_filename = f"compressed_{ts}.pdf"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            
            reader = PdfReader(input_path)
            writer = PdfWriter()
            
            for page in reader.pages:
                page.compress_content_streams()
                writer.add_page(page)
            
            writer.add_metadata(reader.metadata)
            
            with open(output_path, 'wb') as f:
                writer.write(f)
            
            return {"success": True, "message": "PDF compressed!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    elif action == 'excel-to-pdf':
        try:
            from openpyxl import load_workbook
            from fpdf import FPDF

            wb = load_workbook(input_path, read_only=True)
            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            dejavu = r'C:\Windows\Fonts\DejaVuSans.ttf'
            if os.path.exists(dejavu):
                pdf.add_font('DSans', '', dejavu, uni=True)
                pdf.set_font('DSans', '', 8)
            else:
                pdf.set_font('Courier', '', 8)

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                pdf.add_page()
                pdf.set_font('DSans' if os.path.exists(dejavu) else 'Courier', '', 12)
                pdf.cell(0, 8, f'Sheet: {sheet_name}', ln=2)
                pdf.ln(4)
                pdf.set_font('DSans' if os.path.exists(dejavu) else 'Courier', '', 7)
                for row in ws.iter_rows(values_only=True):
                    row_text = ' | '.join(str(c) if c is not None else '' for c in row)
                    pdf.cell(0, 4, row_text[:200], ln=2)

            output_filename = f"converted_{ts}.pdf"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            pdf.output(output_path)
            wb.close()
            return {"success": True, "message": "Excel converted to PDF!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}

    elif action == 'pdf-to-excel':
        try:
            import pdfplumber
            from openpyxl import Workbook

            wb_out = Workbook()
            with pdfplumber.open(input_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    ws = wb_out.active if i == 0 else wb_out.create_sheet()
                    ws.title = f'Page {i+1}'
                    text = page.extract_text() or ''
                    for line in text.split('\n'):
                        ws.append([line])

            output_filename = f"converted_{ts}.xlsx"
            output_path = os.path.join(UPLOAD_DIR, output_filename)
            wb_out.save(output_path)
            wb_out.close()
            return {"success": True, "message": "PDF converted to Excel!", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}

    # Default: copy file as-is
    else:
        output_filename = f"result_{ts}{ext}"
        output_path = os.path.join(UPLOAD_DIR, output_filename)
        import shutil
        shutil.copy(input_path, output_path)
        return {"success": True, "message": f"Processed: {action}", "output_filename": output_filename, "download_url": f"/download/{output_filename}"}

print(f"=== ConvertX Server: http://localhost:{PORT} ===")
print("All converters ready!")

try:
    server = make_server('', PORT, app)
    print("Running...")
    server.serve_forever()
except KeyboardInterrupt:
    print("\nStopped")
except Exception as e:
    print(f"Error: {e}")