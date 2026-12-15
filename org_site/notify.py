"""사건현황 데이터가 바뀌면 계장님 텔레그램으로 알림(배포는 PC에서 '조직도_사건현황_올리기.bat'으로)."""
import json, os, subprocess, sys
import requests
HERE = os.path.dirname(os.path.abspath(__file__))
SN = {1: '접수·배당', 2: '조사', 3: '강제수사', 4: '송치·종결', 9: '타기관 이첩'}
before = os.getenv('BEFORE', '')
new = json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))
old = None
if before and set(before) != {'0'}:
    try:
        old = json.loads(subprocess.run(['git', 'show', f'{before}:org_site/cases.json'], capture_output=True, text=True, check=True).stdout)
    except Exception:
        old = None
ob = {c['id']: c for c in (old or {}).get('cases', [])}
ch = []
for c in new['cases']:
    o = ob.get(c['id'])
    if old is not None and not o:
        ch.append(('신규', c))
    elif o and (o['stage'], o['prog'], o.get('dept'), o['name']) != (c['stage'], c['prog'], c.get('dept'), c['name']):
        ch.append((f"{SN[o['stage']]}→{SN[c['stage']]}" if o['stage'] != c['stage'] else '진행 갱신', c))
esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
if os.getenv('EVENT') == 'workflow_dispatch' or not ch:
    text = f"🗂 <b>조직도·사건현황</b> {new['asof']} 확인 결과 바뀐 사건이 없습니다. (사건 {len(new['cases'])}건)"
    silent = True
else:
    lines = [f"· [{t}] {esc(c['name'][:40])} ({esc(c.get('office',''))} {esc(c.get('dept') or '부서 미상')})" for t, c in ch[:20]]
    if len(ch) > 20: lines.append(f'· 외 {len(ch)-20}건')
    text = (f"🗂 <b>조직도·사건현황 데이터 갱신</b> ({new['asof']}, 바뀐 사건 {len(ch)}건)\n\n" + '\n'.join(lines) +
            "\n\n공개 사이트에는 아직 반영 전입니다. PC 작업 폴더의 <b>조직도_사건현황_올리기.bat</b>을 실행하면 "
            "빌드·검사 후 확인을 거쳐 올라갑니다.")
    silent = False
r = requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
                  json={'chat_id': os.environ['TELEGRAM_CHAT_ID'], 'text': text, 'parse_mode': 'HTML',
                        'disable_notification': silent, 'disable_web_page_preview': True}, timeout=30).json()
print('텔레그램', r.get('ok'), r.get('description', ''))
print(text)
