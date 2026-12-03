import os
import fitz
import numpy as np
import cv2
from rapidocr_onnxruntime import RapidOCR

_OCR = None
def get_ocr():
    global _OCR
    if _OCR is None:
        _OCR = RapidOCR()
    return _OCR

def extract_pdf_with_ocr(fpath: str, max_pages: int = 25) -> tuple[str, str]:
    if not os.path.exists(fpath):
        return "", "Нет файла"
    doc = fitz.open(fpath)
    chunks = []
    # Проверяем титул + вторую половину тома, где находятся спецификации
    idxs = list(range(min(3, len(doc))))
    if len(doc) > 3:
        sp = max(3, len(doc) // 2 - 2)
        for k in range(sp, min(len(doc), sp + 12)):
            if k not in idxs:
                idxs.append(k)
    for i in idxs:
        txt = doc[i].get_text("text").strip()
        if len(txt) >= 40:
            chunks.append(txt)
            continue
        pix = doc[i].get_pixmap(dpi=180)
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        res, _ = get_ocr()(img)
        # Если мало текста — поворачиваем лист на 90° и 270° (для вертикальных таблиц спецификаций)
        if not res or len(res) < 8:
            for rot in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
                res_rot, _ = get_ocr()(cv2.rotate(img, rot))
                if res_rot and len(res_rot) > len(res or []):
                    res = res_rot
        if res:
            chunks.append("\n".join([r[1].strip() for r in res if float(r[2]) > 0.40]))
    return "\n".join(chunks), "RapidOCR (с автоповоротом)"
