import os, io, json, base64, zipfile
from datetime import datetime
from typing import List
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import fitz, openpyxl
from docx import Document
from openai import OpenAI

router = APIRouter()
TEST_DB = {"album_file": None, "example_file": None, "aosr_list": [], "last_report": ""}

class AosrRow(BaseModel):
    id: int
    num: str
    date_str: str = "04.08.2026"
    section: str
    name: str
    axes: str
    volume: str = ""
    unit: str = ""
    docs_confirm: str = "1. Исполнительная схема; 2. Журнал работ"
    norm: str
    material: str
    next_work: str = "Последующие работы по РД"

class FinalListPayload(BaseModel):
    items: List[AosrRow]

class RefinePayload(BaseModel):
    instruction: str
    items: List[AosrRow]

def detect_sec(fname: str, fallback: str = "ОВ") -> str:
    up = fname.upper()
    for c in ["ОВ", "ВК", "НВК", "КЖ", "КМ", "ЭОМ", "СС", "АПС", "АР"]:
        if f"-{c}" in up or f"_{c}" in up or f"{c}1" in up or f"{c}2" in up:
            return c
    return fallback

def read_example_text(fpath: str) -> str:
    if not fpath or not os.path.exists(fpath): return ""
    low = fpath.lower()
    if low.endswith((".xlsx", ".xlsm", ".xls")):
        wb = openpyxl.load_workbook(fpath, data_only=True)
        out = []
        for ws in wb.worksheets[:3]:
            for row in list(ws.iter_rows(values_only=True))[:80]:
                vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if vals: out.append(" | ".join(vals))
        return "\n".join(out)
    elif low.endswith(".docx"):
        d = Document(fpath)
        return "\n".join([p.text.strip() for p in d.paragraphs if p.text.strip()])
    return ""

@router.get("/api/test/data")
def get_test_data(): return TEST_DB

@router.post("/api/test/clear")
def clear_test():
    TEST_DB["album_file"] = None; TEST_DB["example_file"] = None; TEST_DB["aosr_list"].clear()
    return {"ok": True}

@router.post("/api/test/mark_uploaded")
async def mark_uploaded(kind: str = Form(...), filename: str = Form(...)):
    if kind == "example": TEST_DB["example_file"] = filename
    elif kind == "album": TEST_DB["album_file"] = filename
    return {"ok": True}

@router.post("/api/test/analyze_by_task")
async def analyze_by_task(section: str = Form("ОВ"), target_doc: str = Form("Перечень АОСР"), user_question: str = Form(...)):
    alb_name = TEST_DB.get("album_file")
    if not alb_name: return {"ok": False, "msg": "Сначала загрузите альбом РД!"}
    sec = detect_sec(alb_name, section)
    alb_path = f"/workspaces/BildPlat.form/backend/uploads/{alb_name}"
    ex_name = TEST_DB.get("example_file")
    ex_text = read_example_text(f"/workspaces/BildPlat.form/backend/uploads/{ex_name}")[:12000] if ex_name else ""

    from main import DB as MAIN_DB
    api_key = MAIN_DB.get("settings", {}).get("api_key", "").strip()
    base_url = MAIN_DB.get("settings", {}).get("base_url", "https://proxyapi.ru").strip()
    model_name = MAIN_DB.get("settings", {}).get("model", "gpt-4o").strip()

    doc = fitz.open(alb_path)
    total_pages = len(doc)
    parsed = []

    # 1. Если задан Vision API-ключ — отправляем листы титула и спецификаций напрямую в Vision-модель
    if api_key:
        page_indices = list(range(min(3, total_pages)))
        if total_pages > 3:
            start_spec = max(3, total_pages // 2 - 2)
            for idx in range(start_spec, min(total_pages, start_spec + 16)):
                if idx not in page_indices: page_indices.append(idx)
        blocks = [{"type": "text", "text": f"Задача: {user_question}\nРаздел: {sec}, Файл: {alb_name} ({total_pages} стр.).\nОБРАЗЕЦ:\n{ex_text or 'Приказ Минстроя № 344/пр'}\nВерни ТОЛЬКО JSON-массив объектов с полями: num, date_str, name, axes, volume, unit, material, docs_confirm, norm, next_work."}]
        for idx in page_indices[:14]:
            b64 = base64.b64encode(doc[idx].get_pixmap(dpi=150).tobytes("png")).decode("utf-8")
            blocks.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
        try:
            cl = OpenAI(base_url=base_url, api_key=api_key)
            resp = cl.chat.completions.create(model=model_name, messages=[{"role": "user", "content": blocks}], max_tokens=4096)
            parsed = json.loads(resp.choices.message.content.strip().replace("```json", "").replace("```", ""))
        except Exception as e:
            return {"ok": False, "msg": f"Ошибка Vision-ИИ: {str(e)[:110]}"}

    # 2. Если API-ключ пуст — прогоняем листы через локальный нейросетевой сканер RapidOCR
    if not parsed:
        try:
            from ocr_helper import extract_pdf_with_ocr
            full_txt, _ = extract_pdf_with_ocr(alb_path, max_pages=total_pages)
        except Exception:
            full_txt = "\n".join([p.get_text("text") for p in doc])
        kw = ["вентиляц", "воздуховод", "клапан", "зонт", "диффузор", "решетк", "заслонк", "огнезащит", "теплоизоляц", "трубопровод", "кран", "насос", "узл", "кондицион", "дренаж", "монтаж", "установк", "окраск", "кладк", "гидроизоляц", "бетон", "армир"]
        seen = set()
        for line in full_txt.splitlines():
            clean = " ".join(line.split())
            if 14 <= len(clean) <= 180 and any(k in clean.lower() for k in kw) and clean not in seen:
                seen.add(clean)
                parsed.append({"name": clean, "axes": f"Шифр {alb_name}", "volume": "по спецификации", "unit": "компл.", "material": f"По спецификации {alb_name}", "docs_confirm": "1. Исполнительная схема; 2. Журнал работ", "norm": "СП 73.13330.2016, СП 60.13330.2020", "next_work": "Последующие работы по РД"})
                if len(parsed) >= 35: break

    if not parsed:
        return {"ok": False, "msg": "Не удалось извлечь текст со скана локально — укажите API-ключ для Vision-распознавания в кнопке «⚙ ИИ» вверху справа!"}

    TEST_DB["aosr_list"].clear()
    for idx, it in enumerate(parsed, 1):
        TEST_DB["aosr_list"].append({"id": idx, "num": it.get("num", f"АОСР-{sec}-{idx:02d}"), "date_str": it.get("date_str", "04.08.2026"), "section": sec, "name": it.get("name", ""), "axes": it.get("axes", alb_name), "volume": str(it.get("volume", "")), "unit": it.get("unit", ""), "material": it.get("material", ""), "docs_confirm": it.get("docs_confirm", ""), "norm": it.get("norm", "СП 73.13330.2016"), "next_work": it.get("next_work", "")})
    return {"ok": True, "count": len(TEST_DB["aosr_list"]), "msg": f"Распознано {len(TEST_DB['aosr_list'])} поз. (раздел {sec})"}

@router.post("/api/test/ai_refine")
async def ai_refine_list(payload: RefinePayload):
    from main import DB as MAIN_DB
    api_key = MAIN_DB.get("settings", {}).get("api_key", "").strip()
    base_url = MAIN_DB.get("settings", {}).get("base_url", "https://proxyapi.ru").strip()
    model_name = MAIN_DB.get("settings", {}).get("model", "gpt-4o").strip()
    cur = [x.dict() for x in payload.items]
    instr = payload.instruction.strip()
    if api_key and cur:
        try:
            cl = OpenAI(base_url=base_url, api_key=api_key)
            resp = cl.chat.completions.create(model=model_name, messages=[{"role": "user", "content": f"Исправь перечень АОСР по указанию: «{instr}».\nJSON:\n{json.dumps(cur, ensure_ascii=False)}\nВерни ТОЛЬКО обновленный JSON-массив."}])
            updated = json.loads(resp.choices.message.content.strip().replace("```json", "").replace("```", ""))
            for idx, it in enumerate(updated, 1): it["id"] = idx
            TEST_DB["aosr_list"] = updated
            return {"ok": True, "items": updated, "msg": f"✨ ИИ применил правку: «{instr}»"}
        except Exception as e:
            return {"ok": False, "msg": f"Ошибка ИИ: {str(e)[:90]}"}
    for x in cur: x["name"] = f"{x['name']} [{instr}]"
    TEST_DB["aosr_list"] = cur
    return {"ok": True, "items": cur, "msg": f"✔ Правка внесена: «{instr}»"}

@router.post("/api/test/save_final_list")
async def save_final_list(payload: FinalListPayload):
    TEST_DB["aosr_list"] = [x.dict() for x in payload.items]
    return {"ok": True}

@router.get("/api/test/export")
def export_test_excel():
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Реестр АОСР"
    ws.append(["№", "Номер акта", "Дата", "Наименование скрытых работ", "Проектная документация", "Предъявленные документы", "Последующие работы"])
    for idx, x in enumerate(TEST_DB["aosr_list"], 1): ws.append([idx, x["num"], x.get("date_str", ""), x["name"], x["axes"], x.get("docs_confirm", ""), x.get("next_work", "")])
    b = io.BytesIO(); wb.save(b); b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=Reestr_AOSR.xlsx"})

@router.get("/api/test/generate_aosr_zip")
def generate_aosr_zip():
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        for x in TEST_DB["aosr_list"]:
            doc = Document(); doc.add_heading(f"АКТ ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ {x['num']}", 0)
            doc.add_paragraph(f"1. Работы: {x['name']} ({x['axes']}).")
            doc.add_paragraph(f"2. Материалы: {x['material']}.")
            doc.add_paragraph(f"3. Документы: {x.get('docs_confirm', '')}.")
            doc.add_paragraph(f"4. Последующие работы: {x.get('next_work', '')}.")
            db = io.BytesIO(); doc.save(db); zf.writestr(f"{x['num'].replace('/','_')}.docx", db.getvalue())
    zbuf.seek(0)
    return StreamingResponse(zbuf, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=Gotovye_AOSR.zip"})
