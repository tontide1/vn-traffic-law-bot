#!/bin/sh
# Backup logical Postgres + snapshot Qdrant vào backups/YYYYmmdd-HHMMSS/.
# Chạy trên host, stack phải đang chạy. Không đọc .env: user/DB lấy từ env trong container.
set -eu
umask 077

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

BACKUP_DIR=${BACKUP_DIR:-backups}
KEEP=${BACKUP_KEEP:-7}
COLLECTION=${QDRANT_COLLECTION:-traffic_law_chunks}
QURL=${QDRANT_URL:-http://127.0.0.1:6333}
WEB_URL=${WEB_URL:-http://127.0.0.1:8080}
STAMP=$(date -u +%Y%m%d-%H%M%S)
DEST="$BACKUP_DIR/$STAMP"
TMP="$BACKUP_DIR/.tmp-$STAMP-$$"

fail() { echo "FAIL: $*" >&2; exit 1; }
note() { echo "== $*"; }

case "$KEEP" in
    ''|*[!0-9]*) fail "BACKUP_KEEP phải là số nguyên >= 1 (đang: '$KEEP')" ;;
esac
[ "$KEEP" -ge 1 ] || fail "BACKUP_KEEP phải >= 1"

command -v curl >/dev/null 2>&1 || fail "thiếu curl"
command -v python3 >/dev/null 2>&1 || fail "thiếu python3"
command -v tar >/dev/null 2>&1 || fail "thiếu tar"

[ -n "$(docker compose ps --status running -q postgres 2>/dev/null || true)" ] || fail "service postgres không chạy"
[ -n "$(docker compose ps --status running -q qdrant 2>/dev/null || true)" ] || fail "service qdrant không chạy"
curl -fsS --max-time 5 "$QURL/collections/$COLLECTION" >/dev/null 2>&1 \
    || fail "không đọc được Qdrant collection $COLLECTION tại $QURL"

mkdir -p "$BACKUP_DIR"
[ ! -L "$BACKUP_DIR" ] || fail "$BACKUP_DIR là symlink — từ chối ghi backup qua symlink"
chmod 700 "$BACKUP_DIR"

# Một lượt backup tại một thời điểm; file khoá giữ suốt vòng đời process.
exec 9>"$BACKUP_DIR/.lock"
if command -v flock >/dev/null 2>&1; then
    flock -n 9 || fail "đang có lượt backup khác giữ $BACKUP_DIR/.lock"
fi

avail_kb=$(df -Pk "$BACKUP_DIR" | awk 'NR==2 {print $4}')
[ -n "$avail_kb" ] && [ "$avail_kb" -ge 1048576 ] \
    || fail "còn dưới 1 GB trống tại $BACKUP_DIR (${avail_kb:-?} KB)"

[ ! -e "$DEST" ] || fail "$DEST đã tồn tại — chờ sang giây khác rồi chạy lại"
mkdir -p "$TMP"

cleanup_tmp() {
    if [ -d "$TMP" ]; then rm -rf -- "$TMP"; fi
}
trap cleanup_tmp EXIT INT TERM

PG_USER=$(docker compose exec -T postgres printenv POSTGRES_USER | tr -d '\r')
PG_DB=$(docker compose exec -T postgres printenv POSTGRES_DB | tr -d '\r')
[ -n "$PG_USER" ] && [ -n "$PG_DB" ] || fail "không đọc được POSTGRES_USER/POSTGRES_DB từ container"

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

write_counts() {
    docker compose exec -T postgres psql -U "$PG_USER" -d "$PG_DB" -tA -F '|' -c "$counts_sql" \
        | tr -d '\r' | sed '/^$/d' | sort > "$1"
    [ "$(wc -l < "$1" | tr -d ' ')" -eq 12 ] || fail "đếm hàng không đủ 12 bảng ($(wc -l < "$1" | tr -d ' ') dòng)"
}

note "đếm hàng trước dump"
write_counts "$TMP/counts_before.txt"

note "pg_dump -Fc $PG_DB"
docker compose exec -T postgres sh -c \
    'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc --no-owner --no-privileges' \
    > "$TMP/pg.dump"
[ -s "$TMP/pg.dump" ] || fail "pg.dump rỗng"
docker compose exec -T postgres pg_restore --list < "$TMP/pg.dump" >/dev/null \
    || fail "pg_restore --list không đọc được pg.dump"

note "đếm hàng sau dump"
write_counts "$TMP/counts_after.txt"

note "snapshot Qdrant $COLLECTION"
create_resp=$(curl -fsS -X POST "$QURL/collections/$COLLECTION/snapshots")
snap_name=$(printf '%s' "$create_resp" | python3 -c \
    'import json,sys; print(json.load(sys.stdin)["result"]["name"])')
[ -n "$snap_name" ] || fail "Qdrant không trả tên snapshot"
curl -fsS --max-time 120 "$QURL/collections/$COLLECTION/snapshots/$snap_name" \
    -o "$TMP/qdrant.snapshot"
[ -s "$TMP/qdrant.snapshot" ] || fail "snapshot Qdrant rỗng"
tar -tf "$TMP/qdrant.snapshot" >/dev/null 2>&1 || fail "snapshot Qdrant không phải tar hợp lệ"

# Chỉ xoá đúng snapshot vừa tạo sau khi đã tải và kiểm xong.
if ! curl -fsS -X DELETE "$QURL/collections/$COLLECTION/snapshots/$snap_name" >/dev/null; then
    echo "WARN: không xoá được snapshot $snap_name trong Qdrant (file trên host vẫn OK)" >&2
fi

points=$(curl -fsS "$QURL/collections/$COLLECTION" | python3 -c \
    'import json,sys; print(json.load(sys.stdin)["result"]["points_count"])')
[ -n "$points" ] || fail "không đọc được points_count"

corpus=$(curl -fsS --max-time 5 "$WEB_URL/api/health" 2>/dev/null \
    | python3 -c 'import json,sys; print(json.load(sys.stdin).get("corpus","unknown"))' 2>/dev/null \
    || echo unknown)

key_counts() {
    for t in accounts traces documents provisions; do
        sed -n "s/^$t|//p" "$1" | awk -v t="$t" '{printf "%s=%s ", t, $1}'
    done
}

pg_sha=$(sha256sum "$TMP/pg.dump" | awk '{print $1}')
snap_sha=$(sha256sum "$TMP/qdrant.snapshot" | awk '{print $1}')
pg_bytes=$(wc -c < "$TMP/pg.dump" | tr -d ' ')
snap_bytes=$(wc -c < "$TMP/qdrant.snapshot" | tr -d ' ')

{
    echo "project=vn-traffic-law-bot"
    echo "created_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "created_at_local=$(date +%Y-%m-%dT%H:%M:%S%z)"
    echo "corpus=$corpus"
    echo "pg_database=$PG_DB"
    echo "pg_user=$PG_USER"
    echo "pg_dump_file=pg.dump"
    echo "pg_dump_bytes=$pg_bytes"
    echo "pg_dump_sha256=$pg_sha"
    echo "qdrant_collection=$COLLECTION"
    echo "qdrant_snapshot_file=qdrant.snapshot"
    echo "qdrant_snapshot_name=$snap_name"
    echo "qdrant_snapshot_bytes=$snap_bytes"
    echo "qdrant_snapshot_sha256=$snap_sha"
    echo "qdrant_points=$points"
    echo "counts_before_file=counts_before.txt"
    echo "counts_after_file=counts_after.txt"
    echo "counts_before: $(key_counts "$TMP/counts_before.txt")"
    echo "counts_after: $(key_counts "$TMP/counts_after.txt")"
} > "$TMP/MANIFEST.txt"

chmod 600 "$TMP"/*

mv -- "$TMP" "$DEST"
trap - EXIT INT TERM

note "backup xong: $DEST (và kiểm tra rotate, giữ $KEEP bản)"
total=0
# Chỉ xét thư mục tên timestamp do script này tạo; marker project là điều kiện xoá.
for d in "$BACKUP_DIR"/*; do
    [ -d "$d" ] || continue
    case "${d##*/}" in
        [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]) ;;
        *) continue ;;
    esac
    grep -q '^project=vn-traffic-law-bot$' "$d/MANIFEST.txt" 2>/dev/null || continue
    total=$((total + 1))
done

if [ "$total" -gt "$KEEP" ]; then
    remove=$((total - KEEP))
    for d in "$BACKUP_DIR"/*; do
        [ "$remove" -gt 0 ] || break
        [ -d "$d" ] || continue
        case "${d##*/}" in
            [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9]) ;;
            *) continue ;;
        esac
        grep -q '^project=vn-traffic-law-bot$' "$d/MANIFEST.txt" 2>/dev/null || continue
        if [ "$d" = "$DEST" ]; then continue; fi
        case "$(realpath -- "$d")" in
            "$(realpath -- "$BACKUP_DIR")"/*) ;;
            *) echo "WARN: bỏ qua đường dẫn ngoài $BACKUP_DIR: $d" >&2; continue ;;
        esac
        echo "xoá bản cũ: $d"
        rm -rf -- "$d"
        remove=$((remove - 1))
    done
fi

echo
echo "OK: $DEST"
echo "  pg.dump          $pg_bytes B  sha256=$pg_sha"
echo "  qdrant.snapshot  $snap_bytes B  sha256=$snap_sha  points=$points"
echo "  corpus=$corpus"
echo "  giữ tối đa $KEEP bản trong $BACKUP_DIR"
echo "  kiểm khôi phục: ./deploy/restore_check.sh \"$DEST\""
