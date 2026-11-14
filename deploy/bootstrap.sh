#!/bin/sh
# Job một lần của compose (vé p8/05): migrate + nạp Bản corpus vào PG → nhúng/nạp Qdrant nếu
# thiếu hoặc lệch → seed admin. Idempotent: lần hai không lỗi, không nhúng lại.
#
# Chạy trong image API (`/app`), nên `python` là venv đã cài `--extra embed`, và artifact
# corpus nằm ở `/app/docs/corpus/artifacts` (layout repo, xem Dockerfile).
set -eu

echo "[bootstrap] migrate + nạp Bản corpus vào PostgreSQL"
python scripts/load_pg_corpus.py

# Quyết định có nhúng lại Qdrant hay không, bằng **mã Bản corpus** chứ không chỉ bằng số điểm:
# collection cùng số chunk nhưng khác Bản corpus vẫn làm `api` crash-loop `CorpusMismatchError`.
# Mã thoát quy ước: 0 = bỏ qua, 2 = cần nhúng lại, khác = lỗi (bootstrap phải đỏ, không im lặng).
set +e
python - <<'PY'
import os
import sys

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import chunk_file, startup

chunks, corpus_code = chunk_file.read_chunks(
    build.COMMITTED / chunk_file.CHUNKS_FILENAME
)
try:
    facts = startup.qdrant_facts()
except startup.SourceUnavailable as exc:
    print(f"[bootstrap] LỖI: không kiểm được Qdrant: {exc}", file=sys.stderr)
    raise SystemExit(3)
points = facts.points if facts.points is not None else 0
if facts.codes == {corpus_code} and points == len(chunks):
    print(f"[bootstrap] Qdrant khớp Bản corpus {corpus_code}, {points} điểm ⇒ bỏ qua nhúng")
    raise SystemExit(0)
shown = sorted(facts.codes) or ["(không có mã)"]
print(
    f"[bootstrap] Qdrant cần dựng lại: mã {shown} vs artifact {corpus_code}, "
    f"{points}/{len(chunks)} điểm"
)
raise SystemExit(2)
PY
status=$?
set -e

case "$status" in
0) ;;
2)
    echo "[bootstrap] nhúng + nạp lại (device ${EMBED_DEVICE:-cuda})"
    python -m traffic_law_chatbot.retrieval.embed_index \
        --url "${QDRANT_URL:-http://qdrant:6333}" \
        --device "${EMBED_DEVICE:-cuda}" \
        index --recreate
    ;;
*)
    echo "[bootstrap] LỖI: không kiểm được Qdrant (exit $status)" >&2
    exit 1
    ;;
esac

# `--create-only`: mỗi `make up` không được reset mật khẩu admin (đổi mật khẩu là việc có chủ
# đích — `make seed-admin`). Thiếu ADMIN_EMAIL/ADMIN_PASSWORD thì bỏ qua thay vì để
# `seed_admin.py` hỏi tương tác và treo container.
if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
    echo "[bootstrap] đảm bảo có admin ${ADMIN_EMAIL} (không reset mật khẩu)"
    python scripts/seed_admin.py --email "$ADMIN_EMAIL" --create-only
else
    echo "[bootstrap] bỏ qua seed_admin (thiếu ADMIN_EMAIL hoặc ADMIN_PASSWORD)"
fi

echo "[bootstrap] xong"
