"""Claude가 브리핑 원고를 직접 쓸 때 쓰는 도구(AI 호출 없음)

  python brief_tool.py prepare [아침|오후]        → 이번 브리핑에 들어갈 기사 목록(본문 포함)을 brief_input.json으로
  python brief_tool.py prepare 아침 --test 24     → 시험: 최근 24시간 기사로("test": true를 원고 파일에 그대로 넣으면 발송 기록을 안 바꿈)
  python brief_tool.py check briefs/파일.json     → 원고·카드를 원문과 기계적으로 대조해 문제 목록 출력(문제 있으면 종료 코드 1)
  python brief_tool.py preview briefs/파일.json   → GitHub과 같은 틀로 카드 그림을 미리 만들어 preview/sheet.png로(눈으로 확인)
  python brief_tool.py publish briefs/파일.json   → 점검 통과 시 저장소에 올리고 GitHub에 발송 요청

원고 파일 형식(briefs/YYYYMMDD_HHMM.json):
{
  "label": "아침",                      # 아침 | 오후
  "since": "...", "cut": "...",          # prepare가 알려 준 값 그대로
  "paras": [{"text": "사안 문단(넘김말·첫머리·맺음말 없이)", "sources": ["a3", "a7"]}],
  "cards": [{"tag": "수사", "headline": "30자 이내", "lead": "무슨 일인지 한 문장(80자 이내)",
             "points": ["보충 요점 1~3개(50자 이내)"],
             "stat": {"big": "900", "unit": "명+", "desc": "설명", "bar": 76, "after": 2},   # 선택: 숫자 강조 칸(after: 그 숫자를 말한 문장 아래 — "lead" 또는 요점 번호)
             "viz": {"type": "ratio", "title": "시각화 장 제목", "data": {...}},                         # 선택: 시각화 1장 추가
             "sources": ["a3"]}],   # 사안당 글 카드 1장 + (viz가 있으면) 시각화 1장 = 최대 2장. viz 형식은 cards_v2.py 머리말
  "articles": {"a3": {"title": "...", "press": "...", "url": "..."}},   # prepare의 기사 정보 그대로
  "title_only": ["본문을 못 읽어 원고에서 뺀 기사 제목"],
  "more": 0,
  "check": "점검 결과 한 줄(예: 기사 9건 원문 대조 · 고친 문장 2개)"
}
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_alert as n  # noqa: E402

REPO = "hoon3961-dev/news-alert"
BANNED = [  # 지금까지 지적된 표현(평가·전망·해설, 소속 변화 등)
    (r"관할하게 (?:됩니다|된|됨)|산하(?:가|로) (?:됐|되었|됩니다|놓이)", "소속·관할이 새로 바뀌는 표현(원래 행안부 소속)"),
    (r"떠올랐습니다|부상했습니다|도마에 올랐습니다|셈입니다|전망입니다|것으로 보입니다|중요해질 것", "앵커가 단정하는 평가·전망"),
    (r"그쳤습니다|그치고 있습니다|불과했습니다", "평가가 섞인 끝맺음('~였습니다'로)"),
    (r"(?<![가-힣])(?:드문|이례적)", "원문에 없는 평가일 가능성"),
    (r"(?<![가-힣])(?:오늘|어제|내일|그제|지난주|이번 주)(?![가-힣])", "상대 날짜(날짜로 쓸 것)"),
    (r"퍼센트인 [\d,]+\s*[억만조]", "숫자 겹치기('~인 금액')"),
    (r"^(?:먼저|이어서|다음 소식|마지막 소식)", "넘김말은 프로그램이 붙임"),
    (r"[一-鿿]", "한자(한글로)"),
    (r"[()\[\]「」『』\"“”]", "괄호·따옴표"),
    (r"내용입니다|로 보도됐습니다", "기사 설명투"),
]


def _state():
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json"), encoding="utf-8"))


def prepare(label="", hours=0, test=False):
    now = dt.datetime.now(n.KST)
    st = _state()
    holiday = now.weekday() >= 5 or now.date() in n._kr_holidays()
    label = label or ("아침" if now.hour < 12 else "오후")
    since = dt.datetime.fromisoformat(st["audio_cut"]) if st.get("audio_cut") else now - dt.timedelta(hours=14)
    if hours:                                       # 시험: 최근 N시간 기사로(발송 범위·시각 기록은 바꾸지 않음)
        since = now - dt.timedelta(hours=hours)
    recs = [n.from_record(r) for r in st.get("audio_log", []) if dt.datetime.fromisoformat(r["found"]) > since]
    recs = [r for r in recs if not n.is_photo(r)]
    arts, seen_u = {}, set()
    for k, r in enumerate(sorted(recs, key=lambda x: x["found"]), 1):
        if r["url"] in seen_u:
            continue
        seen_u.add(r["url"])
        body = (r.get("body") or "").strip()
        words = [w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", re.sub(r"\[[^\]]*\]", " ", r["title"])) if w not in n._STOP]
        head_ = re.sub(r"(\.\.\.|…)$", "", re.sub(r"\[[^\]]*\]", "", r["title"])).strip()
        rest = body.replace(head_, " ", 1) if head_ else body   # 본문 맨 앞에 제목만 붙고 나머지는 딴 내용인 경우 제목은 빼고 봄
        hit = sum(1 for w in set(words) if w in rest)
        if body and hit < min(2, len(set(words))):                      # 본문 자리에 다른 기사·광고가 잡힌 경우(11.27. 세계일보) → 본문 없음으로
            body = ""
        arts[f"a{k}"] = {"title": r["title"], "press": r["press"], "url": r["url"], "pub": r["pub"].isoformat(),
                         "summary": r.get("summary") or "", "body": body}
    out = {"label": label, "test": test, "now": now.isoformat(), "since": since.isoformat(), "cut": now.isoformat(),
           "briefing_day": not holiday, "intro": n.intro_text(label, now),
           "articles": arts,
           "title_only_ids": [i for i, a in arts.items() if not a["body"]]}
    json.dump(out, open("brief_input.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"브리핑 날: {'예' if not holiday else '아니오(주말·공휴일)'} · {label} · 기사 {len(arts)}건"
          f"(본문 없음 {len(out['title_only_ids'])}건) · 범위 {since:%m-%d %H:%M}~{now:%m-%d %H:%M} → brief_input.json")


def design_check(v: dict) -> list:
    """디자인 점검 목록(design_checklist.md) 중 자동으로 잡을 수 있는 것"""
    t, d, out = v.get("type"), v.get("data") or {}, []
    if t == "stance" and not ((d.get("a") or {}).get("quote") and (d.get("b") or {}).get("quote")):
        out.append("입장(stance)은 양쪽 발언을 모두 실어야 함")
    if t == "ask" and not (d.get("answer") and d.get("ask")):
        out.append("요청·응답(ask)은 요청과 응답이 모두 기사에 있을 때만")
    if t == "parties" and len(d.get("rows", [])) < 3:
        out.append("기관별 입장(parties)은 3곳 이상일 때만 — 두 기관이면 ask·table·stance")
    if t == "timeline":
        bad = [s_.get("when") for s_ in d.get("steps", []) if not re.search(r"\d+\s*(?:월|일|년)|\d{4}", s_.get("when") or "")]
        if bad:
            out.append(f"타임라인 시점 칸은 날짜만: {bad}")
    if t == "vs":
        na, nb = len((d.get("a") or {}).get("points", [])), len((d.get("b") or {}).get("points", []))
        if abs(na - nb) >= 2:
            out.append(f"VS 양쪽 요점 수 차이가 큼({na} vs {nb}) — 비슷하게 맞추면 칸이 고르게 보임")
    return out


def check(path):
    d = json.load(open(path, encoding="utf-8"))
    st = _state()
    by_url = {r["url"]: r for r in st.get("audio_log", [])}
    arts = d.get("articles", {})
    now = dt.datetime.fromisoformat(d["now"]) if d.get("now") else dt.datetime.now(n.KST)   # 지난 날짜 시험용
    probs = []

    def src_of(ids):
        g = []
        for i in ids:
            a = arts.get(i)
            if not a:
                probs.append(f"없는 기사 id: {i}")
                continue
            r = by_url.get(a["url"]) or {}
            g.append({"title": a["title"], "summary": r.get("summary") or "", "body": r.get("body") or a.get("body") or ""})
        return g

    def lint(where, text, ids):
        g = src_of(ids)
        if not g:
            probs.append(f"{where}: 근거 기사(sources) 없음")
            return
        if not any(x["body"] for x in g):
            probs.append(f"{where}: 근거 기사 본문이 없음(제목뿐) → 원고에서 빼고 title_only로")
        src = n._src_text(g)
        for sent in re.split(r"(?<=[.?!])\s+", text):
            bad = n.unsupported(sent, src, now)
            if bad:
                probs.append(f"{where}: 원문에 없는 숫자·기관명 {', '.join(bad)} | {sent[:60]}")
        for pat, why in BANNED:
            for sent in re.split(r"(?<=[.?!])\s+", text):
                if re.search(pat, sent) and not (why.startswith("앵커") and n._SAID.search(sent)):
                    probs.append(f"{where}: {why} | {sent[:60]}")
    if d.get("label") not in ("아침", "오후"):
        probs.append("label은 아침 또는 오후")
    for k, p in enumerate(d.get("paras", []), 1):
        lint(f"원고 {k}문단", p.get("text", ""), p.get("sources", []))
        for sent in re.split(r"(?<=[.?!])\s+", p.get("text", "").strip()):
            if sent and not re.search(r"(니다|니까)[.?!]?$", sent):
                probs.append(f"원고 {k}문단: '~습니다/~입니다'로 끝나지 않음 | {sent[:50]}")
            if len(sent) > 95:
                probs.append(f"원고 {k}문단: 문장이 김({len(sent)}자) | {sent[:40]}")
    import cards_v2
    cs = d.get("cards", [])
    n_pg = 3 + sum(1 + len(cards_v2.viz_list(c)) for c in cs)
    if len(cs) > n.CARD_MAX:
        probs.append(f"카드: 사안은 {n.CARD_MAX}개까지(지금 {len(cs)}개)")
    for k, c in enumerate(cs, 1):
        src = n._src_text(src_of(c.get("sources", [])))
        ids = c.get("sources", [])
        pn = n.press_name(arts[ids[0]].get("press", "")) if ids and ids[0] in arts else "가"
        if not re.search(r"[가-힣]", pn) and re.search(r"[a-z.]", pn):   # YTN·KBS 같은 대문자 약칭은 통과
            probs.append(f"카드 {k}: 출처가 한글 언론사 이름이 아님({n.press_name(arts[ids[0]].get('press', ''))}) → press_name 사전에 추가 필요")
        if len(c.get("headline", "")) > 30:
            probs.append(f"카드 {k}: 제목이 김({len(c['headline'])}자)")
        if not 1 <= len(c.get("points", [])) <= 3:
            probs.append(f"카드 {k}: 요점은 1~3개")
        if c.get("tag") not in n.CARD_TAGS:
            probs.append(f"카드 {k}: tag는 {', '.join(n.CARD_TAGS)} 중 하나")
        if len(c.get("lead", "")) > 80:
            probs.append(f"카드 {k}: 핵심 문장이 김({len(c['lead'])}자)")
        texts = [c.get("headline", ""), c.get("lead", "")] + c.get("points", [])
        st = c.get("stat") or {}
        if st:
            texts += [str(st.get("big", "")) + str(st.get("unit", "")), st.get("desc", "")]
        for v in ([c.get("viz")] if c.get("viz") else []) + list(c.get("more_viz") or []):
            if not v.get("lead"):
                probs.append(f"카드 {k}: 시각화 장에 그림 위 한 문장(viz.lead)이 없음")
            elif len(v["lead"]) > 70:
                probs.append(f"카드 {k}: 시각화 한 문장이 김({len(v['lead'])}자)")
            if v.get("type") not in cards_v2.RENDER:
                probs.append(f"카드 {k}: viz.type은 {', '.join(cards_v2.RENDER)} 중 하나")
            probs += [f"카드 {k}: {x}" for x in design_check(v)]
            texts += cards_v2.viz_texts(v)
            if any(ln.get("km") for ln in (v.get("data") or {}).get("links", [])):
                probs.append(f"카드 {k}: 지도 직선거리(km:true)는 기사 밖 숫자라 쓰지 않음(11.28. 결정) — 거리는 기사에 있을 때 label로")
        for t in texts:
            if not t:
                continue
            if t in c.get("points", []) and len(t) > 50:
                probs.append(f"카드 {k}: 요점이 김({len(t)}자) | {t[:30]}")
            bad = n.unsupported(re.sub(r"<[^>]+>", " ", t), src, now)
            if bad:
                probs.append(f"카드 {k}: 원문에 없는 숫자·기관명 {', '.join(bad)} | {t[:40]}")
            if re.search(r"관할하게|산하(?:가|로) 됨|[一-鿿]", t):
                probs.append(f"카드 {k}: 소속 변화 표현·한자 | {t[:40]}")
    if not d.get("paras"):
        probs.append("원고 문단이 없음")
    for x in probs:
        print("문제 " + x)
    print("점검 통과" if not probs else f"문제 {len(probs)}건 — 고친 뒤 다시 check")
    return not probs


def preview(path):
    """GitHub이 만들 것과 같은 틀로 카드 그림을 미리 만들고 한 장으로 모은 그림(preview/sheet.png)을 만듦 → 눈으로 확인"""
    d = json.load(open(path, encoding="utf-8"))
    arts = d.get("articles", {})
    now = dt.datetime.fromisoformat(d["now"]) if d.get("now") else dt.datetime.now(n.KST)   # 지난 날짜 시험용
    use, cards = [], []
    for c in d.get("cards", [])[:n.CARD_MAX]:
        g = [arts[i] for i in c.get("sources", []) if i in arts]
        if not g:
            continue
        use.append(g)
        cards.append(n.card_fields(c))
    if not cards:
        print("카드 없음")
        return
    sources = [n.press_name(g[0]["press"]) + (f" 외 {len(g) - 1}건" if len(g) > 1 else "") for g in use]
    import cards_v2
    since = dt.datetime.fromisoformat(d["since"]) if d.get("since") else now - dt.timedelta(hours=14)
    until = min(dt.datetime.fromisoformat(d["cut"]), now) if d.get("cut") else now
    pages = cards_v2.build(cards, sources, now, d["label"], since, until, fit=False)   # 실제 발송과 같게(장수 제한 없음)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview")
    for f in os.listdir(out) if os.path.isdir(out) else []:
        if f.startswith("card_"):
            os.remove(os.path.join(out, f))
    paths = n.render_cards(pages, out, 1080)
    print("카드 모양 점검:", "문제 없음" if not n.LAST_LINT else "")
    for k, p_ in n.LAST_LINT:
        print(f"  {k}쪽 · {p_}")
    try:                                            # 한눈에 보도록 4장씩 한 줄로 모은 그림
        from PIL import Image
        ims = [Image.open(p_).resize((540, 540)) for p_ in paths]
        cols = 4
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 560 + 20, rows * 560 + 20), "#cfd6df")
        for i, im in enumerate(ims):
            sheet.paste(im, (20 + (i % cols) * 560, 20 + (i // cols) * 560))
        sheet.save(os.path.join(out, "sheet.png"))
        print(f"미리보기: {os.path.join(out, 'sheet.png')} (카드 {len(paths)}장, 낱장은 {out}/card_N.png)")
    except Exception as e:
        print(f"미리보기 낱장: {out} ({type(e).__name__})")


def speak(path):
    """음성 엔진이 실제로 읽을 글(소리 나는 대로)을 보여 주고, 엉뚱하게 읽힐 수 있는 곳을 짚는다(11.29.)"""
    import datetime as dt
    import re
    import news_alert as n
    d = json.load(open(path, encoding="utf-8"))
    now = dt.datetime.fromisoformat(d["now"]) if d.get("now") else dt.datetime.now(n.KST)
    body = [(k, n._plain(n._fix_facts(p_["text"].strip()), "")) for k, p_ in enumerate(d["paras"], 1)]
    raw = n._transitions(n.intro_text(d["label"], now), body, n.closing_text(d["label"], now, int(d.get("more") or 0)))
    spoken = n.speakable(raw, sound=True)
    risky = [
        (r"\d+", "숫자가 그대로 남음(엔진이 읽는 방식이 흔들림)"),
        (r"[A-Za-z]{2,}", "영문이 남음(한글 소리로)"),
        (r"[·/~→()\[\]%]", "기호가 남음"),
    ]
    probs = 0
    for i, para in enumerate([x for x in spoken.split("\n") if x.strip()], 1):
        print(f"[{i}] {para}")
        for pat, why in risky:
            for m in re.finditer(pat, para):
                probs += 1
                print(f"    ⚠ {why}: …{para[max(0, m.start() - 8):m.end() + 8]}…")
    # 12.01. 소리 표기로 바뀐 말 목록: 규칙이 잘못돼 엉뚱하게 읽히는 말(예: 자격→자껵)을 보내기 전에 눈으로 대조
    import collections
    plain = n.speakable(raw, sound=False)
    chg = collections.Counter()
    for pat, rep in n._SOUND:
        for m in re.finditer(pat, plain):
            w = m.group(0)
            out = rep(m) if callable(rep) else re.sub(pat, rep, w)
            if out != w and not re.search(r"\d", w):
                chg[f"{w}→{out}"] += 1
    if chg:
        print("\n소리 표기로 바뀐 말(표준 발음과 맞는지 대조): " + ", ".join(f"{k}" + (f"×{v}" if v > 1 else "") for k, v in chg.items()))
    rv = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sound_reviewed.json"), encoding="utf-8")))
    for k in chg:
        if k not in rv:
            probs += 1
            print(f"    ⚠ 검토 안 된 소리 변환: {k} — 표준 발음과 맞으면 sound_reviewed.json에 추가, 아니면 news_alert._SOUND 규칙을 고칠 것")
    print(f"\n음성 글 {len(spoken)}자 · 확인할 곳 {probs}개")
    return probs == 0


def publish(path):
    if not check(path):
        sys.exit(1)
    print("\n── 음성으로 읽힐 글 점검(12.01. 사용자 지시: 발송 전에 반드시) ──")
    if not speak(path):
        print("음성 글에 확인할 곳이 있어 발송을 중단합니다. 위 ⚠를 고친 뒤 다시 publish 하세요.")
        sys.exit(1)
    root = os.path.dirname(os.path.abspath(__file__))
    rel = os.path.relpath(os.path.abspath(path), root)
    run = lambda *a: subprocess.run(a, cwd=root, check=True)  # noqa: E731
    run("git", "add", rel)
    run("git", "commit", "-q", "-m", f"브리핑 원고 {os.path.basename(rel)} [skip ci]")
    for _ in range(3):
        if subprocess.run(["git", "pull", "-q", "--rebase", "--autostash", "origin", "main"], cwd=root).returncode == 0 and \
                subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=root).returncode == 0:
            break
    else:
        sys.exit("올리기 실패")
    run("gh", "api", "-X", "POST", f"repos/{REPO}/actions/workflows/news-alert.yml/dispatches",
        "-f", "ref=main", "-f", f"inputs[brief_file]={rel}")
    print(f"발송 요청 완료: {rel} (1~3분 뒤 텔레그램 도착)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prepare":                            # prepare [아침|오후] [--test 시간]
        args = sys.argv[2:]
        hrs = int(args[args.index("--test") + 1]) if "--test" in args else 0
        prepare(next((x for x in args if x in ("아침", "오후")), ""), hrs, bool(hrs))
    elif cmd == "check":
        sys.exit(0 if check(sys.argv[2]) else 1)
    elif cmd == "preview":
        preview(sys.argv[2])
    elif cmd == "speak":                            # 음성 엔진이 읽을 글과 위험한 곳
        speak(sys.argv[2])
    elif cmd == "publish":
        publish(sys.argv[2])
    else:
        print(__doc__)
