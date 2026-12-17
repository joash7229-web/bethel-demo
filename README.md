# 🧪 벧엘교회 부서 체험판 (bethel-demo)

다른 부서 부장님들과 **함께 눌러 보는 체험·테스트용** 화면입니다.
고등부에서 쓰는 출석·심방 수첩(벧엘교회 고등부)과 **자료가 완전히 분리**되어 있습니다.

- 주소 : https://joash7229-web.github.io/bethel-demo/
- 체험용 비밀번호 : **1004**
- 예시 교사 빠른 입장 : `체험 부장님` + 휴대폰 뒤 4자리 `0101`

## 들어 있는 예시 자료 (모두 가상)

- 예시 학생 12명 — 3학년 1반 · 2학년 1반 · 1학년 1반 각 4명, 번호 `010-0000-0001 ~ 0012`
- 예시 교사 4명 — 체험 부장님 · 김예시 선생님 · 이예시 선생님 · 박예시 선생님
- 예시 행사 1건, 예시 회계 2건, 안내 공지 1건

실제 고등부 학생 88명·교사 16명의 이름·전화번호·사진은 하나도 들어 있지 않습니다.
(빌드할 때마다 `tools/rebuild-demo.py` 가 실제 자료와 겹치는 이름·번호가 있는지 검사합니다.)

## 고등부 자료와 나뉘어 있는 곳

| 무엇 | 고등부 웹판 | 체험판 |
|---|---|---|
| Firebase 저장 자리 | `/bethel_state` | `/bethel_demo_state` |
| 참석 확인(RSVP) | `/bethel_rsvp`, `/bethel_rsvp_meta` | `/bethel_demo_rsvp`, `/bethel_demo_rsvp_meta` |
| 신상카드 접수 | `/bethel_profile_cards` | `/bethel_demo_profile_cards` |
| 폰 저장값(localStorage) | `attendance_pastoral_app_v5_sunday` … | `bethel_demo_*` |

> 같은 `joash7229-web.github.io` 주소를 쓰기 때문에 폰 저장값이 섞이지 않도록
> 체험판의 모든 열쇠 이름 앞에 `bethel_demo_` 를 붙였습니다.

## 다시 만들기 (고등부 앱을 고친 뒤)

```bash
python3 tools/make-seed-demo.py     # 예시 자료 새로 쓰기
python3 tools/rebuild-demo.py       # 미니앱 원본 → 체험판 index.html
python3 tools/test-demo.py          # 화면·실시간 공유·자료 분리 시험
bash publish.sh                     # GitHub Pages 배포
```

## ⛪ 교회학교 전체 현황판 (total.html)

부서 앱들이 쌓는 자료를 **읽기만** 해서 교회학교 전체 숫자로 합산해 보여 주는 별도 페이지입니다.

- 주소 : https://joash7229-web.github.io/bethel-demo/total.html
- 비밀번호 : **1004** (부서 앱과 같은 번호 · 한 번 풀면 그 탭에서는 다시 묻지 않음)
- 보여 주는 것 : 기준 주일별 전체 재적·출석·출석률·헌금, 부서별 재적·출석·본당·결석·남은 예산
- 보여 주지 않는 것 : 학생·교사 이름과 전화번호 (숫자만 집계)
- 저장 자리 : `DEPARTMENTS` 배열 한 줄이 부서 하나. 초등부·중등부를 붙일 때는
  `{ key, path, name, app }` 한 줄만 더하면 그 부서도 자동으로 합산됩니다.
- 이 파일은 `tools/rebuild-demo.py` 가 만들지 않습니다(손으로 고치는 별도 페이지). 재빌드해도 그대로 둡니다.
- 확인 : `python3 tools/check-total.py` (360px·430px 화면, 합산·개인정보·가로 넘침 검사)
