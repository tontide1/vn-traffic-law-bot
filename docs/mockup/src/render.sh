#!/usr/bin/env bash
# Chụp PNG các màn mockup bằng Chrome headless (cần mạng: Tailwind/Lucide/Google Fonts qua CDN).
# Dùng: docs/mockup/src/render.sh [tên-màn ...]   ví dụ 03-chat-da-tra-loi   (bỏ trống = chụp hết)
set -euo pipefail
cd "$(dirname "$0")"
out=..
chrome=${CHROME:-google-chrome}

shot() { # $1=tên  $2=rộng  $3=cao
  "$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
    --window-size="$2,$3" --virtual-time-budget=8000 \
    --screenshot="$out/$1.png" "file://$PWD/$1.html" 2>/dev/null
  echo "$1.png"
}

names=("$@")
[ ${#names[@]} -eq 0 ] && names=($(ls *.html | sed 's/\.html$//'))
for n in "${names[@]}"; do
  case $n in *mobile*) shot "$n" 412 915 ;; *) shot "$n" 1440 900 ;; esac
done
