import urllib.request, json, io

boundary = '----TestBoundary'
data = b''
data += b'--' + boundary.encode() + b'\r\n'
data += b'Content-Disposition: form-data; name="file"; filename="test.pdf"\r\n'
data += b'Content-Type: application/pdf\r\n\r\n'

pdf = (
    b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n'
    b'2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n'
    b'3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]'
    b'/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n'
    b'4 0 obj<</Length 44>>stream\n'
    b'BT /F1 24 Tf 100 700 Td (Hello World) Tj ET\nendstream\nendobj\n'
    b'5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n'
    b'xref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n'
    b'0000000058 00000 n \n0000000115 00000 n \n0000000266 00000 n \n'
    b'0000000363 00000 n \ntrailer<</Size 6/Root 1 0 R>>\n'
    b'startxref\n406\n%%EOF'
)
data += pdf + b'\r\n'
data += b'--' + boundary.encode() + b'--\r\n'

req = urllib.request.Request('http://127.0.0.1:9878/api/pdf-editor/page-image?page=0&dpi=200', data=data)
req.add_header('Content-Type', 'multipart/form-data; boundary=' + boundary)

try:
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read())
    print('SUCCESS: page_count=%d width=%d height=%d image_len=%d' % (
        result['page_count'], result['width'], result['height'], len(result['image'])))
except Exception as e:
    print('FAILED: %s' % e)
    if hasattr(e, 'read'):
        print(e.read().decode())
