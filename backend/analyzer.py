# -*- coding: utf-8 -*-
"""analyzer.py — локальный анализ загружаемых файлов платформы BildPlat.form.
Читает .xlsx/.xlsm/.xls/.csv/.pdf/.docx, определяет раздел РД,
извлекает паспорт проекта и объёмы работ, строит каркас АОСР."""
import os, io, re, tempfile

# ---------- чтение файлов ----------
def _read_xlsx(data):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), data_only=True)
    out = []
    for ws in wb.worksheets:
        rows = [[str(c) if c is not None else "" for c in r] for r in ws.iter_rows(values_only=True)]
        out.append({"sheet": ws.title, "rows": rows})
    return out

def _read_xls(data, suffix=".xls"):
    import pandas as pd
    bio = io.BytesIO(data)
    sheets = pd.read_excel(bio, sheet_name=None, engine="xlrd", header=None)
    return [{"sheet": n, "rows": [[("" if v != v else str(v)) for v in row] for row in df.values.tolist()]}
            for n, df in sheets.items()]

def _read_csv(data):
    import pandas as pd
    df = pd.read_csv(io.BytesIO(data), sep=None, engine="python", header=None)
    return [{"sheet": "csv", "rows": [[("" if v != v else str(v)) for v in row] for row in df.values.tolist()]}]

def _read_pdf(data):
    import fitz
    doc = fitz.open(stream=data, filetype="pdf")
    return [{"sheet": f"стр. {i+1}", "rows": [[line] for line in p.get_text().splitlines() if line.strip()]}
            for i, p in enumerate(doc)]

def _read_docx(data):
    from docx import Document
    d = Document(io.BytesIO(data))
    return [{"sheet": "docx", "rows": [[p.text] for p in d.paragraphs if p.text.strip()]}]

def read_file(filename: str, data: bytes):
    ext = os.path.splitext(filename)[1].lower()
    if ext in (".xlsx", ".xlsm"): return _read_xlsx(data)
    if ext == ".xls":             return _read_xls(data)
    if ext == ".csv":             return _read_csv(data)
    if ext == ".pdf":             return _read_pdf(data)
    if ext == ".docx":            return _read_docx(data)
    return None

# ---------- определение раздела РД ----------
SECTION_MARKERS = {
    "КЖ":  ["железобетон", "фундамент", "арматур", "бетон", "монолит", "опалубк", "цифоль", "БА56", "А500С"],
    "ОВ":  ["вентиляц", "воздуховод", "отоплен", "теплообменник", "калорифер", "вентагрегат"],
    "ВК":  ["водопровод", "канализац", "трубопровод", "гидравлическое испытание", "К1", "В1"],
    "ЭО":  ["кабел", "электромонтаж", "щит", "заземлен", "освещен"],
    "АС1": ["разбивк", "гидроизоляц", "обратная засыпк", "щебен", "освидетельствован грунт"],
}
def detect_section(text: str) -> str:
    t = text.lower(); scores = {}
    for sec, marks in SECTION_MARKERS.items():
        scores[sec] = sum(t.count(m) for m in marks)
    return max(scores, key=scores.get) if max(scores.values()) > 0 else "?"

# ---------- паспорт проекта ----------
def extract_passport(text: str) -> dict:
    p = {}
    m = re.search(r"[ВВ]-\d{1,2}/\d{1,2}[-–]\d*", text)
    p["cipher"] = m.group(0) if m else ""
    m = re.search(r"ЭТАП\s*\.?\s*(\d+)", text)
    p["stage"] = m.group(1) if m else ""
    m = re.search(r"инв\.?\s*№?\s*(\d+)\s*дсп", text, re.I)
    p["inventory"] = m.group(1) if m else ""
    m = re.search(r"ГИП\s+([А-ЯЁ][а-яё]+ [А-ЯЁ]\.[А-ЯЁ]\.)", text)
    p["gip"] = m.group(1) if m else ""
    m = re.search(r"Том\s*\.?\s*(\d+(?:\.\d+)?)", text)
    p["volume"] = m.group(1) if m else ""
    return p

# ---------- объёмы работ ----------
UNIT_PAT = re.compile(r"(\d+(?:[.,]\d+)?\s*(?:м³|м2|м²|м\.пог|п\.м|шт\.?|компл\.?))", re.I)
def extract_works(text: str, max_items=30) -> list:
    works, seen = [], set()
    for line in text.splitlines():
        cln = " ".join(line.split())
        if len(cln) < 15: continue
        units = UNIT_PAT.findall(cln)
        if not units: continue
        if cln in seen: continue
        seen.add(cln)
        works.append({"name": cln[:250], "volumes": units[:5]})
        if len(works) >= max_items: break
    return works

# ---------- каркас АОСР ----------
def build_aosr_framework(section, passport, works) -> list:
    acts = []
    for i, w in enumerate(works, 1):
        acts.append({
            "num": f"{i}",
            "name": w["name"],
            "volumes": ", ".join(w["volumes"]),
            "docs_confirm": "1. Исполнительная схема; 2. Журнал работ; 3. Протокол испытаний",
            "norm": {"КЖ": "СП 70.13330.2012, СП 63.13330.2018", "ОВ": "СП 73.13330.2016",
                     "ВК": "СП 73.13330.2016", "ЭО": "СП 76.13330.2016", "АС1": "СП 45.13330.2017"
                    }.get(section, "СП 70.13330.2012"),
            "note": "Паспорта и сертификаты — отдельный реестр (не входят в п. 4)",
        })
    return acts

# ---------- публичная точка входа ----------
def analyze_uploaded(uploads) -> dict:
    """uploads: список кортежей (filename, bytes). Возвращает JSON-отчёт."""
    report = {"files": [], "section": "?", "passport": {}, "works": [], "aosr_framework": []}
    all_text = []
    for fname, data in uploads:
        try:
            sheets = read_file(fname, data)
        except Exception as e:
            report["files"].append({"name": fname, "status": f"ошибка чтения: {e}"})
            continue
        if not sheets:
            report["files"].append({"name": fname, "status": "формат не поддерживается"})
            continue
        txt = "\n".join(" | ".join(c for c in r if c) for s in sheets for r in s["rows"][:400])
        all_text.append(txt)
        report["files"].append({"name": fname, "status": "ok", "sheets": [s["sheet"] for s in sheets]})
    big = "\n".join(all_text)
    report["section"] = detect_section(big)
    report["passport"] = extract_passport(big)
    report["works"] = extract_works(big)
    report["aosr_framework"] = build_aosr_framework(report["section"], report["passport"], report["works"])
    return report
