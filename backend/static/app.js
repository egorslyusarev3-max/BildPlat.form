let D=null,curSec='АР',cid=null;
async function ld(){
  const r = await fetch('/api/data');
  if(!r.ok) return;
  D = await r.json();
  document.getElementById('ot').innerText = D.object.name;
  document.getElementById('os').innerText = D.object.address;
  ra();
}
function ra(){
  document.getElementById('comp-l').innerHTML=D.companies.map(c=>`<tr><td><b>${c.role}</b></td><td><span class="ai-pink">${c.name}</span></td><td>${c.inn} / ${c.ogrn}</td><td>${c.address}</td><td>${c.sro}</td></tr>`).join('');
  document.getElementById('side-l').innerHTML=D.signatories.map(s=>`<tr><td><b>${s.role}</b></td><td><span class="ai-pink">${s.fio}</span></td><td>${s.position}</td><td>${s.order}</td><td>${s.nrs}</td></tr>`).join('');
  const st=document.getElementById('sec-tabs');st.innerHTML='';
  Object.keys(D.sections_kb).forEach(k=>{st.innerHTML+=`<button onclick="curSec='${k}';ra()" class="btn ${k===curSec?'btn-blue':'btn-light'}" style="padding:5px 10px;font-size:12px">${k}</button>`;});
  st.innerHTML+=`<button onclick="curSec='ALL';ra()" class="btn ${curSec==='ALL'?'btn-pink':'btn-light'}" style="padding:5px 10px;font-size:12px">Все</button>`;
  const f=a=>curSec==='ALL'?a:a.filter(x=>x.section===curSec);
  const t=document.getElementById('wt');t.innerHTML='';
  f(D.work_items).forEach(i=>{
    const c=i.verified?'':'ai-pink',dh=i.docs.length?`<span class="${c}" style="font-size:11px">${i.docs.join(', ')}</span>`:`<span class="${i.verified?'':'warn-orange'}" style="font-size:11px">Нет документов!</span>`;
    t.innerHTML+=`<tr><td><b>${i.aosr_num}</b></td><td>${i.floor}<div>${i.axes}</div></td><td>${i.name}</td><td><span class="${c}">${i.volume} ${i.unit}</span><div>${i.start_date}—${i.end_date}</div></td><td>${i.material}<div>${dh}</div></td><td style="display:flex;flex-direction:column;gap:4px"><button onclick="op(${i.id},'aosr')" class="btn btn-blue" style="font-size:11px;padding:5px 8px">👁 Предпросмотр</button></td></tr>`;
  });
}
function sw(n){document.querySelectorAll('.lp').forEach(e=>e.classList.add('hidden'));document.getElementById('l'+n).classList.remove('hidden');document.querySelectorAll('.lb').forEach((b,k)=>b.className=(k===n)?'lb active':'lb');}
ld();
