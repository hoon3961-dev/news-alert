#!/usr/bin/env bash
# 공개 사이트 빌드: build_public.py(원래 공개판) → 사건현황 끼워넣기 → 검사
set -euo pipefail
cd "$(dirname "$0")"
VER=$(python3 -c "import json;print(json.load(open('site_state.json'))['sw_ver']+1)")
export SW_VER="jsc-org-v$VER"
rm -rf src/공개용/배포
python3 src/build_public.py
python3 cases_patch.py
python3 check_site.py
echo "SW_VER=$SW_VER"
