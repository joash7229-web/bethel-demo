#!/usr/bin/env python3
"""🌐 배포된 체험판(https://joash7229-web.github.io/bethel-demo/) 실제 접속 시험.

  1) HTTP 200
  2) 잠금 화면 → 비밀번호 1004 통과
  3) 예시 학생 12명 · 교사 4명 표시, 실제 고등부 이름·번호 미노출(화면 + 소스)
  4) bethel_demo_state 로 실시간 동기화 (창 두 개)
  5) 실제 고등부 자료(bethel_state) 그대로
"""
import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.cache/libs/root/usr/lib/x86_64-linux-gnu'

import hashlib
import json
import urllib.request

from playwright.sync_api import sync_playwright

URL = 'https://joash7229-web.github.io/bethel-demo/'
DB = 'https://bethel-highschool-default-rtdb.firebaseio.com'
DEMO_NAMES = ['윤가온', '배도윤', '문채원', '서한별', '김하늘', '이준서',
              '박서연', '정민준', '최지우', '한예린', '송도현', '임수아']
DEMO_TEACHERS = ['체험 부장님', '김예시 선생님', '이예시 선생님', '박예시 선생님']
REAL_BLOCK = ['김흥국', '이병문', '박진선', '장효린', '이승아', '정은비', '박건우', '이보라', '박하율',
              '고영인', '박찬영', '이민형', '이서준', '01028814089']

results = []


def check(name, ok, extra=''):
    ok = bool(ok)
    results.append((name, ok))
    print(('PASS  ' if ok else 'FAIL  ') + name + (('  -> ' + str(extra)) if (extra and not ok) else ''))


def get_json(path):
    req = urllib.request.Request(DB + path + '.json', headers={'cache-control': 'no-store'})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode('utf-8')
    return json.loads(body) if body else None


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def unlock(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_selector('#lock-pin', state='visible', timeout=30000)
    page.fill('#lock-pin', '1004')
    page.click('#lock-pin-btn')
    page.wait_for_function("document.getElementById('lock-screen').classList.contains('hidden')", timeout=30000)


def wait_live(page, seconds=60):
    for _ in range(seconds * 4):
        txt = page.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent||''")
        if '공유 중' in txt:
            return True
        page.wait_for_timeout(250)
    return False


def main():
    with urllib.request.urlopen(URL, timeout=30) as r:
        check('HTTP 200 접속', r.status == 200, r.status)
        head = r.read(400).decode('utf-8', 'replace')

    real_before = digest(get_json('/bethel_state'))
    demo_before = get_json('/bethel_demo_state')
    print('실제 자료 지문(전) :', real_before[:16])

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx_a = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        page_a = ctx_a.new_page()
        page_a.goto(URL, wait_until='domcontentloaded')
        page_a.wait_for_selector('#lock-pin', state='visible', timeout=30000)
        lock_text = page_a.inner_text('#lock-screen')
        check('배포 화면 잠금 안내에 체험용 비밀번호 1004', '체험용 비밀번호: 1004' in lock_text, lock_text[:200])
        page_a.screenshot(path='/workspace/work/bethel-demo/tools/live-lock.png')

        page_a.fill('#lock-pin', '1004')
        page_a.click('#lock-pin-btn')
        page_a.wait_for_function("document.getElementById('lock-screen').classList.contains('hidden')", timeout=30000)
        page_a.wait_for_timeout(1000)
        check('비밀번호 1004 로 들어감', not page_a.is_visible('#lock-screen'))
        check('체험판 띠지', page_a.is_visible('#demo-top-banner'))
        check('앱 이름', page_a.inner_text('h1').strip() == '벧엘교회 부서 체험판', page_a.inner_text('h1'))
        check('학생 수 배지 12', page_a.inner_text('#badge-total-students').strip() == '12')

        body = page_a.inner_text('body')
        check('예시 학생 12명 중 대표 이름 보임', all(n in body for n in ['윤가온', '임수아', '김하늘']))
        check('예시 교사 4명 보임', all(t in body for t in DEMO_TEACHERS), [t for t in DEMO_TEACHERS if t not in body])
        leaked = [n for n in REAL_BLOCK if n in body]
        check('실제 고등부 이름·번호 화면 미노출', not leaked, leaked)
        src = page_a.content()
        check('실제 고등부 이름·번호 소스 미노출', not [n for n in REAL_BLOCK if n in src],
              [n for n in REAL_BLOCK if n in src])

        live_a = wait_live(page_a)
        check('창 A 실시간 공유 연결', live_a,
              page_a.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent"))
        keys = page_a.evaluate("Object.keys(localStorage)")
        check('폰 저장값이 체험판 전용 열쇠', all(k.startswith('bethel_demo_') for k in keys), keys)

        ctx_b = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        page_b = ctx_b.new_page()
        unlock(page_b)
        page_b.wait_for_timeout(1000)
        check('창 B 실시간 공유 연결', wait_live(page_b),
              page_b.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent"))
        check('창 B 예시 학생 보임', '윤가온' in page_b.inner_text('body'))
        check('창 B 실제 이름 없음', not [n for n in REAL_BLOCK if n in page_b.inner_text('body')])

        # 서버 자료가 기준 — 창 A 에서 첫 학생 출석 체크 → 창 B 에 저절로 반영
        stu_id = page_a.evaluate("String(appState.students[0].id)")
        stu_name = page_a.evaluate("String(appState.students[0].name)")
        page_a.locator('.att-row').first.locator('button.st-btn.present').click()
        page_a.wait_for_timeout(1500)
        status_a = page_a.evaluate("(function(){var d=Object.keys(appState.attendance).sort().pop();"
                                   "return (appState.attendance[d]||{})['%s'] ? appState.attendance[d]['%s'].status : '';})()"
                                   % (stu_id, stu_id))
        check('창 A 출석 체크 (%s)' % stu_name, status_a == '출석', status_a)

        mirrored = False
        for _ in range(80):
            got = page_b.evaluate("(function(){var id='%s';var days=Object.keys(appState.attendance||{});"
                                  "for(var i=0;i<days.length;i++){var r=appState.attendance[days[i]][id];"
                                  "if(r&&r.status==='출석')return days[i];}return '';})()" % stu_id)
            if got:
                mirrored = True
                break
            page_b.wait_for_timeout(500)
        check('창 A 출석이 창 B 에 실시간 반영', mirrored)
        page_b.screenshot(path='/workspace/work/bethel-demo/tools/live-b.png')

        page_a.evaluate("switchTab('students')")
        page_a.wait_for_timeout(800)
        page_a.screenshot(path='/workspace/work/bethel-demo/tools/live-students.png')
        check('개인신상 탭에 예시 학생만', '예시 학생' in page_a.inner_text('body'))

        browser.close()

    demo_after = get_json('/bethel_demo_state')
    names = [s.get('name') for s in (demo_after or {}).get('students', [])]
    check('bethel_demo_state 학생 12명', len(names) == 12, names)
    check('bethel_demo_state 이름이 모두 예시', all(n in DEMO_NAMES for n in names), names)
    tnames = [t.get('name') for t in (demo_after or {}).get('teachers', [])]
    check('bethel_demo_state 교사 4명', sorted(tnames) == sorted(DEMO_TEACHERS), tnames)

    real_after = digest(get_json('/bethel_state'))
    check('실제 고등부 자료(bethel_state) 그대로', real_after == real_before,
          (real_before[:16], real_after[:16]))

    ok = sum(1 for _, v in results if v)
    print('\n== 결과 : %d/%d 통과' % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
