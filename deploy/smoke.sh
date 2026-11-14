#!/bin/sh
# Smoke qua nginx (vé p8/05): `/api/health` phải 200 và một lượt `/api/chat` phải trả về
# chuỗi SSE thật (event `analyzing` … `done`) — chứng minh `proxy_buffering off` có hiệu lực.
#
# Không kiểm nội dung câu trả lời: smoke chạy được cả khi thiếu `OPENROUTER_API_KEY`
# (lượt đó phát `error` rồi `done`, vẫn là stream thật). Chờ `: ping` (vé 09) bằng
# `SMOKE_REQUIRE_PING=1` khi heartbeat đã merge.
set -eu

ORIGIN=${SMOKE_ORIGIN:-http://127.0.0.1:8080}
QUESTION=${SMOKE_QUESTION:-Điều 6 Nghị định 168/2024/NĐ-CP quy định mức phạt nào?}
TURN_TIMEOUT=${SMOKE_TIMEOUT:-240}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "== health: $ORIGIN/api/health"
code=$(curl -sS -o "$tmp/health.json" -w '%{http_code}' "$ORIGIN/api/health")
cat "$tmp/health.json"; echo
if [ "$code" != "200" ]; then
    echo "FAIL: /api/health trả $code (Qdrant/PG chết?)" >&2
    exit 1
fi

echo "== chat SSE: $ORIGIN/api/chat"
started=$(date +%s)
curl -N -sS --max-time "$TURN_TIMEOUT" -X POST "$ORIGIN/api/chat" \
    -H 'Content-Type: application/json' \
    --data "$(printf '{"question":"%s"}' "$QUESTION")" > "$tmp/turn.sse" || true
elapsed=$(( $(date +%s) - started ))

echo "-- event nhận được (thứ tự):"
grep -o '^event: [a-z]*' "$tmp/turn.sse" | sed 's/^event: /   /' || true
echo "-- số byte: $(wc -c < "$tmp/turn.sse"), thời gian: ${elapsed}s"

for expected in analyzing done; do
    if ! grep -q "^event: $expected" "$tmp/turn.sse"; then
        if [ "$expected" = "analyzing" ] && grep -q "^event: error" "$tmp/turn.sse"; then
            echo "FAIL: lượt không phát 'analyzing' — thiếu OPENROUTER_API_KEY ở đâu (vé p8/03 phát
'error' + 'done' ngay khi không có khoá)? Cấu hình khoá rồi thử lại." >&2
        else
            echo "FAIL: thiếu event '$expected' (stream bị buffer hoặc chặn ở nginx?)" >&2
        fi
        exit 1
    fi
done

pings=$(grep -c '^: ping' "$tmp/turn.sse" || true)
echo "-- số ': ping': $pings"
if [ "${SMOKE_REQUIRE_PING:-0}" = "1" ] && [ "$pings" -lt 1 ]; then
    echo "FAIL: SMOKE_REQUIRE_PING=1 nhưng không thấy ': ping' (vé 09 đã merge?)" >&2
    exit 1
fi

echo "OK: health 200 + SSE analyzing→done qua nginx"
