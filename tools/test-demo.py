#!/usr/bin/env python3
"""🧪 체험판(bethel-demo) 실제 화면 시험.

하는 일
  1) work/bethel-demo 를 localhost 로 띄운다(배포 전 화면 확인)
  2) 잠금 화면에 '체험용 비밀번호: 1004' 안내가 보이는지
  3) 1004 로 들어가 예시 학생 12명이 뜨고 실제 고등부 이름이 하나도 안 보이는지
  4) Firebase `bethel_demo_state` 로 실시간 공유되는지 (창 두 개로 확인)
  5) 실제 고등부 자료(`bethel_state`)는 그대로인지 (앞뒤 지문 비교)

사용법:  python3 tools/test-demo.py
"""
import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.cache/libs/root/usr/lib/x86_64-linux-gnu'

import functools
import hashlib
import http.server
import json
import random
import re
import socketserver
import threading
import urllib.request

from playwright.sync_api import sync_playwright

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = 'https://bethel-highschool-default-rtdb.firebaseio.com'
PORT = random.randint(8800, 8999)
URL = 'http://127.0.0.1:%d/index.html' % PORT

# 실제 고등부 자료 — 이 이름·번호가 체험판 화면에 절대 나오면 안 된다
REAL_SEED = '/workspace/work/bethel-site/tools/seed-state.json'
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


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Handler, directory=SITE))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def unlock(page):
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_selector('#lock-pin', state='visible', timeout=20000)
    page.fill('#lock-pin', '1004')
    page.click('#lock-pin-btn')
    page.wait_for_function("document.getElementById('lock-screen').classList.contains('hidden')", timeout=20000)


def wait_live(page, seconds=40):
    """머리말 알약이 '실시간 공유 중'이 될 때까지 기다린다."""
    end = seconds * 4
    for _ in range(end):
        txt = page.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent||''")
        if '공유 중' in txt:
            return True
        page.wait_for_timeout(250)
    return False


def main():
    httpd = serve()
    real_before = digest(get_json('/bethel_state'))
    demo_before = get_json('/bethel_demo_state')
    print('실제 자료 지문(전) :', real_before[:16], '· 체험판 저장 자리(전):', '있음' if demo_before else '비어 있음')

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-dev-shm-usage"])
        # ---------- 창 A : 처음 들어온 부장님 ----------
        ctx_a = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        page_a = ctx_a.new_page()
        page_a.goto(URL, wait_until='domcontentloaded')
        page_a.wait_for_selector('#lock-pin', state='visible', timeout=20000)
        lock_text = page_a.inner_text('#lock-screen')
        check('잠금 화면에 체험용 비밀번호 1004 안내', '체험용 비밀번호: 1004' in lock_text, lock_text[:300])
        check('잠금 화면 이름이 체험판', '체험판' in lock_text)
        page_a.screenshot(path='/workspace/work/bethel-demo/tools/shot-lock.png')

        # 틀린 비밀번호는 막히는지
        page_a.fill('#lock-pin', '1234')
        page_a.click('#lock-pin-btn')
        page_a.wait_for_timeout(400)
        check('틀린 비밀번호는 막힘', page_a.is_visible('#lock-screen') and not page_a.is_visible('#lock-screen.hidden'))

        page_a.fill('#lock-pin', '1004')
        page_a.click('#lock-pin-btn')
        page_a.wait_for_function("document.getElementById('lock-screen').classList.contains('hidden')", timeout=20000)
        page_a.wait_for_timeout(800)

        check('맨 위 체험판 띠지', page_a.is_visible('#demo-top-banner'))
        check('앱 이름이 벧엘교회 부서 체험판', page_a.inner_text('h1').strip() == '벧엘교회 부서 체험판',
              page_a.inner_text('h1'))
        check('학생 수 배지 12', page_a.inner_text('#badge-total-students').strip() == '12',
              page_a.inner_text('#badge-total-students'))

        body = page_a.inner_text('body')
        check('예시 학생 이름이 보임(윤가온)', '윤가온' in body)
        check('예시 교사 이름이 보임(체험 부장님)', '체험 부장님' in body)
        leaked = [n for n in REAL_BLOCK if n in body]
        check('실제 고등부 이름·번호가 화면에 없음', not leaked, leaked)

        src = page_a.content()
        leaked_src = [n for n in REAL_BLOCK if n in src]
        check('실제 고등부 이름이 페이지 소스에도 없음', not leaked_src, leaked_src)

        live_a = wait_live(page_a)
        check('창 A 실시간 공유 연결', live_a,
              page_a.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent"))

        keys = page_a.evaluate("Object.keys(localStorage)")
        check('이 폰 저장 열쇠가 체험판 전용', all(k.startswith('bethel_demo_') for k in keys), keys)
        check('고등부 열쇠와 섞이지 않음', 'attendance_pastoral_app_v5_sunday' not in keys, keys)

        # ---------- 창 B : 다른 부장님 ----------
        ctx_b = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        page_b = ctx_b.new_page()
        unlock(page_b)
        page_b.wait_for_timeout(800)
        live_b = wait_live(page_b)
        check('창 B 실시간 공유 연결', live_b,
              page_b.evaluate("(document.getElementById('bethel-sync-status')||{}).textContent"))
        body_b = page_b.inner_text('body')
        check('창 B 에도 예시 학생 12명', '윤가온' in body_b and '임수아' in body_b)
        check('창 B 에 실제 이름 없음', not [n for n in REAL_BLOCK if n in body_b])

        # 창 A 에서 첫 학생 출석 누르기 → 창 B 에 저절로 반영되는지
        first = page_a.locator('.att-row').first
        first.locator('button.st-btn.present').click()
        page_a.wait_for_timeout(1200)
        stu_id = page_a.evaluate("String(appState.students[0].id)")
        stu_name = page_a.evaluate("String(appState.students[0].name)")
        status_a = page_a.evaluate("(function(){var d=Object.keys(appState.attendance).sort().pop();"
                                   "return (appState.attendance[d]||{})['%s'] ? appState.attendance[d]['%s'].status : '';})()"
                                   % (stu_id, stu_id))
        check('창 A 에서 출석 체크됨 (%s)' % stu_name, status_a == '출석', status_a)

        mirrored = False
        for _ in range(60):
            got = page_b.evaluate("(function(){var id='%s';var days=Object.keys(appState.attendance||{});"
                                  "for(var i=0;i<days.length;i++){var r=appState.attendance[days[i]][id];"
                                  "if(r&&r.status==='출석')return days[i];}return '';})()" % stu_id)
            if got:
                mirrored = True
                break
            page_b.wait_for_timeout(500)
        check('창 A 의 출석이 창 B 화면에 저절로 반영', mirrored)
        check('창 B 화면 글자에도 출석 반영', '출석' in page_b.inner_text('body'))
        page_b.screenshot(path='/workspace/work/bethel-demo/tools/shot-b-attendance.png')

        # 창 A 에서 행사 이름 바꿔 보기(관리자모드 없이 되는지 확인용) — 저장 경로만 확인
        page_a.evaluate("appState.events[0].title='체험판 동기화 시험';saveState();")
        got_evt = ''
        for _ in range(40):
            got_evt = page_b.evaluate("(appState.events[0]||{}).title||''")
            if got_evt == '체험판 동기화 시험':
                break
            page_b.wait_for_timeout(500)
        check('행사 수정도 창 B 에 반영', got_evt == '체험판 동기화 시험', got_evt)

        # 학생 탭 화면 한 장
        page_a.evaluate("switchTab('students')")
        page_a.wait_for_timeout(700)
        page_a.screenshot(path='/workspace/work/bethel-demo/tools/shot-students.png')
        check('개인신상 탭에 예시 학생 12명', '예시 학생' in page_a.inner_text('body'))

        browser.close()
    httpd.shutdown()

    # ---------- 서버 쪽 확인 ----------
    demo_after = get_json('/bethel_demo_state')
    names = [s.get('name') for s in (demo_after or {}).get('students', [])]
    check('체험판 저장 자리에 학생 12명', len(names) == 12, names)
    check('체험판 저장 자리 이름이 모두 예시', all(n in ['윤가온', '배도윤', '문채원', '서한별', '김하늘', '이준서',
                                              '박서연', '정민준', '최지우', '한예린', '송도현', '임수아'] for n in names), names)
    tnames = [t.get('name') for t in (demo_after or {}).get('teachers', [])]
    check('체험판 교사 4명', sorted(tnames) == sorted(['체험 부장님', '김예시 선생님', '이예시 선생님', '박예시 선생님']), tnames)
    check('체험판 행사 1건', len((demo_after or {}).get('events', [])) == 1,
          len((demo_after or {}).get('events', [])))
    check('체험판 회계 2건', len((demo_after or {}).get('ledger', [])) == 2,
          len((demo_after or {}).get('ledger', [])))

    real_after = digest(get_json('/bethel_state'))
    check('실제 고등부 자료(bethel_state) 그대로', real_after == real_before, (real_before[:16], real_after[:16]))

    ok = sum(1 for _, v in results if v)
    print('\n== 결과 : %d/%d 통과' % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
