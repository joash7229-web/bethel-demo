#!/usr/bin/env python3
"""🧪 체험판 기본 자료(seed-demo.json)를 만든다.

실제 고등부 자료(이름·전화번호·생일·사진)는 하나도 쓰지 않는다.
가상의 예시 학생 12명(1·2·3학년 각 4명) · 예시 교사 4명 · 예시 행사 1건 · 예시 회계 2건.

사용법:
    python3 tools/make-seed-demo.py        # tools/seed-demo.json 새로 쓰기
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "seed-demo.json")

# 체험판 교사 — 이름·번호 모두 가상 (010-0000-0101 ~ 0104)
TEACHERS = [
    {"id": "tch_demo_1", "name": "체험 부장님", "roles": ["부장"], "role": "부장",
     "classId": "cls_g3_1", "phone": "010-0000-0101", "birth": "1980-01-15", "memo": "체험판 예시 부장"},
    {"id": "tch_demo_2", "name": "김예시 선생님", "roles": ["담임교사"], "role": "담임교사",
     "classId": "cls_g2_1", "phone": "010-0000-0102", "birth": "", "memo": "체험판 예시 교사"},
    {"id": "tch_demo_3", "name": "이예시 선생님", "roles": ["담임교사"], "role": "담임교사",
     "classId": "cls_fr_1", "phone": "010-0000-0103", "birth": "", "memo": "체험판 예시 교사"},
    {"id": "tch_demo_4", "name": "박예시 선생님", "roles": ["담임교사"], "role": "담임교사",
     "classId": "", "phone": "010-0000-0104", "birth": "", "memo": "체험판 예시 교사(반 미지정)"},
]

CLASSES = [
    {"id": "cls_g3_1", "grade": "3학년", "code": "1반", "name": "1반",
     "teacher": "체험 부장님", "teacherPhone": "010-0000-0101"},
    {"id": "cls_g2_1", "grade": "2학년", "code": "1반", "name": "1반",
     "teacher": "김예시 선생님", "teacherPhone": "010-0000-0102"},
    {"id": "cls_fr_1", "grade": "1학년", "code": "1반", "name": "1반",
     "teacher": "이예시 선생님", "teacherPhone": "010-0000-0103"},
]

# 반별 4명씩 — 이름은 모두 가상, 번호는 010-0000-0001 ~ 0012
STUDENT_GROUPS = [
    ("3학년", "1반", [("윤가온", "여"), ("배도윤", "남"), ("문채원", "여"), ("서한별", "남")]),
    ("2학년", "1반", [("김하늘", "여"), ("이준서", "남"), ("박서연", "여"), ("정민준", "남")]),
    ("1학년", "1반", [("최지우", "여"), ("한예린", "여"), ("송도현", "남"), ("임수아", "여")]),
]
# 생일 배너를 확인해 볼 수 있게 두 명만 12월 생일을 넣어 둔다
BIRTHS = {3: "2009-12-20", 8: "2010-12-24"}


def build():
    students = []
    idx = 1
    for grade, team, rows in STUDENT_GROUPS:
        for name, gender in rows:
            students.append({
                "id": "stu_" + ("000" + str(idx)).zfill(3)[-3:],
                "name": name,
                "grade": grade,
                "team": team,
                "gender": gender,
                "level": ["A", "B", "C"][(idx - 1) % 3],
                "birth": BIRTHS.get(idx, ""),
                "phone": "010-0000-%04d" % idx,
                "parentPhone": "",
                "school": "",
                "address": "",
                "memo": "체험판 예시 학생",
                "officerRoles": [],
                "officerRole": "",
                "officerTerm": "",
                "officerNote": "",
            })
            idx += 1

    events = [{
        "id": "evt_demo_1",
        "date": "2026-12-20",
        "time": "09:30 ~ 11:30",
        "category": "예배/집회",
        "target": "전체",
        "title": "체험용 예시 행사 — 주일 예배 및 반별 모임",
        "location": "체험 예배실",
        "manager": "체험 부장님",
        "desc": "체험판에서 행사 등록·완료 체크·참석 확인(RSVP)을 눌러 보실 수 있는 예시 행사입니다.",
        "done": False,
    }]

    ledger = [
        {"id": "led_demo_1", "date": "2026-12-01", "kind": "예산청구", "category": "부서지원금",
         "title": "체험용 예산 청구 (예시)", "amount": 200000, "owner": "체험 부장님",
         "memo": "체험판 예시 자료입니다.", "createdAt": 1796000000000},
        {"id": "led_demo_2", "date": "2026-12-14", "kind": "지출", "category": "간식·식비",
         "title": "체험용 간식 구매 (예시)", "amount": 45000, "owner": "김예시 선생님",
         "memo": "", "createdAt": 1797200000000},
    ]

    announcements = [{
        "id": "not_demo_1",
        "category": "필독/긴급",
        "target": "전체",
        "author": "체험판",
        "date": "2026-12-17",
        "title": "[체험판 안내] 여기서 누른 것은 실제 고등부 자료에 들어가지 않습니다",
        "content": ("이 화면은 다른 부서 부장님들과 기능을 함께 시험해 보는 체험·테스트판입니다.\n"
                    "· 학생·교사 이름과 번호는 모두 가상의 예시입니다. (010-0000-0000)\n"
                    "· 여기서 등록·수정·삭제한 내용은 실제 고등부 자료와 완전히 분리되어 있습니다.\n"
                    "· 체험용 비밀번호는 1004 입니다. 마음껏 눌러 보세요."),
        "pinned": True,
        "checked": False,
    }]

    return {
        "deptName": "벧엘교회 부서 체험판",
        "hiddenTabs": [],
        "classes": CLASSES,
        "students": students,
        "attendance": {},
        "visitations": [],
        "teacherVisitations": [],
        "events": events,
        "announcements": announcements,
        "teachers": TEACHERS,
        "teacherAttendance": {},
        "meetings": [],
        "offerings": [],
        "evangelism": [],
        "bulletins": [],
        "ledger": ledger,
        "duty": [],
        "budgets": {"2026": 1000000},
        "budgetPlans": {},
        "carryovers": {},
        "reportNotes": {},
        "lastTeacherName": "",
        "security": {"lock": True, "pin": "1004", "miniAppLock": False, "pinChangedAt": 0},
    }


def main():
    seed = build()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(seed, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("seed-demo.json 씀: 학생 %d명 · 교사 %d명 · 반 %d개 · 행사 %d건 · 회계 %d건" % (
        len(seed["students"]), len(seed["teachers"]), len(seed["classes"]),
        len(seed["events"]), len(seed["ledger"])))


if __name__ == "__main__":
    main()
