#!/usr/bin/env bash
# 🧪 체험판(bethel-demo) → GitHub Pages 배포
# 주의: total.html(교회학교 전체 현황판)은 이 저장소에서 손으로 고치는 별도 페이지다.
#       tools/rebuild-demo.py 가 다시 만드는 것은 index.html · rsvp.html · card.html 뿐이므로
#       total.html 은 여기서 지우지 말고 그대로 함께 올린다.
set -uo pipefail
REPO="joash7229-web/bethel-demo"
SITE="/workspace/work/bethel-demo"

echo "== 1) 저장소 확인"
gh repo view "$REPO" --json name,visibility,defaultBranchRef,url 2>&1 || { echo "저장소 없음/접근 불가"; exit 1; }

echo "== 2) git 인증 설정"
gh auth setup-git >/dev/null 2>&1 || true

echo "== 3) 커밋 & 푸시"
cd "$SITE" || exit 1
# ⛪ 교회학교 전체 현황판은 함께 배포되는 별도 페이지 — 없어졌으면 알려 준다(지우지 않는다)
if [ ! -f total.html ]; then
  echo "⚠️  total.html(교회학교 전체 현황판)이 없습니다 — 이 페이지는 rebuild-demo.py 가 만들지 않습니다."
fi
if [ ! -d .git ]; then
  git init -q -b main
  git config user.name "김흥국"
  git config user.email "joash720209@gmail.com"
  git remote add origin "https://github.com/${REPO}.git"
fi
git add -A
git -c user.name="김흥국" -c user.email="joash720209@gmail.com" commit -q -m "벧엘교회 부서 체험판 배포" || echo "(커밋할 변경 없음)"
git push -u origin main 2>&1 | tail -5

echo "== 4) Pages 활성화 시도"
BODY='{"source":{"branch":"main","path":"/"}}'
if gh api -X POST "repos/${REPO}/pages" --input - <<< "$BODY" 2>&1 | head -3; then echo "pages POST ok"; fi
gh api "repos/${REPO}/pages" 2>&1 | head -20
