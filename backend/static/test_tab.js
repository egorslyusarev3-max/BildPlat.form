document.addEventListener("DOMContentLoaded", () => {
  const tabs = document.querySelector(".tabs");
  if (tabs) {
    const btn = document.createElement("button");
    btn.className = "lb"; btn.style.borderColor = "#10b981"; btn.innerText = "🧪 Тест";
    btn.onclick = () => sw(6); tabs.appendChild(btn);
  }
  const cont = document.querySelector(".container");
  if (cont) {
    const pane = document.createElement("div");
    pane.id = "l6"; pane.className = "lp hidden";
    pane.innerHTML = `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
          <div><h2 style="margin:0 0 4px 0;font-size:18px">🧪 Тест: Анализ РД + Пример (Excel/Word/PDF) → Перечень → АОСР</h2>
          <div style="font-size:13px;color:#475569">1) Загрузите пример и альбом РД → 2) Сформируйте и поправьте перечень → 3) Выпустите АОСР по итоговому перечню.</div></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <select id="test-sec" style="padding:7px;border-radius:6px;border:1px solid #94a3b8;font-weight:700;font-size:12px"><option value="АР">АР</option><option value="КЖ">КЖ</option><option value="ОВ">ОВ</option><option value="ВК">ВК</option><option value="НВК">НВК</option></select>
            <label class="btn btn-light" style="border-color:#db2777;color:#be185d">📎 1. Пример (Excel/Word/PDF) <input type="file" accept=".pdf,.docx,.xlsx,.xls,.xlsm" class="hidden" onchange="uploadTestExample(this)"></label>
            <label class="btn btn-blue">⬆ 2. Альбом РД <input type="file" accept=".pdf,.dwg,.dxf" class="hidden" onchange="uploadTestAlbumOnly(this)"></label>
            <button onclick="runBuildPerechen()" class="btn btn-pink">🔍 3. Сформировать перечень</button>
            <button onclick="clearTestSandbox()" class="btn btn-light">🗑 Очистить</button>
          </div>
        </div>
        <div id="test-status-cards" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px"></div>
        <div id="test-prog-box"></div>
      </div>
      <div class="card" style="padding:0;overflow:hidden">
        <div style="padding:12px 16px;background:#f8fafc;border-bottom:1px solid #cbd5e1;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <div><b>Итоговый перечень АОСР (редактируемо)</b> <span id="test-count" style="font-size:12px;font-weight:700;color:#db2777;margin-left:8px">Позиций: 0</span></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button onclick="addTestRowManual()" class="btn btn-light" style="font-size:12px">+ Строка</button>
            <a href="/api/test/export" class="btn btn-green" style="font-size:12px">📊 Перечень (.xlsx)</a>
            <button onclick="buildAosrFromFinalList()" class="btn btn-dark" style="font-size:12px">⚡ 4. Сформировать АОСР исходя из итогового перечня</button>
          </div>
        </div>
        <table><thead><tr><th style="width:120px">№ АОСР</th><th>Наименование работ</th><th style="width:150px">Оси</th><th style="width:170px">Норматив</th><th style="width:180px">Материалы</th><th style="width:45px"></th></tr></thead>
        <tbody id="test-aosr-body"></tbody></table>
      </div>`;
    cont.appendChild(pane); loadTestTab();
  }
});
let currentTestItems = [];
async function loadTestTab() {
  const res = await fetch('/api/test/data'); if (!res.ok) return;
  const td = await res.json(); currentTestItems = td.aosr_list || [];
  const sc = document.getElementById('test-status-cards');
  sc.innerHTML = (td.example ? `<div style="background:#fdf2f8;border:1px solid #f472b6;padding:8px;border-radius:6px;font-size:12px">📎 <b>Пример:</b> ${td.example.filename} (считано ${td.example.chars || 0} симв.)</div>` : `<div style="background:#f8fafc;border:1px solid #cbd5e1;padding:8px;border-radius:6px;font-size:12px">📎 Пример не загружен (форма Приказа № 344/пр)</div>`) +
                 (td.current_album ? `<div style="background:#eff6ff;border:1px solid #60a5fa;padding:8px;border-radius:6px;font-size:12px">📁 <b>Альбом РД:</b> ${td.current_album.filename} (${td.current_album.chars || 0} симв.)</div>` : `<div style="background:#fff7ed;border:1px solid #fdba74;padding:8px;border-radius:6px;font-size:12px">📁 Альбом РД не загружен</div>`);
  renderTestRows();
}
function renderTestRows() {
  document.getElementById('test-count').innerText = 'Позиций: ' + currentTestItems.length;
  const tb = document.getElementById('test-aosr-body');
  if (!currentTestItems.length) { tb.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#64748b;padding:24px">Загрузите пример (при желании) и альбом РД, затем нажмите «🔍 3. Сформировать перечень».</td></tr>'; return; }
  tb.innerHTML = currentTestItems.map((x, i) => `<tr><td><input value="${x.num}" onchange="currentTestItems[${i}].num=this.value" style="width:100%;font-weight:700;padding:4px"></td><td><textarea rows="2" onchange="currentTestItems[${i}].name=this.value" class="ai-pink" style="width:100%">${x.name}</textarea></td><td><input value="${x.axes}" onchange="currentTestItems[${i}].axes=this.value" style="width:100%;padding:4px"></td><td><input value="${x.norm}" onchange="currentTestItems[${i}].norm=this.value" style="width:100%;padding:4px"></td><td><input value="${x.material}" onchange="currentTestItems[${i}].material=this.value" style="width:100%;padding:4px"></td><td><button onclick="currentTestItems.splice(${i},1);renderTestRows()" class="btn btn-light" style="padding:4px 8px;color:#dc2626">✕</button></td></tr>`).join('');
}
function addTestRowManual() { const s = document.getElementById('test-sec').value; const n = currentTestItems.length + 1; currentTestItems.push({ id: n, num: `АОСР-${s}-${String(n).padStart(2,'0')}`, section: s, name: 'Новая позиция работ', axes: 'По РД', norm: 'СП 71.13330', material: 'По спецификации', next_work: 'Далее по РД' }); renderTestRows(); }
async function uploadChunkedHelper(fileObj, folder, fill, txt) {
  const cs = 512 * 1024; const tc = Math.max(1, Math.ceil(fileObj.size / cs)); const uid = 't_' + Date.now(); const sec = document.getElementById('test-sec').value;
  for (let i = 0; i < tc; i++) {
    const sl = fileObj.slice(i * cs, Math.min(fileObj.size, (i + 1) * cs));
    const b64 = await new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(sl); });
    const isLast = (i === tc - 1);
    const resp = await fetch('/api/upload_chunk', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ upload_id: uid, filename: fileObj.name, folder: folder, section: sec, doc_meta: fileObj.name, chunk_b64: b64, is_last: isLast }) });
    if (!resp.ok) return false;
    const pct = isLast ? 95 : Math.min(94, Math.round(((i + 1) / tc) * 95)); fill.style.width = pct + '%'; txt.innerText = 'Загрузка «' + fileObj.name + '»: ' + pct + '%';
  }
  return true;
}
function initProgBar() { document.getElementById('test-prog-box').innerHTML = '<div style="width:100%;background:#e2e8f0;border-radius:6px;overflow:hidden;height:22px;border:1px solid #94a3b8;position:relative;"><div id="tp-fill" style="height:100%;width:5%;background:#2563eb;transition:width 0.2s;"></div><span id="tp-txt" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:700;color:#0f172a;">5%</span></div>'; return [document.getElementById('tp-fill'), document.getElementById('tp-txt')]; }
async function uploadTestExample(inp) { const f = inp.files.item(0); if (!f) return; const [fl, tx] = initProgBar(); if (!await uploadChunkedHelper(f, 'test_example', fl, tx)) return; const fd = new FormData(); fd.append('filename', f.name); await fetch('/api/test/set_example', { method: 'POST', body: fd }); inp.value=''; fl.style.width='100%'; fl.style.background='#059669'; tx.style.color='#fff'; tx.innerText='✔ Пример «'+f.name+'» загружен!'; loadTestTab(); }
async function uploadTestAlbumOnly(inp) { const f = inp.files.item(0); if (!f) return; const [fl, tx] = initProgBar(); if (!await uploadChunkedHelper(f, 'test', fl, tx)) return; const fd = new FormData(); fd.append('filename', f.name); fd.append('section', document.getElementById('test-sec').value); await fetch('/api/test/register_album', { method: 'POST', body: fd }); inp.value=''; fl.style.width='100%'; fl.style.background='#059669'; tx.style.color='#fff'; tx.innerText='✔ Альбом «'+f.name+'» загружен! Нажмите «🔍 3. Сформировать перечень».'; loadTestTab(); }
async function runBuildPerechen() {
  const [fl, tx] = initProgBar(); fl.style.width='50%'; tx.innerText='⏳ Анализ альбома РД с учетом примера...';
  const fd = new FormData(); fd.append('section', document.getElementById('test-sec').value);
  const resp = await fetch('/api/test/build_list', { method: 'POST', body: fd });
  if (!resp.ok) { fl.style.background='#ef4444'; tx.style.color='#fff'; tx.innerText='Ошибка сервера: ' + resp.status; return; }
  const r = await resp.json();
  if (!r.ok) { fl.style.background='#ef4444'; tx.style.color='#fff'; tx.innerText=r.msg || 'Сначала загрузите альбом РД!'; return; }
  fl.style.width='100%'; fl.style.background='#059669'; tx.style.color='#fff'; tx.innerText='✔ Готово ('+r.count+' поз.) | '+r.engine; loadTestTab();
}
async function buildAosrFromFinalList() { if (!currentTestItems.length) { alert('Перечень пуст!'); return; } await fetch('/api/test/save_final_list', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: currentTestItems }) }); window.location.href = '/api/test/generate_aosr_zip'; }
async function clearTestSandbox() { await fetch('/api/test/clear', { method: 'POST' }); document.getElementById('test-prog-box').innerHTML=''; loadTestTab(); }
