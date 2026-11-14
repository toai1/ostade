#!/usr/bin/env python3
"""ConvertX Minimal Server"""

import os
import json
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = 8080
UPLOAD_DIR = "D:/new pr 1/convertx-arabic/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

print(f"Server: http://localhost:{PORT}")

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            with open('D:/new pr 1/convertx-arabic/demo.html', 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode())
    
    def do_POST(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({"success": True, "message": "ok"}).encode())

server = HTTPServer(('', PORT), H)
print("Running...")
server.serve_forever()