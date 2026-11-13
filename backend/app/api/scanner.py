from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import os
import cv2
import numpy as np
from PIL import Image
import io
from typing import Optional
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User

router = APIRouter()


def order_points(pts):
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def four_point_transform(image, pts):
    rect = order_points(pts)
    (tl, tr, br, bl) = rect
    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))
    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))
    dst = np.array([[0, 0], [maxWidth - 1, 0], [maxWidth - 1, maxHeight - 1], [0, maxHeight - 1]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped


def auto_detect_document(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(gray, 75, 200)
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

    for cnt in contours:
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) == 4:
            pts = approx.reshape(4, 2)
            return pts
    return None


@router.post("/detect-edges")
async def detect_edges(file: UploadFile = File(...)):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    pts = auto_detect_document(image)
    if pts is None:
        raise HTTPException(status_code=400, detail="No document detected")

    return {"corners": pts.tolist(), "message": "Document detected. You can adjust corners manually."}


@router.post("/scan")
async def scan_document(
    file: UploadFile = File(...),
    corners: Optional[str] = Form(None),
    enhance: bool = Form(True)
):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if corners:
        import json
        pts = np.array(json.loads(corners), dtype="float32")
        scanned = four_point_transform(image, pts)
    else:
        pts = auto_detect_document(image)
        if pts is not None:
            scanned = four_point_transform(image, pts)
        else:
            scanned = image

    if enhance:
        scanned = enhance_document(scanned)

    output_path = os.path.join(settings.PROCESSED_DIR, f"scanned_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, scanned)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": f"attachment; filename=scanned.jpg"})


def enhance_document(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
    kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
    enhanced = cv2.filter2D(enhanced, -1, kernel)
    return enhanced


@router.post("/perspective-transform")
async def perspective_transform(
    file: UploadFile = File(...),
    corners: str = Form(...)
):
    import json
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    pts = np.array(json.loads(corners), dtype="float32")
    warped = four_point_transform(image, pts)

    output_path = os.path.join(settings.PROCESSED_DIR, f"warped_{datetime.now().timestamp()}.jpg")
    cv2.imwrite(output_path, warped)

    return FileResponse(output_path, media_type="image/jpeg", headers={"Content-Disposition": f"attachment; filename=warped.jpg"})