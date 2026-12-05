document.addEventListener("DOMContentLoaded", () => {
  const l2 = document.getElementById("l2");
  if (!l2) return;
  l2.className = "lp hidden";
  l2.innerHTML = `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
        <div>
          <h2 style="margin:0 0 4px 0;font-size:18px">💰 Уровень 2: Экономика (ЛСР), Трудозатраты и Снабжение Камчатки</h2>
          <div style="font-size:13px;color:#475569">Выборка смет с материалами или на давальческом сырье, расчет чел.-часов и бригад, логистика доставки в Петропавловск-Камчатский.</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
          <select id="ec-mode" onchange="recalcEcon()" style="padding:7px;border-radius:6px;border:1px solid #94a3b8;font-weight:700;font-size:12px">
            <option value="with_mat">С материалами подрядчика</option>
            <option value="no_mat">Без материалов (давальческое сырье)</option>
          </select>
          <label style="font-size:12px;font-weight:700">Коэф.: <input id="ec-coeff" type="number" step="0.01" value="0.92" onchange="recalcEcon()" style="width:65px;padding:6px;border-radius:6px;border:1px solid #94a3b8"></label>
          <button type="button" onclick="blobDownloadEcon()" class="btn btn-green" style="font-size:12px">📊 Выгрузить ЛСР (.xlsx)</button>
        </div>
      </div>

      <div id="ec-kpi" style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:12px"></div>
    </div>

    <div class="card" style="padding:0;overflow:hidden;margin-bottom:16px">
      <div style="padding:10px 16px;background:#f8fafc;border-bottom:1px solid #cbd5e1"><b>1. Сметный расчет (ЛСР) и расчет трудозатрат / бригад по объемам РД</b></div>
      <table>
        <thead><tr><th>Шифр ГЭСН</th><th>Наименование работ</th><th>Объем</th><th>Работы, ₽</th><th>Материалы, ₽</th><th>Итого с коэф., ₽</th><th>Трудозатраты / Техника</th><th>Рекомендуемая бригада</th></tr></thead>
        <tbody id="ec-lsr-body"></tbody>
      </table>
    </div>

    <div class="card" style="padding:0;overflow:hidden">
      <div style="padding:10px 16px;background:#f8fafc;border-bottom:1px solid #cbd5e1"><b>2. Снабжение и калькулятор логистики доставки (РФ → Петропавловск-Камчатский)</b></div>
      <table>
        <thead><tr><th>Материал / Оборудование</th><th>Кол-во</th><th>Поставщик (КП)</th><th>Цена закупки, ₽</th><th>Маршрут доставки на Камчатку</th><th>Фрахт/ед., ₽</th><th>Итого на объекте, ₽</th></tr></thead>
        <tbody id="ec-sup-body"></tbody>
      </table>
    </div>`;
  loadEconTab();
});

async function loadEconTab() {
  const r = await fetch('/api/econ/data');
  if (!r.ok) return;
  const d = await r.json();
  document.getElementById('ec-mode').value = d.mode;
  document.getElementById('ec-coeff').value = d.coeff;

  let totMoney = 0, totLabor = 0, totMach = 0;
  document.getElementById('ec-lsr-body').innerHTML = d.estimate_rows.map(x => {
    const mp = (d.mode === 'with_mat') ? x.mat_price : 0;
    const sum = (x.work_price + mp) * x.qty * d.coeff;
    const lh = x.labor_h * x.qty;
    const mh = x.mach_h * x.qty;
    totMoney += sum; totLabor += lh; totMach += mh;
    return `<tr>
      <td><b>${x.code}</b></td>
      <td>${x.name}</td>
      <td>${x.qty} ${x.unit}</td>
      <td>${(x.work_price * x.qty * d.coeff).toLocaleString('ru-RU')}</td>
      <td>${(mp * x.qty * d.coeff).toLocaleString('ru-RU')}</td>
      <td><b style="color:#059669">${Math.round(sum).toLocaleString('ru-RU')} ₽</b></td>
      <td><b>${Math.round(lh)} чел.-ч</b><div style="font-size:11px;color:#475569">${mh.toFixed(1)} маш.-ч</div></td>
      <td style="font-size:11.5px">${x.workers}</td>
    </tr>`;
  }).join('');

  let totSup = 0;
  document.getElementById('ec-sup-body').innerHTML = d.supply_rows.map(s => {
    const rowTot = (s.base_price + s.delivery_per_unit) * s.qty;
    totSup += rowTot;
    return `<tr>
      <td><b>${s.mat}</b></td>
      <td>${s.qty} ${s.unit}</td>
      <td>${s.supplier}</td>
      <td>${s.base_price.toLocaleString('ru-RU')} ₽</td>
      <td><span class="ai-pink">${s.route}</span></td>
      <td>+${s.delivery_per_unit.toLocaleString('ru-RU')} ₽</td>
      <td><b>${rowTot.toLocaleString('ru-RU')} ₽</b></td>
    </tr>`;
  }).join('');

  document.getElementById('ec-kpi').innerHTML = `
    <div style="background:#ecfdf5;border:1px solid #6ee7b7;padding:10px;border-radius:8px"><div style="font-size:11px;color:#065f46">ИТОГО ПО СМЕТЕ (С КОЭФ. ${d.coeff})</div><div style="font-size:18px;font-weight:800;color:#047857">${Math.round(totMoney).toLocaleString('ru-RU')} ₽</div></div>
    <div style="background:#eff6ff;border:1px solid #93c5fd;padding:10px;border-radius:8px"><div style="font-size:11px;color:#1e40af">ТРУДОЕМКОСТЬ РАБОЧИХ</div><div style="font-size:18px;font-weight:800;color:#1d4ed8">${Math.round(totLabor).toLocaleString('ru-RU')} чел.-ч</div></div>
    <div style="background:#fefce8;border:1px solid #fde047;padding:10px;border-radius:8px"><div style="font-size:11px;color:#854d0e">РАБОТА ТЕХНИКИ И МЕХАНИЗМОВ</div><div style="font-size:18px;font-weight:800;color:#a16207">${totMach.toFixed(1)} маш.-ч</div></div>
    <div style="background:#fdf2f8;border:1px solid #f9a8d4;padding:10px;border-radius:8px"><div style="font-size:11px;color:#9d174d">БЮДЖЕТ ЗАКУПОК + ЛОГИСТИКА</div><div style="font-size:18px;font-weight:800;color:#be185d">${Math.round(totSup).toLocaleString('ru-RU')} ₽</div></div>`;
}

async function recalcEcon() {
  const fd = new FormData();
  fd.append('mode', document.getElementById('ec-mode').value);
  fd.append('coeff', document.getElementById('ec-coeff').value);
  await fetch('/api/econ/recalc', { method: 'POST', body: fd });
  loadEconTab();
}

async function blobDownloadEcon() {
  const resp = await fetch('/api/econ/export_lsr');
  const blob = await resp.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'LSR_Ekonomika.xlsx';
  document.body.appendChild(a); a.click(); a.remove();
}
