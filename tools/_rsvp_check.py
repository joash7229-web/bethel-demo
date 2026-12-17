import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.cache/libs/root/usr/lib/x86_64-linux-gnu'
import json
import urllib.request
from playwright.sync_api import sync_playwright

URL = ('https://joash7229-web.github.io/bethel-demo/rsvp.html'
       '?event=evt_demo_1&t=%EC%B2%B4%ED%97%98%EC%9A%A9%20%EC%98%88%EC%8B%9C%20%ED%96%89%EC%82%AC'
       '&d=2026-12-20&tm=09%3A30%20~%2011%3A30&p=%EC%B2%B4%ED%97%98%20%EC%98%88%EB%B0%B0%EC%8B%A4')
DB = 'https://bethel-highschool-default-rtdb.firebaseio.com'

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR').new_page()
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(1500)
    print('제목:', pg.title())
    print('행사 제목 보임:', '체험용 예시 행사' in pg.inner_text('body'))
    pg.fill('#f-name', '윤가온')
    pg.select_option('#f-class', '3학년 1반')
    pg.click('button.pick[data-st="attend"]')
    pg.click('#f-submit')
    pg.wait_for_timeout(3000)
    pg.screenshot(path='/workspace/work/bethel-demo/tools/live-rsvp.png')
    txt = pg.inner_text('body')
    print('보낸 뒤 감사 화면:', ('보냈' in txt or '감사' in txt or '기록' in txt), txt[:200].replace('\n', ' | '))
    b.close()

def get(path):
    with urllib.request.urlopen(DB + path + '.json', timeout=30) as r:
        body = r.read().decode()
    return json.loads(body) if body else None

print('bethel_demo_rsvp:', json.dumps(get('/bethel_demo_rsvp'), ensure_ascii=False))
print('bethel_rsvp (실제, 비어 있어야):', get('/bethel_rsvp'))
