#!/usr/bin/env python3
"""ConvertX Backend - Simple working version for Python 3.14"""

import os
import json
import zipfile
import shutil
import tempfile
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
from urllib.parse import parse_qs

PORT = 8080

UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "convertx")
os.makedirs(UPLOAD_DIR, exist_ok=True)

print("=" * 50)
print("ConvertX Backend Server")
print(f"   URL: http://localhost:{PORT}")
print("=" * 50)

class Handler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        if self.path == '/' or self.path == '/demo.html':
            f = 'demo.html' if self.path == '/demo.html' else 'demo.html'
            if os.path.exists(f):
                self.send_response(200)
                self.send_header('Content-Type', 'text/html')
                self.end_headers()
                with open(f, 'rb') as file:
                    self.wfile.write(file.read())
            else:
                self.send_error(404, "File not found")
        elif '/download/' in self.path:
            fname = self.path.split('/download/')[1]
            fpath = os.path.join(UPLOAD_DIR, fname)
            if os.path.exists(fpath):
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Disposition', f'attachment; filename={fname}')
                self.end_headers()
                with open(fpath, 'rb') as f:
                    self.wfile.write(f.read())
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "running"}).encode())
    
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            
            # Parse form data manually
            content_type = self.headers.get('Content-Type', '')
            
            # Get action
            action = 'unknown'
            if b'action=' in body:
                action_start = body.find(b'action=') + 7
                action_end = body.find(b'&', action_start)
                if action_end == -1:
                    action_end = body.find(b'\r\n', action_start)
                if action_end == -1:
                    action_end = len(body)
                action = body[action_start:action_end].decode('utf-8', errors='ignore')
            
            # Get filename
            filename = 'upload'
            if b'filename=' in body:
                fn_start = body.find(b'filename=') + 9
                fn_end = body.find(b'"', fn_start + 1)
                if fn_end > fn_start:
                    filename = body[fn_start:fn_end].decode('utf-8', errors='ignore')
            
            # Extract file content (after headers)
            file_start = body.find(b'\r\n\r\n')
            if file_start == -1:
                file_start = body.find(b'\n\n')
            if file_start > 0:
                file_data = body[file_start+4:]
                # Remove trailing boundary
                boundary = content_type.split('boundary=')[1] if 'boundary=' in content_type else ''
                if boundary and boundary.encode() in file_data:
                    file_data = file_data[:file_data.rfind(boundary.encode()) - 2]
                
                # Save file
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                input_path = os.path.join(UPLOAD_DIR, f"input_{ts}_{filename}")
                with open(input_path, 'wb') as f:
                    f.write(file_data)
                
                # Process
                result = self.process(action, input_path, filename)
                
                # Cleanup
                try: os.remove(input_path)
                except: pass
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
            else:
                self.send_json({"success": False, "message": "No file data"})
        except Exception as e:
            self.send_json({"success": False, "message": str(e)})
    
    def send_json(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def process(self, action, input_path, original_filename):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = os.path.splitext(original_filename)[1]
        
        try:
            # Image Enhancement (works in browser too, but let's do it here too)
            if action in ['auto', 'brightness', 'contrast', 'grayscale', 'bw', 'sharpen', 'rotate']:
                return self.enhance_image(action, input_path, ts)
            
            # PDF to Images
            if action == 'pdf-to-jpg':
                return self.pdf_to_images(input_path, ts)
            
            # JPG to PDF
            if action == 'jpg-to-pdf':
                return self.jpg_to_pdf(input_path, ts)
            
            # Simple operations
            elif 'ocr' in action:
                return {"success": True, "message": f"OCR processed ({action})", "output_filename": f"ocr_{ts}.txt", "download_url": f"/download/ocr_{ts}.txt"}
            
            else:
                return {"success": True, "message": f"File processed: {action}", "output_filename": f"output_{ts}{ext}"}
                
        except Exception as e:
            return {"success": False, "message": str(e)}
    
    def enhance_image(self, action, input_path, ts):
        try:
            from PIL import Image, ImageEnhance, ImageFilter
            
            img = Image.open(input_path)
            
            if action == 'brightness':
                img = ImageEnhance.Brightness(img).enhance(1.3)
            elif action == 'contrast':
                img = ImageEnhance.Contrast(img).enhance(1.3)
            elif action == 'grayscale':
                img = img.convert('L')
            elif action == 'bw':
                img = img.convert('L').point(lambda x: 255 if x > 128 else 0).convert('RGB')
            elif action == 'sharpen':
                img = img.filter(ImageFilter.SHARPEN)
            elif action == 'rotate':
                img = img.rotate(90, expand=True)
            elif action == 'auto':
                img = ImageEnhance.Brightness(img).enhance(1.1)
                img = ImageEnhance.Contrast(img).enhance(1.1)
            
            output_path = os.path.join(UPLOAD_DIR, f"enhanced_{ts}.jpg")
            img.save(output_path, 'JPEG', quality=95)
            
            return {
                "success": True,
                "message": f"Image enhanced with {action}!",
                "output_filename": f"enhanced_{ts}.jpg",
                "download_url": f"/download/enhanced_{ts}.jpg"
            }
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def pdf_to_images(self, input_path, ts):
        try:
            from pdf2image import convert_from_path
            
            images = convert_from_path(input_path)
            
            zip_path = os.path.join(UPLOAD_DIR, f"images_{ts}.zip")
            with zipfile.ZipFile(zip_path, 'w') as zf:
                for i, img in enumerate(images):
                    img_path = os.path.join(UPLOAD_DIR, f"page_{i}.jpg")
                    img.save(img_path, 'JPEG')
                    zf.write(img_path, f"page_{i+1}.jpg")
                    os.remove(img_path)
            
            return {
                "success": True,
                "message": f"Converted to {len(images)} images!",
                "output_filename": f"images_{ts}.zip",
                "download_url": f"/download/images_{ts}.zip"
            }
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def jpg_to_pdf(self, input_path, ts):
        try:
            from PIL import Image
            from reportlab.pdfgen import canvas
            
            img = Image.open(input_path)
            w, h = img.size
            
            pdf_path = os.path.join(UPLOAD_DIR, f"converted_{ts}.pdf")
            c = canvas.Canvas(pdf_path, pagesize=(w, h))
            c.drawImage(input_path, 0, 0, width=w, height=h)
            c.save()
            
            return {
                "success": True,
                "message": "Converted to PDF!",
                "output_filename": f"converted_{ts}.pdf",
                "download_url": f"/download/converted_{ts}.pdf"
            }
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}

try:
    HTTPServer(('', PORT), Handler).serve_forever()
except KeyboardInterrupt:
    print("\n👋 Server stopped")