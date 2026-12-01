let D=null,curSec='АР',cid=null;
async function ld(){
  D=await(await fetch('/api/data')).json();
  document.getElementById('ot').innerText=D.object.name;
  document.getElementById('os').innerText=D.object.address;
  ra();
  if(typeof runLawCheck==='function') runLawCheck();
}
function ra(){
  document.getElementById('comp-l').innerHTML=D.companies.map(c=>`<tr><td><b>${c.role}</b></td><td><span class="ai-pink">${c.name}</span></td><td>${c.inn} / ${c.ogrn}</td><td>${c.address}</td><td>${c.sro}</td></tr>`).join('');
  document.getElementById('side-l').innerHTML=D.signatories.map(s=>`<tr><td><b>${s.role}</b></td><td><span class="ai-pink">${s.fio}</span></td><td>${s.position}</td><td>${s.order}</td><td>${s.nrs}</td></tr>`).join('');
  document.getElementById('tmpl-l').innerHTML=D.custom_templates.map((t,i)=>`<tr><td>${i+1}</td><td><b>${t.category}</b></td><td>${t.filename}</td><td><span class="ai-pink">${t.status}</span></td></tr>`).join('');
  const st=document.getElementById('sec-tabs');st.innerHTML='';
  Object.keys(D.sections_kb).forEach(k=>{st.innerHTML+=`<button onclick="curSec='${k}';ra()" class="btn ${k===curSec?'btn-blue':'btn-light'}" style="padding:5px 10px;font-size:12px">${k}</button>`;});
  st.innerHTML+=`<button onclick="curSec='ALL';ra()" class="btn ${curSec==='ALL'?'btn-pink':'btn-light'}" style="padding:5px 10px;font-size:12px">Все</button>`;
  const f=a=>curSec==='ALL'?a:a.filter(x=>x.section===curSec);
  document.getElementById('rd-l').innerHTML=f(D.rd_albums).map(r=>`<tr><td><b>${r.section}</b></td><td>${r.filename}</td><td><span class="ai-pink">${r.format}</span></td><td>${r.status}</td><td><button onclick="genFromRd(${r.id})" class="btn btn-pink" style="font-size:12px;padding:6px 12px">🔍 Подготовить ведомость (Черновики)</button></td></tr>`).join('');
  document.getElementById('jg-l').innerHTML=f(D.work_items).map(w=>`<tr><td>${w.start_date}—${w.end_date}</td><td><b>${w.section}</b></td><td>${w.name}</td><td>${w.volume} ${w.unit}</td><td>${w.verified?'✔':'В работе'}</td></tr>`).join('');
  document.getElementById('sc-l').innerHTML=f(D.exec_schemes).map(s=>`<tr><td><b>${s.section}</b></td><td>${s.title}</td><td>${s.filename}</td><td>${s.source}</td></tr>`).join('');
  document.getElementById('es-l').innerHTML=f(D.exec_schemes).map((s,i)=>`<tr><td>${i+1}</td><td><b>${s.section}</b></td><td>${s.title}</td><td>${s.filename}</td><td>${s.source}</td></tr>`).join('');
  document.getElementById('q-l').innerHTML=f(D.quality_docs).map((q,i)=>`<tr><td>${i+1}</td><td><b>${q.section}</b></td><td><span class="ai-pink">${q.number}</span></td><td>${q.material}</td><td>${q.filename}</td><td>${q.aosr_link}</td></tr>`).join('');
  document.getElementById('lab-l').innerHTML=f(D.protocols).map((p,i)=>`<tr><td>${i+1}</td><td><b>${p.section}</b></td><td>${p.title}</td><td>${p.lab}</td><td>${p.number}</td><td>${p.result}</td></tr>`).join('');
  document.getElementById('tpl-l').innerHTML=D.protocol_templates.map(t=>`<div style="background:#f8fafc;border:1px solid #cbd5e1;padding:8px;border-radius:6px;display:flex;justify-content:space-between;align-items:center;font-size:12px"><b>${t.name}</b><button onclick="addPT('${t.name}')" class="btn btn-light" style="padding:4px 8px;font-size:11px;color:#db2777">Заполнить</button></div>`).join('');
  const t=document.getElementById('wt');t.innerHTML='';
  f(D.work_items).forEach(i=>{
    const c=i.verified?'':'ai-pink',dh=i.docs.length?`<span class="${c}" style="font-size:11px">${i.docs.join(', ')}</span>`:`<span class="${i.verified?'':'warn-orange'}" style="font-size:11px">Нет документов!</span>`;
    t.innerHTML+=`<tr><td><b>${i.aosr_num}</b><div style="font-size:10.5px;color:#db2777">${i.doc_type||"АОСР"}</div></td><td>${i.floor}<div>${i.axes}</div></td><td>${i.name}<div>${i.norm}</div></td><td><span class="${c}">${i.volume} ${i.unit}</span><div>${i.start_date}—${i.end_date}</div></td><td>${i.material}<div>${dh}</div><button onclick="ad(${i.id})" class="btn btn-blue" style="font-size:11px;padding:5px 10px;margin-top:6px">+ Внести данные</button></td><td style="display:flex;flex-direction:column;gap:4px"><div style="font-size:11px;font-weight:800;color:${i.verified?'#059669':'#d97706'}">${i.verified?'✅ Проверено':'⏳ Требует проверки'}</div><button onclick="op(${i.id},'aosr')" class="btn btn-blue" style="font-size:11px;padding:5px 8px;text-align:left">👁 Предпросмотр / правка АОСР</button><button onclick="op(${i.id},'dxf')" class="btn btn-light" style="font-size:11px;padding:5px 8px;text-align:left">📐 Предпросмотр / правка Схемы</button><button onclick="sp(${i.id})" class="btn btn-light" style="font-size:11px;padding:4px 8px;text-align:left;color:#db2777">⚡ Разбить на слои</button>${i.verified?`<a href="/api/download_aosr/${i.id}" class="btn btn-green" style="font-size:11px;padding:5px 8px;text-align:center">⬇ Выпустить АОСР (.docx)</a><a href="/api/download_dxf/${i.id}" class="btn btn-dark" style="font-size:11px;padding:5px 8px;text-align:center">⬇ Выпустить Схему (.dxf)</a>`:''}</td></tr>`;
  });
}
function sw(n){document.querySelectorAll('.lp').forEach(e=>e.classList.add('hidden'));document.getElementById('l'+n).classList.remove('hidden');document.querySelectorAll('.lb').forEach((b,k)=>b.className=(k===n)?'lb active':'lb');}
function swInit(s){document.querySelectorAll('.in-sub').forEach(e=>e.classList.add('hidden'));document.getElementById('in-'+s).classList.remove('hidden');['comp','side','tmpl'].forEach(k=>document.getElementById('ib-'+k).className=(k===s?'btn btn-blue':'btn btn-light'));}
function swPto(p){document.querySelectorAll('.pto-pane').forEach(e=>e.classList.add('hidden'));document.getElementById('pto-'+p).classList.remove('hidden');['rd','jg','sc','id'].forEach(k=>document.getElementById('pt-'+k).className=(k===p?'btn btn-pink':'btn btn-light'));}
function swId(s){document.querySelectorAll('.id-sub').forEach(e=>e.classList.add('hidden'));document.getElementById('id-'+s).classList.remove('hidden');['acts','pass','sch','lab'].forEach(k=>document.getElementById('idb-'+k).className=(k===s?'btn btn-blue':'btn btn-light'));}
async function genFromRd(rdId){const r=await(await fetch('/api/generate_from_rd/'+rdId,{method:'POST'})).json();alert(r.msg);await ld();swPto('id');swId('acts');}
async function sp(id){await fetch('/api/split_aosr/'+id,{method:'POST'});ld();}
async function ad(id){const x=prompt('Реквизиты документа:');if(x){const f=new FormData();f.append('doc_text',x);await fetch('/api/add_doc/'+id,{method:'POST',body:f});ld();}}
async function addPT(n){const l=prompt('Лаборатория:','ООО «СтройЛаб»');const r=prompt('Результат:','Соответствует СП');if(l&&r){const f=new FormData();f.append('section',curSec==='ALL'?'АР':curSec);f.append('title',n);f.append('lab',l);f.append('result',r);await fetch('/api/add_protocol_tpl',{method:'POST',body:f});ld();}}
async function createTypedAct(){const tp=document.getElementById('new-act-type').value;const s=curSec==='ALL'?'АР':curSec;const desc=prompt(`Суть для «${tp}»:`);if(!desc)return;const f=new FormData();f.append('section',s);f.append('act_type',tp);f.append('desc',desc);await fetch('/api/add_typed_act',{method:'POST',body:f});ld();}
async function runLawCheck(){const r=await(await fetch('/api/check_law')).json();const box=document.getElementById('law-audit-box');if(!box)return;if(r.ok){box.style.background='#dcfce7';box.innerHTML='✅ <b>Юридическая проверка пройдена (Приказ № 344/пр, ГрК РФ).</b>';}else{box.style.background='#ffedd5';box.innerHTML='⚠ <b>Замечания по закону:</b> '+r.issues.join('; ');}}
ld();
