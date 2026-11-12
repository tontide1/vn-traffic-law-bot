#!/usr/bin/env bash
# Dựng lại 3 hình của deck: chép nguồn HTML từ báo cáo, đổi bảng màu xám/cam sang palette lam
# trong slide/DESIGN.md §2, rồi render PNG 2x bằng chromium headless. Không sửa gì trong docs/reports/.
# Chạy: bash render-hinh.sh   (từ thư mục này)
set -euo pipefail

src=../../docs/reports/tien-do-10-11/hinh/nguon/ban-b
out=assets/nguon
mkdir -p "$out"

for name in h1-pipeline h2-pipeline-rag h3-tien-do; do
  cp "$src/$name.html" "$out/$name.html"
done

# palette báo cáo -> palette deck (slide/DESIGN.md §2). #ffffff giữ nguyên vì khối bước vẫn là thẻ trắng.
sed -i \
  -e 's/#f5f5f5/#F7F8FA/g' \
  -e 's/#2d3142/#26344D/g' \
  -e 's/#4f5d75/#60708A/g' \
  -e 's/#5a6580/#60708A/g' \
  -e 's/#bf4520/#3155B7/g' \
  -e 's/rgba(191,69,32,0.08)/#DCE6FA/g' \
  -e 's/rgba(79,93,117,0.10)/#DDE6F6/g' \
  -e 's/rgba(45,49,66,0.05)/#E7EDF9/g' \
  -e 's/rgba(45,49,66,0.03)/#F1F4FA/g' \
  -e 's/rgba(45,49,66,0.35)/rgba(96,112,138,0.55)/g' \
  -e 's/rgba(45,49,66,0.12)/rgba(38,52,77,0.12)/g' \
  -e 's/rgba(45,49,66,0.07)/rgba(38,52,77,0.07)/g' \
  "$out"/*.html

# Thuật ngữ ML/IR giữ tiếng Anh (slide/DESIGN.md §3). Chép nguồn từ báo cáo vốn dịch nghĩa,
# nên đổi ngay trên bản sao của deck — không sửa bản trong docs/reports/.
sed -i \
  -e 's/đoạn trích/chunk/g' \
  -e 's/Jev xếp lại/Jev rerank/g' \
  -e 's/Cổng Jev/Gate Jev/g' \
  -e 's/>Ngữ nghĩa</>dense</g' \
  "$out"/*.html

# window-size = viewBox, --force-device-scale-factor=2 => PNG rộng 3200 px (docs/reports/AGENTS.md §4).
for pair in "h1-pipeline 380" "h2-pipeline-rag 1260" "h3-tien-do 976"; do
  set -- $pair
  chromium --headless=new --disable-gpu --hide-scrollbars --no-sandbox \
    --force-device-scale-factor=2 --window-size=1600,"$2" \
    --virtual-time-budget=15000 --run-all-compositor-stages-before-draw \
    --screenshot="assets/$1.png" "file://$PWD/$out/$1.html"
done

magick identify assets/h1-pipeline.png assets/h2-pipeline-rag.png assets/h3-tien-do.png
