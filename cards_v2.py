"""카드뉴스 2판(정사각 1080×1080): 표지 → 목차 → 사안 카드(사안당 1~2장) → 마무리.

사안 카드 데이터(원고 파일 cards[] 한 개):
  {"tag": "수사", "headline": "제목", "lead": "무슨 일인지 한 문장", "points": ["보충 요점", "..."],
   "stat": {"big": "900", "unit": "명+", "desc": "설명", "bar": 76, "after": 2},   # 선택
   "viz": {"type": "ratio|hbar|vs|timeline|flow|route|tree|grid|quote|waffle", "title": "시각화 장 제목", "data": {...}},  # 선택
   "sources": ["a3"]}
- 사안마다 글 카드 1장이 기본. viz가 있으면 바로 뒤에 시각화 1장을 더 붙임(사안당 최대 2장).
- 글자에는 <br>, <b>만 허용(나머지는 그대로 글자로 표시).
"""
import base64
import html
import os
import re

B1, B2, DEEP, PALE, BG, LINE, TXT, SUB, WARN = (
    "#3A74FF", "#1534C4", "#0E2148", "#DCE6FF", "#E9EEF6", "#D5DDEB", "#1B2A3D", "#5B6B82", "#E4572E")
ACC = "#BFD3FF"
COLORS = {"main": B2, "light": B1, "warn": WARN, "soft": "#9DB4E8", "pale": PALE}
FONT = 'font-family:Pretendard,"Noto Sans KR","Noto Sans CJK KR",sans-serif;letter-spacing:-0.5px;word-break:keep-all;overflow-wrap:break-word;'
VIZ_TYPES = ("ratio", "hbar", "vs", "timeline", "flow", "route", "tree", "grid", "quote", "waffle")
KIND = dict(ratio="비율", hbar="막대그래프", vs="비교", timeline="타임라인", flow="흐름도", route="연결도",
            tree="구조도", grid="항목 정리", quote="발언", waffle="한눈에 보기")
WD = "월화수목금토일"


def t(s) -> str:
    """글자 안전 처리: <br>, <b>만 살림"""
    s = html.escape(str(s or ""))
    return re.sub(r"&lt;(/?b|br\s*/?)&gt;", r"<\1>", s)


def _asset(name: str) -> str:
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name)
    return "data:image/png;base64," + base64.b64encode(open(fp, "rb").read()).decode() if os.path.exists(fp) else ""


def page(body: str) -> str:
    return ("<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><style>*{margin:0;padding:0;box-sizing:border-box}"
            "html,body{width:1080px;height:1080px;overflow:hidden}body{word-break:keep-all;text-wrap:pretty}</style></head><body>" + body + "</body></html>")


def band(date_label: str, pg: str) -> str:
    return (f"<div style='background:linear-gradient(90deg,{B1},{B2});color:#fff;border-radius:32px 32px 0 0;padding:28px 48px 68px;display:flex;align-items:center'>"
            f"<div style='border-left:3px solid #fff;padding-left:16px;font-size:22px;font-weight:500;letter-spacing:2px;line-height:1.5'>PRESS BRIEFING<br>{t(date_label)}</div>"
            f"<div style='margin-left:auto;font-size:24px;font-weight:700;opacity:.9'>{pg}</div></div>")


def shell(date_label: str, pg: str, inner: str, pad: str = "36px 52px 26px") -> str:
    return page(f"<div style='width:1080px;height:1080px;background:{BG};color:{DEEP};{FONT}padding:40px 48px 48px;display:flex;flex-direction:column'>"
                + band(date_label, pg) +
                f"<div style='flex:1;min-height:0;margin-top:-40px;background:#fff;border-radius:32px;padding:{pad};display:flex;flex-direction:column;box-shadow:0 8px 24px rgba(14,33,72,.08)'>"
                + inner + "</div></div>")


def head(no: int, tag: str, right: str = "") -> str:
    return (f"<div style='display:flex;align-items:center;gap:14px'>"
            f"<div style='width:56px;height:56px;border-radius:50%;background:{B2};color:#fff;display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:500'>{no:02d}</div>"
            f"<span style='font-size:23px;font-weight:700;color:{B2};background:{PALE};border-radius:999px;padding:5px 18px'>{t(tag)}</span>"
            + (f"<span style='margin-left:auto;font-size:20px;font-weight:700;color:{SUB}'>{t(right)}</span>" if right else "") + "</div>")


def _hsize(s: str, big=52, mid=46, small=40) -> int:
    n = len(re.sub(r"<[^>]+>", "", s))
    return big if n <= 18 else mid if n <= 24 else small


# ───────── 표지 ─────────
_PAPER = ("<svg viewBox='0 0 420 380' width='450' height='407' aria-hidden='true' style='display:block'>"
          "<rect x='70' y='30' width='270' height='300' rx='16' fill='#DCE7FF' transform='rotate(-9 205 180)'/>"
          "<rect x='60' y='50' width='280' height='300' rx='16' fill='#FFFFFF'/>"
          "<rect x='90' y='84' width='170' height='24' rx='6' fill='#1F5BD8'/>"
          "<rect x='90' y='124' width='220' height='10' rx='5' fill='#C9D6EE'/><rect x='90' y='144' width='200' height='10' rx='5' fill='#C9D6EE'/>"
          "<rect x='90' y='174' width='100' height='86' rx='8' fill='#BFD3FF'/>"
          "<rect x='206' y='178' width='104' height='10' rx='5' fill='#C9D6EE'/><rect x='206' y='198' width='90' height='10' rx='5' fill='#C9D6EE'/>"
          "<rect x='206' y='218' width='100' height='10' rx='5' fill='#C9D6EE'/>"
          "<rect x='90' y='282' width='220' height='10' rx='5' fill='#C9D6EE'/><rect x='90' y='302' width='160' height='10' rx='5' fill='#C9D6EE'/>"
          "<circle cx='318' cy='262' r='60' fill='rgba(255,255,255,0.35)' stroke='#0E2148' stroke-width='18'/>"
          "<line x1='362' y1='306' x2='404' y2='348' stroke='#F2B630' stroke-width='28' stroke-linecap='round'/></svg>")


def cover(day: str, label: str, period: tuple) -> str:
    """day='11.27.', 요일은 day_wd로 분리해 크기 보정 / period=(시작 문자열, 끝 문자열)"""
    mi = _asset("sci_mi_white.png")
    d, wd = day
    return page(
        f"<div style='width:1080px;height:1080px;background:linear-gradient(160deg,{B1} 0%,{B2} 100%);color:#fff;{FONT}position:relative;overflow:hidden;padding:60px 72px 56px;display:flex;flex-direction:column'>"
        "<div style='position:absolute;right:-140px;bottom:-140px;width:760px;height:760px;border-radius:50%;background:rgba(255,255,255,.08)'></div>"
        f"<div style='position:absolute;right:36px;bottom:44px'>{_PAPER}</div>"
        + (f"<div style='position:relative;display:flex;justify-content:flex-end'><img src='{mi}' style='height:62px;width:auto;display:block'></div>" if mi else "<div style='height:62px'></div>") +
        "<div style='position:relative;margin-top:90px'>"
        f"<h1 style='font-size:120px;font-weight:900;line-height:1.22;letter-spacing:-1px'>"
        f"<span style='font-size:77px;letter-spacing:-2px'>{t(d)}<span style='font-size:.84em'>({t(wd)})</span></span><br>언론보도<br>{t(label)} 브리핑</h1>"
        f"<div style='margin-top:40px;font-size:26px;font-weight:700;line-height:1.6;color:{ACC}'>"
        f"<span style='margin-left:-.45em'>〈보도기간〉</span><br>{t(period[0])} 부터<br>{t(period[1])} 까지</div></div>"
        f"<div style='position:relative;margin-top:auto;max-width:560px;font-size:22px;line-height:1.5;color:{ACC}'>중수청 공식 자료가 아니며, 언론보도를 개인적으로<br>모아 요약한 것으로 사실관계가 확인되지 않은<br>내용이 포함될 수 있습니다.</div></div>")


# ───────── 목차 ─────────
def toc(date_label: str, pg: str, items: list) -> str:
    """items=[(tag, headline)]"""
    k = len(items)
    fs = 30 if k <= 6 else 26 if k <= 8 else 23
    circ = 68 if k <= 6 else 56 if k <= 8 else 48
    rh = min(118, 690 // max(k, 1))              # 줄 높이 고정 → 사안이 적어도 위에서부터(11.28. 지적: 1건이면 가운데 떠 있었음)
    rows = ""
    for i, (tag, hl) in enumerate(items, 1):
        style = (f"background:{B2};color:#fff;border:3px solid {B2}" if i % 2 == 0 else f"background:#fff;color:{DEEP};border:3px solid {DEEP}")
        rows += (f"<div style='flex:none;height:{rh}px;display:flex;align-items:center;gap:24px;border-bottom:2px solid {DEEP}'>"
                 f"<div style='flex:none;width:{circ}px;height:{circ}px;border-radius:50%;{style};display:flex;align-items:center;justify-content:center;font-size:{int(circ * .44)}px;font-weight:500'>{i:02d}</div>"
                 f"<div style='flex:1;min-width:0;font-size:{fs}px;font-weight:700;line-height:1.3;color:{DEEP}'>{t(hl)}</div>"
                 f"<div style='flex:none;width:120px;text-align:right;font-size:22px;font-weight:500;color:{SUB}'>{t(tag)}</div></div>")
    return shell(date_label, pg,
                 f"<h1 style='text-align:center;font-size:72px;font-weight:900;color:{DEEP}'>주요 보도 사안</h1>"
                 f"<div style='flex:1;margin-top:18px;display:flex;flex-direction:column'>{rows}</div>", "40px 52px 28px")


# ───────── 사안 글 카드 ─────────
def text_card(date_label: str, pg: str, no: int, c: dict, src: str) -> str:
    st = c.get("stat") or {}
    has = bool(st.get("big"))
    lead = c.get("lead") or ""
    pts = [p for p in (c.get("points") or []) if p][:3]
    statb = ""
    if has:
        bar = ""
        if st.get("bar") not in (None, ""):
            try:
                w = max(0.0, min(100.0, float(st["bar"])))
                bar = (f"<div style='height:10px;background:rgba(255,255,255,.25);border-radius:5px;margin-top:12px;overflow:hidden'>"
                       f"<div style='height:100%;width:{w}%;background:#fff;border-radius:5px'></div></div>")
            except (TypeError, ValueError):
                pass
        # 읽는 순서대로: 무엇인지(설명) → 숫자. 비율 막대는 숫자 아래
        lab = (f"<div style='font-size:21px;font-weight:700;opacity:.85;margin-bottom:6px'>{t(st['label'])}</div>" if st.get("label") else "")
        statb = (f"<div style='margin-top:22px;display:flex;align-items:center;gap:30px;background:linear-gradient(120deg,{B1},{B2});color:#fff;border-radius:24px;padding:22px 32px'>"
                 f"<div style='flex:1;min-width:0'>{lab}<div style='font-size:29px;font-weight:700;line-height:1.4'>{t(st.get('desc'))}</div></div>"
                 f"<div style='flex:none;white-space:nowrap;text-align:right;min-width:240px'><span style='font-size:88px;font-weight:900;line-height:1'>{t(st['big'])}</span>"
                 f"<span style='font-size:34px;font-weight:700;margin-left:4px'>{t(st.get('unit'))}</span>{bar}</div></div>")
    fs = 33 if has else 38
    # 숫자 칸은 그 숫자를 말한 문장 바로 아래에 둠: stat.after = "lead"(기본) 또는 요점 번호(1부터)
    after = str(st.get("after") or "lead") if has else ""
    rows = []
    for k, p in enumerate(pts, 1):
        rows.append(f"<div style='display:flex;align-items:flex-start;gap:18px;padding:{16 if has else 22}px 0;border-bottom:2px solid {LINE}'>"
                    f"<span style='flex:none;width:12px;height:12px;border-radius:50%;background:{B2};margin-top:{int(fs * .62)}px'></span>"
                    f"<p style='font-size:{fs}px;line-height:1.45;font-weight:500;color:#33415C'>{t(p)}</p></div>")
        if has and after == str(k):
            rows.append(statb.replace("margin-top:22px", "margin:6px 0 10px", 1))
    bl = "".join(rows)
    leadb = (f"<p style='margin-top:22px;border-left:6px solid {B2};padding:4px 0 4px 22px;font-size:{34 if has else 38}px;line-height:1.5;font-weight:700;color:{TXT}'>{t(lead)}</p>" if lead else "")
    inner = (head(no, c.get("tag", "기타")) +
             f"<h1 style='margin-top:22px;font-size:{_hsize(c['headline'])}px;font-weight:900;line-height:1.28;color:{DEEP}'>{t(c['headline'])}</h1>"
             + leadb + (statb if after == "lead" else "") + f"<div style='margin-top:10px;display:flex;flex-direction:column'>{bl}</div>"
             f"<div style='margin-top:auto;font-size:20px;color:#6B7A94'>출처: {t(src)}</div>")
    return shell(date_label, pg, inner, "40px 52px 30px")


# ───────── 시각화 카드 ─────────
def _num(v, u="", size=96, color=B2):
    return (f"<span style='font-size:{size}px;font-weight:900;line-height:1;color:{color}'>{t(v)}</span>"
            f"<span style='font-size:{int(size * .38)}px;font-weight:700;color:{color};margin-left:4px'>{t(u)}</span>")


def _note(d, mt="12px"):
    return f"<div style='margin-top:{mt};font-size:24px;color:{SUB};line-height:1.5'>{t(d['note'])}</div>" if d.get("note") else ""


def _f(x, default=0.0) -> float:
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return default


def v_ratio(d):
    part, total = _f(d.get("part")), _f(d.get("total"), 1) or 1
    pct = part / total * 100
    rows = "".join(f"<div style='display:flex;justify-content:space-between;gap:20px;font-size:26px;padding:12px 0;border-bottom:2px solid {LINE}'><span>{t(k)}</span><b style='text-align:right'>{t(v)}</b></div>"
                   for k, v in d.get("rows", []))
    return (f"<div style='display:flex;gap:28px'>"
            f"<div style='flex:1;background:{PALE};border-radius:24px;padding:26px 30px'><div style='font-size:23px;font-weight:700;color:{SUB}'>{t(d.get('total_label'))}</div>{_num(d.get('total_txt'), d.get('unit'), 84, DEEP)}</div>"
            f"<div style='flex:1;background:linear-gradient(120deg,{B1},{B2});border-radius:24px;padding:26px 30px;color:#fff'><div style='font-size:23px;font-weight:700;opacity:.85'>{t(d.get('part_label'))}</div>{_num(d.get('part_txt'), d.get('unit'), 84, '#fff')}</div></div>"
            f"<div style='margin-top:26px;display:flex;align-items:center;gap:20px'><div style='flex:1;height:34px;background:{PALE};border-radius:17px;overflow:hidden'>"
            f"<div style='height:100%;width:{max(pct, 1.2):.2f}%;background:{B2};border-radius:17px'></div></div><b style='font-size:40px;color:{B2}'>{t(d.get('pct_label'))}</b></div>"
            f"<div style='margin-top:8px;font-size:22px;color:{SUB}'>{t(d.get('bar_note'))}</div><div style='margin-top:10px'>{rows}</div>")


def v_hbar(d):
    items = d.get("items", [])
    mx = max([_f(it.get("value")) for it in items] or [1]) or 1
    lw = d.get("lw", 200)
    out = ""
    for it in items:
        col = COLORS.get(it.get("color") or "light", B1)
        out += (f"<div style='display:grid;grid-template-columns:{lw}px 1fr auto;align-items:center;gap:18px;padding:12px 0'>"
                f"<span style='font-size:27px;font-weight:700'>{t(it.get('label'))}</span>"
                f"<div style='height:38px;background:{BG};border-radius:10px;overflow:hidden'><div style='height:100%;width:{max(_f(it.get('value')) / mx * 100, 1.5):.1f}%;background:{col};border-radius:10px'></div></div>"
                f"<b style='font-size:27px;text-align:right;color:{B2 if it.get('color') in ('main', 'warn') else DEEP}'>{t(it.get('text'))}</b></div>")
    ttl = f"<div style='font-size:23px;font-weight:700;color:{SUB};margin-bottom:8px'>{t(d['title'])}</div>" if d.get("title") else ""
    return ttl + out + _note(d)


def v_vs(d):
    def side(s, dark):
        bg, col = (f"linear-gradient(150deg,{B1},{B2})", "#fff") if dark else (PALE, DEEP)
        pts = "".join(f"<li style='margin:0 0 16px'>{t(p)}</li>" for p in s.get("points", []))
        big = f"<div style='margin:12px 0 4px'>{_num(s['big'], s.get('unit', ''), 76, col)}</div>" if s.get("big") else ""
        return (f"<div style='flex:1;background:{bg};color:{col};border-radius:26px;padding:34px 40px 24px;display:flex;flex-direction:column;justify-content:flex-start'>"
                f"<div style='font-size:36px;font-weight:900'>{t(s.get('name'))}</div>{big}<ul style='margin-top:16px;padding-left:28px;font-size:29px;line-height:1.5'>{pts}</ul></div>")
    mid = (f"<div style='align-self:center;flex:none;width:64px;height:64px;border-radius:50%;background:#fff;border:3px solid {B2};color:{B2};font-weight:900;font-size:24px;"
           f"display:flex;align-items:center;justify-content:center;margin:0 -32px;z-index:1'>{t(d.get('mid', 'VS'))}</div>")
    return f"<div style='flex:1;display:flex'>{side(d.get('a', {}), False)}{mid}{side(d.get('b', {}), True)}</div>" + _note(d, "16px")


def v_timeline(d):
    steps = d.get("steps", [])
    grow = "flex:1;min-height:0" if len(steps) > 4 else "flex:none;min-height:120px"   # 단계가 적으면 간격을 좁게(11.28.)
    out = ""
    for i, s in enumerate(steps):
        on, last = bool(s.get("hl")), i == len(steps) - 1
        out += (f"<div style='display:flex;gap:22px;{grow}'>"
                f"<div style='flex:none;width:150px;text-align:right;font-size:28px;font-weight:900;color:{B2 if on else DEEP};padding-top:2px'>{t(s.get('when'))}</div>"
                f"<div style='flex:none;display:flex;flex-direction:column;align-items:center;width:26px'><div style='width:24px;height:24px;border-radius:50%;background:{B2 if on else '#fff'};border:4px solid {B2};margin-top:6px'></div>"
                + ("" if last else f"<div style='flex:1;width:4px;background:{PALE}'></div>") +
                f"</div><div style='flex:1;font-size:30px;line-height:1.45;font-weight:{700 if on else 500};padding-bottom:12px'>{t(s.get('text'))}</div></div>")
    return f"<div style='flex:1;display:flex;flex-direction:column'>{out}</div>" + _note(d, "6px")


def v_flow(d):
    steps = d.get("steps", [])
    out = ""
    for i, s in enumerate(steps):
        dark = bool(s.get("hl"))
        out += (f"<div style='display:flex;align-items:center;gap:20px;background:{('linear-gradient(90deg,' + B1 + ',' + B2 + ')') if dark else PALE};color:{'#fff' if dark else DEEP};border-radius:20px;padding:18px 26px'>"
                f"<b style='flex:none;font-size:24px;min-width:120px;opacity:.9'>{t(s.get('who'))}</b><span style='font-size:27px;line-height:1.4;font-weight:{700 if dark else 500}'>{t(s.get('text'))}</span></div>")
        if i < len(steps) - 1:
            out += f"<div style='text-align:center;color:{B2};font-size:26px;line-height:1;margin:6px 0'>▼</div>"
    return out + _note(d)


def v_route(d):
    rows = ""
    for r in d.get("rows", []):
        warn = r.get("warn")
        rows += (f"<div style='display:grid;grid-template-columns:1fr 54px 1fr;align-items:start;gap:8px'>"
                 f"<div style='background:{PALE};border-radius:16px;padding:14px 18px;font-size:24px;font-weight:700;line-height:1.35'>{t(r.get('from'))}</div>"
                 f"<div style='padding-top:10px;text-align:center;color:{B2};font-size:30px;font-weight:900'>→</div>"
                 f"<div style='background:{'#FDE7E0' if warn else B2};color:{WARN if warn else '#fff'};border-radius:16px;padding:14px 18px;font-size:24px;font-weight:700;line-height:1.35'>{t(r.get('to'))}</div></div>")
    hd = (f"<div style='display:grid;grid-template-columns:1fr 54px 1fr;gap:8px;font-size:21px;font-weight:700;color:{SUB};margin-bottom:4px'>"
          f"<span>{t(d.get('left'))}</span><span></span><span>{t(d.get('right'))}</span></div>")
    return hd + f"<div style='display:flex;flex-direction:column;gap:12px'>{rows}</div>" + _note(d)


def v_tree(d):
    kids = d.get("kids", [])
    n = max(len(kids), 1)
    kid = "".join(f"<div style='flex:1;display:flex;flex-direction:column;align-items:center'><div style='width:4px;height:30px;background:{B2}'></div>"
                  f"<div style='width:100%;background:{PALE};border-radius:20px;padding:18px 14px;text-align:center;flex:1;display:flex;flex-direction:column;justify-content:flex-start;text-wrap:wrap'>"
                  f"<div style='font-size:{30 if n <= 3 else 26}px;font-weight:900;color:{B2};line-height:1.3'>{t(k.get('name'))}</div>"
                  f"<div style='margin-top:8px;font-size:{25 if n <= 3 else 22}px;line-height:1.45;color:{TXT}'>{t(k.get('text'))}</div></div></div>" for k in kids)
    bar = f"<div style='height:4px;background:{B2};margin:0 calc(100%/{2 * n})'></div>" if n > 1 else ""
    sub = f"<div style='font-size:22px;opacity:.9;margin-top:4px'>{t(d['root_sub'])}</div>" if d.get("root_sub") else ""
    return (f"<div style='align-self:center;background:linear-gradient(90deg,{B1},{B2});color:#fff;border-radius:20px;padding:18px 40px;text-align:center'>"
            f"<div style='font-size:34px;font-weight:900'>{t(d.get('root'))}</div>{sub}</div>"
            f"<div style='align-self:center;width:4px;height:26px;background:{B2}'></div>{bar}<div style='display:flex;gap:16px;flex:1'>{kid}</div>" + _note(d, "16px"))


def _grid_rows(cells):
    return 2 <= len(cells) <= 4 and all(c.get('text') and not c.get('big') for c in cells)


def v_grid(d):
    cells = d.get("cells", [])
    cols = int(d.get("cols") or (3 if len(cells) in (3, 6, 9) else 2))
    many = len(cells) > 4
    if _grid_rows(cells):   # 숫자 없는 짧은 항목 2~4개: 가로 칸 대신 위에서부터 줄로(11.29. 가로 칸은 위아래 공백이 큼)
        tw = max(len(str(c.get('title') or '')) for c in cells) * 29 + 6   # 제목 칸은 가장 긴 제목만큼
        out = "".join(f"<div style='display:grid;grid-template-columns:{tw}px 1fr;gap:26px;align-items:start;background:{B2 if c.get('hl') else PALE};color:{'#fff' if c.get('hl') else DEEP};border-radius:20px;padding:22px 28px'>"
                      f"<div style='font-size:29px;font-weight:900;line-height:1.4'>{t(c.get('title'))}</div>"
                      f"<div style='font-size:27px;line-height:1.45;text-wrap:wrap'>{t(c.get('text'))}</div></div>" for c in cells)
        return f"<div style='display:flex;flex-direction:column;gap:14px'>{out}</div>" + _note(d, "14px")
    out = ""
    for c in cells:
        hl = bool(c.get("hl"))
        out += (f"<div style='background:{B2 if hl else PALE};color:{'#fff' if hl else DEEP};border-radius:22px;padding:22px 26px;text-wrap:wrap'>"
                f"<div style='font-size:{27 if many else 32}px;font-weight:900;line-height:1.3'>{t(c.get('title'))}</div>"
                + (f"<div style='margin-top:6px'>{_num(c['big'], c.get('unit', ''), 72 if many else 84, '#fff' if hl else B2)}</div>" if c.get("big") else "")
                + (f"<div style='margin-top:8px;font-size:{24 if many else 27}px;line-height:1.45;opacity:.92'>{t(c.get('text'))}</div>" if c.get("text") else "") + "</div>")
    return f"<div style='display:grid;grid-template-columns:repeat({cols},minmax(0,1fr));gap:16px;align-items:stretch'>{out}</div>" + _note(d, "14px")


def v_quote(d):
    facts = "".join(f"<div style='flex:1;background:{PALE};border-radius:20px;padding:18px 20px'><div style='font-size:21px;color:{SUB};font-weight:700'>{t(k)}</div>"
                    f"<div style='font-size:30px;font-weight:900;color:{B2};margin-top:4px'>{t(v)}</div></div>" for k, v in d.get("facts", []))
    return (f"<div style='background:linear-gradient(140deg,{B1},{B2});color:#fff;border-radius:28px;padding:30px 40px'>"
            f"<div style='font-size:90px;line-height:.6;font-weight:900;opacity:.5'>“</div><div style='font-size:38px;font-weight:900;line-height:1.4'>{t(d.get('quote'))}</div>"
            f"<div style='margin-top:16px;font-size:24px;opacity:.9'>— {t(d.get('who'))}</div></div>"
            + (f"<div style='margin-top:20px;display:flex;gap:14px'>{facts}</div>" if facts else "") + _note(d, "16px"))


def v_waffle(d):
    total = max(1, min(int(_f(d.get("total"), 100)), 100))
    parts = [(int(_f(p.get("count"))), COLORS.get(p.get("color") or "main", B2), p.get("label", "")) for p in d.get("parts", [])]
    cols = int(d.get("cols") or (10 if total > 30 else 4 if total <= 16 else 7))
    cells, acc_list = "", []
    acc = 0
    for cnt, col, _ in parts:
        acc += cnt
        acc_list.append((acc, col))
    for i in range(total):
        col = next((c for a, c in acc_list if i < a), PALE)
        cells += f"<div style='aspect-ratio:1;border-radius:{10 if total > 30 else 14}px;background:{col}'></div>"
    leg = "".join(f"<div style='display:flex;align-items:center;gap:12px;font-size:30px'><span style='width:26px;height:26px;border-radius:7px;background:{c}'></span><b>{t(lab)}</b></div>"
                  for _, c, lab in parts)
    if d.get("rest_label"):
        leg += f"<div style='display:flex;align-items:center;gap:12px;font-size:30px'><span style='width:26px;height:26px;border-radius:7px;background:{PALE}'></span><b>{t(d['rest_label'])}</b></div>"
    side = f"<div style='font-size:24px;color:{SUB};font-weight:700'>{t(d['caption'])}</div>" if d.get("caption") else ""
    w = 440 if total > 30 else 400
    return (f"<div style='display:flex;gap:34px;flex:1;align-items:center'><div style='width:{w}px;display:grid;grid-template-columns:repeat({cols},1fr);gap:{7 if total > 30 else 14}px'>{cells}</div>"
            f"<div style='flex:1;display:flex;flex-direction:column;gap:16px'>{side}{leg}</div></div>" + _note(d))


RENDER = dict(ratio=v_ratio, hbar=v_hbar, vs=v_vs, timeline=v_timeline, flow=v_flow, route=v_route,
              tree=v_tree, grid=v_grid, quote=v_quote, waffle=v_waffle)
FIT = {"ratio", "hbar", "flow", "route", "quote"}
# 그림을 칸에 맞게 키우기. 크롬 버전마다 CSS zoom 계산이 달라(11.29. 텔레그램 카드에서 글자 겹침)
# zoom 대신 transform으로 키우고, 글꼴을 다 받은 뒤(fonts.ready) offsetHeight로 잰다.
_FIT_JS = ("<script>(document.fonts?document.fonts.ready:Promise.resolve()).then(function(){var f=document.getElementById('fit'),i=document.getElementById('inner');"
           "var fw=f.clientWidth,fh=f.clientHeight,z=+(f.dataset.max||1.45);i.style.transformOrigin='0 0';"
           "for(;z>0.7;z-=0.03){i.style.width=(fw/z)+'px';"
           "if(i.offsetHeight*z<=fh*0.97&&i.scrollWidth<=i.clientWidth+2)break}"
           "i.style.transform='scale('+z+')';i.style.marginTop=Math.max(0,(fh-i.offsetHeight*z)/2)+'px';"
           "i.style.marginBottom=(-i.offsetHeight*(1-z))+'px'})</script>")


def viz_list(c: dict) -> list:
    """카드 한 개의 시각화 목록: viz 1개 + more_viz(12.01. 예외로 한 사안에 시각화를 여러 장 붙일 때)"""
    return [v for v in [c.get("viz")] + list(c.get("more_viz") or []) if (v or {}).get("type") in RENDER]


def viz_card(date_label: str, pg: str, no: int, c: dict, src: str, v: dict = None) -> str:
    v = v or c["viz"]
    typ = v.get("type")
    body = RENDER[typ](v.get("data") or {})
    if typ in FIT:
        body = (f"<div id='fit' data-max='{1.45 if typ != "grid" or _grid_rows((v.get("data") or {}).get("cells", [])) else FIT_MAX["grid"]}' style='flex:1;min-height:0;margin-top:22px;overflow:hidden'>"
                f"<div id='inner'>{body}</div></div>" + _FIT_JS)
    else:
        body = f"<div style='flex:1;min-height:0;margin-top:24px;display:flex;flex-direction:column'>{body}</div>"
    title = v.get("title") or c["headline"]
    lead = f"<p style='margin-top:14px;border-left:6px solid {B2};padding:2px 0 2px 20px;font-size:30px;line-height:1.5;font-weight:700;color:{TXT}'>{t(v['lead'])}</p>" if v.get("lead") else ""
    inner = (head(no, c.get("tag", "기타"), KIND.get(typ, "")) +
             f"<h1 style='margin-top:18px;font-size:{_hsize(title, 48, 44, 40)}px;font-weight:900;line-height:1.25;color:{DEEP}'>{t(title)}</h1>"
             + lead + body + f"<div style='margin-top:14px;font-size:19px;color:#7A889E'>출처: {t(src)}</div>")
    return shell(date_label, pg, inner)


# ───────── 마무리 ─────────
def closing(pg: str) -> str:
    mi = _asset("sci_mi_white.png")
    return page(
        f"<div style='width:1080px;height:1080px;background:linear-gradient(160deg,{B1} 0%,{B2} 100%);color:#fff;{FONT}position:relative;overflow:hidden;padding:60px 72px 56px;display:flex;flex-direction:column'>"
        "<div style='position:absolute;right:-140px;bottom:-140px;width:760px;height:760px;border-radius:50%;background:rgba(255,255,255,.08)'></div>"
        f"<div style='position:relative;display:flex;align-items:center'><span style='font-size:24px;font-weight:700;opacity:.9'>{pg}</span>"
        + (f"<img src='{mi}' style='margin-left:auto;height:62px;width:auto;display:block'>" if mi else "") + "</div>"
        "<div style='position:relative;margin:auto 0'>"
        "<div style='width:96px;height:96px;border-radius:28px;background:rgba(255,255,255,.16);display:flex;align-items:center;justify-content:center'>"
        "<svg width='52' height='52' viewBox='0 0 64 64' fill='none' stroke='#FFFFFF' stroke-width='5' stroke-linecap='round'><path d='M27 37a10 10 0 0 0 14 0l9-9a10 10 0 0 0-14-14l-3 3'/><path d='M37 27a10 10 0 0 0-14 0l-9 9a10 10 0 0 0 14 14l3-3'/></svg></div>"
        f"<h1 style='margin-top:40px;font-size:76px;font-weight:900;line-height:1.3'>기사 원문은<br>텔레그램 메시지의<br><span style='color:{ACC}'>링크</span>에서 확인하세요</h1>"
        f"<div style='margin-top:40px;padding-top:30px;border-top:2px solid rgba(255,255,255,.3);font-size:28px;line-height:1.7;color:{ACC}'>중수청 공식 자료가 아니며, 언론보도를 개인적으로 모아<br>요약한 것으로 사실관계가 확인되지 않은 내용이<br>포함될 수 있습니다.</div></div>"
        "</div>")   # 맨 아래 줄은 11.29. 삭제(가운데 문구와 겹침)


# ───────── 전체 묶음 ─────────
ALBUM_MAX = 10   # 텔레그램 앨범 한 번에 10장 → 넘으면 '이어서'로 두 번 나가 보였음(11.27. 사용자 지적)


def fit_album(cards: list) -> list:
    """표지·목차·마무리 포함 ALBUM_MAX장 안에 들도록, 뒤 사안의 시각화 장부터 뺌(글 카드·마무리 안내는 유지)"""
    cards = [dict(c) for c in cards]
    total = lambda: 3 + sum(1 + len(viz_list(c)) for c in cards)
    for c in reversed(cards):
        if total() <= ALBUM_MAX:
            break
        if viz_list(c):
            print(f"카드 10장 맞춤: '{c.get('headline', '')}' 시각화 장 뺌")
            c.pop("viz", None)
            c.pop("more_viz", None)
    return cards
def build(cards: list, sources: list, now, label: str, since, until, fit: bool = True, cover_on: bool = True, dated: bool = True) -> list:
    """cards: 사안 카드 목록, sources: 사안별 출처 문구. 반환: 페이지 HTML 목록(표지·목차·사안·마무리)"""
    date_label = f"{now:%m. %d.}({WD[now.weekday()]}) {label}" if dated else ""   # 12.09. 통계 카드: 날짜 없이(card_opts)
    period = (f"{since:%Y. %m. %d.}({WD[since.weekday()]}) {since:%H:%M}", f"{until:%Y. %m. %d.}({WD[until.weekday()]}) {until:%H:%M}")
    if fit:
        cards = fit_album(cards)
    off = 1 if cover_on else 0                   # 표지를 뺀 카드(card_opts.no_cover)는 쪽 번호가 하나씩 앞섬
    n_pages = 2 + off + sum(1 + len(viz_list(c)) for c in cards)
    pages = ([cover((f"{now:%m.%d.}", WD[now.weekday()]), label, period)] if cover_on else []) + \
            [toc(date_label, f"{1 + off} / {n_pages}", [(c.get("tag", "기타"), c["headline"]) for c in cards])]
    k = 1 + off
    for i, (c, s) in enumerate(zip(cards, sources), 1):
        k += 1
        pages.append(text_card(date_label, f"{k} / {n_pages}", i, c, s))
        for v in viz_list(c):
            k += 1
            pages.append(viz_card(date_label, f"{k} / {n_pages}", i, c, s, v))
    pages.append(closing(f"{n_pages} / {n_pages}"))
    return pages


def viz_texts(v: dict) -> list:
    """원문 대조용: 시각화 데이터 안의 모든 글자"""
    out = []

    def walk(x):
        if isinstance(x, dict):
            for k, y in x.items():
                if k not in ("type", "color", "hl", "warn", "cols", "lw", "value", "part", "total", "count", "bar", "kind", "answer_kind"):
                    walk(y)
        elif isinstance(x, (list, tuple)):
            for y in x:
                walk(y)
        elif isinstance(x, str):
            out.append(re.sub(r"<[^>]+>", " ", x))
    walk(v)
    return out


# ───────── 추가 틀(11~16) ─────────
def v_law(d):
    """법 조항: 조문 상자 + 쟁점"""
    pts = "".join(f"<div style='display:flex;gap:16px;padding:14px 0;border-bottom:2px solid {LINE}'><b style='flex:none;min-width:110px;font-size:24px;color:{B2}'>{t(p.get('who'))}</b>"
                  f"<span style='font-size:27px;line-height:1.45'>{t(p.get('text'))}</span></div>" for p in d.get("issues", []))
    return (f"<div style='border:3px solid {B2};border-radius:24px;overflow:hidden'>"
            f"<div style='background:{B2};color:#fff;padding:14px 28px;font-size:27px;font-weight:900'>{t(d.get('law'))}</div>"
            f"<div style='padding:22px 28px;font-size:29px;line-height:1.55;font-weight:500;background:#F6F8FD'>{t(d.get('text'))}</div></div>"
            + (f"<div style='margin-top:22px;font-size:23px;font-weight:700;color:{SUB}'>{t(d.get('issue_title') or '쟁점')}</div>" if pts else "")
            + f"<div>{pts}</div>" + _note(d))


def v_table(d):
    """두 기관 항목별 비교 표"""
    a, b = d.get("a", "A"), d.get("b", "B")
    head = (f"<div style='display:grid;grid-template-columns:170px 1fr 1fr;gap:10px'><span></span>"
            f"<div style='background:{PALE};color:{DEEP};border-radius:16px;padding:14px;text-align:center;font-size:30px;font-weight:900'>{t(a)}</div>"
            f"<div style='background:{B2};color:#fff;border-radius:16px;padding:14px;text-align:center;font-size:30px;font-weight:900'>{t(b)}</div></div>")
    rows = "".join(f"<div style='display:grid;grid-template-columns:170px 1fr 1fr;gap:10px;align-items:stretch'>"
                   f"<div style='padding-top:18px;font-size:25px;font-weight:900;line-height:1.45;color:{B2}'>{t(r.get('item'))}</div>"
                   f"<div style='border:2px solid {LINE};border-radius:16px;padding:16px 18px;font-size:26px;line-height:1.45;text-wrap:wrap'>{t(r.get('a'))}</div>"
                   f"<div style='border:2px solid {B2};border-radius:16px;padding:16px 18px;font-size:26px;line-height:1.45;text-wrap:wrap'>{t(r.get('b'))}</div></div>"
                   for r in d.get("rows", []))
    return head + f"<div style='margin-top:12px;display:flex;flex-direction:column;gap:12px'>{rows}</div>" + _note(d)


def v_profile(d):
    """인물 소개(사진 없이)"""
    init = t((d.get("name") or " ")[0])
    rows = "".join(f"<div style='display:grid;grid-template-columns:170px 1fr;gap:18px;padding:14px 0;border-bottom:2px solid {LINE}'>"
                   f"<b style='font-size:25px;color:{B2};white-space:nowrap'>{t(k)}</b><span style='font-size:27px;line-height:1.5'>{t(v)}</span></div>" for k, v in d.get("rows", []))
    return (f"<div style='display:flex;align-items:center;gap:26px'>"
            f"<div style='flex:none;width:120px;height:120px;border-radius:50%;background:linear-gradient(140deg,{B1},{B2});color:#fff;display:flex;align-items:center;justify-content:center;font-size:56px;font-weight:900'>{init}</div>"
            f"<div><div style='font-size:46px;font-weight:900'>{t(d.get('name'))}</div><div style='margin-top:6px;font-size:27px;color:{SUB};font-weight:700'>{t(d.get('role'))}</div></div></div>"
            f"<div style='margin-top:16px'>{rows}</div>" + _note(d))


# 한반도 개략도(정확한 지도가 아닌 위치 안내용 그림): 좌표는 0~100
_KMAP = ("M38,4 L52,3 L60,8 L66,6 L72,12 L70,20 L74,28 L78,40 L80,52 L78,62 L74,70 L70,78 L62,84 L52,86 L44,84 "
         "L38,80 L34,72 L30,66 L34,60 L30,54 L32,46 L28,40 L32,34 L30,26 L34,18 Z")
_CITY = {"서울": (40, 33), "수원": (40, 39), "성남": (45, 37), "원주": (55, 36), "대전": (46, 54), "대구": (62, 62),
         "광주": (38, 72), "부산": (70, 72), "제주": (36, 94), "인천": (34, 34), "춘천": (52, 29), "창원": (62, 72), "전주": (42, 62)}
# 글자 위치(점 기준 x, y 이동, 정렬) — 수도권처럼 붙은 곳 겹침 방지
_LAB = {"서울": (-3.4, -1.2, "end"), "수원": (-3.4, 2.6, "end"), "성남": (2.6, 3.8, "start"), "원주": (3.4, -1.4, "start"),
        "제주": (5.4, 1.2, "start")}


def v_map(d):
    """지역 위치(개략도): spots=[{city, label, kind: main/ask/move}]"""
    marks, leg = "", ""
    for s_ in d.get("spots", []):
        x, y = _CITY.get(s_.get("city"), (50, 50))
        k = s_.get("kind") or "main"
        col = {"main": B2, "ask": WARN, "move": "#9DB4E8"}.get(k, B2)
        dx, dy, anc = _LAB.get(s_.get("city"), (3.4, 1.3, "start"))
        marks += (f"<circle cx='{x}' cy='{y}' r='2.2' fill='{col}' stroke='#fff' stroke-width='.7'/>"
                  f"<text x='{x + dx}' y='{y + dy}' text-anchor='{anc}' font-size='3.3' font-weight='700' fill='{DEEP}'>{t(s_.get('label') or s_.get('city'))}</text>")
    for k, lab in (d.get("legend") or {}).items():
        col = {"main": B2, "ask": WARN, "move": "#9DB4E8"}.get(k, B2)
        leg += f"<div style='display:flex;align-items:center;gap:12px;font-size:27px'><span style='width:22px;height:22px;border-radius:50%;background:{col}'></span><b>{t(lab)}</b></div>"
    side = "".join(f"<div style='font-size:24px;line-height:1.5;color:{TXT};padding:10px 0;border-bottom:2px solid {LINE}'>{t(x)}</div>" for x in d.get("side", []))
    return (f"<div style='flex:1;display:flex;gap:26px;align-items:center'>"
            f"<svg viewBox='14 0 76 100' style='flex:none;height:600px;width:auto'><path d='{_KMAP}' fill='{PALE}' stroke='{B1}' stroke-width='.6'/>"
            f"<ellipse cx='36' cy='94' rx='5' ry='2.4' fill='{PALE}' stroke='{B1}' stroke-width='.6'/>{marks}</svg>"
            f"<div style='flex:1;display:flex;flex-direction:column;gap:14px'>{leg}<div style='margin-top:8px'>{side}</div></div></div>"
            f"<div style='font-size:19px;color:#8592A3'>※ 위치 안내용 개략도</div>" + _note(d, "6px"))


def v_change(d):
    """전·후 변화: items=[{label, before, after, diff, down?}]"""
    out = ""
    for it in d.get("items", []):
        down = it.get("down")
        out += (f"<div style='background:#F6F8FD;border-radius:22px;padding:20px 26px'>"
                f"<div style='font-size:26px;font-weight:900;color:{DEEP}'>{t(it.get('label'))}</div>"
                f"<div style='margin-top:8px;display:flex;align-items:center;gap:18px'>"
                f"<span style='font-size:44px;font-weight:700;color:#8592A3'>{t(it.get('before'))}</span>"
                f"<span style='font-size:40px;color:{B2};font-weight:900'>→</span>"
                f"<span style='font-size:58px;font-weight:900;color:{B2}'>{t(it.get('after'))}</span>"
                f"<span style='margin-left:auto;font-size:28px;font-weight:900;color:#fff;background:{B1};border-radius:999px;padding:6px 18px'>{t(it.get('diff'))}</span></div></div>")
    head = (f"<div style='display:flex;gap:18px;font-size:23px;font-weight:700;color:{SUB};margin-bottom:10px'><span>{t(d.get('before_label'))}</span><span>→</span><span>{t(d.get('after_label'))}</span></div>"
            if d.get("before_label") else "")
    return head + f"<div style='display:flex;flex-direction:column;gap:16px'>{out}</div>" + _note(d)


def v_stance(d):
    """입장 대비: 양쪽 발언 말풍선"""
    def bub(s, right):
        col, fg = ((B2, "#fff") if right else (PALE, DEEP))
        return (f"<div style='display:flex;flex-direction:column;align-items:{'flex-end' if right else 'flex-start'}'>"
                f"<div style='font-size:25px;font-weight:900;color:{B2 if right else DEEP};margin-bottom:8px'>{t(s.get('who'))}</div>"
                f"<div style='max-width:88%;background:{col};color:{fg};border-radius:{'28px 28px 6px 28px' if right else '28px 28px 28px 6px'};padding:24px 30px;font-size:30px;line-height:1.5;font-weight:700'>"
                + (t(s.get('quote')) if re.search(r"[‘’'\"“”]", s.get('quote') or "") else f"“{t(s.get('quote'))}”") + "</div>"
                + (f"<div style='margin-top:8px;font-size:22px;color:{SUB}'>{t(s.get('sub'))}</div>" if s.get("sub") else "") + "</div>")
    return f"<div style='display:flex;flex-direction:column;gap:30px'>{bub(d.get('a', {}), False)}{bub(d.get('b', {}), True)}</div>" + _note(d, "20px")


RENDER.update(law=v_law, table=v_table, profile=v_profile, map=v_map, change=v_change, stance=v_stance)
KIND.update(law="법 조항", table="비교표", profile="인물", map="지도", change="변화", stance="입장")
FIT.update({"law", "table", "profile", "change", "stance", "grid"})
# 칸 나열은 많이 키우면 칸이 좁아져 글자가 잘게 꺾임(11.29.)
FIT_MAX = {"grid": 1.25}
VIZ_TYPES = tuple(RENDER)


# ───────── 기관 간 요청·응답, 여러 기관 입장(11.28. 추가) ─────────
_ANS = {"no": ("#FDE7E0", "#C2410C"), "hold": ("#FEF3C7", "#B45309"), "yes": ("#DCFCE7", "#15803D")}


def v_ask(d):
    """두 기관: 요청(→)과 응답(←). a가 요청한 쪽, b가 받은 쪽.
    data: a{name,sub}, b{name,sub}, ask, answer, answer_kind(no/hold/yes), a_why[], b_why[], basis, status"""
    a, b = d.get("a", {}), d.get("b", {})
    abg, afg = _ANS.get(d.get("answer_kind") or "no")

    def box(x, dark):
        bg, fg = (f"linear-gradient(150deg,{B1},{B2})", "#fff") if dark else (PALE, DEEP)
        sub = f"<div style='margin-top:6px;font-size:22px;opacity:.85'>{t(x.get('sub'))}</div>" if x.get("sub") else ""
        return (f"<div style='flex:none;width:250px;background:{bg};color:{fg};border-radius:24px;padding:24px 18px;text-align:center'>"
                f"<div style='font-size:34px;font-weight:900'>{t(x.get('name'))}</div>{sub}</div>")

    mid = (f"<div style='flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px;padding:0 14px'>"
           f"<div><div style='text-align:center;font-size:24px;font-weight:700;color:{B2};margin-bottom:6px'>{t(d.get('ask'))}</div>"
           f"<div style='display:flex;align-items:center'><div style='flex:1;height:5px;background:{B2}'></div>"
           f"<div style='width:0;height:0;border-left:20px solid {B2};border-top:12px solid transparent;border-bottom:12px solid transparent'></div></div></div>"
           f"<div><div style='display:flex;align-items:center'><div style='width:0;height:0;border-right:20px solid {afg};border-top:12px solid transparent;border-bottom:12px solid transparent'></div>"
           f"<div style='flex:1;height:5px;background:{afg}'></div></div>"
           f"<div style='text-align:center;margin-top:10px'><span style='display:inline-block;background:{abg};color:{afg};border:3px solid {afg};border-radius:12px;padding:4px 18px;font-size:28px;font-weight:900'>{t(d.get('answer'))}</span></div></div></div>")
    top = f"<div style='display:flex;align-items:center'>{box(a, False)}{mid}{box(b, True)}</div>"

    def why(lst, dark):
        if not lst:
            return "<div style='flex:1'></div>"
        li = "".join(f"<li style='margin-bottom:10px'>{t(x)}</li>" for x in lst)
        return (f"<div style='flex:1;border:2px solid {B2 if dark else LINE};border-radius:20px;padding:18px 22px 8px'>"
                f"<ul style='padding-left:24px;font-size:25px;line-height:1.45;color:{TXT}'>{li}</ul></div>")
    mids = f"<div style='margin-top:22px;display:flex;gap:16px'>{why(d.get('a_why'), False)}{why(d.get('b_why'), True)}</div>"
    foot = ""
    if d.get("basis") or d.get("status"):
        foot = (f"<div style='margin-top:18px;display:flex;gap:14px;align-items:stretch'>"
                + (f"<div style='flex:1;background:{BG};border-radius:16px;padding:14px 18px;font-size:22px;line-height:1.45;color:{TXT}'><b style='color:{B2}'>근거</b> {t(d.get('basis'))}</div>" if d.get("basis") else "")
                + (f"<div style='flex:none;background:{DEEP};color:#fff;border-radius:16px;padding:14px 20px;font-size:23px;font-weight:700;display:flex;align-items:center'>{t(d.get('status'))}</div>" if d.get("status") else "")
                + "</div>")
    return top + mids + foot + _note(d)


def v_parties(d):
    """여러 기관(3곳 이상)과 한 기관 사이 쟁점: 가운데 기관 + 기관별 쟁점·반응.
    data: center, rows[{name, issue, answer, kind(no/hold/yes)}], note"""
    rows = ""
    for r in d.get("rows", []):
        bg, fg = _ANS.get(r.get("kind") or "hold")
        rows += (f"<div style='display:grid;grid-template-columns:150px 1fr 150px;gap:14px;align-items:center;border-bottom:2px solid {LINE};padding:14px 0'>"
                 f"<b style='font-size:28px;color:{DEEP}'>{t(r.get('name'))}</b>"
                 f"<span style='font-size:25px;line-height:1.4;color:{TXT}'>{t(r.get('issue'))}</span>"
                 f"<span style='justify-self:end;background:{bg};color:{fg};border:2px solid {fg};border-radius:10px;padding:4px 12px;font-size:22px;font-weight:900;text-align:center'>{t(r.get('answer'))}</span></div>")
    head_ = (f"<div style='display:flex;align-items:center;gap:16px;margin-bottom:6px'>"
             f"<span style='background:linear-gradient(120deg,{B1},{B2});color:#fff;border-radius:999px;padding:10px 26px;font-size:30px;font-weight:900'>{t(d.get('center'))}</span>"
             f"<span style='font-size:24px;color:{SUB};font-weight:700'>{t(d.get('center_sub'))}</span></div>")
    hd = (f"<div style='display:grid;grid-template-columns:150px 1fr 150px;gap:14px;font-size:21px;font-weight:700;color:{SUB};padding-top:12px'>"
          f"<span>기관</span><span>쟁점</span><span style='text-align:right'>반응</span></div>")
    return head_ + hd + rows + _note(d)


RENDER.update(ask=v_ask, parties=v_parties)
KIND.update(ask="요청·응답", parties="기관별 입장")
FIT.update({"ask", "parties"})
VIZ_TYPES = tuple(RENDER)


# ───────── 지도 2판(11.28.): 실제 시·도 경계(통계청 2013 경계, southkorea-maps 단순화) ─────────
_GEO = {"서울": (126.978, 37.566), "인천": (126.705, 37.456), "수원": (127.029, 37.263), "성남": (127.137, 37.420),
        "춘천": (127.730, 37.881), "원주": (127.920, 37.342), "강릉": (128.876, 37.752), "청주": (127.489, 36.642),
        "세종": (127.289, 36.480), "대전": (127.385, 36.351), "전주": (127.148, 35.824), "광주": (126.852, 35.160),
        "대구": (128.601, 35.871), "창원": (128.682, 35.228), "부산": (129.075, 35.180), "울산": (129.311, 35.539),
        "제주": (126.531, 33.500)}
_PROV_SHORT = {"서울특별시": "서울", "경기도": "경기", "강원도": "강원", "충청북도": "충북", "충청남도": "충남", "세종특별자치시": "세종",
               "대전광역시": "대전", "전라북도": "전북", "전라남도": "전남", "광주광역시": "광주", "경상북도": "경북", "대구광역시": "대구",
               "경상남도": "경남", "울산광역시": "울산", "부산광역시": "부산", "인천광역시": "인천", "제주특별자치도": "제주"}


def _km(a, b):
    import math
    (x1, y1), (x2, y2) = _GEO[a], _GEO[b]
    p1, p2 = math.radians(y1), math.radians(y2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(x2 - x1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def v_map2(d):
    """지도: regions=[{name:'강원', kind:'ask'|'main'}], spots=[{city, label, kind:main/ask/move}],
    links=[{from, to, label?, km?:true}], legend{main,ask}, side[], note. km:true면 지도상 직선거리(기사 밖 정보라 표시)"""
    import json as _j
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "kr_prov.json")
    prov = _j.load(open(fp, encoding="utf-8"))
    zoom = d.get("zoom") or "all"            # all: 전국 | mainland: 제주 빼고 | north: 수도권·강원·충청(중부)
    box = {"all": (124.5, 130.0, 33.0, 38.7), "mainland": (125.0, 129.7, 34.2, 38.65), "north": (125.9, 129.6, 36.2, 38.65)}.get(zoom)
    lon0, lon1, lat1, lat0 = box
    k = 100.0
    import math
    cx = math.cos(math.radians(36))
    P = lambda lo, la: ((lo - lon0) * k * cx, (lat0 - la) * k)  # noqa: E731
    fs = (lon1 - lon0) / 5.5                  # 확대할수록 글자·점이 커지지 않게
    reg = {r.get("name"): r.get("kind", "ask") for r in d.get("regions", [])}
    fills = {"ask": "#FDE7E0", "main": "#D6E2FF"}
    paths = ""
    for name, polys in prov.items():
        f = fills.get(reg.get(_PROV_SHORT.get(name)), "#EEF2F9")
        for poly in polys:
            pts = " ".join(f"{P(x, y)[0]:.1f},{P(x, y)[1]:.1f}" for x, y in poly)
            paths += f"<polygon points='{pts}' fill='{f}' stroke='#AFC2E6' stroke-width='0.9'/>"
    lines, marks = "", ""
    for ln in d.get("links", []):
        a, b = ln.get("from"), ln.get("to")
        if a not in _GEO or b not in _GEO:
            continue
        (x1, y1), (x2, y2) = P(*_GEO[a]), P(*_GEO[b])
        lab = ln.get("label") or ""
        if ln.get("km"):
            lab = (lab + " " if lab else "") + f"직선 약 {round(_km(a, b) / 5) * 5}km"
        lines += (f"<line x1='{x1:.1f}' y1='{y1:.1f}' x2='{x2:.1f}' y2='{y2:.1f}' stroke='{WARN}' stroke-width='{3 * fs:.1f}' stroke-dasharray='{7 * fs:.1f} {6 * fs:.1f}'/>")
        if lab:
            mx, my = (x1 + x2) / 2 - 20 * fs, (y1 + y2) / 2 + 36 * fs
            w = len(lab) * 15 * fs + 16 * fs
            lines += (f"<rect x='{mx - w / 2:.1f}' y='{my - 17 * fs:.1f}' width='{w:.1f}' height='{28 * fs:.1f}' rx='{8 * fs:.1f}' fill='#fff' stroke='{WARN}' stroke-width='{2 * fs:.1f}'/>"
                      f"<text x='{mx:.1f}' y='{my + 3 * fs:.1f}' text-anchor='middle' font-size='{17 * fs:.1f}' font-weight='900' fill='{WARN}'>{t(lab)}</text>")
    for s_ in d.get("spots", []):
        if s_.get("city") not in _GEO:
            continue
        x, y = P(*_GEO[s_["city"]])
        col = {"main": B2, "ask": WARN, "move": "#9DB4E8"}.get(s_.get("kind") or "main", B2)
        lab = s_.get("label") or s_["city"]
        left = s_.get("side") == "left"
        marks += (f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{8 * fs:.1f}' fill='{col}' stroke='#fff' stroke-width='{3 * fs:.1f}'/>"
                  f"<text x='{x + (-14 if left else 14) * fs:.1f}' y='{y + 6 * fs:.1f}' text-anchor='{'end' if left else 'start'}' font-size='{20 * fs:.1f}' font-weight='900' fill='{DEEP}' "
                  f"paint-order='stroke' stroke='#fff' stroke-width='{5 * fs:.1f}'>{t(lab)}</text>")
    leg = ""
    for kk, lab in (d.get("legend") or {}).items():
        col = {"main": B2, "ask": WARN, "move": "#9DB4E8"}.get(kk, B2)
        leg += f"<div style='display:flex;align-items:center;gap:12px;font-size:26px'><span style='flex:none;width:22px;height:22px;border-radius:50%;background:{col}'></span><b>{t(lab)}</b></div>"
    side = "".join(f"<div style='font-size:24px;line-height:1.5;color:{TXT};padding:10px 0;border-bottom:2px solid {LINE}'>{t(x)}</div>" for x in d.get("side", []))
    any_km = any(ln.get("km") for ln in d.get("links", []))
    foot = "※ 시·도 경계 개략도" + (" · 거리는 지도상 직선거리(기사 내용 아님)" if any_km else "")
    W, H = P(lon1, lat1)
    return (f"<div style='flex:1;display:flex;gap:22px;align-items:center;min-height:0'>"
            f"<svg viewBox='0 0 {W:.0f} {H:.0f}' style='flex:none;height:{d.get('h', 450)}px;max-width:560px;width:auto;overflow:hidden'>{paths}{lines}{marks}</svg>"
            f"<div style='flex:1;display:flex;flex-direction:column;gap:14px'>{leg}<div style='margin-top:6px'>{side}</div></div></div>"
            f"<div style='font-size:19px;color:#8592A3'>{foot}</div>" + _note(d, "6px"))


RENDER.update(map2=v_map2)
KIND.update(map2="지도")
VIZ_TYPES = tuple(RENDER)
