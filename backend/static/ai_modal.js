
function cfgAI() {
  let m = document.getElementById('ai-cfg-modal');
  if (!m) {
    m = document.createElement('div');
    m.id = 'ai-cfg-modal';
    m.className = 'modal';
    m.innerHTML = `<div class="modal-box" style="max-width:460px">
      <h3 style="margin-top:0">⚙ Подключение Vision-ИИ (чтение сканов чертежей)</h3>
      <div style="margin-bottom:8px"><label style="font-size:12px;font-weight:700">Адрес шлюза ИИ:</label><br><input id="ai-u" value="https://googleapis.com" style="width:100%;padding:7px;border:1px solid #94a3b8;border-radius:6px;box-sizing:border-box"></div>
      <div style="margin-bottom:8px"><label style="font-size:12px;font-weight:700">API-ключ (AIzaSy...):</label><br><input id="ai-k" type="password" placeholder="Вставьте ключ..." style="width:100%;padding:7px;border:1px solid #94a3b8;border-radius:6px;box-sizing:border-box"></div>
      <div style="margin-bottom:12px"><label style="font-size:12px;font-weight:700">Модель Vision:</label><br><input id="ai-m" value="gemini-2.5-flash" style="width:100%;padding:7px;border:1px solid #94a3b8;border-radius:6px;box-sizing:border-box"></div>
      <div style="display:flex;gap:8px;justify-content:flex-end">
        <button onclick="document.getElementById('ai-cfg-modal').classList.add('hidden')" class="btn btn-light">Закрыть</button>
        <button onclick="saveAiModal()" class="btn btn-green">💾 Сохранить</button>
      </div>
    </div>`;
    document.body.appendChild(m);
  }
  m.classList.remove('hidden');
}
async function saveAiModal() {
  const f = new FormData();
  f.append('base_url', document.getElementById('ai-u').value);
  f.append('api_key', document.getElementById('ai-k').value);
  f.append('model', document.getElementById('ai-m').value);
  await fetch('/api/save_ai_settings', { method: 'POST', body: f });
  document.getElementById('ai-cfg-modal').classList.add('hidden');
  ld();
}
