#!/bin/sh
# Smoke qua nginx (vé p8/05): `/api/health` phải 200 và một lượt `/api/chat` phải **chảy**
# qua nginx chứ không bị gom thành một cục.
#
# Cách đo: đọc từng dòng khi stream còn mở và ghi mốc thời gian ngay lúc đọc (không grep sau
# khi stream đóng — buffer vẫn gửi đủ event, chỉ muộn, nên grep sau sẽ xanh giả). Nếu lượt
# kéo dài ≥ SMOKE_SLOW_MS mà event đầu tới sau SMOKE_FIRST_EVENT_MS ⇒ nginx đang buffer.
#
# Luồng thiếu khoá LLM (vé p8/03 phát `error` + `done` ngay, rất nhanh) vẫn là passthrough hợp
# lệ: smoke cảnh báo thay vì fail, và không kết luận được gì về buffer (lượt quá ngắn).
# Đòi `analyzing` khi đã có khoá: SMOKE_REQUIRE_ANALYZING=1. Đòi `: ping` (vé 09): SMOKE_REQUIRE_PING=1.
# Chạy trên origin công khai (sau Cloudflare Access): script tự nhận 302 của Access ở `/admin`
# và bỏ phần kiểm tuyến nội bộ; muốn bắt buộc kiểm cả khi có Access: SMOKE_REQUIRE_ADMIN_ROUTING=1.
set -eu

ORIGIN=${SMOKE_ORIGIN:-http://127.0.0.1:8080}
QUESTION=${SMOKE_QUESTION:-Điều 6 Nghị định 168/2024/NĐ-CP quy định mức phạt nào?}
TURN_TIMEOUT=${SMOKE_TIMEOUT:-240}
HEALTH_TIMEOUT=${SMOKE_HEALTH_TIMEOUT:-10}
FIRST_EVENT_MS=${SMOKE_FIRST_EVENT_MS:-3000}
SLOW_MS=${SMOKE_SLOW_MS:-5000}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Dựng JSON bằng python: câu hỏi có `"`/`\` vẫn hợp lệ, không phải tự escape trong shell.
payload=$(python3 -c 'import json,sys; print(json.dumps({"question": sys.argv[1]}))' "$QUESTION")

echo "== health: $ORIGIN/api/health"
code=$(curl -sS --max-time "$HEALTH_TIMEOUT" -o "$tmp/health.json" -w '%{http_code}' \
    "$ORIGIN/api/health")
cat "$tmp/health.json"; echo
if [ "$code" != "200" ]; then
    echo "FAIL: /api/health trả $code (Qdrant/PG chết?)" >&2
    exit 1
fi

echo "== chat SSE: $ORIGIN/api/chat"
started=$(date +%s%3N)
curl -N -sS --max-time "$TURN_TIMEOUT" -X POST "$ORIGIN/api/chat" \
    -H 'Content-Type: application/json' \
    --data "$payload" \
    | while IFS= read -r line; do
        case "$line" in
            event:* | ": ping"* | data:*)
                printf '%s\t%s\n' "$(date +%s%3N)" "$line" >> "$tmp/timeline"
                ;;
        esac
    done || true
ended=$(date +%s%3N)

total_ms=$(( ended - started ))

echo "-- timeline (ms tính từ lúc gửi request):"
if [ -s "$tmp/timeline" ]; then
    awk -F'\t' -v start="$started" '{ printf "   +%5d ms  %s\n", $1 - start, $2 }' "$tmp/timeline"
else
    echo "   (không nhận được dòng nào)"
fi

events=$(awk -F'\t' '$2 ~ /^event: /{ sub(/^event: /, "", $2); print $2 }' "$tmp/timeline" 2>/dev/null || true)
echo "-- event: $(echo "$events" | tr '\n' ' ')"
echo "-- thời gian: ${total_ms} ms"

if ! echo "$events" | grep -qx "done"; then
    echo "FAIL: không thấy 'event: done' — request lỗi hoặc nginx cắt stream" >&2
    exit 1
fi

# Chứng minh nginx không gom: lượt đủ dài mà event đầu vẫn tới muộn = đang buffer.
first_ms=$(awk -F'\t' -v start="$started" '$2 ~ /^(event|: ping)/{ print $1 - start; exit }' "$tmp/timeline")
first_ms=${first_ms:-0}
if [ "$total_ms" -ge "$SLOW_MS" ] && [ "$first_ms" -gt "$FIRST_EVENT_MS" ]; then
    echo "FAIL: lượt dài ${total_ms} ms nhưng event đầu tới sau ${first_ms} ms" \
        "(> ${FIRST_EVENT_MS} ms) ⇒ nginx đang buffer; thiếu 'proxy_buffering off'?" >&2
    exit 1
fi

if echo "$events" | grep -qx "analyzing"; then
    :
elif [ "${SMOKE_REQUIRE_ANALYZING:-0}" = "1" ]; then
    echo "FAIL: SMOKE_REQUIRE_ANALYZING=1 nhưng thiếu 'analyzing' (thiếu khoá LLM?)" >&2
    exit 1
elif echo "$events" | grep -qx "error"; then
    echo "CẢNH BÁO: lượt phát 'error' thay vì 'analyzing' — thiếu OPENROUTER_API_KEY ở đâu" \
        "(vé p8/03 phát error+done ngay). Passthrough vẫn hợp lệ nhưng lượt quá ngắn để đo buffer." >&2
else
    echo "FAIL: thiếu 'event: analyzing'" >&2
    exit 1
fi

# Đếm theo cột: timeline có dạng `<mốc ms>\t<nội dung dòng>` nên `^: ping` không bao giờ khớp.
pings=$(awk -F'\t' '$2 ~ /^: ping/{ n++ } END { print n+0 }' "$tmp/timeline")
echo "-- số ': ping': $pings"
if [ "${SMOKE_REQUIRE_PING:-0}" = "1" ] && [ "$pings" -lt 1 ]; then
    echo "FAIL: SMOKE_REQUIRE_PING=1 nhưng không thấy ': ping' (vé 09 đã merge?)" >&2
    exit 1
fi

# Định tuyến ứng dụng quản trị (vé p9/06) là hợp đồng của nginx ngoài, không có test mã nguồn nào
# canh được: `/admin` phải 301, `/admin/` phải là index của app quản trị **chứ không** phải chat,
# và asset quản trị phải tới được web-admin (nginx bỏ tiền tố `/admin/`).
echo "== admin: $ORIGIN/admin"
admin_head=$(curl -sS --max-time "$HEALTH_TIMEOUT" -I "$ORIGIN/admin" || true)
admin_code=$(printf '%s' "$admin_head" | sed -n '1s/^HTTP\/[0-9.]* \([0-9]*\).*/\1/p')
admin_loc=$(printf '%s' "$admin_head" | tr -d '\r' | sed -n 's/^[Ll]ocation: *//p')

# Edge công khai có Cloudflare Access trước `/admin/` (app `tlc-admin`, đường dẫn `admin*`):
# request không phiên Access nhận **302 về `*.cloudflareaccess.com`** trước khi tới nginx, nên
# không thấy được 301 → /admin/ và không đọc được index/assets quản trị. Nhận đúng dấu hiệu đó
# (302 + host Access) chứ không nới lỏng cho mọi 302, vì 302 khác vẫn là lỗi định tuyến.
access_login=$(printf '%s' "$admin_loc" | grep -c '^https://[a-z0-9-]*\.cloudflareaccess\.com/' \
    || true)
if [ "$admin_code" = "302" ] && [ "$access_login" -ge 1 ] \
    && [ "${SMOKE_REQUIRE_ADMIN_ROUTING:-0}" != "1" ]; then
    echo "-- admin: Cloudflare Access chắn trước nginx (302 → $(printf '%s' "$admin_loc" | cut -d'?' -f1))"
    echo "   bỏ kiểm tuyến nội bộ: 'make smoke' trên origin local kiểm 301/index/asset;" \
        "bắt buộc kiểm cả ở đây bằng SMOKE_REQUIRE_ADMIN_ROUTING=1"
    echo "OK: health 200 + SSE qua nginx không bị buffer (event đầu +${first_ms} ms / ${total_ms} ms)" \
        "+ /admin/ sau Cloudflare Access"
    exit 0
fi

if [ "$admin_code" != "301" ] || [ "$admin_loc" != "/admin/" ]; then
    echo "FAIL: $ORIGIN/admin trả '$admin_code' Location '$admin_loc' (muốn 301 → /admin/)" >&2
    exit 1
fi

admin_body=$(curl -sS --max-time "$HEALTH_TIMEOUT" "$ORIGIN/admin/" || true)
if ! printf '%s' "$admin_body" | grep -q '<title>Quản trị'; then
    echo "FAIL: $ORIGIN/admin/ không phải index của app quản trị (fallback chat nuốt mất?)" \
        "— tiêu đề nhận được: $(printf '%s' "$admin_body" | grep -o '<title>[^<]*</title>' | head -1)" >&2
    exit 1
fi
admin_asset=$(printf '%s' "$admin_body" | grep -o '/admin/assets/[^"]*\.js' | head -1)
if [ -z "$admin_asset" ]; then
    echo "FAIL: index quản trị không tham chiếu asset dưới /admin/assets/" >&2
    exit 1
fi
asset_code=$(curl -sS --max-time "$HEALTH_TIMEOUT" -o /dev/null -w '%{http_code}' "$ORIGIN$admin_asset")
if [ "$asset_code" != "200" ]; then
    echo "FAIL: asset quản trị $admin_asset trả $asset_code (thiếu bỏ tiền tố /admin/ ở nginx?)" >&2
    exit 1
fi

# Asset quản trị không tồn tại phải 404, không được rơi vào fallback SPA của chat (200 index chat).
missing_code=$(curl -sS --max-time "$HEALTH_TIMEOUT" -o /dev/null -w '%{http_code}' \
    "$ORIGIN/admin/assets/khong-ton-tai.js")
if [ "$missing_code" != "404" ]; then
    echo "FAIL: /admin/assets/khong-ton-tai.js trả $missing_code (muốn 404, không bị fallback nuốt)" >&2
    exit 1
fi
echo "-- admin: 301 /admin → /admin/, index quản trị, asset $admin_asset 200, asset thiếu 404"

echo "OK: health 200 + SSE qua nginx không bị buffer (event đầu +${first_ms} ms / ${total_ms} ms) + /admin/ đúng tuyến"
