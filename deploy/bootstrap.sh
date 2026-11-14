#!/bin/sh
# Job một lần của compose (vé p8/05): migrate + nạp Bản corpus vào PG → nhúng/nạp Qdrant nếu
# thiếu hoặc lệch → seed admin. Idempotent: lần hai không lỗi, không nhúng lại.
#
# Chạy trong image API (`/app`), nên `python` là venv đã cài `--extra embed`, và artifact
# corpus nằm ở `/app/docs/corpus/artifacts` (layout repo, xem Dockerfile).
set -eu

echo "[bootstrap] migrate + nạp Bản corpus vào PostgreSQL"
python scripts/load_pg_corpus.py

# So số điểm Qdrant với số chunk của artifact: lệch (0, thiếu, hay của Bản corpus khác) thì
# dựng lại toàn bộ; bằng thì bỏ qua để lần chạy thứ hai rẻ như lần đầu.
counts=$(python - <<'PY'
import os

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import chunk_file
from traffic_law_chatbot.retrieval import embed_index as EI

chunks, _ = chunk_file.read_chunks(build.COMMITTED / chunk_file.CHUNKS_FILENAME)
client = EI._client(os.environ.get("QDRANT_URL", "http://qdrant:6333"))
try:
    points = EI.count_points(client)
except Exception:  # collection chưa có
    points = 0
print(points, len(chunks))
PY
)
points=${counts% *}
chunks=${counts#* }

if [ "$points" = "$chunks" ]; then
    echo "[bootstrap] Qdrant đã đủ ($points điểm) ⇒ bỏ qua nhúng"
else
    echo "[bootstrap] Qdrant có $points/$chunks điểm ⇒ nhúng lại (device ${EMBED_DEVICE:-cuda})"
    python -m traffic_law_chatbot.retrieval.embed_index \
        --url "${QDRANT_URL:-http://qdrant:6333}" \
        --device "${EMBED_DEVICE:-cuda}" \
        index --recreate
fi

# seed_admin đặt lại mật khẩu từ ADMIN_PASSWORD; thiếu biến thì script hỏi tương tác (treo
# trong container) nên phải chặn ở đây thay vì để nó tự hỏi.
if [ -n "${ADMIN_EMAIL:-}" ] && [ -n "${ADMIN_PASSWORD:-}" ]; then
    echo "[bootstrap] đặt mật khẩu admin ${ADMIN_EMAIL}"
    python scripts/seed_admin.py --email "$ADMIN_EMAIL"
else
    echo "[bootstrap] bỏ qua seed_admin (thiếu ADMIN_EMAIL hoặc ADMIN_PASSWORD)"
fi

echo "[bootstrap] xong"
