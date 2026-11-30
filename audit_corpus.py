"""4주치 보관 기사로 음성 변환을 전수 점검한다(12.01. 사용자 지시). 기사 본문은 파일에 남기지 않고 횟수·짧은 예시만 저장.

  python audit_corpus.py collect     → /tmp/corpus.json (state.json 이력의 audio_log·pending 전부, 고유 주소별)
  python audit_corpus.py run         → audit/corpus_audit.json·.md (소리 변환·남는 패턴 빈도)
"""
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_alert as n  # noqa: E402

CORPUS = "/tmp/corpus.json"
SINCE = "2026-11-03"


def collect():
    revs = subprocess.run(["git", "log", "--format=%H", "--", "state.json"], capture_output=True, text=True).stdout.split()
    corp = {}
    for i, h in enumerate(revs):
        s = subprocess.run(["git", "show", f"{h}:state.json"], capture_output=True, text=True).stdout
        try:
            d = json.loads(s)
        except Exception:
            continue
        for k in ("audio_log", "pending"):
            for x in d.get(k, []):
                x = dict(x, _src=k)
                old = corp.get(x["url"])
                if not old or len(x.get("body") or "") > len(old.get("body") or ""):
                    corp[x["url"]] = x
    items = [v for v in corp.values() if (v.get("pub") or v.get("found") or "")[:10] >= SINCE]
    json.dump(items, open(CORPUS, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"이력 {len(revs)}개 → 고유 기사 {len(corp)}건 중 {SINCE} 이후 {len(items)}건(본문 있음 {sum(1 for v in items if (v.get('body') or '').strip())}) → {CORPUS}")


_BOILER = re.compile(r"(?i)copyright|all rights|protected|e-?mail|@|https?://|www\.|\.(?:com|kr|co|net)\b|jebo|yna|okjebo|kakao|카카오톡")
_DIGIT = re.compile(r"\d[\d,.]*\s?[가-힣A-Za-z%]{0,3}")


def _shape(tok):
    return re.sub(r"\d[\d,.]*", "N", tok)


def run():
    items = json.load(open(CORPUS, encoding="utf-8"))
    rv = n.sound_reviewed()
    conv = collections.Counter()
    conv_ex = {}
    risk = collections.defaultdict(collections.Counter)
    risk_ex = {}
    for v in items:
        txt = " ".join([v.get("title", ""), v.get("summary", ""), (v.get("body") or "")[:4000]])
        plain = n.speakable(txt, sound=False)
        for pat, rep in n._SOUND:
            for m in re.finditer(pat, plain):
                w = m.group(0)
                o = rep(m) if callable(rep) else re.sub(pat, rep, w)
                if o != w and not re.search(r"\d", w):
                    k = f"{w}→{o}"
                    conv[k] += 1
                    conv_ex.setdefault(k, plain[max(0, m.start() - 8): m.end() + 8].replace("\n", " "))
        sp = n.speakable(txt, sound=True)
        for m in _DIGIT.finditer(sp):
            k = _shape(m.group(0).strip())
            risk["숫자 남음"][k] += 1
            risk_ex.setdefault(("숫자 남음", k), sp[max(0, m.start() - 8): m.end() + 8].replace("\n", " "))
        for m in re.finditer(r"[A-Za-z][A-Za-z.&]{1,}", sp):
            w = m.group(0)
            ctx = sp[max(0, m.start() - 12): m.end() + 12]
            if _BOILER.search(ctx) or w.islower():
                continue
            risk["영문 남음"][w] += 1
            risk_ex.setdefault(("영문 남음", w), ctx.replace("\n", " "))
        for m in re.finditer(r"[一-鿿]+", sp):
            risk["한자 남음"][m.group(0)] += 1
    out = {"기사 수": len(items), "만든 날": dt.date.today().isoformat(),
           "소리 변환": [{"변환": k, "횟수": c, "검토": k in rv, "예": conv_ex[k]} for k, c in conv.most_common()],
           "남는 패턴": {t: [{"패턴": k, "횟수": c, "예": risk_ex.get((t, k), "")} for k, c in cnt.most_common(80)] for t, cnt in risk.items()}}
    json.dump(out, open("audit/corpus_audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = [f"# 4주치 전수 점검 결과 (기사 {len(items)}건)", "",
             f"## 소리 변환 {len(conv)}종 (검토 안 된 것 {sum(1 for k in conv if k not in rv)}종)"]
    for k, c in conv.most_common():
        lines.append(f"- {'✔' if k in rv else '⬜'} {k} ×{c}  | {conv_ex[k]}")
    for t, cnt in risk.items():
        lines += ["", f"## {t} (상위 40)"] + [f"- {k} ×{c}  | {risk_ex.get((t, k), '')}" for k, c in cnt.most_common(40)]
    open("audit/corpus_audit.md", "w", encoding="utf-8").write("\n".join(lines))
    print(f"소리 변환 {len(conv)}종(미검토 {sum(1 for k in conv if k not in rv)}종) · 숫자 패턴 {len(risk['숫자 남음'])}종 · 영문 {len(risk['영문 남음'])}종 · 한자 {len(risk['한자 남음'])}종")


if __name__ == "__main__":
    {"collect": collect, "run": run}[sys.argv[1]]()
