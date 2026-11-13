from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import cv2
import numpy as np
import pytesseract
from PIL import Image
import io
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User

router = APIRouter()

if settings.TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH

SHORT_TO_LANG = {
    "ara": "ara", "eng": "eng", "fra": "fra", "rus": "rus",
    "chi_sim": "chi_sim", "chi_tra": "chi_tra", "spa": "spa",
    "deu": "deu", "ita": "ita", "por": "por", "tur": "tur",
    "jpn": "jpn", "kor": "kor", "hin": "hin",
}

FULL_TO_SHORT = {
    "arabic": "ara", "english": "eng", "french": "fra", "russian": "rus",
    "chinese": "chi_sim", "chinese_simplified": "chi_sim", "chinese_traditional": "chi_tra",
    "spanish": "spa", "german": "deu", "italian": "ita",
    "portuguese": "por", "turkish": "tur", "japanese": "jpn",
    "korean": "kor", "hindi": "hin",
}

def resolve_lang(language: str) -> str:
    lang = language.strip().lower()
    if lang == "auto":
        return "ara+eng+fra+rus+spa+deu+ita+por+tur+jpn+kor+hin+chi_sim"
    if lang in SHORT_TO_LANG:
        return SHORT_TO_LANG[lang]
    if lang in FULL_TO_SHORT:
        return FULL_TO_SHORT[lang]
    return lang
def get_pdf_images(contents: bytes, dpi: int = 300):
    import fitz
    doc = fitz.open(stream=contents, filetype="pdf")
    images = []
    for page in doc:
        pix = page.get_pixmap(dpi=dpi)
        img_data = pix.tobytes("png")
        images.append(Image.open(io.BytesIO(img_data)))
    doc.close()
    return images


@router.post("/extract-text")
async def extract_text(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    output_format: str = Form("text")
):
    contents = await file.read()
    filename = file.filename.lower()

    lang_code = resolve_lang(language)

    if filename.endswith('.pdf'):
        text = await extract_from_pdf(contents, lang_code)
    else:
        text = await extract_from_image(contents, lang_code)

    if output_format == "json":
        return JSONResponse({"text": text, "language_detected": lang_code})
    return {"text": text}


async def extract_from_image(contents: bytes, lang_code: str):
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    image = preprocess_for_ocr(image, lang_code)

    try:
        text = pytesseract.image_to_string(image, lang=lang_code)
        return text
    except Exception:
        text = pytesseract.image_to_string(image, lang="eng")
        return text


async def extract_from_pdf(contents: bytes, lang_code: str):
    try:
        images = get_pdf_images(contents)
        all_text = []

        for i, image in enumerate(images):
            processed = preprocess_pil_image(image, lang_code)
            try:
                text = pytesseract.image_to_string(processed, lang=lang_code)
            except:
                text = pytesseract.image_to_string(processed, lang="eng")
            all_text.append(f"--- Page {i+1} ---\n{text}")

        return "\n\n".join(all_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF processing error: {str(e)}")


def preprocess_for_ocr(image, lang_code=""):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    is_arabic = "ara" in lang_code
    if is_arabic:
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        scale = 2.0
        width = int(denoised.shape[1] * scale)
        height = int(denoised.shape[0] * scale)
        upscaled = cv2.resize(denoised, (width, height), interpolation=cv2.INTER_CUBIC)
        _, binary = cv2.threshold(upscaled, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def preprocess_pil_image(image, lang_code=""):
    img = np.array(image)
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    else:
        gray = img
    is_arabic = "ara" in lang_code
    if is_arabic:
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        scale = 2.0
        width = int(denoised.shape[1] * scale)
        height = int(denoised.shape[0] * scale)
        upscaled = cv2.resize(denoised, (width, height), interpolation=cv2.INTER_CUBIC)
        _, binary = cv2.threshold(upscaled, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    return enhanced


@router.post("/extract-text-json")
async def extract_text_json(
    file: UploadFile = File(...),
    languages: str = Form("eng+ara+fra")
):
    contents = await file.read()
    filename = file.filename.lower()

    codes = [resolve_lang(l.strip()) for l in languages.split("+")]
    combined = "+".join(c for c in codes if c)

    if filename.endswith('.pdf'):
        images = get_pdf_images(contents)
        results = []
        for i, image in enumerate(images):
            processed = preprocess_pil_image(image, combined)
            text = pytesseract.image_to_string(processed, lang=combined)
            results.append({"page": i+1, "text": text})
    else:
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        image = preprocess_for_ocr(image, combined)
        text = pytesseract.image_to_string(image, lang=combined)
        results = [{"page": 1, "text": text}]

    return {"results": results, "languages": languages}


@router.post("/ocr-pdf")
async def ocr_pdf(
    file: UploadFile = File(...),
    language: str = Form("ara"),
    output_format: str = Form("pdf")
):
    contents = await file.read()
    lang_code = resolve_lang(language)

    try:
        images = get_pdf_images(contents)
    except:
        raise HTTPException(status_code=400, detail="Could not process PDF")

    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter

    output_path = os.path.join(settings.PROCESSED_DIR, f"ocr_{datetime.now().timestamp()}.pdf")

    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter

    for i, image in enumerate(images):
        if i > 0:
            c.showPage()
        processed = preprocess_pil_image(image, lang_code)
        text = pytesseract.image_to_string(processed, lang=lang_code)

        text = text.encode('utf-8').decode('utf-8')
        c.drawString(50, height - 50, f"Page {i+1}")
        text_obj = c.beginText(50, height - 80)
        for line in text.split('\n')[:50]:
            try:
                text_obj.textLine(line[:80])
            except:
                pass
        c.drawText(text_obj)

    c.save()

    return FileResponse(output_path, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=ocr_result.pdf"})


@router.get("/languages")
async def get_supported_languages():
    return {
        "languages": [
            {"code": "ara", "name": "Arabic", "native": "العربية"},
            {"code": "eng", "name": "English", "native": "English"},
            {"code": "fra", "name": "French", "native": "Français"},
            {"code": "rus", "name": "Russian", "native": "Русский"},
            {"code": "chi_sim", "name": "Chinese (Simplified)", "native": "简体中文"},
            {"code": "chi_tra", "name": "Chinese (Traditional)", "native": "繁體中文"},
            {"code": "spa", "name": "Spanish", "native": "Español"},
            {"code": "deu", "name": "German", "native": "Deutsch"},
            {"code": "ita", "name": "Italian", "native": "Italiano"},
            {"code": "por", "name": "Portuguese", "native": "Português"},
            {"code": "tur", "name": "Turkish", "native": "Türkçe"},
            {"code": "jpn", "name": "Japanese", "native": "日本語"},
            {"code": "kor", "name": "Korean", "native": "한국어"},
            {"code": "hin", "name": "Hindi", "native": "हिन्दी"},
        ]
    }
