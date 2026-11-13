from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import shutil
import io
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User

router = APIRouter()


@router.post("/pdf/merge")
async def merge_pdfs(files: list[UploadFile] = File(...)):
    from PyPDF2 import PdfMerger, PdfReader
    from io import BytesIO

    output_path = os.path.join(settings.PROCESSED_DIR, f"merged_{datetime.now().timestamp()}.pdf")
    merger = PdfMerger()

    for file in files:
        contents = await file.read()
        reader = PdfReader(BytesIO(contents))
        merger.append(reader)

    merger.write(output_path)
    merger.close()

    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=merged.pdf"})


@router.post("/pdf/split")
async def split_pdf(file: UploadFile = File(...), pages: str = Form("all")):
    from PyPDF2 import PdfReader, PdfWriter
    import zipfile

    contents = await file.read()
    temp_path = os.path.join(settings.UPLOAD_DIR, f"temp_{datetime.now().timestamp()}.pdf")
    with open(temp_path, "wb") as f:
        f.write(contents)

    reader = PdfReader(temp_path)

    if pages.strip().lower() == "all":
        output_dir = os.path.join(settings.PROCESSED_DIR, f"split_pages_{datetime.now().timestamp()}")
        os.makedirs(output_dir, exist_ok=True)
        for i, page in enumerate(reader.pages):
            writer = PdfWriter()
            writer.add_page(page)
            page_path = os.path.join(output_dir, f"page_{i+1}.pdf")
            with open(page_path, "wb") as f:
                writer.write(f)

        zip_path = os.path.join(settings.PROCESSED_DIR, f"split_{datetime.now().timestamp()}.zip")
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, dirs, files in os.walk(output_dir):
                for fn in files:
                    zipf.write(os.path.join(root, fn), fn)

        shutil.rmtree(output_dir)
        os.remove(temp_path)
        return FileResponse(zip_path, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=split_pages.zip"})

    writer = PdfWriter()
    page_list = [int(p.strip()) - 1 for p in pages.split(",") if p.strip().isdigit()]

    for page_num in page_list:
        if 0 <= page_num < len(reader.pages):
            writer.add_page(reader.pages[page_num])

    output_path = os.path.join(settings.PROCESSED_DIR, f"split_{datetime.now().timestamp()}.pdf")
    with open(output_path, "wb") as f:
        writer.write(f)

    os.remove(temp_path)

    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=split.pdf"})


@router.post("/pdf/compress")
async def compress_pdf(file: UploadFile = File(...), quality: str = Form("medium")):
    from pikepdf import Pdf, StreamDecodeLevel
    from io import BytesIO

    contents = await file.read()
    pdf = Pdf.open(BytesIO(contents))

    output_path = os.path.join(settings.PROCESSED_DIR, f"compressed_{datetime.now().timestamp()}.pdf")

    if quality == "high":
        pdf.save(output_path, compress_streams=True, recompress_flate=True)
    elif quality == "low":
        pdf.save(output_path, compress_streams=True, recompress_flate=True,
                 stream_decode_level=StreamDecodeLevel.specialized)
    else:
        pdf.save(output_path, compress_streams=True)

    pdf.close()
    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=compressed.pdf"})


@router.post("/pdf/to-images")
async def pdf_to_images(file: UploadFile = File(...), dpi: int = Form(150)):
    import fitz
    import zipfile

    contents = await file.read()
    doc = fitz.open(stream=contents, filetype="pdf")

    scale = dpi / 72
    mat = fitz.Matrix(scale, scale)

    output_dir = os.path.join(settings.PROCESSED_DIR, f"pdf_images_{datetime.now().timestamp()}")
    os.makedirs(output_dir, exist_ok=True)

    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat)
        pix.save(os.path.join(output_dir, f"page_{i+1}.jpg"))

    doc.close()

    zip_path = os.path.join(settings.PROCESSED_DIR, f"images_{datetime.now().timestamp()}.zip")
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for root, dirs, files in os.walk(output_dir):
            for fn in files:
                zipf.write(os.path.join(root, fn), fn)

    shutil.rmtree(output_dir)

    return FileResponse(zip_path, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=pdf_images.zip"})


@router.post("/pdf/to-word")
async def pdf_to_word(file: UploadFile = File(...)):
    from pdf2docx import Converter

    contents = await file.read()
    temp_path = os.path.join(settings.UPLOAD_DIR, f"temp_{datetime.now().timestamp()}.pdf")
    with open(temp_path, "wb") as f:
        f.write(contents)

    output_path = os.path.join(settings.PROCESSED_DIR, f"converted_{datetime.now().timestamp()}.docx")
    cv = Converter(temp_path)
    cv.convert(output_path)
    cv.close()

    os.remove(temp_path)

    return FileResponse(output_path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": "attachment; filename=converted.docx"})


@router.post("/images/to-pdf")
async def images_to_pdf(files: list[UploadFile] = File(...)):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    from PIL import Image

    output_path = os.path.join(settings.PROCESSED_DIR, f"images_{datetime.now().timestamp()}.pdf")
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    for file in files:
        contents = await file.read()
        img = Image.open(io.BytesIO(contents))
        img_width, img_height = img.size
        aspect = img_height / img_width

        if width / height > aspect:
            new_width = width
            new_height = width * aspect
        else:
            new_height = height
            new_width = height / aspect

        c.setPageSize((new_width, new_height))

        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            img.save(tmp, format='JPEG')
            tmp_path = tmp.name
        c.drawImage(tmp_path, 0, 0, width=new_width, height=new_height)
        c.showPage()
        os.unlink(tmp_path)

    c.save()

    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=images.pdf"})


@router.post("/doc/to-pdf")
async def doc_to_pdf(file: UploadFile = File(...)):
    contents = await file.read()
    filename = file.filename.lower()

    temp_path = os.path.join(settings.UPLOAD_DIR, f"temp_{datetime.now().timestamp()}_{file.filename}")
    with open(temp_path, "wb") as f:
        f.write(contents)

    output_path = os.path.join(settings.PROCESSED_DIR, f"converted_{datetime.now().timestamp()}.pdf")

    if filename.endswith(('.doc', '.docx')):
        try:
            from docx2pdf import convert
            convert(temp_path, output_path)
        except:
            try:
                from docx import Document
                from reportlab.pdfgen import canvas
                from reportlab.lib.pagesizes import letter

                doc = Document(temp_path)
                c = canvas.Canvas(output_path)
                width, height = letter

                for para in doc.paragraphs:
                    c.drawString(50, height - 50, para.text)
                    height -= 20
                    if height < 50:
                        c.showPage()
                        height = letter[1]

                c.save()
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Conversion failed: {str(e)}")
    elif filename.endswith(('.txt', '.md')):
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(output_path)
        with open(temp_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        y = 750
        for line in lines:
            c.drawString(50, y, line.strip()[:100])
            y -= 15
            if y < 50:
                c.showPage()
                y = 750
        c.save()
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    os.remove(temp_path)

    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=converted.pdf"})