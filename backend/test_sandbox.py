import os, io, re, json, zipfile
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import fitz, openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from copy import copy
from docx import Document

router = APIRouter()
STATE_PATH = "/workspaces/BildPlat.form/backend/chat_state.json"
TEST_DB = {"album_files": [], "example_files": [], "aosr_list": [], "chat": []}

if os.path.exists(STATE_PATH):
    try: TEST_DB.update(json.load(open(STATE_PATH, encoding="utf-8")))
    except Exception: pass

def save_state():
    json.dump(TEST_DB, open(STATE_PATH, "w", encoding="utf-8"), ensure_ascii=False)

def file_meta(fname: str) -> dict:
    fp = f"/workspaces/BildPlat.form/backend/uploads/{fname}"
    if not os.path.exists(fp): return {"name": fname, "info": "файл не найден"}
    low = fname.lower()
    if low.endswith(".pdf"):
        try: return {"name": fname, "info": f"{len(fitz.open(fp))} стр."}
        except Exception: pass
    elif low.endswith(".xlsx"):
        try:
            wb = openpyxl.load_workbook(fp, data_only=True)
            return {"name": fname, "info": f"{wb.active.max_row} строк"}
        except Exception: pass
    elif low.endswith(".xls"):
        return {"name": fname, "info": "таблица .xls"}
    elif low.endswith(".docx"):
        return {"name": fname, "info": "документ Word"}
    return {"name": fname, "info": f"{round(os.path.getsize(fp)/1024)} КБ"}

class AosrRow(BaseModel):
    id: int = 1; num: str = ""; date_str: str = "04.08.2026"; section: str = ""; name: str = ""; axes: str = ""
    volume: str = ""; unit: str = ""; docs_confirm: str = ""; norm: str = ""; material: str = ""; next_work: str = ""
    extra_cols: Optional[Dict[str, Any]] = None

class FinalListPayload(BaseModel):
    items: List[AosrRow]

class ChatPayload(BaseModel):
    message: str; items: List[AosrRow]

@router.get("/api/test/data")
def get_test_data():
    return {
        **TEST_DB,
        "album_meta": [file_meta(f) for f in TEST_DB.get("album_files", [])],
        "example_meta": [file_meta(f) for f in TEST_DB.get("example_files", [])]
    }

@router.post("/api/test/clear")
def clear_test():
    TEST_DB.update({"album_files": [], "example_files": [], "aosr_list": [], "chat": []}); save_state()
    return {"ok": True}

@router.post("/api/test/remove_file")
async def remove_file(kind: str = Form(...), filename: str = Form(...)):
    key = "album_files" if kind == "album" else "example_files"
    TEST_DB[key] = [x for x in TEST_DB.get(key, []) if x != filename]
    save_state(); return {"ok": True}

@router.post("/api/test/mark_uploaded")
async def mark_uploaded(kind: str = Form(...), filename: str = Form(...)):
    key = "album_files" if kind == "album" else "example_files"
    lst = TEST_DB.setdefault(key, [])
    if filename not in lst: lst.append(filename)
    save_state(); return {"ok": True}

@router.post("/api/test/save_final_list")
async def save_final_list(payload: FinalListPayload):
    TEST_DB["aosr_list"] = [x.dict() for x in payload.items]; save_state()
    return {"ok": True}

@router.get("/api/test/progress")
def get_progress():
    from expert_ai import PROGRESS_STATE
    return PROGRESS_STATE

@router.post("/api/test/free_task")
def free_task_dialog(payload: ChatPayload):
    from expert_ai import run_deep_pipeline
    msg = payload.message.strip(); cur = [x.dict() for x in payload.items]
    if any(k in msg.lower() for k in ["очистить историю", "очисти историю", "очистить чат", "очисти чат", "сбросить историю", "новый диалог"]):
        TEST_DB["chat"] = [{"role": "ai", "text": "✔ История диалога очищена. Подгруженные файлы сохранены — поставьте новую задачу."}]
        save_state()
        return {"ok": True, "reply": TEST_DB["chat"][0]["text"], "items": cur, "chat": TEST_DB["chat"], "ready_zip": False}
    TEST_DB["chat"].append({"role": "user", "text": msg})
    ok, data, used_mdl = run_deep_pipeline(msg, TEST_DB.get("album_files", []), TEST_DB.get("example_files", []), cur, TEST_DB["chat"])
    upd = data.get("items", cur)
    for idx, it in enumerate(upd, 1): it["id"] = idx
    TEST_DB["aosr_list"] = upd
    rep = data.get("reply", "")
    if ok and used_mdl: rep = f"[{used_mdl}]\n" + rep
    TEST_DB["chat"].append({"role": "ai", "text": rep})
    save_state()
    return {"ok": ok, "reply": rep, "items": upd, "chat": TEST_DB["chat"], "ready_zip": data.get("ready_zip", False)}

@router.get("/api/test/export")
def export_test_excel():
    items = TEST_DB.get("aosr_list", [])
    ex_xlsx = next((f for f in TEST_DB.get("example_files", []) if f.lower().endswith(".xlsx") and os.path.exists(f"/workspaces/BildPlat.form/backend/uploads/{f}")), None)
    thin = Side(border_style="thin", color="000000")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    if ex_xlsx:
        wb = openpyxl.load_workbook(f"/workspaces/BildPlat.form/backend/uploads/{ex_xlsx}")
        ws = wb.active
        hdr_row = 1; best_cnt = 0
        for r in range(1, min(ws.max_row + 1, 25)):
            cnt = sum(1 for c in range(1, ws.max_column + 1) if ws.cell(r, c).value is not None)
            if cnt > best_cnt: best_cnt = cnt; hdr_row = r
        tpl_row = hdr_row + 1 if hdr_row < ws.max_row else hdr_row
        ncols = max(ws.max_column, 7)
        col_styles = [(copy(ws.cell(tpl_row, c).font), copy(ws.cell(tpl_row, c).alignment)) for c in range(1, ncols + 1)]
        for m_range in list(ws.merged_cells.ranges):
            if m_range.min_row > hdr_row: ws.unmerge_cells(str(m_range))
        if ws.max_row > hdr_row: ws.delete_rows(hdr_row + 1, ws.max_row - hdr_row)
        for idx, x in enumerate(items, 1):
            r_num = hdr_row + idx
            vals = [idx, x.get("num",""), x.get("date_str",""), x.get("name",""), f"{x.get('axes','')} ({x.get('volume','')} {x.get('unit','')})".strip(), x.get("material",""), x.get("docs_confirm",""), x.get("norm",""), x.get("next_work","")]
            max_lines = 1
            for c in range(1, ncols + 1):
                val = vals[c - 1] if c - 1 < len(vals) and str(vals[c - 1]).strip() else (x.get("name","") if c == 4 else "По РД")
                cell = ws.cell(r_num, c, value=val)
                fnt, aln = col_styles[c - 1]
                cell.font = fnt if fnt and fnt.name else Font(name="Times New Roman", size=10)
                cell.alignment = Alignment(horizontal=aln.horizontal or "left", vertical="center", wrap_text=True)
                cell.border = border
                col_w = ws.column_dimensions[openpyxl.utils.get_column_letter(c)].width or 18
                max_lines = max(max_lines, int(len(str(val)) / max(10, col_w * 0.85)) + 1)
            ws.row_dimensions[r_num].height = max(24, max_lines * 15)
    else:
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Результат ПТО"
        ws.merge_cells("A1:I1")
        ws["A1"] = "РЕЕСТР ИСПОЛНИТЕЛЬНОЙ ДОКУМЕНТАЦИИ И ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ (Приказ Минстроя РФ от 16.05.2023 № 344/пр)"
        ws["A1"].font = Font(name="Times New Roman", size=11, bold=True)
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[1].height = 28
        headers = ["№ п/п", "Номер / Шифр", "Дата", "Наименование скрытых работ и конструкций", "Проектная документация (лист, оси, объем)", "Примененные материалы, ГОСТ, паспорта/сертификаты", "Предъявленные документы (схемы, протоколы, ОЖР)", "Нормативные документы (СП, ГОСТ)", "Разрешаемые последующие работы"]
        widths = [7, 18, 12, 46, 28, 36, 32, 22, 30]
        ws.append(headers)
        for c_i, w in enumerate(widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(c_i)].width = w
            hc = ws.cell(2, c_i); hc.font = Font(name="Times New Roman", size=10, bold=True); hc.border = border
            hc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[2].height = 34
        for idx, x in enumerate(items, 1):
            row_vals = [idx, x.get("num") or f"АОСР-{idx:02d}", x.get("date_str") or "04.08.2026", x.get("name") or "По РД", f"{x.get('axes','')} — {x.get('volume','')} {x.get('unit','')}".strip(" —"), x.get("material") or "По спецификации РД", x.get("docs_confirm") or "Исполнительная схема, ОЖР", x.get("norm") or "СП, ГОСТ", x.get("next_work") or "Последующие работы по РД"]
            ws.append(row_vals)
            max_l = 1
            for c_i, val in enumerate(row_vals, 1):
                cell = ws.cell(idx + 2, c_i); cell.font = Font(name="Times New Roman", size=10); cell.border = border
                cell.alignment = Alignment(horizontal="center" if c_i in (1,2,3) else "left", vertical="center", wrap_text=True)
                max_l = max(max_l, int(len(str(val)) / max(10, widths[c_i-1] * 0.85)) + 1)
            ws.row_dimensions[idx + 2].height = max(26, max_l * 15)

    b = io.BytesIO(); wb.save(b); b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=Itogovy_Fail_PTO.xlsx"})

@router.get("/api/test/generate_aosr_zip")
def generate_aosr_zip():
    zb = io.BytesIO()
    with zipfile.ZipFile(zb, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, x in enumerate(TEST_DB.get("aosr_list", []), 1):
            d = Document()
            p0 = d.add_paragraph("Приложение № 3 к Приказу Министерства строительства и жилищно-коммунального хозяйства Российской Федерации от 16 мая 2023 г. № 344/пр")
            p0.alignment = 2
            d.add_heading(f"АКТ ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ № {x.get('num') or idx}", 0)
            d.add_paragraph(f"Дата составления акта: {x.get('date_str', '04.08.2026')}")

