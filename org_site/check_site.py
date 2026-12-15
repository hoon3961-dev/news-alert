"""배포 전 검사(하나라도 걸리면 실패 → 배포 중단). 인수인계 문서 5-4 기준."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get('ORG_DIST_DIR') or os.path.join(HERE, 'src', '공개용', '배포')
need = ['index.html', 'sw.js', 'manifest.webmanifest', 'robots.txt', 'readme.md',
        'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png', 'icons/apple-touch-icon-180.png']
err = []
for f in need:
    if not os.path.isfile(os.path.join(D, f)): err.append(f'빠진 파일: {f}')
for root, _, fs in os.walk(D):
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), D).replace('\\', '/')
        if re.search(r'\.(hwpx|hwp|xlsx|xls|zip|bak|csv|json)$', f, re.I): err.append(f'올리면 안 되는 파일: {rel}')
        if rel not in need: err.append(f'목록에 없는 파일: {rel}')
h = open(os.path.join(D, 'index.html'), encoding='utf-8').read()
for w in ['jscSeat', 'readHwpx', '배치표 등록', '즐겨찾기']:
    if w in h: err.append(f'금지어 포함: {w} ({h.count(w)}건)')
if not re.search(r'<meta name="robots" content="noindex', h): err.append('noindex 메타 없음')
if re.search(r'\bP\d{6,}\b', h): err.append('P코드 형식 문자열 포함')
for w in ['사건 현황', 'CASE_DATA', '중대범죄수사청 조직도·사건현황']:
    if w not in h: err.append(f'사건현황 반영 안 됨: {w}')
sw = open(os.path.join(D, 'sw.js'), encoding='utf-8').read()
m = re.search(r"const CACHE = '(jsc-org-v\d+)';", sw)
exp = os.environ.get('SW_VER')
if not m: err.append('sw.js 캐시 이름 없음')
elif exp and m.group(1) != exp: err.append(f'sw.js 캐시 이름 {m.group(1)} ≠ {exp}')
db = json.load(open(os.environ.get('ORG_CASES') or os.path.join(HERE, 'cases.json'), encoding='utf-8'))
for c in db['cases']:
    if not c.get('src'): err.append(f"근거 기사 없는 사건: {c.get('name')}")
    for s in c.get('src', []):
        if not str(s.get('u', '')).startswith('http'): err.append(f"링크 이상: {c.get('name')}")
if err:
    print('검사 실패:'); [print(' -', e) for e in err]; sys.exit(1)
print(f"검사 통과 · 사건 {len(db['cases'])}건 · 캐시 {m.group(1)}")
