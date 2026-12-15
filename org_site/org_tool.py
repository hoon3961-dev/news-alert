"""매일 사건현황 반영용 도구 (Claude 예약 작업이 사용)

  python org_site/org_tool.py prepare [--end 2026-12-16T09:00] [--hours 24]
      전일 09:00 ~ 당일 09:00(KST) 사이에 수집된 기사를 state.json의 git 기록에서 모아
      /tmp/org_input.json 에 저장(본문 포함, 저장소에 올리지 않음).
      사건과 관련 있어 보이는 기사(후보)와 본문이 비어 제목만 있는 후보를 나눠 보여 줌.
  python org_site/org_tool.py check
      cases.json 형식 검사(필수 항목·날짜 형식·단계 값·근거 링크).
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
KST = dt.timezone(dt.timedelta(hours=9))
SPECIAL_DEPTS = {'내란 합동 특별수사본부'}   # 조직도에 없는 합동 조직(사건현황 탭에만 표시)
OFFICES = {'서울', '수원', '대전', '대구', '부산', '광주', '(지방청 미상)'}
CASE_KW = re.compile(r'송치|구속|체포|압수수색|영장|배당|고발|고소|이첩|이송|수사 ?착수|입건|소환|출국금지|기소|수사 ?의뢰|통보')
JSC_KW = re.compile(r'중수청|중대범죄수사청|수사청')


def git(*a):
    return subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True, check=True).stdout


def prepare(end=None, hours=24):
    now = dt.datetime.now(KST)
    end = dt.datetime.fromisoformat(end).replace(tzinfo=KST) if end else now.replace(hour=9, minute=0, second=0, microsecond=0)
    if not end.tzinfo:
        end = end.replace(tzinfo=KST)
    start = end - dt.timedelta(hours=hours)
    since = (start - dt.timedelta(hours=6)).isoformat()
    revs = git('log', f'--since={since}', '--format=%H', '--', 'state.json').split()
    pool = {}
    for rev in revs + ['WORKTREE']:
        try:
            s = json.load(open(os.path.join(REPO, 'state.json'), encoding='utf-8')) if rev == 'WORKTREE' \
                else json.loads(git('show', f'{rev}:state.json'))
        except Exception:
            continue
        for k in ('pending', 'audio_log'):
            for a in s.get(k) or []:
                if not isinstance(a, dict) or not a.get('url'):
                    continue
                c = pool.get(a['url'])
                if not c or len(a.get('body') or '') > len(c.get('body') or ''):
                    pool[a['url']] = a
    used = set()
    try:
        for c in json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))['cases']:
            used |= {s['u'] for s in c['src']}
    except Exception:
        pass
    arts = []
    for a in pool.values():
        try:
            t = dt.datetime.fromisoformat(a.get('pub') or a.get('found'))
        except Exception:
            continue
        if not (start <= t < end):
            continue
        text = (a.get('title') or '') + ' ' + (a.get('body') or '')
        arts.append({'pub': t.isoformat(timespec='minutes'), 'press': a.get('press', ''), 'title': a.get('title', ''),
                     'url': a['url'], 'body': a.get('body') or '', 'jsc': str(a.get('jsc')) == 'True',
                     'cand': bool(JSC_KW.search(text) and CASE_KW.search(text)), 'in_cases': a['url'] in used})
    arts.sort(key=lambda a: a['pub'])
    for i, a in enumerate(arts, 1):
        a['id'] = i
    json.dump({'start': start.isoformat(), 'end': end.isoformat(), 'articles': arts},
              open('/tmp/org_input.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    cand = [a for a in arts if a['cand']]
    tonly = [a for a in arts if not a['body'] and CASE_KW.search(a['title'])]
    print(f"기간 {start:%m-%d %H:%M} ~ {end:%m-%d %H:%M} · 기사 {len(arts)}건 · 사건 후보 {len(cand)}건 · "
          f"제목만 있는 사건성 기사 {len(tonly)}건 · 저장 /tmp/org_input.json")
    for a in cand:
        print(f"[{a['id']}] {a['pub'][5:16]} {a['press']} | {a['title'][:60]}{' (대장에 이미 있음)' if a['in_cases'] else ''}")
    if tonly:
        print('--- 본문 없이 제목만 있는 기사(웹에서 원문 확인 필요) ---')
        for a in tonly:
            print(f"[{a['id']}] {a['pub'][5:16]} {a['press']} | {a['title'][:60]}")


def check():
    db = json.load(open(os.path.join(HERE, 'cases.json'), encoding='utf-8'))
    err = []
    iso = re.compile(r'^\d{4}-\d{2}-\d{2}$')
    if not iso.match(db.get('asof', '')):
        err.append('asof 날짜 형식')
    ids = [c.get('id') for c in db['cases']]
    if len(ids) != len(set(ids)):
        err.append('id 중복')
    for c in db['cases']:
        n = c.get('name', '?')
        for k in ('id', 'office', 'dept', 'name', 'charge', 'stage', 'prog', 'last', 'recv', 'src', 'lv', 'note'):
            if k not in c:
                err.append(f'{n}: {k} 없음')
        if c.get('office') not in OFFICES:
            err.append(f"{n}: office 값 {c.get('office')}")
        if c.get('stage') not in (1, 2, 3, 4, 9):
            err.append(f'{n}: stage 값')
        if c.get('lv') not in ('A', 'B', 'C'):
            err.append(f'{n}: lv 값')
        for k in ('last', 'recv'):
            if c.get(k) and not iso.match(c[k]):
                err.append(f'{n}: {k} 날짜 형식')
        if not c.get('src'):
            err.append(f'{n}: 근거 기사 없음')
        for s in c.get('src', []):
            if not iso.match(s.get('d', '')) or not str(s.get('u', '')).startswith('http') or not s.get('p') or not s.get('t'):
                err.append(f'{n}: 근거 기사 항목 형식')
        if c.get('lv') == 'A' and len(c.get('src', [])) < 2:
            err.append(f'{n}: A(기사 2건 이상 일치)인데 근거 기사 1건')
    dj = json.load(open(os.path.join(HERE, 'depts.json'), encoding='utf-8'))
    oid = {'서울': 'seoul', '수원': 'suwon', '대전': 'daejeon', '대구': 'daegu', '부산': 'busan', '광주': 'gwangju'}
    for c in db['cases']:
        o = oid.get(c.get('office'))
        names = set()
        for b, dv in (dj['bureaus'].get(o) or {}).items():
            names |= {b, *dv}
        if c.get('dept') and c['dept'] not in names and c['dept'] not in SPECIAL_DEPTS:
            err.append(f"{c.get('name')}: 수사부서 '{c['dept']}'가 {c.get('office')}청 조직도에 없음(depts.json 이름으로)")
    if err:
        print('cases.json 문제:'); [print(' -', e) for e in err]; sys.exit(1)
    print(f"cases.json 정상 · 사건 {len(db['cases'])}건 · 기준일 {db['asof']}")


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['prepare']:
        end = a[a.index('--end') + 1] if '--end' in a else None
        hours = int(a[a.index('--hours') + 1]) if '--hours' in a else 24
        prepare(end, hours)
    elif a[:1] == ['check']:
        check()
    else:
        print(__doc__)
