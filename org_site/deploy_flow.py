"""중수청 조직도·사건현황 공개 사이트 자동 배포 (GitHub Actions에서 실행)

  python org_site/deploy_flow.py preview   빌드·검사 → Netlify 미리보기(draft) 배포 → 텔레그램 승인 버튼 발송
  python org_site/deploy_flow.py poll      텔레그램 버튼 확인 → 승인이면 그 미리보기본을 그대로 운영 반영 → 라이브 확인

규칙(인수인계 문서 261215):
- 올리는 폴더는 org_site/src/공개용/배포 하나뿐(다른 폴더 지정 불가)
- 운영 반영은 계장님 개인 대화의 '운영 반영' 버튼(본인 계정 id 확인)으로만
- 검사(check_site.py) 하나라도 실패하면 배포하지 않음
- 다른 사이트(imaginative-kashata-10da55)는 site_state.json의 site_id만 쓰므로 건드릴 수 없음
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, 'src', '공개용', '배포')
STATE = os.path.join(HERE, 'site_state.json')
PROD_CASES = os.path.join(HERE, 'prod_cases.json')     # 마지막 운영 반영 때의 사건 데이터(변경 비교용)
PEND_CASES = os.path.join(HERE, 'pending_cases.json')  # 승인 대기 중인 미리보기에 들어간 사건 데이터
KST = dt.timezone(dt.timedelta(hours=9))
TG_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TG_CHAT = os.getenv('TELEGRAM_CHAT_ID', '')               # 계장님 개인 대화(채널 아님)
NF_TOKEN = os.getenv('NETLIFY_AUTH_TOKEN', '')
NF_API = 'https://api.netlify.com/api/v1'


def load(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError:
        return default


def save(p, obj):
    json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def tg(method, **data):
    r = requests.post(f'https://api.telegram.org/bot{TG_TOKEN}/{method}', json=data, timeout=30).json()
    if not r.get('ok'):
        print('텔레그램 오류:', method, r.get('description'))
    return r


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


SN = {1: '접수·배당', 2: '조사', 3: '강제수사', 4: '송치·종결', 9: '타기관 이첩'}


def case_changes(old, new):
    """운영 사이트 대비 바뀐 사건 목록(새 사건 / 단계·진행 변경)."""
    ob = {c['id']: c for c in (old or {}).get('cases', [])}
    out = []
    for c in new['cases']:
        o = ob.get(c['id'])
        if not o:
            out.append(('신규', c))
        elif (o['stage'], o['prog'], o.get('dept'), o['name']) != (c['stage'], c['prog'], c.get('dept'), c['name']):
            tag = f"{SN[o['stage']]}→{SN[c['stage']]}" if o['stage'] != c['stage'] else '진행 갱신'
            out.append((tag, c))
    gone = [o for i, o in ob.items() if i not in {c['id'] for c in new['cases']}]
    out += [('삭제', o) for o in gone]
    return out


def preview():
    st = load(STATE)
    ver = st['sw_ver'] + 1
    env = dict(os.environ, SW_VER=f'jsc-org-v{ver}')
    subprocess.run(['bash', os.path.join(HERE, 'build_site.sh')], check=True, env=env)   # 검사 실패 시 여기서 중단
    new = load(os.path.join(HERE, 'cases.json'))
    ch = case_changes(load(PROD_CASES), new)
    force = os.getenv('FORCE', '').lower() == 'true'
    if not ch and not force:
        print('운영 사이트와 비교해 바뀐 사건 없음 - 배포하지 않음')
        if os.getenv('NOTIFY_NO_CHANGE', '').lower() == 'true':
            tg('sendMessage', chat_id=TG_CHAT, disable_notification=True, parse_mode='HTML',
               text=f"🗂 <b>조직도·사건현황</b> {new['asof']} 확인 결과 바뀐 사건이 없어 배포하지 않았습니다.")
        return 0
    if not NF_TOKEN:
        print('NETLIFY_AUTH_TOKEN 비밀값이 없습니다. GitHub 저장소 Settings > Secrets에 등록해 주세요.')
        tg('sendMessage', chat_id=TG_CHAT, disable_notification=True,
           text=f"🗂 조직도·사건현황 {new['asof']}: 바뀐 사건 {len(ch)}건이 있지만 Netlify 토큰(NETLIFY_AUTH_TOKEN)이 아직 등록되지 않아 미리보기를 만들지 못했습니다.")
        return 0
    msg = f"자동 미리보기 {new['asof']} 사건 {len(new['cases'])}건 v{ver}"
    out = subprocess.run(['npx', '-y', 'netlify-cli@27', 'deploy', '--dir', DIST, '--site', st['site_id'],
                          '--no-build', '--json', '--message', msg],
                         check=True, capture_output=True, text=True, env=os.environ).stdout
    d = json.loads(out[out.index('{'):])
    dep_id, url = d['deploy_id'], d.get('deploy_url') or d.get('url')
    for _ in range(10):                                   # 미리보기 주소가 실제로 열리는지
        try:
            if requests.get(url, timeout=20).status_code == 200:
                break
        except Exception:
            pass
        time.sleep(6)
    lines = []
    for tag, c in ch[:15]:
        lines.append(f"· [{tag}] {esc(c['name'][:40])} ({esc(c.get('office',''))} {esc(c.get('dept') or '부서 미상')})")
    if len(ch) > 15:
        lines.append(f'· 외 {len(ch) - 15}건')
    text = (f"🗂 <b>조직도·사건현황 업데이트 승인 요청</b>\n{new['asof']} 기준 · 바뀐 사건 {len(ch)}건\n\n" + '\n'.join(lines) +
            f"\n\n🔎 미리보기(아직 공개 주소에는 반영 전):\n{url}\n\n검사 통과 · 캐시 jsc-org-v{ver}\n"
            "확인 후 아래 버튼을 눌러 주세요. 버튼은 10분 안에 처리됩니다.")
    kb = {'inline_keyboard': [[{'text': '✅ 운영 사이트에 반영', 'callback_data': f'org:ok:{dep_id}'},
                               {'text': '⏸ 보류', 'callback_data': f'org:no:{dep_id}'}]]}
    r = tg('sendMessage', chat_id=TG_CHAT, text=text, parse_mode='HTML', reply_markup=kb, disable_web_page_preview=True)
    st['pending'] = {'deploy_id': dep_id, 'url': url, 'ver': ver, 'asof': new['asof'],
                     'changes': len(ch), 'msg_id': (r.get('result') or {}).get('message_id'),
                     'at': dt.datetime.now(KST).isoformat(timespec='minutes')}
    save(STATE, st)
    save(PEND_CASES, new)
    print('미리보기 배포', dep_id, url)
    return 0


def live_check(ver):
    base = load(STATE)['site_url']
    bad = []
    for _ in range(12):
        bad = []
        try:
            sw = requests.get(base + '/sw.js', timeout=20, headers={'Cache-Control': 'no-cache'}).text
            if f"const CACHE = 'jsc-org-v{ver}';" not in sw:
                bad.append('sw.js 캐시 이름이 아직 이전 것')
            for p in ['/', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png', '/robots.txt']:
                if requests.get(base + p, timeout=20).status_code != 200:
                    bad.append(f'{p} 응답 200 아님')
        except Exception as e:
            bad.append(str(e)[:80])
        if not bad:
            return []
        time.sleep(10)
    return bad


def poll():
    st = load(STATE)
    pend = st.get('pending')
    off = st.get('tg_offset')
    r = requests.get(f'https://api.telegram.org/bot{TG_TOKEN}/getUpdates',
                     params={'offset': off, 'timeout': 0, 'allowed_updates': json.dumps(['callback_query'])},
                     timeout=30).json()
    ups = r.get('result', [])
    if not ups:
        return 0
    st['tg_offset'] = ups[-1]['update_id'] + 1
    decision = None
    for u in ups:
        q = u.get('callback_query')
        if not q:
            continue
        m = re.fullmatch(r'org:(ok|no):(\w+)', q.get('data', ''))
        if not m:
            continue
        if str(q['from']['id']) != str(TG_CHAT):       # 계장님 본인 계정만
            tg('answerCallbackQuery', callback_query_id=q['id'], text='승인 권한이 없습니다.')
            continue
        if not pend or m.group(2) != pend['deploy_id']:
            tg('answerCallbackQuery', callback_query_id=q['id'], text='이미 처리됐거나 지난 요청입니다.')
            continue
        decision = m.group(1)
        tg('answerCallbackQuery', callback_query_id=q['id'], text='운영 반영을 시작합니다.' if decision == 'ok' else '보류했습니다.')
    if decision == 'no':
        if pend.get('msg_id'):
            tg('editMessageReplyMarkup', chat_id=TG_CHAT, message_id=pend['msg_id'], reply_markup={'inline_keyboard': []})
        tg('sendMessage', chat_id=TG_CHAT, text=f"⏸ {pend['asof']} 사건현황 업데이트를 보류했습니다. 운영 사이트는 그대로입니다.")
        st['pending'] = None
    elif decision == 'ok':
        rr = requests.post(f"{NF_API}/sites/{st['site_id']}/deploys/{pend['deploy_id']}/restore",
                           headers={'Authorization': f'Bearer {NF_TOKEN}'}, timeout=60)
        if rr.status_code >= 300:
            tg('sendMessage', chat_id=TG_CHAT, text=f'⚠️ 운영 반영 실패(Netlify {rr.status_code}). 운영 사이트는 그대로입니다.')
            save(STATE, st)
            return 1
        bad = live_check(pend['ver'])
        if pend.get('msg_id'):
            tg('editMessageReplyMarkup', chat_id=TG_CHAT, message_id=pend['msg_id'], reply_markup={'inline_keyboard': []})
        if bad:
            tg('sendMessage', chat_id=TG_CHAT, text='⚠️ 운영 반영은 요청됐지만 라이브 확인에서 문제가 있습니다: ' + ' / '.join(bad))
        else:
            tg('sendMessage', chat_id=TG_CHAT, parse_mode='HTML', disable_web_page_preview=True,
               text=f"✅ <b>운영 사이트 반영 완료</b> ({pend['asof']}, 바뀐 사건 {pend['changes']}건)\n"
                    f"{st['site_url']}\n라이브 확인: sw.js jsc-org-v{pend['ver']} · 주요 파일 응답 정상")
        st['sw_ver'] = pend['ver']
        st['last_prod'] = {'deploy_id': pend['deploy_id'], 'date': dt.datetime.now(KST).date().isoformat(), 'cases_asof': pend['asof']}
        st['pending'] = None
        save(PROD_CASES, load(PEND_CASES))
    save(STATE, st)
    return 0


if __name__ == '__main__':
    sys.exit({'preview': preview, 'poll': poll}[sys.argv[1]]())
