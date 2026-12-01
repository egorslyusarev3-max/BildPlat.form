let curPreviewType = 'aosr';
function op(id, tp) {
  cid = id; curPreviewType = tp;
  const i = D.work_items.find(x => x.id === id);
  const b = document.getElementById('pb');
  b.classList.remove('clean-mode');
  document.getElementById('bc').checked = false;
  const cp = i.verified ? '' : 'ai-pink';
  const cw = (i.verified || i.docs.length) ? cp : 'warn-orange';
  const dlBtn = document.getElementById('dl');
  dlBtn.href = (tp === 'aosr' ? '/api/download_aosr/' : '/api/download_dxf/') + id;
  dlBtn.style.opacity = i.verified ? '1' : '0.45';
  dlBtn.style.pointerEvents = i.verified ? 'auto' : 'none';
  dlBtn.innerText = i.verified ? '⬇ Сформировать финальный файл' : '🔒 Выпуск после проверки';
  const signs = D.signatories.map(s => `<div style="font-size:12px">• <b>${s.role}:</b> <span class="${cp}">${s.fio} (${s.order}, НРС: ${s.nrs || 'НЕТ НРС!'})</span></div>`).join('');
  if (tp === 'aosr') {
    b.innerHTML = `<div style="background:#fef3c7;border:1px solid #f59e0b;padding:8px 12px;border-radius:6px;font-size:12px;margin-bottom:10px" class="no-print">✏ Исправьте любые поля ниже, нажмите <b>«💾 Сохранить правки»</b>, затем <b>«✔ Проверено»</b>.</div>
      <h3 style="text-align:center;margin-top:0">${i.doc_type || 'АКТ'} № <input id="ed-num" value="${i.aosr_num}" class="${cp}" style="font-weight:bold;width:160px"></h3>
      <p><b>Объект:</b> ${D.object.name} (${D.object.address})</p>
      <div style="background:#f8fafc;border:1px solid #cbd5e1;padding:8px;border-radius:6px;margin-bottom:10px">${signs}</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:13px">
        <div style="grid-column:span 2"><b>1. Работы:</b><br><input id="ed-name" value="${i.name}" class="${cp}" style="width:100%"></div>
        <div><b>Оси / участок:</b><br><input id="ed-axes" value="${i.axes}" class="${cp}" style="width:100%"></div>
        <div><b>Отметка:</b><br><input id="ed-elev" value="${i.elevation}" class="${cp}" style="width:100%"></div>
        <div><b>Объем и ед.:</b><br><input id="ed-vol" type="number" step="0.1" value="${i.volume}" class="${cp}" style="width:80px"> <input id="ed-unit" value="${i.unit}" class="${cp}" style="width:60px"></div>
        <div><b>Даты:</b><br><input id="ed-sd" value="${i.start_date}" class="${cp}" style="width:105px"> — <input id="ed-ed" value="${i.end_date}" class="${cp}" style="width:105px"></div>
        <div style="grid-column:span 2"><b>2. Основание:</b><br><input id="ed-bed" value="${i.bedding}" class="${cp}" style="width:100%"></div>
        <div style="grid-column:span 2"><b>3. Материалы:</b><br><input id="ed-mat" value="${i.material}" class="${cp}" style="width:100%"></div>
        <div style="grid-column:span 2"><b>Документы качества:</b> <span class="${cw}">${i.docs.length ? i.docs.join('; ') : '⚠ Внесите данные в таблице'}</span></div>
        <div><b>4. Норматив:</b><br><input id="ed-norm" value="${i.norm}" class="${cp}" style="width:100%"></div>
        <div><b>5. Последующие работы:</b><br><input id="ed-next" value="${i.next_work}" class="${cp}" style="width:100%"></div>
      </div><div style="margin-top:12px;text-align:right" class="no-print"><button onclick="saveEdits()" class="btn btn-blue">💾 Сохранить правки</button></div>`;
  } else {
    b.innerHTML = `<h3 style="text-align:center;margin-top:0">ИСПОЛНИТЕЛЬНАЯ СХЕМА К ${i.aosr_num}</h3>
      <div style="border:2px solid #059669;padding:18px;background:#f8fafc;border-radius:8px">
        <div style="font-weight:bold;text-align:center;margin-bottom:10px">${i.name}</div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:13px">
          <div><b>Оси:</b><br><input id="ed-axes" value="${i.axes}" class="${cp}" style="width:100%"></div>
          <div><b>Отметка:</b><br><input id="ed-elev" value="${i.elevation}" class="${cp}" style="width:100%"></div>
          <div><b>Отклонения:</b><br><input id="ed-dev" value="${i.deviation || '+3 мм (допуск 10 мм)'}" class="${cp}" style="width:100%"></div>
          <div><b>Основание:</b><br><input id="ed-bed" value="${i.bedding}" class="${cp}" style="width:100%"></div>
        </div>
        <div style="margin-top:12px;border:1px solid #64748b;padding:8px;background:#fff;font-size:12px"><b>Штамп ГОСТ:</b> ${D.object.name}</div>
      </div><div style="margin-top:12px;text-align:right" class="no-print"><button onclick="saveEdits()" class="btn btn-blue">💾 Сохранить правки схемы</button></div>`;
  }
  document.getElementById('pm').classList.remove('hidden');
}
async function saveEdits() {
  const i = D.work_items.find(x => x.id === cid);
  const payload = {
    aosr_num: document.getElementById('ed-num') ? document.getElementById('ed-num').value : i.aosr_num,
    name: document.getElementById('ed-name') ? document.getElementById('ed-name').value : i.name,
    axes: document.getElementById('ed-axes') ? document.getElementById('ed-axes').value : i.axes,
    elevation: document.getElementById('ed-elev') ? document.getElementById('ed-elev').value : i.elevation,
    bedding: document.getElementById('ed-bed') ? document.getElementById('ed-bed').value : i.bedding,
    volume: document.getElementById('ed-vol') ? parseFloat(document.getElementById('ed-vol').value) : i.volume,
    unit: document.getElementById('ed-unit') ? document.getElementById('ed-unit').value : i.unit,
    material: document.getElementById('ed-mat') ? document.getElementById('ed-mat').value : i.material,
    norm: document.getElementById('ed-norm') ? document.getElementById('ed-norm').value : i.norm,
    next_work: document.getElementById('ed-next') ? document.getElementById('ed-next').value : i.next_work,
    start_date: document.getElementById('ed-sd') ? document.getElementById('ed-sd').value : i.start_date,
    end_date: document.getElementById('ed-ed') ? document.getElementById('ed-ed').value : i.end_date,
    deviation: document.getElementById('ed-dev') ? document.getElementById('ed-dev').value : (i.deviation || '+3 мм')
  };
  await fetch('/api/update_item/' + cid, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  await ld(); alert('✅ Правки сохранены!');
}
function tb() {
  const bypass = document.getElementById('bc').checked;
  document.getElementById('pb').classList.toggle('clean-mode', bypass);
  const dlBtn = document.getElementById('dl');
  if (bypass) { dlBtn.style.opacity = '1'; dlBtn.style.pointerEvents = 'auto'; dlBtn.innerText = '⬇ Сформировать без проверки'; }
}
async function cv() {
  if (document.getElementById('ed-axes')) await saveEdits();
  await fetch('/api/verify/' + cid, { method: 'POST' });
  document.getElementById('pb').classList.add('clean-mode');
  const dlBtn = document.getElementById('dl');
  dlBtn.style.opacity = '1'; dlBtn.style.pointerEvents = 'auto'; dlBtn.innerText = '⬇ Сформировать финальный файл';
  await ld();
}
