import os
os.environ['LD_LIBRARY_PATH'] = '/workspace/.cache/libs/root/usr/lib/x86_64-linux-gnu'
from playwright.sync_api import sync_playwright
URL = 'https://joash7229-web.github.io/bethel-demo/'
OUT = '/workspace/work/bethel-demo/tools/'
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 430):
        ctx = b.new_context(viewport={'width': w, 'height': 800}, locale='ko-KR')
        pg = ctx.new_page()
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#lock-pin', state='visible', timeout=30000)
        pg.screenshot(path=OUT + 'live-lock-%d.png' % w)
        if w == 360:
            pg.fill('#lock-teacher-name', '체험 부장님')
            pg.fill('#lock-teacher-tail', '0101')
            pg.click('#lock-teacher-btn')
            pg.wait_for_timeout(800)
            print('빠른 입장:', pg.evaluate("document.getElementById('lock-screen').classList.contains('hidden')"))
        else:
            pg.fill('#lock-pin', '1004')
            pg.click('#lock-pin-btn')
            pg.wait_for_function("document.getElementById('lock-screen').classList.contains('hidden')", timeout=20000)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=OUT + 'live-att-%d.png' % w)
        print(w, 'scrollW', pg.evaluate("document.documentElement.scrollWidth"),
              'clientW', pg.evaluate("document.documentElement.clientWidth"))
        for tab, name in (('students', 'students'), ('events', 'events'), ('offerings', 'offerings')):
            pg.evaluate("switchTab('%s')" % tab)
            pg.wait_for_timeout(700)
            pg.screenshot(path=OUT + 'live-%s-%d.png' % (name, w))
        ctx.close()
    b.close()
