-- Ticket 20: corpus có cấu trúc (bản dựng JSONL) vào PostgreSQL.
-- Ba bảng + view quan hệ hai chiều. Quy ước thay Bản corpus: mỗi lần nạp là
-- thay toàn bộ trong MỘT transaction (xem db/load.py) — bảng không bao giờ giữ
-- hai bản corpus cùng lúc, nên không có hàng mồ côi.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Một hàng mỗi văn bản trong registry (`documents.jsonl`).
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    number TEXT NOT NULL,
    type TEXT NOT NULL,
    kind TEXT NOT NULL,
    label TEXT NOT NULL,
    title TEXT,
    issued DATE,
    effective DATE,
    status TEXT,
    status_note TEXT,
    is_index BOOLEAN NOT NULL,
    loaded BOOLEAN NOT NULL,
    source TEXT,
    sources TEXT[] NOT NULL DEFAULT '{}',
    parser TEXT,
    units TEXT[] NOT NULL DEFAULT '{}',
    part_of TEXT,
    part_of_loaded BOOLEAN NOT NULL DEFAULT FALSE,
    consolidates TEXT[] NOT NULL DEFAULT '{}',
    filter JSONB,
    articles_total INTEGER,
    articles_kept INTEGER,
    nodes_total INTEGER,
    nodes_kept INTEGER,
    corpus TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS documents_corpus_idx ON documents (corpus);

-- Một hàng mỗi dòng `provisions.jsonl` (kể cả dòng `id` null như preamble hay
-- đoạn không đánh số). Khoá chính là (văn bản, thứ tự) — tất định theo artifact;
-- `id` (địa chỉ ADR-0012) duy nhất khi khác null (UNIQUE cho phép nhiều NULL).
-- KHÔNG đặt FK từ `parent`: bộ lọc theo Điều có thể giữ đoạn con (ticket 11).
CREATE TABLE IF NOT EXISTS provisions (
    doc_id TEXT NOT NULL,
    doc_order INTEGER NOT NULL,
    id TEXT,
    kind TEXT NOT NULL,
    address TEXT,
    parent TEXT,
    text TEXT NOT NULL,
    title TEXT,
    chapter TEXT,
    chapter_title TEXT,
    section TEXT,
    section_title TEXT,
    annex_note TEXT,
    is_index BOOLEAN NOT NULL,
    status TEXT NOT NULL,
    status_via TEXT[] NOT NULL DEFAULT '{}',
    status_inherited_from TEXT,
    corpus TEXT NOT NULL,
    PRIMARY KEY (doc_id, doc_order)
);
CREATE UNIQUE INDEX IF NOT EXISTS provisions_id_uidx ON provisions (id);
CREATE INDEX IF NOT EXISTS provisions_parent_idx ON provisions (parent);
CREATE INDEX IF NOT EXISTS provisions_doc_idx ON provisions (doc_id);
CREATE INDEX IF NOT EXISTS provisions_corpus_idx ON provisions (corpus);

-- Một hàng mỗi dòng `relations.jsonl` (số hàng trong bảng KHỚP số dòng file —
-- chiều ngược KHÔNG lưu thành hàng, xem view `relations_both`).
CREATE TABLE IF NOT EXISTS relations (
    id BIGSERIAL PRIMARY KEY,
    level TEXT NOT NULL,
    kind TEXT NOT NULL,
    source_doc TEXT,
    target_doc TEXT,
    source_id TEXT,
    target_id TEXT,
    span TEXT,
    span_start INTEGER,
    span_end INTEGER,
    resolution TEXT,
    detail TEXT,
    origin TEXT,
    note TEXT,
    corpus TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS relations_source_idx ON relations (source_id);
CREATE INDEX IF NOT EXISTS relations_target_idx ON relations (target_id);
CREATE INDEX IF NOT EXISTS relations_corpus_idx ON relations (corpus);

-- Quan hệ hai chiều để truy vấn (ticket 16/ADR-0002: chiều ngược dựng khi nạp,
-- không nằm trong `relations.jsonl`). Hàng document (`source_id` null) không
-- vào view; `direction` phân biệt chiều để UI/S2 dùng đúng.
CREATE OR REPLACE VIEW relations_both AS
SELECT level, kind, source_doc, target_doc, source_id, target_id, span,
       span_start, span_end, resolution, detail, origin, note, corpus,
       'forward'::TEXT AS direction
FROM relations
WHERE source_id IS NOT NULL
UNION ALL
SELECT level, kind, target_doc AS source_doc, source_doc AS target_doc,
       target_id AS source_id, source_id AS target_id, span,
       span_start, span_end, resolution, detail, origin, note, corpus,
       'reverse'::TEXT AS direction
FROM relations
WHERE target_id IS NOT NULL;
