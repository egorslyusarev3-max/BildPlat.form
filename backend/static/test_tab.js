document.addEventListener("DOMContentLoaded", () => {
  const tabs = document.querySelector(".tabs");
  if (tabs) {
    const btn = document.createElement("button");
    btn.className = "lb"; btn.style.borderColor = "#10b981"; btn.innerText = "🧪 Тест (ИИ-диалог)";
    btn.onclick = () => sw(6); tabs.appendChild(btn);
  }
  const cont = document.querySelector(".container");
  if (cont) {
    const pane = document.createElement("div");
    pane.id = "l6"; pane.className = "lp hidden";
    pane.innerHTML = `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px">
          <b>🧪 Тест: Загрузил → Проверил галочки → Посмотрел предпросмотр → Поставил правку ИИ</b>
          <button onclick="clearTestSandbox()" class="btn btn-light" style="font-size:11.5px;padding:5px 10px">🗑 Сбросить</button>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px">
          <div style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;padding:10px">
            <label style="display:flex;align-items:center;gap:6px;font-weight:800;font-size:12.5px;margin-bottom:8px;color:#0f172a">
              <input type="checkbox" id="chk-ex-loaded" disabled style="width:16px;height:16px">
              <span id="txt-ex-loaded">Пример не подгружен</span>
            </label>
            <label class="btn btn-light" style="border-color:#db2777;color:#be185d;font-size:12px">📎 1. Загрузить пример (Excel / Word / PDF) <input type="file" accept=".pdf,.docx,.xlsx,.xls" class="hidden" onchange="uploadTestFileOnly('example', this)"></label>
          </div>

          <div style="background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;padding:10px">
            <label style="display:flex;align-items:center;gap:6px;font-weight:800;font-size:12.5px;margin-bottom:8px;color:#0f172a">
              <input type="checkbox" id="chk-alb-loaded" disabled style="width:16px;height:16px">
              <span id="txt-alb-loaded">Альбом РД не подгружен</span>
            </label>
            <label class="btn btn-blue" style="font-size:12px">⬆ 2. Загрузить альбом РД (PDF / DWG / DXF) <input type="file" accept=".pdf,.dwg,.dxf" class="hidden" onchange="uploadTestFileOnly('album', this)"></label>
          </div>
        </div>

        <!-- ШКАЛА 1: ПРОГРЕСС ЗАГРУЗКИ ФАЙЛОВ -->
        <div id="upload-scale-wrap" style="margin-bottom:8px"></div>

        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px">
          <input id="test-question" value="Сформируй перечень АОСР по альбому согласно образцу" style="flex:1;min-width:240px;padding:8px 10px;border-radius:6px;border:1px solid #94a3b8;font-size:13px">
          <button onclick="runTargetedAnalysis()" class="btn btn-pink" style="padding:8px 16px">🔍 3. Запустить анализ и открыть предпросмотр</button>
        </div>

        <!-- ШКАЛА 2: ПРОГРЕСС АНАЛИЗА ДАННЫХ -->
        <div id="analyze-scale-wrap"></div>
      </div>

      <div id="test-preview-card" class="card hidden" style="border:2px solid #3b82f6">
        <div style="background:#eff6ff;border:1px solid #93c5fd;padding:10px;border-radius:8px;margin-bottom:12px">
          <div style="font-weight:800;font-size:12.5px;color:#1e3a8a;margin-bottom:6px">💬 Поставить задачу ИИ прямо на платформе (что нужно исправить в результате):</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <input id="ai-fix-input" placeholder="Например: Объедини воздуховоды по классам герметичности А и В, добавь листы 28-55 и протокол испытаний..." style="flex:1;min-width:260px;padding:8px 10px;border-radius:6px;border:1px solid #2563eb;font-size:13px">
            <button onclick="applyAiRefine()" class="btn btn-blue">✨ Исправить через ИИ</button>
          </div>
          <div id="ai-fix-status" style="font-size:12px;font-weight:700;color:#059669;margin-top:6px"></div>
        </div>

        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
          <div><b>👁 Предпросмотр результата</b> <span id="test-count" style="font-size:12px;font-weight:700;color:#db2777;margin-left:6px"></span></div>
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button onclick="showActCardPreview(0)" class="btn btn-light" style="font-size:11.5px;padding:5px 10px">📄 Вид бланка АОСР</button>
            <button onclick="doExportAction('list_xlsx')" class="btn btn-green" style="font-size:11.5px;padding:5px 10px">📊 Скачать Excel</button>
            <button onclick="doExportAction('aosr_zip')" class="btn btn-dark" style="font-size:11.5px;padding:5px 10px">⚡ Скачать АОСР (.zip)</button>
          </div>
        </div>

        <div id="aosr-sheet-preview" class="hidden" style="background:#f8fafc;border:1px solid #94a3b8;padding:12px;border-radius:8px;margin-bottom:12px;font-size:12.5px"></div>

        <table>
          <thead><tr><th style="width:130px">№ Акта</th><th>Наименование скрытых работ (результат ИИ)</th><th style="width:170px">Листы РД / Оси</th><th style="width:180px">Материалы и схемы</th><th style="width:170px">Последующие работы</th></tr></thead>
          <tbody id="test-aosr-body"></tbody>
        </table>
      </div>`;
    cont.appendChild(pane);
    loadTestTab();
  }
});
let currentTestItems = [];

async function loadTestTab() {
  const res = await fetch('/api/test/data');
  if (!res.ok) return;
  const td = await res.json();
  currentTestItems = td.aosr_list || [];

  const chkEx = document.getElementById('chk-ex-loaded');
  const txtEx = document.getElementById('txt-ex-loaded');
  chkEx.checked = !!td.example_file;
  txtEx.innerHTML = td.example_file ? `✅ Пример подгружен для анализа: <span style="color:#059669">${td.example_file}</span>` : 'Пример (образец) не подгружен';

  const chkAlb = document.getElementById('chk-alb-loaded');
  const txtAlb = document.getElementById('txt-alb-loaded');
  chkAlb.checked = !!td.album_file;
  txtAlb.innerHTML = td.album_file ? `✅ Альбом РД подгружен для анализа: <span style="color:#059669">${td.album_file}</span>` : 'Альбом РД не подгружен';

  if (currentTestItems.length) {
    document.getElementById('test-preview-card').classList.remove('hidden');
    renderTestRows();
  } else {
    document.getElementById('test-preview-card').classList.add('hidden');
  }
}

function renderTestRows() {
  document.getElementById('test-count').innerText = '(Позиций: ' + currentTestItems.length + ')';
  document.getElementById('test-aosr-body').innerHTML = currentTestItems.map((x, i) => `
    <tr onclick="showActCardPreview(${i})" style="cursor:pointer" title="Кликните для предпросмотра бланка акта">
      <td><b>${x.num}</b></td>
      <td><span class="ai-pink">${x.name}</span></td>
      <td>${x.axes}</td>
      <td>${x.material}</td>
      <td>${x.next_work || ''}</td>
    </tr>`).join('');
}

function showActCardPreview(idx) {
  const x = currentTestItems[idx];
  if (!x) return;
  const box = document.getElementById('aosr-sheet-preview');
  box.classList.remove('hidden');
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;margin-bottom:6px">
      <b>📄 ПРЕДПРОСМОТР БЛАНКА: ${x.num} (от ${x.date_str || '04.08.2026'})</b>
      <button onclick="document.getElementById('aosr-sheet-preview').classList.add('hidden')" class="btn btn-light" style="padding:2px 8px;font-size:11px">Скрыть</button>
    </div>
    <div><b>1. Предъявлены работы:</b> ${x.name}</div>
    <div><b>2. Проектная документация:</b> ${x.axes}</div>
    <div><b>3. Применены материалы:</b> ${x.material}</div>
    <div><b>4. Документы соответствия:</b> ${x.docs_confirm || 'Исполнительная схема, журнал работ'}</div>
    <div><b>7. Последующие работы:</b> ${x.next_work || 'По РД'}</div>`;
}

function makeScale(containerId, colorGrad) {
  const box = document.getElementById(containerId);
  box.innerHTML = `<div style="width:100%;background:#e2e8f0;border-radius:6px;overflow:hidden;height:20px;border:1px solid #94a3b8;position:relative;"><div class="sc-fill" style="height:100%;width:5%;background:${colorGrad};transition:width 0.25s;"></div><span class="sc-txt" style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:#0f172a;">5%</span></div>`;
  return [box.querySelector('.sc-fill'), box.querySelector('.sc-txt')];
}

async function uploadTestFileOnly(kind, inp) {
  const f = inp.files.item(0);
  if (!f) return;
  const [fl, tx] = makeScale('upload-scale-wrap', 'linear-gradient(90deg,#3b82f6,#2563eb)');
  const cs = 512 * 1024;
  const tc = Math.max(1, Math.ceil(f.size / cs));
  const uid = 't_' + Date.now();
  for (let i = 0; i < tc; i++) {
    const sl = f.slice(i * cs, Math.min(f.size, (i + 1) * cs));
    const b64 = await new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(sl); });
    const isLast = (i === tc - 1);
    const resp = await fetch('/api/upload_chunk', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ upload_id: uid, filename: f.name, folder: 'test_' + kind, section: 'ОВ', doc_meta: f.name, chunk_b64: b64, is_last: isLast }) });
    if (!resp.ok) { fl.style.background = '#ef4444'; tx.style.color = '#fff'; tx.innerText = 'Ошибка загрузки: ' + resp.status; return; }
    const pct = isLast ? 95 : Math.min(94, Math.round(((i + 1) / tc) * 95));
    fl.style.width = pct + '%'; tx.innerText = 'Шкала загрузки «' + f.name + '»: ' + pct + '%';
  }
  const fd = new FormData(); fd.append('kind', kind); fd.append('filename', f.name);
  await fetch('/api/test/mark_uploaded', { method: 'POST', body: fd });
  inp.value = ''; fl.style.width = '100%'; fl.style.background = '#059669'; tx.style.color = '#fff';
  tx.innerText = '✔ Загрузка завершена (100%): ' + f.name;
  loadTestTab();
}

async function runTargetedAnalysis() {
  const q = document.getElementById('test-question').value.trim() || 'Сформируй перечень АОСР по альбому согласно образцу';
  const [fl, tx] = makeScale('analyze-scale-wrap', 'linear-gradient(90deg,#8b5cf6,#db2777)');
  let pct = 15;
  fl.style.width = pct + '%';
  tx.innerText = 'Шкала анализа данных и образца: ' + pct + '%';
  const timer = setInterval(() => {
    if (pct < 88) { pct += 12; fl.style.width = pct + '%'; tx.innerText = 'Шкала анализа чертежей и сопоставления с образцом: ' + pct + '%'; }
  }, 400);

  const fd = new FormData(); fd.append('section', 'ОВ'); fd.append('target_doc', 'Перечень АОСР'); fd.append('user_question', q);
  const resp = await fetch('/api/test/analyze_by_task', { method: 'POST', body: fd });
  clearInterval(timer);
  if (!resp.ok) { fl.style.background = '#ef4444'; tx.style.color = '#fff'; tx.innerText = 'Ошибка сервера: ' + resp.status; return; }
  const r = await resp.json();
  if (!r.ok) { fl.style.background = '#ef4444'; tx.style.color = '#fff'; tx.innerText = r.msg; return; }

  fl.style.width = '100%'; fl.style.background = '#059669'; tx.style.color = '#fff';
  tx.innerText = '✔ Анализ данных завершен (100%): ' + r.msg;
  await loadTestTab();
  showActCardPreview(0);
}

async function applyAiRefine() {
  const instr = document.getElementById('ai-fix-input').value.trim();
  if (!instr) return;
  const st = document.getElementById('ai-fix-status');
  st.style.color = '#1d4ed8'; st.innerText = '⏳ ИИ вносит правки в предпросмотр...';
  const resp = await fetch('/api/test/ai_refine', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction: instr, items: currentTestItems })
  });
  const r = await resp.json();
  if (r.ok) {
    currentTestItems = r.items;
    document.getElementById('ai-fix-input').value = '';
    st.style.color = '#059669'; st.innerText = r.msg;
    renderTestRows();
    showActCardPreview(0);
  } else {
    st.style.color = '#dc2626'; st.innerText = r.msg;
  }
}

async function doExportAction(mode) {
  await fetch('/api/test/save_final_list', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: currentTestItems }) });
  window.location.href = (mode === 'list_xlsx') ? '/api/test/export' : '/api/test/generate_aosr_zip';
}

async function clearTestSandbox() {
  await fetch('/api/test/clear', { method: 'POST' });
  document.getElementById('upload-scale-wrap').innerHTML = '';
  document.getElementById('analyze-scale-wrap').innerHTML = '';
  document.getElementById('aosr-sheet-preview').classList.add('hidden');
  loadTestTab();
}
