import json,re
import os,sys,datetime
HERE=os.path.dirname(os.path.abspath(__file__))
DIST=os.environ.get('ORG_DIST') or os.path.join(HERE,'src','공개용','배포','index.html')   # PC: 공개용/배포/index.html
DB=json.load(open(os.environ.get('ORG_CASES') or os.path.join(HERE,'cases.json'),encoding='utf-8'))
C=DB['cases']; ASOF=datetime.date.fromisoformat(DB['asof'])
OID={'서울':'seoul','수원':'suwon','대전':'daejeon','대구':'daegu','부산':'busan','광주':'gwangju'}
for c in C:
    c['oid']=OID.get(c['office'])
    d=c['dept'];c['est']=bool(c.get('est'))
    if d.endswith('(추정)'): d=d[:-4];c['est']=True
    if d=='(부서 미상)': d=''
    if d=='보이스피싱합동수사과': d='보이스피싱범죄합동수사과'
    c['dept']=d
    if c['id']==3: c['dept']='반독점수사국';c['est']=True
js_data=json.dumps(C,ensure_ascii=False)

CSS='''
/* 탭 그룹: 지방청 | 핵심 기능(사건 현황) | 참고 자료 */
.tab-btn.grp-start{position:relative;margin-left:16px}
.tab-btn.grp-start::before{content:"";position:absolute;left:-12px;top:18%;height:64%;border-left:1.5px solid #c9d2dc}
.tab-btn.tab-cases{background:#e3f4ef;color:#1d6f5f;border:1.5px solid #8fcfbf;font-weight:700}
.tab-btn.tab-cases:hover{background:#d2ede5;color:#155a4d;border-color:#1d6f5f}
.tab-btn.tab-cases.active{background:#1d6f5f;color:#fff;border-color:#1d6f5f}
.tab-btn.tab-ref{background:#eef1f4;color:#4a5562;border:1px solid #cfd6de;border-radius:8px}
.tab-btn.tab-ref:hover{background:#e4e9ee;color:var(--navy);border-color:#9fb0c3}
.tab-btn.tab-ref.active{background:#4a5562;color:#fff;border-color:#4a5562}
.hdr-sub{font-size:13px;font-weight:600;color:var(--muted);margin-left:8px}
.cs-wrap{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}
.cs-banner{background:#fff4d6;border:1px solid #e8d38b;border-radius:6px;padding:8px 12px;font-size:12.5px;margin-bottom:12px;line-height:1.55}
.cs-sub{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:12px;flex-wrap:wrap}
.cs-sub button{border:0;background:none;padding:8px 14px;font:inherit;font-size:13px;cursor:pointer;color:var(--muted);border-bottom:3px solid transparent}
.cs-sub button.on{color:var(--navy-deep);font-weight:700;border-color:var(--navy-deep)}
.cs-filters{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;font-size:13px;align-items:center}
.cs-filters select,.cs-filters input[type=text]{font:inherit;padding:4px 7px;border:1px solid #c5ccd3;border-radius:4px}
.cs-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;margin-bottom:14px}
.cs-tile{border:1px solid var(--line);border-radius:8px;padding:10px}.cs-tile b{font-size:24px;display:block}.cs-tile span{font-size:12px;color:var(--muted)}
.cs-bar{display:flex;height:24px;border-radius:5px;overflow:hidden;margin:6px 0}.cs-bar div{color:#fff;font-size:12px;display:flex;align-items:center;justify-content:center}
.cs-h{font-size:14px;font-weight:700;margin:14px 0 6px;color:var(--navy-deep)}
.cs-leg{display:flex;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
.cs-dot{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:middle;margin-right:4px}
.cs-s1{background:#9aa0a6}.cs-s2{background:#2a6fdb}.cs-s3{background:#e8710a}.cs-s4{background:#188038}.cs-s9{background:#fff;border:2px solid #c0392b}
.cs-chip{display:inline-flex;align-items:center;margin:2px 6px 2px 0;padding:3px 9px;border:1px solid #d3d9e0;border-radius:14px;cursor:pointer;background:#fff;font-size:12px}
.cs-chip:hover{border-color:var(--navy);background:#f0f6ff}
.cs-off{margin-bottom:14px}.cs-off h4{margin:0;padding:7px 11px;background:#e9eef4;border-radius:6px 6px 0 0;font-size:13.5px;display:flex;justify-content:space-between}
.cs-tb{width:100%;border-collapse:collapse;font-size:12.5px}.cs-tb td,.cs-tb th{border:1px solid #e1e5ea;padding:6px 8px;text-align:left;vertical-align:top}.cs-tb th{background:#f0f3f6;color:var(--muted);font-size:12px}
.cs-tb td.d{width:170px;font-weight:700;background:#fafbfc}
.cs-tl{border-left:3px solid #c9d2dc;margin-left:6px;padding-left:16px}.cs-tli{position:relative;margin-bottom:11px;cursor:pointer;font-size:13px}
.cs-tli:before{content:"";position:absolute;left:-25px;top:3px;width:12px;height:12px;border-radius:50%;background:#fff;border:3px solid var(--navy)}
.cs-tli .d{font-weight:700;color:var(--navy-deep)}.cs-tli small{color:var(--muted)}
.cs-card{border:1px solid var(--line);border-radius:8px;padding:11px 13px;margin-bottom:10px}
.cs-card h4{margin:4px 0;font-size:14px}.cs-tag{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11px;color:#fff;margin-right:4px}
.cs-note{background:#f5f6f8;border-radius:6px;padding:7px 9px;margin:6px 0;font-size:12.5px;line-height:1.55}
.cs-lv{font-size:11px;color:var(--muted)}.cs-card ul{margin:4px 0 0;padding-left:18px;font-size:12.5px}
.cs-btn{display:inline-block;margin:6px 8px 8px 0;padding:6px 12px;border:1px solid var(--navy);border-radius:6px;background:#fff;color:var(--navy-deep);cursor:pointer;font:inherit;font-size:13px;font-weight:600}
.cs-btn:hover{background:var(--navy);color:#fff}
.node.has-cases::before,.division.has-cases::before,.bureau-title.has-cases::before{content:attr(data-cs);position:absolute;top:-8px;right:-6px;background:#e8710a;color:#fff;border-radius:10px;font-size:11px;font-weight:700;min-width:20px;height:20px;line-height:20px;text-align:center;padding:0 5px;z-index:3;box-shadow:0 1px 3px rgba(0,0,0,.3)}
.node.has-cases,.division.has-cases,.bureau-title.has-cases{position:relative;cursor:pointer}
'''

JS='''
/* ===================== 사건 현황 (언론보도 기준, __ASOF__ 확인분, cases.json에서 자동 생성) ===================== */
const CASE_DATA = __CASES__;
const CASE_ASOF = '__ASOFKO__';
const CASE_TODAY = new Date(__Y__,__M__-1,__D__);
const CS_SN={1:'접수·배당',2:'조사',3:'강제수사(압수수색 등)',4:'송치·종결',9:'타기관 이첩(중수청 수사 아님)'};
const CS_SC={1:'#9aa0a6',2:'#2a6fdb',3:'#e8710a',4:'#188038',9:'#c0392b'};
const CS_LV={A:'기사 2건 이상 일치',B:'기사 1건 기준',C:'원문 대조 필요'};
const CS_BANNER='<b>언론보도 기준이며 실제 수사 규모가 아닙니다.</b> 기사에 나온 사건만 담았고 진행 단계는 기사 표현 그대로입니다. 개청 초기(10/2~11/2) 사건은 웹검색으로 보완했으나 빠진 사건이 있을 수 있습니다. 기사 요약이므로 인용 전 원문을 확인하세요. (' + CASE_ASOF + ' 현재)';
const csEsc = s => (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const csDate = s => { const [y,m,d]=(s||'1970-01-01').split('-').map(Number); return new Date(y,m-1,d); };
const csISO = t => t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0');
const csMD = s => { if(!s) return ''; const [y,m,d]=s.split('-').map(Number); return m+'/'+d; };
const csOffName = id => id ? (OFFICE_LABEL[id] || id) : '지방청 미상';
const csOffOf = c => c.oid || '';
/* 조직도 구조에서 '국 → 과' 대응표를 만든다 */
const CS_BUREAU = (function(){
  const m={};
  data.forEach(d=>{
    if(!d.id||d.id==='hq') return;
    const bs=[];
    if(d.bureaus) d.bureaus.forEach(b=>bs.push(b));
    if(d.charges) d.charges.forEach(ch=>(ch.bureaus||[]).forEach(b=>bs.push(b)));
    m[d.id]={};
    bs.forEach(b=>{ m[d.id][b.title]=(b.divs||[]).map(x=>Array.isArray(x)?x[0]:x); });
  });
  return m;
})();
function csIsInv(oid, name){
  if(!oid || oid==='hq' || !CS_BUREAU[oid]) return false;
  return Object.keys(CS_BUREAU[oid]).some(t=> t!=='사무국' && (t===name || CS_BUREAU[oid][t].indexOf(name)>=0));
}
function csCasesFor(oid, name){
  if(!oid||!name) return [];
  const sub=(CS_BUREAU[oid]&&CS_BUREAU[oid][name])||[];
  return CASE_DATA.filter(c=>c.oid===oid && c.dept && (c.dept===name || sub.indexOf(c.dept)>=0));
}
function csCard(c, showDept){
  return '<div class="cs-card"><span class="cs-tag" style="background:'+CS_SC[c.stage]+'">'+CS_SN[c.stage]+'</span><span class="cs-lv">'+CS_LV[c.lv]+'</span>'
   +'<h4>'+csEsc(c.name)+'</h4>'
   +(showDept?'<div style="font-size:12.5px"><b>'+csEsc(csOffName(c.oid))+'</b> · '+csEsc(c.dept||'수사부서 미상')+(c.est?' (추정)':'')+'</div>':'')
   +(c.charge?'<div style="font-size:12.5px">혐의: '+csEsc(c.charge)+'</div>':'')
   +(c.recv?'<div style="font-size:12.5px">접수·배당: '+csEsc(csMD(c.recv))+'</div>':'')
   +'<div class="cs-note"><b>진행</b><br>'+csEsc(c.prog)+'</div>'
   +(c.note?'<div class="cs-note">'+csEsc(c.note)+'</div>':'')
   +'<b style="font-size:12.5px">근거 기사</b><ul>'+c.src.map(s=>'<li>'+csEsc(csMD(s.d))+' '+csEsc(s.p)+' · <a href="'+csEsc(s.u)+'" target="_blank" rel="noopener">'+csEsc(s.t)+'</a></li>').join('')+'</ul>'
   +'<div style="font-size:11px;color:#6b7480;margin-top:4px">최근 보도 '+csEsc(csMD(c.last))+'</div></div>';
}
function csShowModal(title, basis, html){
  document.getElementById('dutyModalTitle').textContent=title;
  document.getElementById('dutyModalBasis').textContent=basis;
  document.getElementById('dutyModalBody').innerHTML=html;
  document.getElementById('dutyModalBackdrop').classList.add('open');
  document.getElementById('dutyModalBody').scrollTop=0;
}
/* 부서(박스)를 눌렀을 때: 사건 먼저, 직무는 버튼으로 */
window.openCasesModal = function(oid, name, dutyKey){
  const ALL=csCasesFor(oid,name).sort((a,b)=>csDate(b.last)-csDate(a.last));
  const L=ALL.filter(c=>c.stage!=9), M=ALL.filter(c=>c.stage==9);
  let h='<div class="cs-banner">'+CS_BANNER+'</div>';
  if(L.length){
    const cnt=k=>L.filter(c=>c.stage==k).length;
    h+='<div class="cs-leg" style="margin-bottom:8px">'+[1,2,3,4].filter(cnt).map(k=>'<span><i class="cs-dot cs-s'+k+'"></i>'+CS_SN[k].split('(')[0]+' '+cnt(k)+'</span>').join('')+'</div>';
    h+=L.map(c=>csCard(c,false)).join('');
  } else {
    h+='<div class="cs-note">이 부서가 수사 중인 사건은 아직 언론보도에서 확인되지 않았습니다. <b>보도가 없다는 뜻이며 사건이 없다는 뜻은 아닙니다.</b></div>';
  }
  if(M.length) h+='<div class="cs-h">다른 기관으로 넘긴 사건 '+M.length+'건 (중수청 수사 아님)</div>'+M.map(c=>csCard(c,false)).join('');
  if(dutyKey) h+='<button class="cs-btn" id="csDutyBtn">부서 직무(업무분장) 보기 →</button>';
  csShowModal(name+' · 보도된 사건 '+L.length+'건'+(M.length?' (이첩 '+M.length+'건 별도)':''), csOffName(oid)+' · 언론보도 기준', h);
  const b=document.getElementById('csDutyBtn');
  if(b) b.onclick=function(){
    window.openDutyModalByName(dutyKey);
    const body=document.getElementById('dutyModalBody');
    body.insertAdjacentHTML('afterbegin','<button class="cs-btn" id="csBackBtn">← 보도된 사건으로</button>');
    document.getElementById('csBackBtn').onclick=()=>window.openCasesModal(oid,name,dutyKey);
  };
};
window.openCaseOne = function(id){
  const c=CASE_DATA.find(x=>x.id==id); if(!c) return;
  csShowModal(c.name, '언론보도 기준 · '+CASE_ASOF+' 현재', '<div class="cs-banner">'+CS_BANNER+'</div>'+csCard(c,true));
};
function buildCasesPanel(){
  const wrap=el('div','cs-wrap');
  wrap.innerHTML='<div class="cs-banner">'+CS_BANNER+'</div>'
   +'<div class="cs-sub"><button data-v="ov" class="on">① 개요</button><button data-v="st">② 지방청 × 수사부서</button><button data-v="tl">③ 타임라인</button><button data-v="tb">④ 사건표</button></div>'
   +'<div class="cs-filters">지방청 <select data-f="o"><option value="">전체</option>'+Object.keys(OFFICE_LABEL).map(k=>'<option value="'+k+'">'+OFFICE_LABEL[k]+'</option>').join('')+'<option value="none">지방청 미상</option></select>'
   +' 단계 <select data-f="s"><option value="">전체</option><option value="1">접수·배당</option><option value="2">조사</option><option value="3">강제수사</option><option value="4">송치·종결</option><option value="9">타기관 이첩</option></select>'
   +' 확인 수준 <select data-f="l"><option value="">전체</option><option value="A">기사 2건 이상 일치</option><option value="B">기사 1건</option><option value="C">원문 대조 필요</option></select>'
   +' <label><input type="checkbox" data-f="x" checked> 타기관 이첩 포함</label> <input type="text" data-f="k" placeholder="키워드" size="12"></div><div class="cs-body"></div>';
  const body=wrap.querySelector('.cs-body'); let view='ov';
  const F=k=>wrap.querySelector('[data-f='+k+']');
  const flt=()=>{const o=F('o').value,s=F('s').value,l=F('l').value,x=F('x').checked,k=F('k').value.trim();
    return CASE_DATA.filter(c=>(!o||(o==='none'?!c.oid:c.oid===o))&&(!s||c.stage==s)&&(!l||c.lv==l)&&(x||c.stage!=9)&&(!k||JSON.stringify(c).indexOf(k)>=0));};
  const chip=c=>'<span class="cs-chip" data-id="'+c.id+'"><i class="cs-dot cs-s'+c.stage+'"></i>'+csEsc(c.name.length>26?c.name.slice(0,26)+'…':c.name)+'</span>';
  const ov=L=>{const cnt=k=>L.filter(c=>c.stage==k).length;
    const offs=[...Object.keys(OFFICE_LABEL),''].map(o=>[o,L.filter(c=>(c.oid||'')===o)]).filter(a=>a[1].length);
    const rec=L.filter(c=>(CASE_TODAY-csDate(c.last))/864e5<7).sort((a,b)=>csDate(b.last)-csDate(a.last));
    return '<div class="cs-tiles"><div class="cs-tile"><b>'+L.length+'</b><span>정리된 사건</span></div>'+offs.map(([o,l])=>'<div class="cs-tile"><b>'+l.length+'</b><span>'+(o?OFFICE_LABEL[o]:'지방청 미상')+'</span></div>').join('')+'</div>'
     +'<div class="cs-h">단계 분포</div><div class="cs-bar">'+[1,2,3,4,9].map(k=>cnt(k)?'<div style="flex:'+cnt(k)+';background:'+CS_SC[k]+'">'+cnt(k)+'</div>':'').join('')+'</div>'
     +'<div class="cs-leg">'+[1,2,3,4,9].map(k=>'<span><i class="cs-dot cs-s'+k+'"></i>'+CS_SN[k]+' '+cnt(k)+'</span>').join('')+'</div>'
     +'<div class="cs-h">확인 수준</div><div class="cs-leg">'+['A','B','C'].map(k=>'<span>'+CS_LV[k]+' '+L.filter(c=>c.lv==k).length+'</span>').join('')+'</div>'
     +'<div class="cs-h">최근 7일('+csMD(csISO(new Date(CASE_TODAY-6*864e5)))+'~'+csMD(csISO(CASE_TODAY))+') 보도가 있었던 사건 '+rec.length+'건</div>'+(rec.map(chip).join('')||'없음');};
  const st=L=>{ let h=''; [...Object.keys(OFFICE_LABEL),''].forEach(o=>{const l=L.filter(c=>(c.oid||'')===o); if(!l.length) return;
      const ds=[...new Set(l.map(c=>c.dept||'(부서 미상)'))];
      h+='<div class="cs-off"><h4><span>'+(o?OFFICE_LABEL[o]:'지방청 미상')+'</span><span>'+l.length+'건</span></h4><table class="cs-tb"><tr><th>수사부서</th><th>사건 (점 색 = 진행 단계, 클릭하면 상세)</th></tr>'
       +ds.map(d=>'<tr><td class="d">'+csEsc(d)+'</td><td>'+l.filter(c=>(c.dept||'(부서 미상)')===d).map(chip).join('')+'</td></tr>').join('')+'</table></div>';});
    return h+'<div class="cs-leg">'+[1,2,3,4,9].map(k=>'<span><i class="cs-dot cs-s'+k+'"></i>'+CS_SN[k]+'</span>').join('')+'</div><div class="cs-note">조직도 탭에서 부서 박스를 누르면 그 부서의 사건이 먼저 나옵니다. 주황색 숫자는 중수청이 수사 중인 것으로 보도된 사건 수입니다(이첩 사건 제외).</div>';};
  const tl=L=>'<div class="cs-tl">'+[...L].sort((a,b)=>csDate(b.last)-csDate(a.last)).map(c=>'<div class="cs-tli" data-id="'+c.id+'"><span class="d">'+csEsc(csMD(c.last))+'</span> <i class="cs-dot cs-s'+c.stage+'"></i><b>'+csEsc(c.name)+'</b><br><small>'+csEsc(csOffName(c.oid))+' · '+csEsc(c.dept||'부서 미상')+' — '+csEsc(c.prog)+'</small></div>').join('')+'</div>';
  const tb=L=>'<div style="overflow-x:auto"><table class="cs-tb"><tr><th>#</th><th>지방청</th><th>수사부서</th><th>사건</th><th>단계</th><th>최근 진행</th><th>보도일</th><th>확인</th></tr>'+L.map(c=>'<tr><td>'+c.id+'</td><td>'+csEsc(csOffName(c.oid))+'</td><td>'+csEsc(c.dept||'-')+'</td><td><a href="#" data-id="'+c.id+'">'+csEsc(c.name)+'</a></td><td><i class="cs-dot cs-s'+c.stage+'"></i>'+CS_SN[c.stage].split('(')[0]+'</td><td>'+csEsc(c.prog)+'</td><td>'+csEsc(csMD(c.last))+'</td><td>'+c.lv+'</td></tr>').join('')+'</table></div>';
  const R={ov,st,tl,tb};
  function draw(){ body.innerHTML=R[view](flt()); body.querySelectorAll('[data-id]').forEach(e=>e.addEventListener('click',ev=>{ev.preventDefault();window.openCaseOne(e.dataset.id);})); }
  wrap.querySelectorAll('.cs-sub button').forEach(b=>b.onclick=()=>{view=b.dataset.v;wrap.querySelectorAll('.cs-sub button').forEach(x=>x.classList.toggle('on',x===b));draw();});
  wrap.querySelectorAll('[data-f]').forEach(e=>e.addEventListener('input',draw));
  draw(); return wrap;
}
'''.replace('__CASES__',js_data).replace('__ASOF__',ASOF.isoformat()).replace('__ASOFKO__',f'{ASOF.month}월 {ASOF.day}일').replace('__Y__',str(ASOF.year)).replace('__M__',str(ASOF.month)).replace('__D__',str(ASOF.day))

h=open(DIST,encoding='utf-8',newline='').read()
# 1) CSS
h=h.replace('</style>',CSS+'\n</style>',1)
# 2) 탭 추가
assert h.count('  { id:"quota", label:"정원 총괄", type:"quota" },')==1
h=h.replace('  { id:"quota", label:"정원 총괄", type:"quota" },','  { id:"cases", label:"사건 현황", type:"cases" },\n  { id:"quota", label:"정원 총괄", type:"quota" },',1)
# 처음 열 때 서울중수청 탭
assert h.count("(i===0 ? ' active' : '')")==2
h=h.replace("(i===0 ? ' active' : '')","(d.id==='seoul' ? ' active' : '')")
# 사건 현황 탭 강조 클래스
old_t="    btn.textContent = d.label;\n    btn.addEventListener('click', ()=>selectTab(d.id));"
assert old_t in h
h=h.replace(old_t,"    btn.textContent = d.label;\n    if(d.type === 'cases'){ btn.className += ' tab-cases grp-start'; btn.textContent = '● ' + d.label; }\n    if(d.type === 'quota'){ btn.className += ' tab-ref grp-start'; }\n    if(d.type === 'appt' || d.type === 'lawindex'){ btn.className += ' tab-ref'; }\n    btn.addEventListener('click', ()=>selectTab(d.id));",1)
# 3) 코드 삽입
h=h.replace('/* ---------- build panels ---------- */',JS+'\n/* ---------- build panels ---------- */',1)
# 4) 패널 생성 분기: quota 분기 앞
old="  if(d.type === 'quota'){\n    panel.appendChild(buildQuotaPanel());"
assert old in h
h=h.replace(old,"  if(d.type === 'cases'){\n    panel.appendChild(buildCasesPanel());\n    panel._plan = [];\n    panelsEl.appendChild(panel);\n    panelEls.push(panel);\n    return;\n  }\n"+old,1)
# 제목: 조직도·사건현황
for a,b in [('<title>중대범죄수사청 조직 직급 배치</title>','<title>중대범죄수사청 조직도·사건현황</title>'),
            ('<meta name="apple-mobile-web-app-title" content="중수청 조직도">','<meta name="apple-mobile-web-app-title" content="중수청 조직도·사건">'),
            ('<h1>중대범죄수사청 조직도·직급·업무분장</h1>','<h1>중대범죄수사청 조직도·사건현황 <span class="hdr-sub">직급·업무분장 포함</span></h1>')]:
    assert h.count(a)==1,a; h=h.replace(a,b)
# 5) 부서 클릭 → 사건 먼저
old2="""      if(key){
        box.classList.add('has-duty');
        box.addEventListener('click', ()=> openDuty(key));
      }"""
assert old2 in h
new2="""      const isInv = csIsInv(officeId, name);
      const nCases = isInv ? csCasesFor(officeId, name).filter(c=>c.stage!=9).length : 0;
      if(isInv && (key || csCasesFor(officeId, name).length)){
        box.classList.add('has-duty');
        if(nCases){ box.classList.add('has-cases'); box.setAttribute('data-cs', nCases); }
        box.addEventListener('click', ()=> window.openCasesModal(officeId, name, key));
      } else if(key && !box.classList.contains('bureau-title')){
        box.classList.add('has-duty');
        box.addEventListener('click', ()=> openDuty(key));
      }"""
h=h.replace(old2,new2,1)
old3="panelEl.querySelectorAll('.node, .division').forEach(box=>{"
assert old3 in h
h=h.replace(old3,"panelEl.querySelectorAll('.node, .division, .bureau-title').forEach(box=>{",1)

open(DIST,'w',encoding='utf-8',newline='').write(h)
print('cases patched',len(C),'asof',ASOF,len(h))
