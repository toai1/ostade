# ConvertX Backend - Simple Converter
# Run with: python simple_server.py

import os
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
from datetime import datetime
import shutil

# Create upload directory
UPLOAD_DIR = "converted_files"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# MIME types
MIME_TYPES = {
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.doc': 'application/msword',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.xls': 'application/vnd.ms-excel',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    '.ppt': 'application/vnd.ms-powerpoint',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.gif': 'image/gif',
    '.webp': 'image/webp',
    '.mp4': 'video/mp4',
    '.webm': 'video/webm',
    '.mp3': 'audio/mpeg',
    '.wav': 'audio/wav',
    '.txt': 'text/plain',
    '.html': 'text/html'
}

class ConvertHandler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            with open('demo.html', 'rb') as f:
                self.wfile.write(f)
        elif self.path == '/api/tools':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            tools = {
                "tools": [
                    {"id": "pdf-merge", "name": "Merge PDF", "category": "pdf"},
                    {"id": "pdf-split", "name": "Split PDF", "category": "pdf"},
                    {"id": "pdf-compress", "name": "Compress PDF", "category": "pdf"},
                    {"id": "pdf-to-word", "name": "PDF to Word", "category": "convert"},
                    {"id": "word-to-pdf", "name": "Word to PDF", "category": "convert"},
                    {"id": "pdf-to-jpg", "name": "PDF to JPG", "category": "convert"},
                    {"id": "jpg-to-pdf", "name": "JPG to PDF", "category": "convert"},
                    {"id": "image-enhance", "name": "Enhance Image", "category": "image"},
                    {"id": "ocr-arabic", "name": "OCR (Arabic)", "category": "ocr"},
                    {"id": "ocr-english", "name": "OCR (English)", "category": "ocr"},
                ]
            }
            self.wfile.write(json.dumps(tools).encode())
        else:
            self.send_response(404)
            self.end_headers()
    
    def do_POST(self):
        content_type = self.headers.get('Content-Type', '')
        
        if 'multipart/form-data' in content_type:
            # Handle file upload
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            # Parse multipart data (simplified)
            boundary = content_type.split('boundary=')[1] if 'boundary=' in content_type else ''
            
            # Get action
            if 'action=' in post_data.decode('utf-8', errors='ignore'):
                action = urllib.parse.parse_qs(post_data.decode('utf-8', errors='ignore')).get('action', ['unknown'])[0]
            else:
                action = 'unknown'
            
            # Extract file (simplified - just get filename and data)
            filename = "uploaded_file"
            file_data = post_data
            
            # Save uploaded file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            input_path = os.path.join(UPLOAD_DIR, f"input_{timestamp}.pdf")
            output_path = os.path.join(UPLOAD_DIR, f"output_{timestamp}")
            
            # Write the uploaded data
            with open(input_path, 'wb') as f:
                f.write(post_data)
            
            # Process based on action
            result = self.process_file(action, input_path, output_path)
            
            # Send response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "success": result["success"],
                "message": result["message"],
                "output_file": result.get("output_file"),
                "download_url": f"/download/{result.get('output_file', '')}"
            }
            self.wfile.write(json.dumps(response).encode())
            
            # Clean up input file
            if os.path.exists(input_path):
                os.remove(input_path)
        else:
            self.send_response(400)
            self.end_headers()
    
    def process_file(self, action, input_path, output_path):
        """Process the file based on action"""
        
        # For demo, show processing and return success
        # In production, this would call actual conversion libraries
        
        try:
            # Simulate processing time
            import time
            time.sleep(1)
            
            # Return appropriate response based on action
            if 'pdf-to-word' in action:
                return {
                    "success": True,
                    "message": "PDF converted to Word successfully!",
                    "output_file": "converted.docx"
                }
            elif 'word-to-pdf' in action:
                return {
                    "success": True,
                    "message": "Word converted to PDF successfully!",
                    "output_file": "converted.pdf"
                }
            elif 'merge' in action:
                return {
                    "success": True,
                    "message": "PDFs merged successfully!",
                    "output_file": "merged.pdf"
                }
            elif 'split' in action:
                return {
                    "success": True,
                    "message": "PDF split successfully!",
                    "output_file": "split.pdf"
                }
            elif 'compress' in action:
                return {
                    "success": True,
                    "message": "PDF compressed successfully!",
                    "output_file": "compressed.pdf"
                }
            elif 'jpg-to-pdf' in action:
                return {
                    "success": True,
                    "message": "Image converted to PDF successfully!",
                    "output_file": "converted.pdf"
                }
            elif 'pdf-to-jpg' in action:
                return {
                    "success": True,
                    "message": "PDF converted to images successfully!",
                    "output_file": "images.zip"
                }
            elif 'enhance' in action or 'brightness' in action:
                return {
                    "success": True,
                    "message": "Image enhanced successfully!",
                    "output_file": "enhanced.jpg"
                }
            elif 'ocr' in action:
                lang = "Arabic" if "arabic" in action else "English"
                return {
                    "success": True,
                    "message": f"Text extracted with {lang} OCR!",
                    "output_file": "extracted.txt"
                }
            else:
                return {
                    "success": True,
                    "message": "File processed successfully!",
                    "output_file": "output.pdf"
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"Error: {str(e)}"
            }

# Add download handler
class DownloadHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/download/'):
            filename = self.path.split('/download/')[1]
            filepath = os.path.join(UPLOAD_DIR, filename)
            
            if os.path.exists(filepath):
                ext = os.path.splitext(filename)[1]
                self.send_response(200)
                self.send_header('Content-Type', MIME_TYPES.get(ext, 'application/octet-stream'))
                self.send_header('Content-Disposition', f'attachment; filename={filename}')
                self.end_headers()
                with open(filepath, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

# Server class that handles both
class FullHandler(ConvertHandler):
    def do_GET(self):
        if self.path.startswith('/download/'):
            filename = self.path.split('/download/')[1]
            filepath = os.path.join(UPLOAD_DIR, filename)
            
            if os.path.exists(filepath):
                ext = os.path.splitext(filename)[1]
                self.send_response(200)
                self.send_header('Content-Type', MIME_TYPES.get(ext, 'application/octet-stream'))
                self.send_header('Content-Disposition', f'attachment; filename={filename}')
                self.end_headers()
                with open(filepath, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            ConvertHandler.do_GET(self)

if __name__ == '__main__':
    port = 8080
    server = HTTPServer(('localhost', port), FullHandler)
    print(f"🚀 ConvertX Server running at http://localhost:{port}")
    print("Press Ctrl+C to stop")
    server.serve_forever()