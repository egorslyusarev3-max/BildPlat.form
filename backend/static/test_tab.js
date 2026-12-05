document.addEventListener("DOMContentLoaded", () => {
  const tabs = document.querySelector(".tabs");
  if (tabs) {
    const b = document.createElement("button"); b.className = "lb"; b.style.borderColor = "#10b981";
    b.innerText = "🧪 ИИ-Инженер ПТО"; b.onclick = () => sw(6); tabs.appendChild(b);
  }
  const cont = document.querySelector(".container");
  if (!cont) return;
  const p = document.createElement("div"); p.id = "l6"; p.className = "lp hidden";
  p.innerHTML = `<div class="card"><div style="display:flex;justify-content:space-between;margin-bottom:8px"><b>🧠 ИИ-Инженер ПТО</b><button onclick="clearTestSandbox()" class="btn btn-light" style="font-size:11px">🗑 Очистить</button></div><div style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><div id="card-alb" style="border:1px dashed #94a3b8;padding:8px;border-radius:6px"><div id="st-alb" style="font-size:12px">⚪ РД не загружена</div><input type="file" id="inp-alb" multiple class="hidden" onchange="upFile('album',this)"><button onclick="document.getElementById('inp-alb').click()" class="btn btn-blue" style="font-size:11px;margin-top:4px">⬆ Загрузить РД</button></div><div id="card-ex" style="border:1px dashed #94a3b8;padding:8px;border-radius:6px"><div id="st-ex" style="font-size:12px">⚪ Образец: автовыбор РФ (344/пр)</div><input type="file" id="inp-ex" multiple class="hidden" onchange="upFile('example',this)"><button onclick="document.getElementById('inp-ex').click()" class="btn btn-light" style="font-size:11px;margin-top:4px">📎 Загрузить образец</button></div></div><div id="up-bar" style="margin-top:6px"></div></div><div style="display:grid;grid-template-columns:480px 1fr;gap:12px"><div class="card" style="display:flex;flex-direction:column;height:520px;border:2px solid #2563eb"><div style="display:flex;justify-content:space-between;padding-bottom:6px;border-bottom:1px solid #cbd5e1"><b>💬 Диалог с ИИ</b><button onclick="quickTask('очистить историю')" class="btn btn-light" style="font-size:11px">🧹 Очистить чат</button></div><div id="proc-bar" style="margin:6px 0"></div><div id="chat-box" style="flex:1;overflow-y:auto;font-size:12px;display:flex;flex-direction:column;gap:6px"></div><div style="display:flex;gap:4px;flex-wrap:wrap;margin:6px 0"><button onclick="quickTask('Сформируй перечень по видам работ')" class="btn btn-light" style="font-size:10px">📋 По видам</button><button onclick="quickTask('Сформируй реестр АОСР')" class="btn btn-light" style="font-size:10px">📑 Реестр АОСР</button><button onclick="quickTask('Сгенерируй сами акты АОСР')" class="btn btn-light" style="font-size:10px">⚡ Акты АОСР</button></div><div style="display:flex;gap:6px"><input id="chat-inp" onkeydown="if(event.key==='Enter')sendTask()" placeholder="Задача или вопрос..." style="flex:1;padding:6px;border:1px solid #2563eb;border-radius:4px"><button onclick="sendTask()" class="btn btn-blue">➤</button></div></div><div class="card" style="padding:0;overflow:hidden"><div style="padding:10px;background:#f8fafc;border-bottom:1px solid #cbd5e1;display:flex;justify-content:space-between"><b>Итоговая таблица <span id="res-cnt"></span></b><div><button onclick="dlBlob('/api/test/export','Itog.xlsx')" class="btn btn-green" style="font-size:11px">📊 Скачать .xlsx</button> <button onclick="dlBlob('/api/test/generate_aosr_zip','Akty.zip')" class="btn btn-dark" style="font-size:11px">⚡ Акты .zip</button></div></div><table><thead><tr><th>№</th><th>Работы</th><th>Листы/Объем</th><th>Материалы</th></tr></thead><tbody id="res-tb"></tbody></table></div></div>`;
  cont.appendChild(p); loadTest();
});
let curItems = [];
async function loadTest() {
  const r = await fetch('/api/test/data'); if (!r.ok) return; const d = await r.json(); curItems = d.aosr_list || [];
  document.getElementById('st-alb').innerHTML = (d.album_meta||[]).map(m => '✅ ' + m.name + ' (' + m.info + ')').join('<br>') || '⚪ РД не загружена';
  document.getElementById('st-ex').innerHTML = (d.example_meta||[]).map(m => '✅ ' + m.name + ' (' + m.info + ')').join('<br>') || '⚪ Образец: автовыбор РФ (344/пр)';
  document.getElementById('res-cnt').innerText = curItems.length ? '(' + curItems.length + ')' : '';
  document.getElementById('res-tb').innerHTML = curItems.map(x => `<tr><td><b>${x.num||''}</b></td><td>${x.name||''}</td><td>${x.axes||''} <b>${x.volume||''} ${x.unit||''}</b></td><td>${x.material||''}</td></tr>`).join('') || '<tr><td colspan="4" style="padding:20px;text-align:center;color:#64748b">Загрузите файлы и поставьте задачу</td></tr>';
  const cb = document.getElementById('chat-box');
  cb.innerHTML = (d.chat||[]).map((m, i) => `<div style="padding:6px 8px;border-radius:6px;background:${m.role==='user'?'#2563eb':'#f1f5f9'};color:${m.role==='user'?'#fff':'#0f172a'};align-self:${m.role==='user'?'flex-end':'flex-start'};max-width:95%;white-space:pre-line">${m.text}</div>`).join('');
  cb.scrollTop = cb.scrollHeight;
}
async function upFile(kind, inp) {
  for (const f of Array.from(inp.files)) {
    const cs = 512*1024, tc = Math.max(1, Math.ceil(f.size/cs)), uid = 'u_'+Date.now();
    for (let i=0; i<tc; i++) {
      const b64 = await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.readAsDataURL(f.slice(i*cs, (i+1)*cs)); });
      await fetch('/api/upload_chunk', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({upload_id:uid, filename:f.name, folder:'test_'+kind, section:'РД', doc_meta:f.name, chunk_b64:b64, is_last:i===tc-1}) });
      document.getElementById('up-bar').innerText = 'Загрузка ' + f.name + ': ' + Math.round(((i+1)/tc)*100) + '%';
    }
    const fd = new FormData(); fd.append('kind', kind); fd.append('filename', f.name);
    await fetch('/api/test/mark_uploaded', { method:'POST', body:fd });
  }
  inp.value = ''; document.getElementById('up-bar').innerText = '✔ Загружено'; loadTest();
}
function quickTask(t) { document.getElementById('chat-inp').value = t; sendTask(); }
async function sendTask() {
  const inp = document.getElementById('chat-inp'), txt = inp.value.trim(); if (!txt) return; inp.value = '';
  const tmr = setInterval(async () => { try { const p = await (await fetch('/api/test/progress')).json(); document.getElementById('proc-bar').innerText = (p.label||'Обработка...') + ' (' + (p.pct||10) + '%)'; } catch(e){} }, 1500);
  const r = await (await fetch('/api/test/free_task', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({message:txt, items:curItems}) })).json();
  clearInterval(tmr); document.getElementById('proc-bar').innerText = r.ok ? '✔ Готово (100%)' : 'Ошибка'; loadTest();
}
async function dlBlob(u, fn) {
  await fetch('/api/test/save_final_list', { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({items:curItems}) });
  const a = document.createElement('a'); a.href = URL.createObjectURL(await (await fetch(u)).blob()); a.download = fn; a.click();
}
async function clearTestSandbox() { await fetch('/api/test/clear', { method:'POST' }); loadTest(); }
