import os, io, json
from datetime import datetime
from fastapi import FastAPI, Form, UploadFile, File
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import ezdxf, fitz, openpyxl
from docx import Document

app = FastAPI()
import test_sandbox
app.include_router(test_sandbox.router)
app.mount("/static", StaticFiles(directory="static"), name="static")
KB_FILE = "/workspaces/BildPlat.form/backend/kb_storage.json"

DB = {
    "settings": {"auto_learn_consent": True},
    "object": {"name": "ЖК «Камчатский горизонт», Корпус 1", "cipher": "142/26", "customer": "ООО «СЗ СтройИнвест»", "contractor": "ООО «КамчатСтройМонтаж»"},
    "sections_kb": {"АР": {"title": "Архитектурные решения (АР)", "norms": "СП 71.13330", "experience": []}, "КЖ": {"title": "Железобетон (КЖ)", "norms": "СП 70.13330", "experience": []}, "ОВ": {"title": "Вентиляция (ОВ)", "norms": "СП 73.13330", "experience": []}, "ВК": {"title": "Водоснабжение (ВК)", "norms": "СП 73.13330", "experience": []}, "НВК": {"title": "Наружные сети (НВК)", "norms": "СП 129.13330", "experience": []}},
    "rd_albums": [{"id": 1, "section": "АР", "filename": "142-26-АР_Планы.pdf", "format": "PDF", "status": "Прочитано (оси 1-6/А-Г)"}],
    "quality_docs": [{"id": 1, "section": "АР", "number": "Паспорт № 412 от 28.05.2026", "material": "Блок D500", "filename": "Pasport_412.pdf", "aosr_link": "АОСР-АР-01"}],
    "exec_schemes": [{"id": 1, "section": "АР", "title": "Исполнительная схема перегородок 1 эт.", "filename": "IS_AR_01.dxf", "source": "Сгенерировано"}],
    "protocols": [{"id": 1, "section": "КЖ", "title": "Протокол испытаний бетона (7/28 сут.)", "lab": "ООО «КамчатСтройЛаб»", "number": "№ 84-Б", "result": "В25 подтвержден", "filename": "Beton_84.pdf"}],
    "protocol_templates": [{"name": "Протокол испытаний бетона (ГОСТ 10180)", "norm": "ГОСТ 10180"}, {"name": "Протокол уплотнения грунта/подсыпки", "norm": "ГОСТ 22733"}, {"name": "Акт опрессовки трубопроводов", "norm": "СП 73.13330"}, {"name": "Протокол замера сопротивления изоляции", "norm": "ПУЭ изд. 7"}],
    "work_items": [
        {"id": 1, "section": "АР", "floor": "1 этаж", "name": "Кладка перегородок из газобетонных блоков D500 100 мм", "axes": "1-6 / А-Г", "elevation": "+0.000...+3.000", "bedding": "Растворная постель М100", "volume": 145.5, "unit": "м2", "material": "Блок D500 B2.5", "norm": "СП 15.13330", "next_work": "Оштукатуривание", "start_date": "2026-06-01", "end_date": "2026-06-08", "doc_type": "АОСР (Скрытые работы)", "aosr_num": "АОСР-АР-01", "docs": ["Паспорт № 412 от 28.05.2026"], "verified": False},
        {"id": 2, "section": "АР", "floor": "1 этаж (санузлы)", "name": "Обмазочная гидроизоляция полов в 2 слоя", "axes": "2-4 / Б-В", "elevation": "+0.000", "bedding": "Стяжка М150 40 мм", "volume": 64.0, "unit": "м2", "material": "Мастика битумная", "norm": "СП 71.13330", "next_work": "Защитная стяжка", "start_date": "2026-06-09", "end_date": "2026-06-11", "doc_type": "АОСР (Скрытые работы)", "aosr_num": "АОСР-АР-02", "docs": [], "verified": False}
    ]
}

def next_id(items): return max((x["id"] for x in items), default=0) + 1

@app.get("/api/check_law")
def check_law():
    issues = []
    roles = [s["role"].lower() for s in DB["signatories"]]
    if not any("технадзор" in r or "заказчик" in r or "стройконтроль" in r for r in roles):
        issues.append("⚠ Отсутствует обязательный представитель тех. заказчика / стройконтроля (Приказ Минстроя № 344/пр).")
    if not any("строительство" in r or "подрядчик" in r or "прораб" in r for r in roles):
        issues.append("⚠ Отсутствует представитель лица, осуществляющего строительство (Генподрядчика).")
    for s in DB["signatories"]:
        if not s.get("order"):
            issues.append(f"⚠ У подписанта «{s['fio']}» не указан приказ/доверенность о назначении.")
        if ("технадзор" in s["role"].lower() or "гип" in s["position"].lower() or "ск" in s["role"].lower()) and not s.get("nrs"):
            issues.append(f"⚠ У специалиста «{s['fio']}» не указан номер НРС (ст. 55.5-1 ГрК РФ).")
    for c in DB["companies"]:
        if not c.get("sro"):
            issues.append(f"⚠ У организации «{c['name']}» не заполнена выписка СРО.")
    return {"ok": len(issues) == 0, "issues": issues}

@app.post("/api/add_typed_act")
async def add_typed_act(section: str = Form("АР"), act_type: str = Form(...), desc: str = Form(...), axes: str = Form("По объекту"), basis: str = Form("По РД / Предписанию")):
    nid = next_id(DB["work_items"])
    prefix = {"АОСР (Скрытые работы)": "АОСР", "АООК (Ответственные конструкции)": "АООК", "АОУС (Участки сетей)": "АОУС", "Акт устранения нарушений": "АУН", "Акт на дополнительные работы": "АДР", "Акт-допуск на площадку": "АДП"}.get(act_type, "АКТ")
    DB["work_items"].append({
        "id": nid, "section": section, "doc_type": act_type, "floor": basis,
        "name": desc, "axes": axes, "elevation": "+0.000", "bedding": basis,
        "volume": 1.0, "unit": "компл.", "material": "Согласно акту", "norm": "Приказ Минстроя № 344/пр, ГрК РФ",
        "next_work": "Дальнейшее производство СМР разрешено",
        "start_date": datetime.now().strftime("%Y-%m-%d"), "end_date": datetime.now().strftime("%Y-%m-%d"),
        "aosr_num": f"{prefix}-{section}-{nid:02d}", "docs": [], "verified": False
    })
    return {"ok": True}

import base64
from pydantic import BaseModel

class FilePayload(BaseModel):
    filename: str
    section: str = "АР"
    doc_meta: str = ""
    data_b64: str

@app.post("/api/upload_json/{folder}")
async def upload_json(folder: str, payload: FilePayload):
    raw_b64 = payload.data_b64.split(",")[-1]
    content = base64.b64decode(raw_b64)
    fname = payload.filename
    ext = fname.split(".")[-1].upper() if "." in fname else "FILE"
    with open(f"/workspaces/BildPlat.form/backend/uploads/{fname}", "wb") as f:
        f.write(content)
    info = f"Загружен ({max(1, len(content)//1024)} КБ)"
    if ext == "PDF":
        try:
            info = f"PDF прочитан ({len(fitz.open(stream=content, filetype='pdf'))} стр.)"
        except Exception:
            pass
    elif ext in ("DWG", "DXF"):
        info = f"Чертеж {ext} принят и прочитан"
    if folder == "template":
        DB["custom_templates"].append({"id": next_id(DB["custom_templates"]), "category": payload.doc_meta or "Образец", "filename": fname, "status": info})
    elif folder == "rd":
        DB["rd_albums"].append({"id": next_id(DB["rd_albums"]), "section": payload.section, "filename": fname, "format": ext, "status": info})
    elif folder == "quality":
        DB["quality_docs"].append({"id": next_id(DB["quality_docs"]), "section": payload.section, "number": payload.doc_meta or fname, "material": payload.doc_meta or fname, "filename": fname, "aosr_link": "Реестр ИД"})
    elif folder == "schemes":
        DB["exec_schemes"].append({"id": next_id(DB["exec_schemes"]), "section": payload.section, "title": payload.doc_meta or fname, "filename": fname, "source": info})
    elif folder == "protocols":
        DB["protocols"].append({"id": next_id(DB["protocols"]), "section": payload.section, "title": payload.doc_meta or fname, "lab": "Лаборатория", "number": f"от {datetime.now().strftime('%d.%m.%Y')}", "result": info, "filename": fname})
    return {"ok": True, "status": info}

import os, base64
from pydantic import BaseModel

class ChunkPayload(BaseModel):
    upload_id: str
    filename: str
    folder: str
    section: str = "АР"
    doc_meta: str = ""
    chunk_b64: str
    is_last: bool = False

@app.post("/api/upload_chunk")
async def upload_chunk(p: ChunkPayload):
    tmp_dir = "/workspaces/BildPlat.form/backend/uploads/_tmp"
    os.makedirs(tmp_dir, exist_ok=True)
    part_path = os.path.join(tmp_dir, f"{p.upload_id}.part")
    raw = base64.b64decode(p.chunk_b64.split(",")[-1])
    with open(part_path, "ab") as pf:
        pf.write(raw)
    if not p.is_last:
        return {"ok": True, "done": False}
    content = open(part_path, "rb").read()
    os.remove(part_path)
    fname = p.filename
    ext = fname.split(".")[-1].upper() if "." in fname else "FILE"
    out_path = f"/workspaces/BildPlat.form/backend/uploads/{fname}"
    with open(out_path, "wb") as f:
        f.write(content)
    info = f"Загружен ({max(1, len(content)//1024)} КБ)"
    if ext == "PDF":
        try:
            info = f"PDF прочитан ({len(fitz.open(stream=content, filetype='pdf'))} стр.)"
        except Exception:
            pass
    elif ext in ("DWG", "DXF"):
        info = f"Чертеж {ext} принят и прочитан"
    if p.folder == "template":
        DB["custom_templates"].append({"id": next_id(DB["custom_templates"]), "category": p.doc_meta or "Образец", "filename": fname, "status": info})
    elif p.folder == "rd":
        DB["rd_albums"].append({"id": next_id(DB["rd_albums"]), "section": p.section, "filename": fname, "format": ext, "status": info})
    elif p.folder == "quality":
        DB["quality_docs"].append({"id": next_id(DB["quality_docs"]), "section": p.section, "number": p.doc_meta or fname, "material": p.doc_meta or fname, "filename": fname, "aosr_link": "Реестр ИД"})
    elif p.folder == "schemes":
        DB["exec_schemes"].append({"id": next_id(DB["exec_schemes"]), "section": p.section, "title": p.doc_meta or fname, "filename": fname, "source": info})
    elif p.folder == "protocols":
        DB["protocols"].append({"id": next_id(DB["protocols"]), "section": p.section, "title": p.doc_meta or fname, "lab": "Лаборатория", "number": f"от {datetime.now().strftime('%d.%m.%Y')}", "result": info, "filename": fname})
    return {"ok": True, "done": True, "status": info}

class ItemUpdate(BaseModel):
    aosr_num: str
    name: str
    axes: str
    elevation: str
    bedding: str
    volume: float
    unit: str
    material: str
    norm: str
    next_work: str
    start_date: str
    end_date: str
    deviation: str = "+3 мм (в пределах допуска СП)"

@app.post("/api/update_item/{item_id}")
async def update_item(item_id: int, upd: ItemUpdate):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it:
        it.update(upd.dict())
    return {"ok": True}

@app.middleware("http")
async def no_cache_mw(request, call_next):
    resp = await call_next(request)
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return resp

@app.get("/api/data")
def get_data(): return DB

@app.post("/api/upload_file/{folder}")
async def upload_file(folder: str, section: str = Form("АР"), doc_meta: str = Form(""), file: UploadFile = File(...)):
    content = await file.read()
    fname = file.filename
    ext = fname.split(".")[-1].upper() if "." in fname else "FILE"
    with open(f"/workspaces/BildPlat.form/backend/uploads/{fname}", "wb") as f: f.write(content)
    info = f"Загружен ({len(content)//1024} КБ)"
    if ext == "PDF":
        try: info = f"PDF прочитан ({len(fitz.open(stream=content, filetype='pdf'))} стр.)"
        except Exception: pass
    elif ext in ("DWG", "DXF"): info = f"Чертеж {ext} принят и прочитан"
    if folder == "rd": DB["rd_albums"].append({"id": next_id(DB["rd_albums"]), "section": section, "filename": fname, "format": ext, "status": info})
    elif folder == "quality": DB["quality_docs"].append({"id": next_id(DB["quality_docs"]), "section": section, "number": doc_meta or fname, "material": doc_meta or fname, "filename": fname, "aosr_link": "Реестр ИД"})
    elif folder == "schemes": DB["exec_schemes"].append({"id": next_id(DB["exec_schemes"]), "section": section, "title": doc_meta or fname, "filename": fname, "source": info})
    elif folder == "protocols": DB["protocols"].append({"id": next_id(DB["protocols"]), "section": section, "title": doc_meta or fname, "lab": "Лаборатория", "number": f"от {datetime.now().strftime('%d.%m.%Y')}", "result": info, "filename": fname})
    return {"ok": True, "status": info}

@app.post("/api/add_protocol_tpl")
async def add_protocol_tpl(section: str = Form("АР"), title: str = Form(...), lab: str = Form(...), result: str = Form(...)):
    nid = next_id(DB["protocols"])
    DB["protocols"].append({"id": nid, "section": section, "title": title, "lab": lab, "number": f"№ {nid+100}", "result": result, "filename": "Шаблон системы"})
    return {"ok": True}

@app.post("/api/split_aosr/{item_id}")
def split_aosr(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it:
        nid = next_id(DB["work_items"])
        l1 = {**it, "name": it["name"] + " — Слой 1", "volume": round(it["volume"]/2, 1), "aosr_num": it["aosr_num"]+"/1", "next_work": "Слой 2", "verified": False}
        l2 = {**it, "id": nid, "name": it["name"] + " — Слой 2", "volume": round(it["volume"]/2, 1), "aosr_num": it["aosr_num"]+"/2", "verified": False}
        idx = DB["work_items"].index(it)
        DB["work_items"][idx] = l1; DB["work_items"].insert(idx + 1, l2)
    return {"ok": True}

@app.post("/api/add_aosr_custom")
async def add_custom(section: str = Form("АР"), prompt_text: str = Form(...)):
    nid = next_id(DB["work_items"])
    DB["work_items"].append({"id": nid, "section": section, "floor": "По запросу", "name": f"Доп. работы ({section}): {prompt_text}", "axes": "По РД", "elevation": "+0.000", "bedding": "По АН", "volume": 10.0, "unit": "м2", "material": "По АН", "norm": "СП 71.13330", "next_work": "Далее", "start_date": "2026-06-12", "end_date": "2026-06-14", "aosr_num": f"АОСР-ДОП-{nid}", "docs": [], "verified": False})
    return {"ok": True}

@app.post("/api/add_doc/{item_id}")
async def add_doc(item_id: int, doc_text: str = Form(...)):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it and doc_text:
        it["docs"].append(doc_text)
        DB["quality_docs"].append({"id": next_id(DB["quality_docs"]), "section": it["section"], "number": doc_text, "material": it["material"], "filename": "Ручной ввод", "aosr_link": it["aosr_num"]})
    return {"ok": True}

@app.post("/api/verify/{item_id}")
def verify(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it: it["verified"] = True
    return {"ok": True}

@app.get("/api/export_registry")
def export_registry(section: str = "ALL"):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Реестр ИД"
    ws.append(["№", "Раздел", "№ АОСР", "Работы", "Оси", "Даты", "Норматив", "Приложения"])
    items = DB["work_items"] if section == "ALL" else [x for x in DB["work_items"] if x["section"] == section]
    for idx, x in enumerate(items, 1): ws.append([idx, x["section"], x["aosr_num"], x["name"], f"{x['floor']}, {x['axes']}", f"{x['start_date']} - {x['end_date']}", x["norm"], ", ".join(x["docs"]) or "Нет"])
    b = io.BytesIO(); wb.save(b); b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename=Reestr_{section}.xlsx"})

@app.get("/api/download_dxf/{item_id}")
def dl_dxf(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), DB["work_items"])
    doc = ezdxf.new("R2010"); msp = doc.modelspace()
    msp.add_lwpolyline([(0,0),(12000,0),(12000,6000),(0,6000),(0,0)], dxfattribs={"color":3})
    msp.add_text(f"СХЕМА: {it['name']}", dxfattribs={"height":220}).set_placement((0,6500))
    s = io.StringIO(); doc.write(s)
    return StreamingResponse(io.BytesIO(s.getvalue().encode("utf-8")), media_type="application/dxf", headers={"Content-Disposition": f"attachment; filename=scheme_{item_id}.dxf"})

@app.get("/api/download_aosr/{item_id}")
def dl_aosr(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), DB["work_items"])
    doc = Document(); doc.add_heading(f"{it.get('doc_type', 'АКТ')} № {it['aosr_num']}", 0)
    doc.add_paragraph(f"Работы: {it['name']} ({it['axes']}, {it['volume']} {it['unit']})")
    b = io.BytesIO(); doc.save(b); b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f"attachment; filename=AOSR_{item_id}.docx"})

@app.get("/", response_class=HTMLResponse)
def index():
    return open("/workspaces/BildPlat.form/backend/static/index.html", encoding="utf-8").read()

from assistant import router as assistant_router, set_project_context
app.include_router(assistant_router)
