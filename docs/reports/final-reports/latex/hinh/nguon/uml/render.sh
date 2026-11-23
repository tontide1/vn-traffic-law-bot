#!/usr/bin/env bash
# Render hình UML của báo cáo KLTN từ nguồn PlantUML trong thư mục này.
# Ghim phiên bản: PlantUML 1.2026.10 (xem README.md). Không dùng bản "latest".
#
#   ./render.sh                               # render tất cả *.puml (trừ style)
#   ./render.sh 04-kien-truc-thanh-phan.puml   # render một hình
set -euo pipefail

JAR="${PLANTUML_JAR:-$HOME/.local/share/plantuml/plantuml-1.2026.10.jar}"
if [ ! -f "$JAR" ]; then
  echo "Thiếu jar PlantUML: $JAR — cách lấy ở README.md" >&2
  exit 1
fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$SRC/../.." && pwd)" # hinh/

if [ $# -eq 0 ]; then
  mapfile -t files < <(ls "$SRC"/*.puml | grep -v '/style\.puml$')
else
  files=()
  for f in "$@"; do files+=("$SRC/$f"); done
fi

# SVG cho LaTeX/Word (vector), PNG làm bản dự phòng khi dán vào Word.
java -jar "$JAR" -charset UTF-8 -tsvg -o "$OUT" "${files[@]}"
java -jar "$JAR" -charset UTF-8 -tpng -Sdpi=200 -o "$OUT" "${files[@]}"

# Kiểm cỡ khi in. Hình rộng W px đặt ở bề rộng 16 cm (453 pt) thì chữ 20 px in ra
# 20 × 453 / W pt, và hình cao H px in ra H × 16 / W cm (khổ chữ A4 cao ~22 cm).
# Ngưỡng: chữ ≥ 7,5 pt (W ≤ 1200 px) và cao ≤ 22 cm. Trượt thì tách hình.
printf '%-42s %6s %6s %8s %8s\n' "tệp" "rộng" "cao" "chữ in" "cao in"
for f in "$OUT"/*.svg; do
  dims=$(sed -n 's/.*<svg[^>]*width="\([0-9]*\)px"[^>]*height="\([0-9]*\)px".*/\1 \2/p' "$f" | head -1)
  [ -z "$dims" ] && continue
  w=${dims% *}; h=${dims#* }
  printf '%-42s %4s px %4s px %6.1f pt %6.1f cm\n' "$(basename "$f")" "$w" "$h" \
    "$(awk -v w="$w" 'BEGIN{print 20*453/w}')" \
    "$(awk -v w="$w" -v h="$h" 'BEGIN{print h*16/w}')"
done
