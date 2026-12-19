#!/usr/bin/env python3
"""🧪 체험판(bethel-demo) 만들기 — 미니앱 원본 → 체험판 웹 사이트(index.html).

흥국 님이 고등부 앱을 고치면 이 스크립트를 한 번 돌려 체험판을 새로 만든다.
원본은 고등부 미니앱(`mini-apps/church-sunday-admin/index.html`)이고,
웹 주소판(`work/bethel-site`)과 같은 방식으로 만들되 아래를 체험판용으로 바꾼다.

  1) 고등부 자료와 완전 분리
     · Firebase 저장 자리 : /bethel_state → /bethel_demo_state
       (/bethel_profile_cards → /bethel_demo_profile_cards, /bethel_rsvp → /bethel_demo_rsvp)
     · 이 폰 저장 자리(localStorage·sessionStorage) : 모든 열쇠 이름 앞에 bethel_demo_ 를 붙인다
       — 같은 github.io 주소라 열쇠를 나누지 않으면 고등부 웹판과 자료가 섞인다
  2) 예시 자료만 : 실제 학생 88명·교사 16명(이름·번호·사진)은 넣지 않는다.
     tools/seed-demo.json (학생 12명 · 교사 4명 · 행사 1건 · 회계 2건)만 기본값으로 굽는다.
  3) 이름 표시 : 벧엘교회 고등부 → 벧엘교회 부서 체험판, 잠금 화면에 체험용 비밀번호 1004 안내

사용법:
    python3 tools/make-seed-demo.py      # (처음 한 번) 예시 자료 만들기
    python3 tools/rebuild-demo.py        # 체험판 index.html 새로 만들기
    python3 tools/rebuild-demo.py --source <파일>   # 다른 원본으로 만들기

⚠️ 이 스크립트가 다시 만드는 것은 index.html · rsvp.html · card.html 세 개뿐이다.
    같은 폴더의 total.html(⛪ 교회학교 전체 현황판)은 손으로 고치는 별도 페이지라서
    여기서 만들지도, 지우지도, 덮어쓰지도 않는다 — 그대로 두어야 배포 뒤에도 살아 있다.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
WORKSPACE = os.path.dirname(os.path.dirname(SITE))
HTML = os.path.join(SITE, "index.html")
SEED_JSON = os.path.join(HERE, "seed-demo.json")
CODE_JS = os.path.join(HERE, "web-seed-code.js")
SYNC_JS = os.path.join(HERE, "firebase-sync.js")
SYNC_MARKER = "/* ===== Firebase 실시간 공유 ===== */"
BOOT_TRIGGER = ("if (document.readyState === 'loading') document.addEventListener"
                "('DOMContentLoaded', boot);")
DEFAULT_SOURCE = os.path.join(WORKSPACE, "mini-apps", "church-sunday-admin", "index.html")
REAL_SEED = os.path.join(WORKSPACE, "work", "bethel-site", "tools", "seed-state.json")

DEMO_NAME = "벧엘교회 부서 체험판"
REAL_NAME = "벧엘교회 고등부"
DEMO_PIN = "1004"

# 🔐 새 기기 승인제 기본값 — 고등부는 켜짐(true), 체험판은 끔(false)
DEVICE_DEFAULT_OLD = "const DEVICE_APPROVAL_REQUIRED_DEFAULT = true;"
# 📸 인스타 기본 계정 — 고등부는 실제 계정, 체험판은 비워 둔다
INSTA_DEFAULT_OLD = "const DEFAULT_INSTA_PROFILE = '@bethel_youthz';      /* 실제 고등부 인스타 계정 (2026-12-19) */"
INSTA_DEFAULT_NEW = "const DEFAULT_INSTA_PROFILE = '';      /* 체험판 : 인스타 계정 없음 */"
CAFE_DEFAULT_OLD = "const DEFAULT_CAFE_URL = 'https://m.cafe.naver.com/bedelyouth.cafe';   /* 흥국 님이 보내 주신 실제 고등부 네이버 카페 (2026-12-19) */"
CAFE_DEFAULT_NEW = "const DEFAULT_CAFE_URL = '';   /* 체험판 : 카페 주소 없음 */"
DEVICE_DEFAULT_NEW = "const DEVICE_APPROVAL_REQUIRED_DEFAULT = false;"

NOINDEX = ('<meta name="robots" content="noindex, nofollow, noarchive, nosnippet" />\n'
           '<meta name="googlebot" content="noindex, nofollow, noarchive, nosnippet" />\n')

SEED_TAG_EMPTY = ('<!-- 🧪 체험판 기본 화면의 기본값 : tools/seed-demo.json '
                  '(가상의 예시 학생 12명 · 교사 4명 · 행사 1건 · 회계 2건) -->\n'
                  '<script type="application/json" id="seed-state">{}</script>\n\n')

MARK_CONST_ANCHOR = "const DELETED_EVENTS_KEY = 'attendance_deleted_events_v1';"
MARK_CONST_ADD = ("\n/* 🧪 체험판 : 이 폰에서 예시 자료를 기본값으로 한 번 채웠는지 적어 두는 칸 */\n"
                  "const SEED_MARK_KEY = 'bethel_demo_seed_applied_v1';")

LOAD_SAVED_OLD = """          polls: normalizePolls(parsed.polls),
          pastorComments: normalizePastorComments(parsed.pastorComments),
          tabOrder: normalizeTabOrder(parsed.tabOrder),
          mediaGallery: normalizeMediaGallery(parsed.mediaGallery),
          instaProfile: normalizeInstaProfile(parsed.instaProfile),
          cafeUrl: normalizeCafeUrl(parsed.cafeUrl),
          prayerRequests: normalizePrayerRequests(parsed.prayerRequests),
          deletedEvents: deletedEvents,
          lastTeacherName: parsed.lastTeacherName || '',
          security: normalizeSecurity(parsed.security)
        };
        saveState();
        return;
      }
    } catch (e) { /* 저장값이 깨졌으면 기본값으로 시작 */ }"""
LOAD_SAVED_NEW = """          polls: normalizePolls(parsed.polls),
          pastorComments: normalizePastorComments(parsed.pastorComments),
          tabOrder: normalizeTabOrder(parsed.tabOrder),
          mediaGallery: normalizeMediaGallery(parsed.mediaGallery),
          instaProfile: normalizeInstaProfile(parsed.instaProfile),
          cafeUrl: normalizeCafeUrl(parsed.cafeUrl),
          prayerRequests: normalizePrayerRequests(parsed.prayerRequests),
          deletedEvents: deletedEvents,
          lastTeacherName: parsed.lastTeacherName || '',
          security: normalizeSecurity(parsed.security)
        };
        mergeSeedOnce(appState);
        saveState();
        return;
      }
    } catch (e) { /* 저장값이 깨졌으면 기본값으로 시작 */ }"""

FRESH_OLD = """  const freshDeleted = readDeletedEventsKey();
  appState = {
    deptName: DEFAULT_DEPT_NAME,
    hiddenTabs: [],
    classes: createInitialClasses(),
    students: createInitialStudents(),
    attendance: {},
    visitations: [],
    teacherVisitations: [],
    events: filterByTombstones(createInitialEvents(), freshDeleted),
    announcements: createInitialAnnouncements(),
    notice: null,
    teachers: [],
    teacherAttendance: {},
    meetings: [],
    offerings: [],
    evangelism: [],
    bulletins: [],
    ledger: [],
    duty: [],
    budgets: {},
    budgetPlans: {},
    carryovers: {},
    reportNotes: {},
    polls: [],
    pastorComments: [],
    tabOrder: TAB_ORDER_DEFAULT.slice(),
    mediaGallery: [],
    instaProfile: '',
    cafeUrl: '',
    prayerRequests: [],
    deletedEvents: freshDeleted,
    lastTeacherName: '',
    security: normalizeSecurity(null)
  };
  saveState();
}"""
FRESH_NEW = """  const freshDeleted = readDeletedEventsKey();
  appState = buildSeedState(freshDeleted);
  markSeedApplied();
  saveState();
}"""

RESET_OLD = """      LEGACY_KEYS.forEach(function (k) { try { localStorage.removeItem(k); } catch (e) {} });
    } catch (e) { /* 무시 */ }
    loadState();"""
RESET_NEW = """      LEGACY_KEYS.forEach(function (k) { try { localStorage.removeItem(k); } catch (e) {} });
    } catch (e) { /* 무시 */ }
    appState = buildFactoryState(readDeletedEventsKey());
    markSeedApplied();
    saveState();"""

# ---------------------------------------------------------------- 체험판 바꿈표
# 열쇠 이름 — 고등부 웹판과 같은 github.io 주소라 반드시 나눠야 한다
KEY_MAP = [
    ("attendance_pastoral_app_v5_sunday", "bethel_demo_state_v1"),
    ("attendance_deleted_events_v1", "bethel_demo_deleted_events_v1"),
    ("bethel_web_seed_applied_v2", "bethel_demo_seed_applied_v1"),
    ("attendance_pastoral_app_v4_sunday", "bethel_demo_legacy_v4"),
    ("attendance_pastoral_app_v3", "bethel_demo_legacy_v3"),
    ("attendance_pastoral_app_v2", "bethel_demo_legacy_v2"),
    ("bethel_large_font", "bethel_demo_large_font"),
    ("bethel_lock_pass_v1", "bethel_demo_lock_pass_v1"),
    ("bethel_profile_cards_applied_v1", "bethel_demo_profile_cards_applied_v1"),
    ("bethel_rsvp_local_v1", "bethel_demo_rsvp_local_v1"),
    ("bethel_rsvp_last_v1", "bethel_demo_rsvp_last_v1"),
    ("bethel_poll_voter_v1", "bethel_demo_poll_voter_v1"),
    ("bethel_poll_last_v1", "bethel_demo_poll_last_v1"),
    ("bethel_my_teacher_id", "bethel_demo_my_teacher_id"),
    ("bethel_my_teacher_device", "bethel_demo_my_teacher_device"),
    ("bethel_undo_stack_v1", "bethel_demo_undo_stack_v1"),
    ("bethel_admin_mode", "bethel_demo_admin_mode"),
    ("bethel_simple_mode", "bethel_demo_simple_mode"),
    ("bethel_weekly_alert_collapsed", "bethel_demo_weekly_alert_collapsed"),
    ("bethel_dismissed_notice_v1", "bethel_demo_dismissed_notice_v1"),
    # 🔐 새 기기 승인제 — 체험판은 이 화면이 뜨지 않게 기본값을 끄고, 열쇠 이름도 나눈다
    ("bethel_device_id_v1", "bethel_demo_device_id_v1"),
    ("bethel_device_ok_v1", "bethel_demo_device_ok_v1"),
]

# 저장 자리(서버 경로)
PATH_MAP = [
    ("/bethel_rsvp_meta/", "/bethel_demo_rsvp_meta/"),
    ("/bethel_polls_meta/", "/bethel_demo_polls_meta/"),
    ("/bethel_polls/", "/bethel_demo_polls/"),
    ("/bethel_profile_cards", "/bethel_demo_profile_cards"),
    ("/bethel_rsvp/", "/bethel_demo_rsvp/"),
    ("/bethel_state", "/bethel_demo_state"),
]

URL_MAP = [
    ("https://joash7229-web.github.io/bethel-highschool/card.html",
     "https://joash7229-web.github.io/bethel-demo/card.html"),
    ("https://joash7229-web.github.io/bethel-highschool/rsvp.html",
     "https://joash7229-web.github.io/bethel-demo/rsvp.html"),
    ("https://joash7229-web.github.io/bethel-highschool/vote.html",
     "https://joash7229-web.github.io/bethel-demo/vote.html"),
]

BANNER = (
    '<div id="demo-top-banner" role="note" style="background:#fff4cf;color:#6b4a00;'
    'font-size:12.5px;font-weight:700;text-align:center;padding:7px 10px;line-height:1.4;'
    'border-bottom:1px solid #efdca0;word-break:keep-all">🧪 <b>체험·테스트판</b> · 실제 고등부 자료와 분리 · '
    '비밀번호 <b>' + DEMO_PIN + '</b></div>\n'
)

DEMO_INITIAL_DATA = """function createInitialClasses() {
  /* 🧪 체험판 : 학년별 1반씩 3개 반(새가족반은 normalizeClasses 가 뒤에 더한다) */
  return [
    { id: 'cls_g3_1', grade: '3학년', code: '1반', name: '1반', teacher: '체험 부장님', teacherPhone: '010-0000-0101' },
    { id: 'cls_g2_1', grade: '2학년', code: '1반', name: '1반', teacher: '김예시 선생님', teacherPhone: '010-0000-0102' },
    { id: 'cls_fr_1', grade: '1학년', code: '1반', name: '1반', teacher: '이예시 선생님', teacherPhone: '010-0000-0103' }
  ];
}

function createInitialStudents() {
  /* 🧪 체험판 : 가상의 예시 학생 12명 — 실제 고등부 학생 이름·번호는 하나도 들어 있지 않다 */
  const groups = [
    { grade: '3학년', team: '1반', gender: '여', list: [['윤가온', 1, 'A'], ['문채원', 3, 'C']] },
    { grade: '3학년', team: '1반', gender: '남', list: [['배도윤', 2, 'B'], ['서한별', 4, 'A']] },
    { grade: '2학년', team: '1반', gender: '여', list: [['김하늘', 5, 'B'], ['박서연', 7, 'A']] },
    { grade: '2학년', team: '1반', gender: '남', list: [['이준서', 6, 'C'], ['정민준', 8, 'B']] },
    { grade: '1학년', team: '1반', gender: '여', list: [['최지우', 9, 'A'], ['한예린', 10, 'B'], ['임수아', 12, 'C']] },
    { grade: '1학년', team: '1반', gender: '남', list: [['송도현', 11, 'B']] }
  ];
  const students = [];
  groups.forEach(function (group) {
    group.list.forEach(function (row) {
      students.push({
        id: 'stu_' + ('000' + row[1]).slice(-3),
        name: row[0], grade: group.grade, team: group.team, gender: group.gender, level: row[2],
        birth: row[1] === 3 ? '2009-12-20' : (row[1] === 8 ? '2010-12-24' : ''),
        phone: '010-0000-' + ('000' + row[1]).slice(-4), parentPhone: '', school: '', address: '',
        memo: '체험판 예시 학생'
      });
    });
  });
  return students;
}

function createInitialEvents() {
  /* 🧪 체험판 : 예시 행사 1건 */
  return [
    { id: 'evt_demo_1', date: '2026-12-20', time: '09:30 ~ 11:30', category: '예배/집회', target: '전체',
      title: '체험용 예시 행사 — 주일 예배 및 반별 모임', location: '체험 예배실', manager: '체험 부장님',
      desc: '체험판에서 행사 등록·완료 체크·참석 확인(RSVP)을 눌러 보실 수 있는 예시 행사입니다.' }
  ];
}

function createInitialAnnouncements() {
  /* 🧪 체험판 : 안내 공지 1건 */
  return [
    {
      id: 'not_demo_1', category: '필독/긴급', target: '전체', author: '체험판', date: getTodayString(),
      title: '[체험판 안내] 여기서 누른 것은 실제 고등부 자료에 들어가지 않습니다',
      content: '이 화면은 다른 부서 부장님들과 기능을 함께 시험해 보는 체험·테스트판입니다.\\n'
        + '· 학생·교사 이름과 번호는 모두 가상의 예시입니다. (010-0000-0000)\\n'
        + '· 여기서 등록·수정·삭제한 내용은 실제 고등부 자료와 완전히 분리되어 있습니다.\\n'
        + '· 체험용 비밀번호는 ' + '1004' + ' 입니다. 마음껏 눌러 보세요.',
      pinned: true, checked: false
    }
  ];
}"""

DEMO_FUNCS = ["createInitialClasses", "createInitialStudents", "createInitialEvents", "createInitialAnnouncements"]

# 당번표 기본값 — 실제 교회 목사님 이름이 들어 있던 자리
DUTY_DEFAULTS_OLD = """const DUTY_FIXED_DEFAULTS = {
  '경배와 찬양': '주의 비전 찬양단',
  '봉헌기도': '이병문 목사님',
  '축도': '이병문 목사님',
  '광고': '임원진'
};"""
DUTY_DEFAULTS_NEW = """const DUTY_FIXED_DEFAULTS = {
  '경배와 찬양': '체험 찬양팀',
  '봉헌기도': '체험 부장님',
  '축도': '체험 부장님',
  '광고': '임원진'
};"""


def replace_once(text, old, new, what):
    if old not in text:
        raise SystemExit("체험판 만들기 실패 — %s 자리를 찾지 못했습니다. 미니앱 원본이 많이 바뀌었는지 확인해 주세요." % what)
    if text.count(old) != 1:
        raise SystemExit("체험판 만들기 실패 — %s 자리가 %d곳입니다." % (what, text.count(old)))
    return text.replace(old, new, 1)


def js_function_span(text, name):
    """`function name(...) { ... }` 의 시작·끝 위치를 찾는다(중괄호 짝으로, 문자열 안의 괄호는 건너뛴다)."""
    m = re.search(r"function\s+" + re.escape(name) + r"\s*\(", text)
    if not m:
        raise SystemExit("체험판 만들기 실패 — %s 함수를 찾지 못했습니다." % name)
    start = m.start()
    i = text.index("{", m.end() - 1)
    depth = 0
    quote = None
    while i < len(text):
      ch = text[i]
      if quote:
          if ch == "\\":
              i += 2
              continue
          if ch == quote:
              quote = None
      elif ch in ("'", '"', "`"):
          quote = ch
      elif ch == "{":
          depth += 1
      elif ch == "}":
          depth -= 1
          if depth == 0:
              return start, i + 1
      i += 1
    raise SystemExit("체험판 만들기 실패 — %s 함수의 끝을 찾지 못했습니다." % name)


def replace_functions(html, block):
    """DEMO_INITIAL_DATA 안의 함수들로 원본 함수를 통째로 바꾼다."""
    for name in DEMO_FUNCS:
        s, e = js_function_span(block, name)
        new_func = block[s:e]
        fs, fe = js_function_span(html, name)
        html = html[:fs] + new_func + html[fe:]
    return html


def apply_firebase_sync(html):
    if SYNC_MARKER in html:
        return html
    with open(SYNC_JS, encoding="utf-8") as f:
        code = f.read()
    return replace_once(html, BOOT_TRIGGER, code + "\n" + BOOT_TRIGGER, "실시간 공유 코드 자리")


def lock_screen(html):
    """잠금 화면에 '체험용 비밀번호: 1004' 안내를 크게 넣는다."""
    html = replace_once(
        html,
        "<p>출석·심방 수첩 · 들어가려면 잠금을 풀어 주세요</p>",
        "<p>체험·테스트판 · 체험용 비밀번호 <b>" + DEMO_PIN + "</b> 로 들어오세요</p>",
        "잠금 화면 설명")
    html = replace_once(
        html,
        "<h3>② 공통 4자리 비밀번호</h3>",
        "<h3>② 체험용 4자리 비밀번호</h3>",
        "잠금 화면 ② 제목")
    html = replace_once(
        html,
        '<p class="lock-hint" id="lock-pin-hint">선생님이 아니거나 번호가 등록되지 않은 분은 공통 4자리 비밀번호를 입력하세요.</p>',
        '<p class="lock-hint" id="lock-pin-hint"><b style="font-size:15px">체험용 비밀번호: ' + DEMO_PIN + '</b>'
        '<br />체험판은 누구나 같은 비밀번호로 들어옵니다. (예시 교사 빠른 입장: 체험 부장님 · 0101)</p>',
        "잠금 화면 비밀번호 안내")
    return html


def demoify(html):
    """미니앱 원본 → 체험판으로 바꾸는 부분(웹 주소판 만들기 다음에 적용)."""
    # 🔐 새 기기 승인제 — 체험판은 누구나 바로 눌러 볼 수 있게 기본값을 "끔"으로 굽는다
    html = replace_once(html, DEVICE_DEFAULT_OLD, DEVICE_DEFAULT_NEW, "새 기기 승인제 기본값 자리")

    # 0) 당번표 기본값
    html = replace_once(html, DUTY_DEFAULTS_OLD, DUTY_DEFAULTS_NEW, "당번표 기본값 자리")
    # 0-b) 인스타 기본 계정 (체험판은 비워 둔다)
    html = replace_once(html, INSTA_DEFAULT_OLD, INSTA_DEFAULT_NEW, "인스타 기본 계정 자리")
    # 0-c) 네이버 카페 기본 주소 (체험판은 비워 둔다)
    html = replace_once(html, CAFE_DEFAULT_OLD, CAFE_DEFAULT_NEW, "카페 기본 주소 자리")

    # 1) 이름 표시
    html = html.replace(REAL_NAME, DEMO_NAME)

    # 2) 이 폰 저장 열쇠 이름
    for old, new in KEY_MAP:
        html = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(old) + r"(?![A-Za-z0-9_])", new, html)

    # 3) 서버 저장 자리 · 페이지 주소
    for old, new in PATH_MAP:
        html = html.replace(old, new)
    for old, new in URL_MAP:
        html = html.replace(old, new)

    # 4) 기본 자료(예시 학생·교사·행사·공지)와 학생 수 배지
    html = replace_functions(html, DEMO_INITIAL_DATA)
    html = html.replace('id="badge-total-students" class="tab-badge">88<', 'id="badge-total-students" class="tab-badge">12<')

    # 5) 잠금 화면 안내
    html = lock_screen(html)

    # 6) 맨 위 체험판 띠지
    html = replace_once(html, '<body>\n<header class="masthead">', '<body>\n' + BANNER + '<header class="masthead">',
                        "본문 시작 자리")

    # 7) 설명글·예시 이름에 남은 실제 교사·학생 이름 지우기
    for old, new in leak_fixes():
        html = html.replace(old, new)

    return html


def demoify_subpage(src, out, extra=()):
    """rsvp.html · card.html 도 같은 규칙(이름·저장 자리·열쇠)으로 바꾼다.
    원본(tools/*-src.html)은 그대로 두고 체험판 파일을 새로 만든다."""
    with open(src, encoding="utf-8") as f:
        html = f.read()
    html = html.replace(REAL_NAME, DEMO_NAME)
    for old, new in KEY_MAP:
        html = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(old) + r"(?![A-Za-z0-9_])", new, html)
    for old, new in PATH_MAP:
        html = html.replace(old, new)
    for old, new in extra:
        html = html.replace(old, new)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("%s 체험판으로 바꿈 (%d bytes)" % (os.path.basename(out), len(html)))


def real_names():
    """실제 고등부 자료에서 이름·번호를 모은다 — 체험판에 새어 들어갔는지 마지막에 검사한다.
    ('김흥국 장로' 뿐 아니라 '김흥국' 처럼 직분을 뺀 이름까지 본다)"""
    names = set()
    try:
        with open(REAL_SEED, encoding="utf-8") as f:
            seed = json.load(f)
    except Exception:
        return names
    for s in seed.get("students") or []:
        if s.get("name"):
            names.add(str(s["name"]).strip())
        for k in ("phone", "parentPhone"):
            d = re.sub(r"[^0-9]", "", str(s.get(k) or ""))
            if len(d) >= 9:
                names.add(d)
    for t in seed.get("teachers") or []:
        full = str(t.get("name") or "").strip()
        if full:
            names.add(full)
            stem = full.split()[0]
            if len(stem) >= 2:
                names.add(stem)
        d = re.sub(r"[^0-9]", "", str(t.get("phone") or ""))
        if len(d) >= 9:
            names.add(d)
    return names


def leak_fixes():
    """설명글·입력 예시에 남아 있는 실제 이름을 가상 이름으로 바꾼다(보기 좋게 직분·예시는 살린다)."""
    fixes = []
    try:
        with open(REAL_SEED, encoding="utf-8") as f:
            seed = json.load(f)
    except Exception:
        return fixes
    # 교사 : '김흥국 장로' → '홍길동 장로', '김흥국' → '홍길동'
    for t in seed.get("teachers") or []:
        full = str(t.get("name") or "").strip()
        if not full:
            continue
        parts = full.split()
        stem = parts[0]
        if len(stem) < 2:
            continue
        if len(parts) > 1:
            fixes.append((full, "홍길동 " + " ".join(parts[1:])))
        fixes.append((stem, "홍길동"))
    # 학생 : 예시로 쓰인 이름은 체험판 예시 학생 이름으로
    demo_names = ["윤가온", "김하늘", "최지우", "배도윤", "이예시", "박예시"]
    i = 0
    for s in seed.get("students") or []:
        name = str(s.get("name") or "").strip()
        if len(name) < 2:
            continue
        fixes.append((name, demo_names[i % len(demo_names)]))
        i += 1
    # 긴 이름부터 바꿔야 '김흥국 장로' 가 '홍길동 장로' 로 제대로 바뀐다
    fixes.sort(key=lambda p: -len(p[0]))
    return fixes


def check_no_real_data(html):
    leaked = sorted(n for n in real_names() if n and n in html)
    if leaked:
        raise SystemExit("체험판에 실제 고등부 자료가 들어갔습니다 — 멈춥니다: %s" % ", ".join(leaked[:10]))
    print("실제 고등부 이름·번호 검사 통과 (새어 들어간 것 없음)")


def main():
    source = DEFAULT_SOURCE
    if "--source" in sys.argv:
        source = sys.argv[sys.argv.index("--source") + 1]
    with open(source, encoding="utf-8") as f:
        html = f.read()
    with open(CODE_JS, encoding="utf-8") as f:
        code = f.read()

    # 1) noindex
    if "noindex" not in html:
        anchor = '<meta name="color-scheme" content="light dark" />\n'
        html = replace_once(html, anchor, anchor + NOINDEX + "\n", "noindex 메타 자리")

    # 2) 기본값 블록 (본문 스크립트 바로 앞)
    marker = "<!-- 🧪 체험판 기본 화면의 기본값"
    if marker not in html:
        anchor = '<button type="submit" class="btn btn-green">전도 기록 저장</button>\n      </div>\n    </form>\n  </div>\n</div>\n\n<script>'
        html = replace_once(html, anchor, anchor.replace("\n\n<script>", "\n\n" + SEED_TAG_EMPTY + "<script>"),
                            "기본값 블록 자리")

    # 3) 표식 상수
    if "SEED_MARK_KEY" not in html:
        html = replace_once(html, MARK_CONST_ANCHOR, MARK_CONST_ANCHOR + MARK_CONST_ADD, "표식 상수 자리")

    # 4) 기본값 코드 묶음
    if "function buildSeedState(" not in html:
        html = replace_once(html, "function loadState() {", code + "function loadState() {", "기본값 코드 자리")

    # 5) loadState · 기본 화면 만들기 · 전체 초기화
    html = replace_once(html, LOAD_SAVED_OLD, LOAD_SAVED_NEW, "저장값 읽기(합치기) 자리")
    html = replace_once(html, FRESH_OLD, FRESH_NEW, "기본 화면 만들기 자리")
    html = replace_once(html, RESET_OLD, RESET_NEW, "전체 초기화 자리")

    # 6) Firebase 실시간 공유(체험판 저장 자리)
    html = apply_firebase_sync(html)

    # 7) 체험판으로 바꾸기
    html = demoify(html)

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print("index.html 생성 완료 (%d bytes)" % len(html))

    # 8) rsvp.html · card.html · vote.html
    demoify_subpage(os.path.join(HERE, "rsvp-src.html"), os.path.join(SITE, "rsvp.html"))
    demoify_subpage(os.path.join(HERE, "card-src.html"), os.path.join(SITE, "card.html"))
    demoify_subpage(os.path.join(HERE, "vote-src.html"), os.path.join(SITE, "vote.html"))

    # 9) 예시 자료 굽기 + 실제 자료 검사
    subprocess.run([sys.executable, os.path.join(HERE, "bake-seed.py")], check=True)
    with open(HTML, encoding="utf-8") as f:
        final = f.read()
    check_no_real_data(final)

    # ⛪ 교회학교 전체 현황판(total.html)은 이 스크립트가 만들지 않는다 — 지워지지 않았는지만 본다
    if not os.path.exists(os.path.join(SITE, "total.html")):
        print("⚠️ total.html(교회학교 전체 현황판)이 없습니다 — 이 파일은 rebuild-demo.py 가 만들지 않습니다.")


if __name__ == "__main__":
    main()
