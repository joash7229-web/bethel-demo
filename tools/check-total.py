#!/usr/bin/env python3
"""⛪ 교회학교 전체 현황판(total.html) 확인 — 360px·430px 모바일 화면.

하는 일
  1) 잠금 화면에서 비밀번호 1004 를 넣어 들어간다(틀린 번호도 한 번 시험한다)
  2) 전체 재적 합산(고등부 88 + 체험판 12 = 100명)과 부서별 숫자·출석률·헌금·예산을 읽는다
  3) 부서 앱에 있는 학생·교사 이름과 전화번호가 화면에 나오지 않는지 본다
  4) 가로 넘침(scrollWidth > clientWidth)이 없는지 본다
  5) 🔄 새로고침·◀ 이전 주 / 다음 주 ▶·🧪 예시 수치가 동작하는지 본다
  6) 화면 사진을 tools/total-*.png 로 남긴다(저장소에는 올리지 않는다)

사용법:
    python3 tools/check-total.py                       # 배포된 주소 확인
    python3 tools/check-total.py --url file:///...     # 작업 중인 파일 확인
"""
import json
import os
import re
import sys
import urllib.request

os.environ.setdefault('LD_LIBRARY_PATH', '/workspace/.cache/libs/root/usr/lib/x86_64-linux-gnu')
from playwright.sync_api import sync_playwright

DB = 'https://bethel-highschool-default-rtdb.firebaseio.com'
HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'https://joash7229-web.github.io/bethel-demo/total.html'
if '--url' in sys.argv:
    URL = sys.argv[sys.argv.index('--url') + 1]


def fetch_json(path):
    try:
        with urllib.request.urlopen(DB + path + '.json', timeout=20) as res:
            return json.loads(res.read().decode('utf-8') or 'null')
    except Exception:
        return None


def personal_words():
    """부서 앱 자료에 있는 학생·교사 이름과 전화번호 — 화면에 나오면 안 되는 것들."""
    names = set()
    phones = set()
    for path in ('/bethel_state', '/bethel_demo_state'):
        state = fetch_json(path) or {}
        for item in (state.get('students') or []) + (state.get('teachers') or []):
            name = str(item.get('name') or '').strip()
            if len(name) >= 2:
                names.add(name)
            for key in ('phone', 'parentPhone'):
                digits = re.sub(r'[^0-9]', '', str(item.get(key) or ''))
                if len(digits) >= 9:
                    phones.add(digits)
    return names, phones


def read_board(pg):
    return pg.evaluate("""() => ({
        total: document.getElementById('t-total').textContent,
        att: document.getElementById('t-att').textContent,
        rate: document.getElementById('t-rate').textContent,
        offer: document.getElementById('t-offer').textContent,
        budget: document.getElementById('t-budget').textContent,
        week: document.getElementById('week-date-main').textContent,
        chip: document.getElementById('week-chip').textContent,
        sync: document.getElementById('sync-pill').textContent,
        cards: [...document.querySelectorAll('.dept')].map(c => c.innerText.replace(/\\n+/g, ' | ')),
        scrollW: document.documentElement.scrollWidth,
        clientW: document.documentElement.clientWidth,
        text: document.body.innerText,
        html: document.body.innerHTML
    })""")


def main():
    names, phones = personal_words()
    ok = True
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (360, 430):
            ctx = browser.new_context(viewport={'width': width, 'height': 820}, locale='ko-KR')
            pg = ctx.new_page()
            errors = []
            pg.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
            pg.on('console', lambda m: errors.append('console: %s' % m.text) if m.type == 'error' else None)
            pg.goto(URL, wait_until='domcontentloaded')
            pg.wait_for_selector('#pin', state='visible', timeout=15000)
            pg.screenshot(path=os.path.join(HERE, 'total-lock-%d.png' % width))

            if width == 360:
                pg.fill('#pin', '1234')
                pg.click('#pin-btn')
                pg.wait_for_timeout(400)
                print('틀린 비밀번호 안내:', pg.inner_text('#pin-error'))

            pg.fill('#pin', '1004')
            pg.click('#pin-btn')
            pg.wait_for_selector('#board:not([hidden])', timeout=15000)
            try:
                pg.wait_for_function("document.getElementById('t-total').textContent !== '0명'", timeout=30000)
            except Exception:
                pass
            pg.wait_for_timeout(1200)
            info = read_board(pg)
            pg.screenshot(path=os.path.join(HERE, 'total-board-%d.png' % width), full_page=True)

            print('== %dpx' % width)
            print('   기준 주일 :', info['week'], '·', info['chip'])
            print('   전체 합계 :', info['total'], '/ 출석', info['att'], '/', info['rate'],
                  '/ 헌금', info['offer'], '/ 예산', info['budget'])
            print('   연결 상태 :', info['sync'])
            for card in info['cards']:
                print('   부서 :', card)

            leaked = sorted(n for n in names if n and n in info['text'])
            leaked_phone = sorted(ph for ph in phones if ph in info['html'] or ph in re.sub(r'[^0-9]', '', info['text']))
            overflow = info['scrollW'] - info['clientW']
            print('   개인 이름 노출 :', leaked[:5] if leaked else '없음')
            print('   전화번호 노출 :', leaked_phone[:3] if leaked_phone else '없음')
            print('   가로 넘침 :', overflow)
            print('   화면 오류 :', errors[:3] if errors else '없음')
            if leaked or leaked_phone or overflow > 0 or errors:
                ok = False
            if info['total'] != '100명':
                print('   ⚠️ 전체 재적이 100명이 아닙니다:', info['total'])
                ok = False
            if info['total'] and '+'.join(re.findall(r'(\d+)명', ' '.join(info['cards']))) and width == 360:
                enrolled = [int(n) for n in re.findall(r'(\d+) \| 재적', ' '.join(info['cards']))]
                if enrolled and sum(enrolled) != 100:
                    print('   ⚠️ 부서 재적 합계가 100명이 아닙니다:', enrolled)
                    ok = False

            if width == 360:
                pg.click('#prev-week')
                pg.wait_for_timeout(300)
                print('   이전 주 :', pg.inner_text('#week-date-main'), '·', pg.inner_text('#week-chip'))
                pg.click('#next-week')
                pg.click('#next-week')
                pg.wait_for_timeout(300)
                print('   다음 주 :', pg.inner_text('#week-date-main'), '·', pg.inner_text('#week-chip'))
                pg.click('#jump-latest')
                pg.wait_for_timeout(300)
                print('   최근 주일로 :', pg.inner_text('#week-date-main'))
                pg.click('#refresh')
                pg.wait_for_timeout(2500)
                print('   새로고침 뒤 :', pg.inner_text('#t-total'), '/', pg.inner_text('#sync-pill'))
                pg.click('#exam-toggle')
                pg.wait_for_timeout(600)
                exam = read_board(pg)
                pg.screenshot(path=os.path.join(HERE, 'total-exam-360.png'), full_page=True)
                print('   예시 수치 :', exam['total'], '/', exam['att'], '/', exam['rate'],
                      '| 띠지', pg.is_visible('#exam-bar'))
                print('   예시 부서 :', exam['cards'][0] if exam['cards'] else '—')
                pg.click('#exam-off')
                pg.wait_for_timeout(400)
                print('   예시 끄기 :', pg.inner_text('#t-total'), '| 띠지', pg.is_visible('#exam-bar'))
            ctx.close()
        browser.close()
    print('\n결과 :', '통과' if ok else '확인 필요')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
