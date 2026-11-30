import os, io
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, StreamingResponse
import ezdxf
from docx import Document

app = FastAPI()
DB = {
    "object": {"name": "ЖК «Камчатский горизонт», Корпус 1", "cipher": "142/26-АР", "customer": "ООО «СЗ СтройИнвест»", "contractor": "ООО «КамчатСтройМонтаж»"},
    "work_items": [
        {"id": 1, "section": "АР", "floor": "1 этаж", "name": "Кладка перегородок из газобетонных блоков D500 100 мм", "axes": "1-6 / А-Г", "elevation": "+0.000...+3.000", "bedding": "Растворная постель М100", "volume": 145.5, "unit": "м2", "material": "Блок D500 B2.5", "norm": "СП 15.13330", "next_work": "Оштукатуривание", "start_date": "2026-06-01", "end_date": "2026-06-08", "aosr_num": "АОСР-АР-01", "docs": ["Паспорт № 412 от 28.05.2026"], "verified": False},
        {"id": 2, "section": "АР", "floor": "1 этаж (санузлы)", "name": "Обмазочная гидроизоляция полов в 2 слоя", "axes": "2-4 / Б-В", "elevation": "+0.000", "bedding": "Стяжка М150 40 мм", "volume": 64.0, "unit": "м2", "material": "Мастика битумно-полимерная", "norm": "СП 71.13330", "next_work": "Защитная стяжка", "start_date": "2026-06-09", "end_date": "2026-06-11", "aosr_num": "АОСР-АР-02", "docs": [], "verified": False}
    ]
}

@app.get("/api/data")
def get_data(): return DB

@app.post("/api/split_aosr/{item_id}")
def split_aosr(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it:
        nid = max([x["id"] for x in DB["work_items"]]) + 1
        l1 = {**it, "name": it["name"] + " — Слой 1 (огрунтовка)", "volume": round(it["volume"]/2, 1), "aosr_num": it["aosr_num"]+"/1", "next_work": "Слой 2 гидроизоляции", "verified": False}
        l2 = {**it, "id": nid, "name": it["name"] + " — Слой 2 (основной ковер)", "volume": round(it["volume"]/2, 1), "aosr_num": it["aosr_num"]+"/2", "verified": False}
        idx = DB["work_items"].index(it)
        DB["work_items"][idx] = l1
        DB["work_items"].insert(idx + 1, l2)
    return {"ok": True}

@app.post("/api/add_aosr_custom")
async def add_custom(prompt_text: str = Form(...)):
    nid = max([x["id"] for x in DB["work_items"]]) + 1
    DB["work_items"].append({"id": nid, "section": "АР", "floor": "По запросу", "name": f"Доп. работы: {prompt_text}", "axes": "По РД", "elevation": "+0.000", "bedding": "По листу АН", "volume": 10.0, "unit": "м2", "material": "Материал по АН", "norm": "СП 71.13330", "next_work": "Отделочные работы", "start_date": "2026-06-12", "end_date": "2026-06-14", "aosr_num": f"АОСР-ДОП-{nid}", "docs": [], "verified": False})
    return {"ok": True}

@app.post("/api/add_doc/{item_id}")
async def add_doc(item_id: int, doc_text: str = Form(...)):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it and doc_text: it["docs"].append(doc_text)
    return {"ok": True}

@app.post("/api/verify/{item_id}")
def verify(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), None)
    if it: it["verified"] = True
    return {"ok": True}

@app.get("/api/download_dxf/{item_id}")
def dl_dxf(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), DB["work_items"][0])
    doc = ezdxf.new("R2010"); msp = doc.modelspace()
    msp.add_lwpolyline([(0,0),(12000,0),(12000,6000),(0,6000),(0,0)], dxfattribs={"color":3})
    msp.add_text(f"СХЕМА: {it['name']} | Оси: {it['axes']}", dxfattribs={"height":220}).set_placement((0,6500))
    s = io.StringIO(); doc.write(s)
    return StreamingResponse(io.BytesIO(s.getvalue().encode("utf-8")), media_type="application/dxf", headers={"Content-Disposition": f"attachment; filename=scheme_{item_id}.dxf"})

@app.get("/api/download_aosr/{item_id}")
def dl_aosr(item_id: int):
    it = next((x for x in DB["work_items"] if x["id"] == item_id), DB["work_items"][0])
    doc = Document(); doc.add_heading(f"АОСР № {it['aosr_num']}", 0)
    doc.add_paragraph(f"Объект: {DB['object']['name']} | Работы: {it['name']} ({it['axes']}, {it['volume']} {it['unit']})")
    doc.add_paragraph(f"Паспорта: {', '.join(it['docs']) if it['docs'] else 'НЕТ'}")
    b = io.BytesIO(); doc.save(b); b.seek(0)
    return StreamingResponse(b, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f"attachment; filename=AOSR_{item_id}.docx"})

@app.get("/", response_class=HTMLResponse)
def index():
    return """<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8"><title>СТРОЙ-ИИ</title><script src="https://tailwindcss.com"></script>
<style>.ai-pink{background:#FCE7F3;border:1px solid #EC4899;padding:2px 5px;border-radius:4px}.warn-orange{background:#FFEDD5;border:1px solid #F97316;padding:2px 5px;border-radius:4px}.clean-mode .ai-pink,.clean-mode .warn-orange{background:transparent!important;border:none!important;padding:0!important}@media print{.no-print{display:none!important}}</style></head>
<body class="bg-slate-50 text-slate-800"><div class="bg-slate-900 text-white px-6 py-3 flex justify-between no-print"><div class="flex items-center space-x-2"><span class="font-bold text-pink-400">СТРОЙ-ИИ</span>
<button onclick="sw(1)" class="lb bg-pink-600 px-3 py-1 rounded text-sm">1. ПТО и РД</button><button onclick="sw(2)" class="lb bg-slate-800 px-3 py-1 rounded text-sm">2. Экономика/Снабжение</button><button onclick="sw(3)" class="lb bg-slate-800 px-3 py-1 rounded text-sm">3. Договоры (+запрос)</button><button onclick="sw(4)" class="lb bg-slate-800 px-3 py-1 rounded text-sm text-slate-400">4. ОТ и ТБ</button><button onclick="sw(5)" class="lb bg-slate-800 px-3 py-1 rounded text-sm">5. Бухгалтерия</button></div><button onclick="alert('API ИИ готов к работе')" class="bg-slate-700 px-3 py-1 rounded text-xs">⚙ ИИ</button></div>
<div class="max-w-7xl mx-auto p-6"><div id="l1" class="lp"><div class="bg-white p-4 rounded border mb-4 flex justify-between items-center"><div><h2 class="font-bold" id="ot"></h2><p class="text-xs text-slate-500" id="os"></p></div><button onclick="addC()" class="bg-pink-600 text-white px-4 py-2 rounded text-sm">+ Доп. АОСР по запросу</button></div>
<div class="bg-white rounded border overflow-hidden"><table class="w-full text-sm text-left"><thead class="bg-slate-100 border-b text-xs uppercase"><tr><th class="p-3">№ АОСР</th><th class="p-3">Этаж / Оси</th><th class="p-3">Работы и норматив</th><th class="p-3">Объем / Даты</th><th class="p-3">Материалы и Паспорта</th><th class="p-3">Действия</th></tr></thead><tbody id="wt" class="divide-y"></tbody></table></div></div>
<div id="l2" class="lp hidden bg-white p-8 rounded border text-center font-bold">Уровень 2: Сметы (ЛСР), Трудозатраты (чел.-часы) и Закупки</div>
<div id="l3" class="lp hidden bg-white p-8 rounded border text-center font-bold">Уровень 3: Конструктор договоров (+ создание по запросу) и Закрытие</div>
<div id="l4" class="lp hidden bg-white p-8 rounded border text-center font-bold">Уровень 4: Охрана труда и Техника безопасности (ОТ и ТБ)</div>
<div id="l5" class="lp hidden bg-white p-8 rounded border text-center font-bold">Уровень 5: Бухгалтерия, УПД/КС, М-15/М-29 и 1С</div></div>
<div id="pm" class="fixed inset-0 bg-black/50 hidden flex items-center justify-center p-4"><div class="bg-white rounded-xl max-w-3xl w-full p-6 space-y-4"><div class="flex justify-between items-center border-b pb-3 no-print"><span class="font-bold">Предпросмотр и верификация</span><label class="text-xs"><input type="checkbox" id="bc" onchange="tb()"> Вывод без проверки</label><div class="space-x-2"><button onclick="cv()" class="bg-emerald-600 text-white px-3 py-1 rounded text-sm">✔ Проверено</button><button onclick="window.print()" class="bg-slate-800 text-white px-3 py-1 rounded text-sm">🖨 Печать</button><a id="dl" href="#" class="bg-blue-600 text-white px-3 py-1 rounded text-sm">⬇ Скачать</a><button onclick="document.getElementById('pm').classList.add('hidden')" class="px-2">✕</button></div></div><div id="pb" class="text-sm space-y-3"></div></div></div>
<script>let D=null,cid=null;async function ld(){D=await(await fetch('/api/data')).json();document.getElementById('ot').innerText=D.object.name+' ('+D.object.cipher+')';document.getElementById('os').innerText=D.object.customer+' | '+D.object.contractor;const t=document.getElementById('wt');t.innerHTML='';D.work_items.forEach(i=>{const c=i.verified?'':'ai-pink',dh=i.docs.length?`<span class="${c} text-xs">${i.docs.join(', ')}</span>`:`<span class="${i.verified?'':'warn-orange'} text-xs">Нет паспорта!</span>`;t.innerHTML+=`<tr><td class="p-3 font-bold">${i.aosr_num}</td><td class="p-3">${i.floor}<div class="text-xs text-slate-500">${i.axes}</div></td><td class="p-3">${i.name}<div class="text-xs text-blue-600">${i.norm}</div></td><td class="p-3"><span class="${c}">${i.volume} ${i.unit}</span><div class="text-xs text-slate-500">${i.start_date} — ${i.end_date}</div></td><td class="p-3">${i.material}<div class="mt-1">${dh}</div><button onclick="ad(${i.id})" class="text-xs text-blue-600 underline">+ Ввести паспорт</button></td><td class="p-3 space-y-1"><button onclick="sp(${i.id})" class="block w-full text-left text-xs bg-pink-50 text-pink-700 px-2 py-1 rounded border border-pink-200">⚡ Разбить по слоям</button><button onclick="op(${i.id},'aosr')" class="block w-full text-left text-xs bg-slate-100 px-2 py-1 rounded">📄 АОСР (.docx)</button><button onclick="op(${i.id},'dxf')" class="block w-full text-left text-xs bg-slate-100 px-2 py-1 rounded">📐 Схема (.dxf)</button></td></tr>`;});}
function sw(n){document.querySelectorAll('.lp').forEach(e=>e.classList.add('hidden'));document.getElementById('l'+n).classList.remove('hidden');document.querySelectorAll('.lb').forEach((b,k)=>b.className=(k+1===n)?'lb bg-pink-600 px-3 py-1 rounded text-sm':'lb bg-slate-800 px-3 py-1 rounded text-sm');}
async function sp(id){await fetch('/api/split_aosr/'+id,{method:'POST'});ld();}
async function addC(){const x=prompt('Опишите доп. работу по РД АР:');if(x){const f=new FormData();f.append('prompt_text',x);await fetch('/api/add_aosr_custom',{method:'POST',body:f});ld();}}
async function ad(id){const x=prompt('Номер и дата паспорта:');if(x){const f=new FormData();f.append('doc_text',x);await fetch('/api/add_doc/'+id,{method:'POST',body:f});ld();}}
function op(id,tp){cid=id;const i=D.work_items.find(x=>x.id===id),b=document.getElementById('pb');b.classList.remove('clean-mode');document.getElementById('bc').checked=false;const cp=i.verified?'':'ai-pink',cw=(i.verified||i.docs.length)?cp:'warn-orange';document.getElementById('dl').href=(tp==='aosr'?'/api/download_aosr/':'/api/download_dxf/')+id;b.innerHTML=tp==='aosr'?`<h3 class="font-bold text-center">АОСР № <span contenteditable="true" class="${cp}">${i.aosr_num}</span></h3><p><b>1. Работы:</b> <span contenteditable="true" class="${cp}">${i.name}</span> (${i.axes}, <span contenteditable="true" class="${cp}">${i.volume} ${i.unit}</span>)</p><p><b>2. Основание:</b> <span contenteditable="true" class="${cp}">${i.bedding}</span></p><p><b>3. Материал и паспорт:</b> <span contenteditable="true" class="${cp}">${i.material}</span> — <span contenteditable="true" class="${cw}">${i.docs.length?i.docs.join('; '):'ВПИСАТЬ ПАСПОРТ'}</span></p><p><b>4. Даты:</b> <span contenteditable="true" class="${cp}">${i.start_date} — ${i.end_date}</span> | <b>Норма:</b> ${i.norm}</p><p><b>5. Разрешается:</b> <span contenteditable="true" class="${cp}">${i.next_work}</span></p>`:`<h3 class="font-bold text-center">ИСПОЛНИТЕЛЬНАЯ СХЕМА (DWG/DXF)</h3><div class="border-2 border-emerald-600 p-6 text-center"><div class="font-bold">${i.name}</div><div class="mt-2">Отметка: <span contenteditable="true" class="${cp}">${i.elevation}</span> | Отклонение: <span contenteditable="true" class="${cp}">+3 мм</span></div><div class="mt-1">Подсыпка/основание: <span contenteditable="true" class="${cp}">${i.bedding}</span></div><div class="mt-3 border p-2 text-xs">Штамп ГОСТ: <span contenteditable="true" class="${cw}">Изм. 0 | Лист 1</span></div></div>`;document.getElementById('pm').classList.remove('hidden');}
function tb(){document.getElementById('pb').classList.toggle('clean-mode',document.getElementById('bc').checked);}
async function cv(){await fetch('/api/verify/'+cid,{method:'POST'});document.getElementById('pb').classList.add('clean-mode');ld();}
ld();</script></body></html>"""
