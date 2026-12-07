#!/bin/sh
# Diễn tập khôi phục một bản backup vào tài nguyên tạm rồi dọn sạch.
# Không ghi vào DB/collection live; chỉ tạo rồi xoá đúng tên có epoch của lượt chạy này.
set -eu
umask 077

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

BACKUP_DIR=${BACKUP_DIR:-backups}
COLLECTION=${QDRANT_COLLECTION:-traffic_law_chunks}
QURL=${QDRANT_URL:-http://127.0.0.1:6333}
STAMP=$(date -u +%Y%m%d%H%M%S)_$$
TMP_DB="traffic_law_restore_check_$STAMP"
DB_NAME=$TMP_DB
TMP_COL="${COLLECTION}_restore_check_$STAMP"
COL_NAME=$TMP_COL
SNAP_FILE="restore-check-$STAMP.snapshot"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/tlc-restore-check.XXXXXX")

fail() { echo "FAIL: $*" >&2; exit 1; }
note() { echo "== $*"; }

PG_USER=""
cleanup() {
    if [ -n "${PG_USER:-}" ] && [ -n "${TMP_DB:-}" ]; then
        docker compose exec -T postgres dropdb -U "$PG_USER" --if-exists "$TMP_DB" >/dev/null 2>&1 || true
    fi
    if [ -n "${TMP_COL:-}" ]; then
        curl -fsS -X DELETE "$QURL/collections/$TMP_COL" >/dev/null 2>&1 || true
    fi
    if [ -n "${SNAP_FILE:-}" ]; then
        docker compose exec -T qdrant rm -f "/qdrant/snapshots/$SNAP_FILE" >/dev/null 2>&1 || true
    fi
    rm -rf -- "$WORK"
}
trap cleanup EXIT INT TERM

latest_backup() {
    for d in "$BACKUP_DIR"/*; do
        [ -d "$d" ] || continue
        case "${d##*/}" in
            [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]) ;;
            *) continue ;;
        esac
        grep -q '^project=vn-traffic-law-bot$' "$d/MANIFEST.txt" 2>/dev/null || continue
        printf '%s\n' "$d"
    done | sort | tail -1
}

if [ "${1:-}" != "" ]; then
    DIR=$1
else
    DIR=$(latest_backup)
fi
[ -n "$DIR" ] && [ -d "$DIR" ] || fail "không tìm thấy thư mục backup (dùng: ./deploy/restore_check.sh backups/<timestamp>)"
[ -f "$DIR/MANIFEST.txt" ] || fail "thiếu $DIR/MANIFEST.txt"
grep -q '^project=vn-traffic-law-bot$' "$DIR/MANIFEST.txt" \
    || fail "MANIFEST không có marker dự án — từ chối restore"
[ -s "$DIR/pg.dump" ] || fail "thiếu/rỗng $DIR/pg.dump"
[ -s "$DIR/qdrant.snapshot" ] || fail "thiếu/rỗng $DIR/qdrant.snapshot"

for f in pg.dump qdrant.snapshot; do
    case "$f" in
        pg.dump) want=$(sed -n 's/^pg_dump_sha256=//p' "$DIR/MANIFEST.txt") ;;
        qdrant.snapshot) want=$(sed -n 's/^qdrant_snapshot_sha256=//p' "$DIR/MANIFEST.txt") ;;
    esac
    got=$(sha256sum "$DIR/$f" | awk '{print $1}')
    [ -n "$want" ] && [ "$want" = "$got" ] || fail "sha256 lệch cho $f (manifest=$want, file=$got)"
done

qdrant_points=$(sed -n 's/^qdrant_points=//p' "$DIR/MANIFEST.txt")
corpus=$(sed -n 's/^corpus=//p' "$DIR/MANIFEST.txt")
[ -n "$qdrant_points" ] || fail "MANIFEST thiếu qdrant_points"

PG_USER=$(docker compose exec -T postgres printenv POSTGRES_USER | tr -d '\r')
PG_DB=$(docker compose exec -T postgres printenv POSTGRES_DB | tr -d '\r')
[ -n "$PG_USER" ] || fail "không đọc được POSTGRES_USER"

counts_sql="select 'accounts', count(*) from accounts
union all select 'traces', count(*) from traces
union all select 'documents', count(*) from documents
union all select 'provisions', count(*) from provisions
union all select 'conversations', count(*) from conversations
union all select 'messages', count(*) from messages
union all select 'feedback', count(*) from feedback
union all select 'admin_audit', count(*) from admin_audit
union all select 'app_settings', count(*) from app_settings
union all select 'settings_audit', count(*) from settings_audit
union all select 'relations', count(*) from relations
union all select 'schema_migrations', count(*) from schema_migrations"

note "restore Postgres vào DB tạm $TMP_DB (live: $PG_DB)"
docker compose exec -T postgres createdb -U "$PG_USER" -O "$PG_USER" "$TMP_DB"
docker compose exec -T postgres pg_restore -U "$PG_USER" -d "$TMP_DB" \
    --no-owner --no-privileges --exit-on-error < "$DIR/pg.dump"
docker compose exec -T postgres psql -U "$PG_USER" -d "$TMP_DB" -tA -F '|' -c "$counts_sql" \
    | tr -d '\r' | sed '/^$/d' | sort > "$WORK/counts_restored.txt"

python3 - "$DIR/counts_before.txt" "$DIR/counts_after.txt" "$WORK/counts_restored.txt" <<'PY'
import sys

def load(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            name, value = line.split("|", 1)
            out[name] = int(value)
    return out

before, after, restored = (load(p) for p in sys.argv[1:4])
# Bảng corpus đóng băng: phải khớp tuyệt đối. Bảng append-only/ghi trong lúc chạy:
# chấp nhận nằm trong khoảng [trước, sau] của chính lượt dump, không so với live hiện tại.
stable = {"documents", "provisions"}
failed = []
for name in sorted(set(before) | set(after) | set(restored)):
    b, a, r = before.get(name), after.get(name), restored.get(name)
    if b is None or a is None or r is None:
        failed.append(f"{name}: thiếu số (before={b} after={a} restored={r})")
        continue
    lo, hi = min(b, a), max(b, a)
    if name in stable:
        if r != b or r != a:
            failed.append(f"{name}: cần đúng {b}..{a}, restore={r}")
        else:
            print(f"PASS {name}: restore={r}")
    elif lo <= r <= hi:
        print(f"PASS {name}: restore={r} (khoảng {lo}..{hi})")
    else:
        failed.append(f"{name}: ngoài khoảng {lo}..{hi}, restore={r}")

if failed:
    for item in failed:
        print(f"FAIL {item}", file=sys.stderr)
    sys.exit(1)
PY

docker compose exec -T postgres dropdb -U "$PG_USER" --if-exists "$TMP_DB"
TMP_DB=""
left=$(docker compose exec -T postgres psql -U "$PG_USER" -d postgres -tAc \
    "select count(*) from pg_database where datname = '$DB_NAME'")
[ "$left" = "0" ] || fail "DB tạm $DB_NAME còn sót lại — kiểm tay trước khi chạy lại"
note "Postgres OK, DB tạm đã xoá"

note "recover Qdrant snapshot vào collection tạm $TMP_COL"
docker compose cp "$DIR/qdrant.snapshot" "qdrant:/qdrant/snapshots/$SNAP_FILE"
recover_body=$(python3 -c \
    'import json,sys; print(json.dumps({"location": sys.argv[1], "priority": "snapshot"}))' \
    "file:///qdrant/snapshots/$SNAP_FILE")
curl -fsS -X PUT "$QURL/collections/$TMP_COL/snapshots/recover" \
    -H 'content-type: application/json' -d "$recover_body" >/dev/null

i=0
got_points=""
status=""
while [ "$i" -lt 90 ]; do
    info=$(curl -fsS --max-time 5 "$QURL/collections/$TMP_COL" 2>/dev/null || true)
    if [ -n "$info" ]; then
        got_points=$(printf '%s' "$info" | python3 -c \
            'import json,sys; d=json.load(sys.stdin)["result"]; print(d.get("points_count",""))' 2>/dev/null \
            || true)
        status=$(printf '%s' "$info" | python3 -c \
            'import json,sys; print(json.load(sys.stdin)["result"].get("status",""))' 2>/dev/null \
            || true)
        [ -n "$got_points" ] && [ "$got_points" = "$qdrant_points" ] && [ "$status" != "red" ] && break
    fi
    i=$((i + 1))
    sleep 1
done
[ -n "$got_points" ] || fail "không đọc được points_count của $TMP_COL sau 90 s"
[ "$status" != "red" ] || fail "collection tạm $TMP_COL ở trạng thái red"
[ "$got_points" = "$qdrant_points" ] \
    || fail "points_count lệch: restore=$got_points, manifest=$qdrant_points"

curl -fsS -X DELETE "$QURL/collections/$TMP_COL" >/dev/null
TMP_COL=""
docker compose exec -T qdrant rm -f "/qdrant/snapshots/$SNAP_FILE"
SNAP_FILE=""
code=$(curl -sS -o /dev/null -w '%{http_code}' "$QURL/collections/$COL_NAME" 2>/dev/null || true)
[ "$code" = "404" ] || fail "collection tạm $COL_NAME vẫn còn (HTTP $code)"
note "Qdrant OK: $got_points điểm, collection tạm đã xoá"

echo
echo "OK: restore check PASS cho $DIR"
echo "  corpus=$corpus"
echo "  PG: restored + so counts trong khoảng dump, DB tạm đã drop"
echo "  Qdrant: $got_points điểm khớp manifest, collection/file tạm đã xoá"
