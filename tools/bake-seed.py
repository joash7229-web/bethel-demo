#!/usr/bin/env python3
"""🧪 체험판 기본값( tools/seed-demo.json )을 index.html 안의 <script id="seed-state"> 블록에 채운다.

사용법:
    python3 tools/bake-seed.py
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
HTML = os.path.join(SITE, "index.html")
SEED_JSON = os.path.join(HERE, "seed-demo.json")


def main():
    with open(SEED_JSON, encoding="utf-8") as f:
        seed = json.load(f)

    payload = json.dumps(seed, ensure_ascii=False, separators=(",", ":"))
    # <script> 안에 넣어도 태그가 닫히지 않게, JSON 에서 허용되는 \/ 표기로 바꾼다
    payload = payload.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")

    with open(HTML, encoding="utf-8") as f:
        html = f.read()

    pattern = re.compile(
        r'(<script type="application/json" id="seed-state">)(.*?)(</script>)', re.S)
    if not pattern.search(html):
        raise SystemExit('index.html 에 <script type="application/json" id="seed-state"> 블록이 없습니다.')

    html = pattern.sub(lambda m: m.group(1) + payload + m.group(3), html, count=1)
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print("index.html 체험판 기본값 채움: %d bytes · 학생 %d명 · 교사 %d명 · 회계 %d건" % (
        len(payload), len(seed.get("students") or []), len(seed.get("teachers") or []),
        len(seed.get("ledger") or [])))


if __name__ == "__main__":
    main()
