from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance
import io
from typing import Optional
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db

router = APIRouter()


@router.post("/auto-enhance")
async def auto_enhance(file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    enhanced = apply_auto_enhance(image)

    output_path = os.path.join(settings.PROCESSED_DIR, f"auto_enhanced_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, enhanced)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=auto_enhanced.jpg"})


def apply_auto_enhance(image):
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.merge([l, a, b])
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

    kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
    enhanced = cv2.filter2D(enhanced, -1, kernel)

    return enhanced


@router.post("/brightness-contrast")
async def brightness_contrast(
    file: UploadFile = File(...),
    brightness: float = Form(1.0),
    contrast: float = Form(1.0)
):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    pil_img = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    enhancer = ImageEnhance.Brightness(pil_img)
    pil_img = enhancer.enhance(brightness)
    enhancer = ImageEnhance.Contrast(pil_img)
    pil_img = enhancer.enhance(contrast)

    result = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    output_path = os.path.join(settings.PROCESSED_DIR, f"bc_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, result)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=enhanced.jpg"})


@router.post("/denoise")
async def denoise(file: UploadFile = File(...), strength: int = Form(10)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    denoised = cv2.fastNlMeansDenoisingColored(image, None, strength, strength, 7, 21)

    output_path = os.path.join(settings.PROCESSED_DIR, f"denoised_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, denoised)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=denoised.jpg"})


@router.post("/sharpen")
async def sharpen(file: UploadFile = File(...), amount: float = Form(1.5)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]]) * amount
    sharpened = cv2.filter2D(image, -1, kernel)

    output_path = os.path.join(settings.PROCESSED_DIR, f"sharpened_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, sharpened)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=sharpened.jpg"})


@router.post("/grayscale")
async def to_grayscale(file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    output_path = os.path.join(settings.PROCESSED_DIR, f"grayscale_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, gray)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=grayscale.jpg"})


@router.post("/bw-threshold")
async def to_blackwhite(file: UploadFile = File(...), threshold: int = Form(128)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, bw = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    bw = cv2.cvtColor(bw, cv2.COLOR_GRAY2BGR)

    output_path = os.path.join(settings.PROCESSED_DIR, f"bw_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, bw)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename= bw.jpg"})


@router.post("/deskew")
async def deskew(file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    coords = np.column_stack(np.where(gray > 0))
    if len(coords) > 0:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    else:
        rotated = image

    output_path = os.path.join(settings.PROCESSED_DIR, f"deskewed_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, rotated)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=deskewed.jpg"})


@router.post("/rotate")
async def rotate_image(file: UploadFile = File(...), angle: int = Form(90)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    output_path = os.path.join(settings.PROCESSED_DIR, f"rotated_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, rotated)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=rotated.jpg"})


@router.post("/crop")
async def crop_image(
    file: UploadFile = File(...),
    x: int = Form(0),
    y: int = Form(0),
    width: int = Form(100),
    height: int = Form(100)
):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    cropped = image[y:y+height, x:x+width]

    output_path = os.path.join(settings.PROCESSED_DIR, f"cropped_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, cropped)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=cropped.jpg"})


@router.post("/remove-shadows")
async def remove_shadows(file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    rgb_planes = cv2.split(image)
    result_planes = []
    for plane in rgb_planes:
        dilated = cv2.dilate(plane, None, iterations=3)
        bg_img = cv2.medianBlur(dilated, 21)
        diff = 255 - cv2.absdiff(plane, bg_img)
        result_planes.append(diff)
    result = cv2.merge(result_planes)

    output_path = os.path.join(settings.PROCESSED_DIR, f"no_shadow_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, result)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": "attachment; filename=no_shadow.jpg"})