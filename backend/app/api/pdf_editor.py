from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional
import os
import json
from datetime import datetime
from io import BytesIO
import base64

from app.core.config import settings

router = APIRouter()


@router.post("/apply")
async def apply_operations(
    file: UploadFile = File(...),
    operations: str = Form(...),
):
    import fitz

    contents = await file.read()
    doc = fitz.open(stream=contents, filetype="pdf")
    ops = json.loads(operations)

    for op in ops:
        op_type = op.get("type")
        page_idx = op.get("page", 0)

        if page_idx < 0 or page_idx >= len(doc):
            continue

        page = doc[page_idx]

        if op_type == "add-text":
            page.insert_text(
                fitz.Point(op["x"], op["y"]),
                op["text"],
                fontsize=op.get("font_size", 12),
                color=op.get("color", [0, 0, 0]),
                fontname=op.get("font", "helv"),
            )

        elif op_type == "add-image":
            img_data = base64.b64decode(op["image_data"])
            rect = fitz.Rect(op["x"], op["y"], op["x"] + op["width"], op["y"] + op["height"])
            page.insert_image(rect, stream=BytesIO(img_data))

        elif op_type == "add-drawing":
            strokes = op.get("strokes", [])
            if len(strokes) < 2:
                continue
            color = op.get("color", [0, 0, 0])
            width = op.get("width", 2)
            points = [fitz.Point(s["x"], s["y"]) for s in strokes]
            page.draw_line(points[0], points[1], color=color, width=width)
            for i in range(2, len(points)):
                page.draw_line(points[i - 1], points[i], color=color, width=width)

        elif op_type == "erase":
            rect = fitz.Rect(op["x"], op["y"], op["x"] + op["width"], op["y"] + op["height"])
            page.add_redact_annot(rect)
            page.apply_redactions()

        elif op_type == "resize-page":
            new_w = op.get("width", page.rect.width)
            new_h = op.get("height", page.rect.height)
            page.set_mediabox(fitz.Rect(0, 0, new_w, new_h))

        elif op_type == "enhance":
            for i in range(len(doc)):
                p = doc[i]
                pix = p.get_pixmap(dpi=300)
                img_bytes = pix.tobytes("png")
                from PIL import Image, ImageEnhance, ImageFilter

                img = Image.open(BytesIO(img_bytes))
                img = img.filter(ImageFilter.SHARPEN)
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(1.3)
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(1.1)
                buf = BytesIO()
                img.save(buf, format="PNG")
                buf.seek(0)
                p.delete_image()
                rect = p.rect
                p.insert_image(rect, stream=buf)

    output_path = os.path.join(settings.PROCESSED_DIR, f"edited_{datetime.now().timestamp()}.pdf")
    doc.save(output_path, deflate=True)
    doc.close()

    return FileResponse(
        output_path,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=edited.pdf"},
    )


@router.post("/page-image")
async def get_page_image(file: UploadFile = File(...), page: int = Form(0), dpi: int = Form(150)):
    import fitz
    from PIL import Image
    import traceback

    try:
        contents = await file.read()
        doc = fitz.open(stream=contents, filetype="pdf")
    except Exception as e:
        return JSONResponse(content={"error": f"Failed to open PDF: {e}\n{traceback.format_exc()}"}, status_code=500)

    if page < 0 or page >= len(doc):
        doc.close()
        raise HTTPException(status_code=400, detail="Invalid page number")

    try:
        p = doc[page]
        scale = dpi / 72
        mat = fitz.Matrix(scale, scale)
        pix = p.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        result = {"image": base64.b64encode(img_bytes).decode(), "page_count": len(doc), "width": pix.width, "height": pix.height}
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"error": f"Failed to render page: {e}\n{traceback.format_exc()}"}, status_code=500)
    finally:
        doc.close()


@router.post("/preview-enhance")
async def preview_enhance(file: UploadFile = File(...), page: int = Form(0)):
    import fitz
    from PIL import Image, ImageEnhance, ImageFilter

    contents = await file.read()
    doc = fitz.open(stream=contents, filetype="pdf")

    if page < 0 or page >= len(doc):
        doc.close()
        raise HTTPException(status_code=400, detail="Invalid page number")

    p = doc[page]
    pix = p.get_pixmap(dpi=300)
    img = Image.open(BytesIO(pix.tobytes("png")))
    doc.close()

    img = img.filter(ImageFilter.SHARPEN)
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(1.3)
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(1.1)

    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    return JSONResponse(content={"image": base64.b64encode(buf.getvalue()).decode()})
