"""공개 사이트(Netlify)용 빌드: base.html + 정확성 수정(A) + 화면 개선(B) + 홈 화면 설치(PWA)
배치표·메모·할 일 등 사람 정보 기능은 넣지 않음. 결과: 공개용/배포/ 폴더(index.html·sw.js·manifest·icons)를 통째로 Netlify에 올림"""
import os
B=os.path.dirname(os.path.abspath(__file__)); O=os.path.join(B,'공개용')
def rd(p): return open(os.path.join(B,p),encoding='utf-8',newline='').read().replace('\r\n','\n')
s=rd('base.html')
def rep(a,b,cnt=1):
    global s
    n=s.count(a); assert n==cnt,(a[:80],n); s=s.replace(a,b)
def cut(a,b,new=''):
    global s
    i=s.index(a); j=s.index(b,i); s=s[:i]+new+s[j:]

# ---------- A. 정확성 ----------
# A1 사회약자범죄특별수사팀 카드 삭제 (직제상 정식 부서는 서울 사회약자범죄특별수사과뿐)
rep(', special:"사회약자범죄특별수사팀"','',5)
rep(", special:{name:\"사회약자범죄특별수사팀\", rank:R(4,'4급')}",'',1)
# A2·A3 마우스 올림 설명: 공고문 별첨2 부서 정원·과별 추정치·예전 배치안 인원/비율 삭제 (직제는 청 단위 정원만 정함)
cut("    const dr = deptByLabel[target.dataset.deptLabel || target.dataset.name];\n    const sub = subByLabel[target.dataset.name];",
    "    tt.innerHTML = html;")
# A4 청별 '부서별 세부 정원표 보기(별첨2)' 삭제
rep("  const deptBlock = buildDeptTableBlock(d.id);\n  if(deptBlock) card.appendChild(deptBlock);\n","")
# A5 직급별 정원표 출처·주의 문구
rep("if(d.staffTable) leftCol.appendChild(buildStaffTable(d.staffTable, d.label));","if(d.staffTable) leftCol.appendChild(buildStaffTable(d.staffTable, d.label, d.id));")
rep("function buildStaffTable(st, label){","function buildStaffTable(st, label, officeId){")
rep("""  table.appendChild(tbody);
  wrap.appendChild(table);
  return wrap;
}""","""  table.appendChild(tbody);
  wrap.appendChild(table);
  const src = el('div','note');
  src.style.cssText = 'font-size:11px;margin-top:6px;line-height:1.5;text-align:left';
  src.innerHTML = officeId === 'hq'
    ? '출처: 「중대범죄수사청과 그 소속기관 직제 시행규칙」 별표1 (총 396명) · 직급별 숫자는 일반직(전산·운전 등) 포함'
    : '출처: 「중대범죄수사청 특례임용 임용희망 신청 공고문」 별첨1·별첨2 합산 · <b>직제 규정상 청별 정원이 아님</b> (직제 시행규칙 별표2는 지방청 6개 합계만 정함) · 변경 가능';
  wrap.appendChild(src);
  return wrap;
}""")

# ---------- B. 화면 개선 ----------
CSS="""
/* [공개판 개선] 서울청 사무국 아래 과: 3열 격자 */
.staff-group.staff-grid{display:grid;grid-template-columns:repeat(3,auto);gap:1px;background:var(--line)}
.staff-group.staff-grid .node{border:none;background:#fff}
.staff-group.staff-grid .node:nth-child(3n+1):last-child{grid-column:span 3}
.staff-group.staff-grid .node:nth-child(3n+2):last-child{grid-column:span 2}
/* [공개판 개선] 상자 높이 줄이기(위·아래 안쪽 여백만, 간격·선 그대로) */
.node.head{padding:8px 26px 10px}
.node.chief{padding:6px 18px 8px}
.node:where(:not(.head,.chief)){padding:6px 18px 8px}
.bureau-title{padding:5px 12px 6px}
"""
i=s.index('</style>'); s=s[:i]+CSS+s[i:]
# B6 서울청 사무국 3열 격자
rep("    const sajStack = el('div','staff-group');","    const sajStack = el('div','staff-group staff-grid');")
# B8 같은 줄 상자 크기 맞추기 (화면이 보일 때마다 측정 후 연결선 다시 그림)
UNIFY="""function unifyBoxes(pan){
  if(!pan||!pan.offsetParent) return;
  const all=s=>[...pan.querySelectorAll(s)];
  const divs=all('.division:not(.special) .dname'), tier=[...all('.bureau-title'),...all('.node:not(.head):not(.chief)').filter(n=>!n.closest('.staff-group'))];
  divs.forEach(n=>{ n.style.minHeight=''; }); tier.forEach(e=>{ e.style.minWidth=''; e.style.minHeight=''; });
  const mx=(arr,f)=>arr.reduce((a,e)=>Math.max(a,f(e)),0);
  const dh=mx(divs,n=>n.getBoundingClientRect().height); if(dh) divs.forEach(n=>{ n.style.minHeight=dh+'px'; });
  for(const grp of [all('.bureau-title'),all('.node:not(.head):not(.chief)').filter(n=>!n.closest('.staff-group'))]){
    const w=mx(grp,e=>e.getBoundingClientRect().width), h=mx(grp,e=>e.getBoundingClientRect().height);
    grp.forEach(e=>{ if(w) e.style.minWidth=w+'px'; if(h) e.style.minHeight=h+'px'; }); } }
"""
rep("function redrawActive(){",UNIFY+"function redrawActive(){")
rep("    if(on) requestAnimationFrame(()=>drawConnectors(p));","    if(on) requestAnimationFrame(()=>{ unifyBoxes(p); drawConnectors(p); });")
rep("  if(p) drawConnectors(p);","  if(p){ unifyBoxes(p); drawConnectors(p); }")
# (국 상자 클릭: 공개판에는 국 단위 업무분장 자료가 없어 효과가 없으므로 넣지 않음)
# B10 업무 찾기: 긴 범례를 결과 아래 작은 한 줄로 (검색어가 있을 때만)
rep("""  const guide = el('div','wf-guide');
  guide.innerHTML = '<span class="wf-tag wf-tag-law">법률·조문</span> 적용 법조로 찾은 소관 부서(분장에 인용된 조문 기준) &nbsp; <span class="wf-tag wf-tag-direct">직접 명시</span> 직제 시행규칙 분장 조문에 그 표현이 그대로 있는 경우 &nbsp; <span class="wf-tag wf-tag-dict">업무 사전</span> 실무 용어를 조문 표현과 이어 둔 참고 자료(공식 분장 아님 · ‘해석상’ 표시는 조문에 직접 명시가 없는 경우)';
  card.appendChild(guide);

  const res = el('div','wf-results');
  card.appendChild(res);
""","""  const guide = el('div','wf-guide-mini');
  guide.innerHTML = '법률·조문: 분장에 인용된 조문 기준 · 직접 명시: 시행규칙 분장 조문에 그대로 있는 표현 · 업무 사전: 참고 자료(공식 분장 아님)';
  guide.style.cssText = 'display:none;font-size:11px;color:#8a929c;margin:14px 2px 4px;line-height:1.5';

  const res = el('div','wf-results');
  card.appendChild(res);
  card.appendChild(guide);
""")
rep("""    const raw = inp.value.trim();
    res.innerHTML = '';""","""    const raw = inp.value.trim();
    res.innerHTML = '';
    guide.style.display = raw ? '' : 'none';""")
# B11 청마다 중복된 '○○ 조직도' 제목 삭제
rep("  const t = el('div','chart-title'); t.textContent = d.title;\n  card.appendChild(t);\n\n  const grid = el('div','chart-grid');","  const grid = el('div','chart-grid');")

# ---------- 홈 화면 설치(PWA): 현재 공개 사이트에 있던 것 그대로 ----------
rep('<meta charset="UTF-8">\n','<meta charset="UTF-8">\n'+rd('공개용/pwa_head.txt')+'\n')
rep('</body>',rd('공개용/pwa_foot.txt')+'\n</body>')
D=os.path.join(O,'배포'); os.makedirs(os.path.join(D,'icons'),exist_ok=True)
import shutil
for f in ('manifest.webmanifest','robots.txt','readme.md'): shutil.copy(os.path.join(O,f),D)
for f in os.listdir(os.path.join(O,'icons')): shutil.copy(os.path.join(O,'icons',f),os.path.join(D,'icons'))
open(os.path.join(D,'index.html'),'w',encoding='utf-8',newline='').write(s)
# 서비스 워커 캐시 이름 올리기(설치된 앱이 새 판을 확실히 받도록)
SW_VER=os.environ.get('SW_VER','jsc-org-v3')  # 자동 배포에서는 site_state.json의 번호를 넘겨받음
w=rd('공개용/sw_원본.js'); import re
w=re.sub(r"const CACHE = 'jsc-org-v\d+';","const CACHE = '%s';"%SW_VER,w,1)
open(os.path.join(D,'sw.js'),'w',encoding='utf-8',newline='').write(w)
print('ok',len(s),re.search(r"jsc-org-v\d+",w).group(0))
