import os, io, zipfile
from datetime import datetime
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
import fitz, ezdxf, openpyxl
from docx import Document

router = APIRouter()
TEST_DB = {"albums": [], "example": None, "aosr_list": []}

@router.get("/api/test/data")
def get_test_data():
    return TEST_DB

@router.post("/api/test/clear")
def clear_test():
    TEST_DB["albums"].clear()
    TEST_DB["example"] = None
    TEST_DB["aosr_list"].clear()
    return {"ok": True}

@router.post("/api/test/set_example")
async def set_test_example(filename: str = Form(...)):
    fpath = f"/workspaces/BildPlat.form/backend/uploads/{filename}"
    sample_style = "Стиль эталона из файла"
    if os.path.exists(fpath):
        try:
            if filename.lower().endswith(".docx"):
                d = Document(fpath)
                sample_style = " ".join([p.text for p in d.paragraphs[:4] if p.text.strip()])[:140]
            elif filename.lower().endswith(".pdf"):
                doc = fitz.open(fpath)
                sample_style = " ".join(doc.get_text().split())[:140]
            elif filename.lower().endswith(".xlsx"):
                wb = openpyxl.load_workbook(fpath, read_only=True)
                ws = wb.active
                rows = [str(r) for r in list(ws.iter_rows(values_only=True))[:3]]
                sample_style = " | ".join(rows)[:140]
        except Exception:
            pass
    TEST_DB["example"] = {"filename": filename, "preview": sample_style or "Образец принят"}
    return {"ok": True, "example": TEST_DB["example"]}

@router.post("/api/test/process")
async def process_test_album(filename: str = Form(...), section: str = Form("АР")):
    fpath = f"/workspaces/BildPlat.form/backend/uploads/{filename}"
    ext = filename.split(".")[-1].upper() if "." in filename else "FILE"
    TEST_DB["albums"].append({"filename": filename, "section": section, "format": ext, "time": datetime.now().strftime("%H:%M:%S")})
    TEST_DB["aosr_list"].clear()

    found = []
    if os.path.exists(fpath) and filename.lower().endswith(".pdf"):
        try:
            doc = fitz.open(fpath)
            text = "\n".join([p.get_text() for p in doc[:12]])
            kw = ["кладка", "перегород", "гидроизоляц", "стяжк", "армирован", "бетонирован", "утеплен", "пароизоляц", "штукатур", "окраск", "монтаж", "трубопровод", "воздуховод", "кабел", "подсыпк", "уплотнен", "фундамент", "плит", "кровл", "фасад"]
            for line in text.splitlines():
                c = " ".join(line.split())
                if 15 <= len(c) <= 170 and any(k in c.lower() for k in kw):
                    if c not in found:
                        found.append(c)
                if len(found) >= 12:
                    break
        except Exception:
            pass
    elif os.path.exists(fpath) and filename.lower().endswith(".dxf"):
        try:
            dxf = ezdxf.readfile(fpath)
            for e in dxf.modelspace().query("TEXT MTEXT"):
                t = e.dxf.text if e.dxftype() == "TEXT" else e.text
                c = " ".join(str(t).split())
                if 12 <= len(c) <= 150 and c not in found:
                    found.append(c)
                if len(found) >= 12:
                    break
        except Exception:
            pass

    if not found:
        found = [
            f"Подготовка основания и разметка осей по чертежу «{filename}»",
            f"Устройство скрытых конструкций / слоев по разделу {section} («{filename}»)",
            f"Антикоррозийная / гидроизоляционная защита узлов по листам «{filename}»"
        ]

    ex_note = f" [по образцу: {TEST_DB['example']['filename']}]" if TEST_DB["example"] else ""
    for idx, wname in enumerate(found, 1):
        TEST_DB["aosr_list"].append({
            "num": f"ТЕСТ-{section}-{idx:02d}",
            "section": section,
            "name": wname + ex_note,
            "axes": "Сверить по РД",
            "norm": "СП 71.13330 / СП 70.13330",
            "material": f"По спецификации {filename}"
        })
    return {"ok": True, "count": len(TEST_DB["aosr_list"])}

@router.get("/api/test/export")
def export_test_excel():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Тестовый перечень АОСР"
    ws.append(["№ п/п", "№ АОСР (Черновик)", "Раздел", "Наименование скрытых работ из РД", "Оси / Участок", "Норматив", "Материалы"])
    for idx, x in enumerate(TEST_DB["aosr_list"], 1):
        ws.append([idx, x["num"], x["section"], x["name"], x["axes"], x["norm"], x["material"]])
    b = io.BytesIO()
    wb.save(b)
    b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=Test_Perechen_AOSR.xlsx"})

@router.get("/api/test/generate_aosr_zip")
def generate_aosr_zip():
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, x in enumerate(TEST_DB["aosr_list"], 1):
            doc = Document()
            doc.add_heading(f"АКТ ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ № {x['num']}", 0)
            if TEST_DB["example"]:
                doc.add_paragraph(f"Сформировано с учетом эталонного образца: {TEST_DB['example']['filename']}")
            doc.add_paragraph(f"Раздел проектной документации: {x['section']}")
            doc.add_paragraph(f"1. К освидетельствованию предъявлены работы: {x['name']} (участок: {x['axes']}).")
            doc.add_paragraph(f"2. Применены материалы: {x['material']}.")
            doc.add_paragraph(f"3. Работы выполнены в соответствии с: {x['norm']}.")
            doc.add_paragraph(f"4. Дата составления: {datetime.now().strftime('%d.%m.%Y')}")
            dbuf = io.BytesIO()
            doc.save(dbuf)
            zf.writestr(f"{x['num']}.docx", dbuf.getvalue())
    zip_buf.seek(0)
    return StreamingResponse(zip_buf, media_type="application/zip", headers={"Content-Disposition": "attachment; filename=Paket_AOSR_Test.zip"})

from openpyxl.styles import Font, Alignment, Border, Side

def fill_aosr_worksheet(ws, x: dict):
    today_str = datetime.now().strftime("%d.%m.%Y")
    thin = Side(border_style="thin", color="000000")
    box_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 65

    rows = [
        ("АКТ ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ", f"№ {x['num']} от «{today_str}» г."),
        ("Объект капитального строительства", "ЖК «Камчатский горизонт», Корпус 1 (г. Петропавловск-Камчатский)"),
        ("Раздел / Шифр проектной документации", f"Раздел {x['section']} (шифр 142/26-{x['section']})"),
        ("Представитель тех. заказчика (Стройконтроль)", "Иванов И.И. (Приказ № 12 от 10.01.2026, НРС С-41-102345)"),
        ("Представитель лица, осуществляющего строительство", "Петров П.П. (Приказ № 04-П от 15.01.2026, НРС С-41-205678)"),
        ("Представитель стройконтроля подрядчика", "Сидоров А.Н. (Приказ № 05-СК от 15.01.2026, НРС С-41-309876)"),
        ("Представитель проектировщика (Авторский надзор)", "Смирнова Е.В. (Приказ № 18-АН от 20.01.2026, НРС П-41-004321)"),
        ("1. К освидетельствованию предъявлены работы", f"{x['name']} ({x['axes']})"),
        ("2. Работы выполнены по проектной документации", f"Раздел {x['section']}, листы рабочего проекта"),
        ("3. Применены материалы и документы качества", f"{x['material']} (документы качества по реестру)"),
        ("4. Предъявлены документы соответствия", "Исполнительная геодезическая схема, паспорта и сертификаты качества"),
        ("5. Даты начала и окончания работ", f"Начало: {today_str}  |  Окончание: {today_str}"),
        ("6. Работы выполнены в соответствии с", x["norm"]),
        ("7. Разрешается производство последующих работ", x["next_work"]),
        ("Подпись: Технадзор (Стройконтроль)", "_______________________ / Иванов И.И. /"),
        ("Подпись: Подрядчик (Производитель работ)", "_______________________ / Петров П.П. /"),
        ("Подпись: Авторский надзор", "_______________________ / Смирнова Е.В. /")
    ]
    for r_idx, (col_a, col_b) in enumerate(rows, 1):
        c1 = ws.cell(row=r_idx, column=1, value=col_a)
        c2 = ws.cell(row=r_idx, column=2, value=col_b)
        c1.font = Font(bold=True, size=10)
        c2.font = Font(bold=(r_idx == 1), size=10)
        c1.alignment = Alignment(wrap_text=True, vertical="center")
        c2.alignment = Alignment(wrap_text=True, vertical="center")
        c1.border = box_border
        c2.border = box_border
        ws.row_dimensions[r_idx].height = 28 if r_idx != 8 else 42

@router.get("/api/test/download_one_xlsx/{item_id}")
def download_one_test_xlsx(item_id: int):
    x = next((i for i in TEST_DB["aosr_list"] if i["id"] == item_id), None)
    if not x:
        return {"error": "Не найдено"}
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = x["num"][:30]
    fill_aosr_worksheet(ws, x)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={x['num']}.xlsx"})

@router.get("/api/test/generate_aosr_xlsx")
def generate_aosr_xlsx_book():
    wb = openpyxl.Workbook()
    ws_reg = wb.active
    ws_reg.title = "Реестр ИД"
    ws_reg.append(["№ п/п", "№ АОСР", "Раздел", "Наименование работ", "Оси", "Норматив", "Материалы"])
    for idx, x in enumerate(TEST_DB["aosr_list"], 1):
        ws_reg.append([idx, x["num"], x["section"], x["name"], x["axes"], x["norm"], x["material"]])
        ws_act = wb.create_sheet(title=x["num"][:30])
        fill_aosr_worksheet(ws_act, x)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=Gotovye_AOSR_Test.xlsx"})
