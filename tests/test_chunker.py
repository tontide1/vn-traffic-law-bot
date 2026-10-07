"""Test chunker lõi (ADR-0016) trên NĐ 168 — cổng qua của P1.

Bất biến đầy đủ ở `tests/test_chunk_invariants.py`; ở đây là snapshot trên
provision đã biết + quy tắc cấu trúc (header không có Chương/Mục, Lời dẫn được
mang, `Khoản#tail`, tham số cấu hình).
"""

import dataclasses
from datetime import date
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import build, registry
from traffic_law_chatbot.corpus.chunker import (
    ChunkConfig,
    chunk_document,
    chunk_stats,
)
from traffic_law_chatbot.corpus.embed_tokenizer import count_tokens

BUILT_AT = date(2026, 10, 7)
COMMIT = "deadbeefcafe"


@pytest.fixture(scope="module")
def corpus() -> dict:
    doc = build.nd168_document()
    rows = build.build_rows(doc, built_at=BUILT_AT, commit=COMMIT)
    chunks = chunk_document(rows, doc.label)
    return {"rows": rows, "chunks": chunks, "label": doc.label}


def by_provision(chunks: list[dict], provision_id: str) -> list[dict]:
    return [c for c in chunks if c["provision_id"] == provision_id]


def test_every_chunk_has_label_and_header_without_chapter_titles(corpus):
    """Header = nhãn văn bản + tiêu đề Điều + Lời dẫn các cha. Tiêu đề Chương/Mục
    **không** nằm trong chữ (chỉ metadata) — ADR-0016."""
    chunks = corpus["chunks"]
    assert chunks
    for chunk in chunks:
        assert chunk["text"].startswith(corpus["label"])
        assert chunk["chapter"] and chunk["chapter_title"]
        # Tiêu đề Chương/Mục không được đưa vào chữ (chỉ metadata). Không kiểm
        # "Chương III" vì đó cũng là chuỗi tham chiếu thật trong điều khoản
        # ("... trong Chương III của Nghị định này").
        assert chunk["chapter_title"] not in chunk["text"]
        if chunk["section"]:
            assert chunk["section_title"] not in chunk["text"]
        assert chunk["text"] == "\n".join(
            part for part in (chunk["header"], chunk["body"]) if part
        )


def test_article_title_in_header_distinguishes_vehicle_type(corpus):
    """Điều 6 (xe ô tô) và Điều 7 (xe mô tô, xe gắn máy) có cùng đoạn mô tả hành vi;
    chỉ tiêu đề Điều phân biệt được → phải có trong header của mọi chunk của Điều đó."""
    chunks = corpus["chunks"]
    oto = [c for c in chunks if c["provision_id"].startswith("168/2024/NĐ-CP:Điều6")]
    moto = [c for c in chunks if c["provision_id"].startswith("168/2024/NĐ-CP:Điều7")]
    assert len(oto) > 1 and len(moto) > 1
    assert all(
        c["header"].startswith(
            "Nghị định 168/2024/NĐ-CP\nĐiều 6. Xử phạt, trừ điểm giấy phép lái xe của"
            " người điều khiển xe ô tô"
        )
        for c in oto
    )
    assert all(c["header"].splitlines()[1].startswith("Điều 7.") for c in moto)
    assert "xe mô tô, xe gắn máy" in moto[0]["header"]


def test_clause_chunk_carries_penalty_lead_in(corpus):
    """Điều 6 Khoản 1 vừa trần nên là một chunk ở mức Khoản: mức phạt
    400.000–600.000 đồng nằm trong Lời dẫn của Khoản phải có trong chữ của chunk."""
    chunks = corpus["chunks"]
    khoan1 = by_provision(chunks, "168/2024/NĐ-CP:Điều6.Khoản1")
    assert len(khoan1) == 1
    chunk = khoan1[0]
    assert chunk["chunk_id"] == "168/2024/NĐ-CP:Điều6.Khoản1"
    assert chunk["kind"] == "clause"
    assert chunk["clause_id"] == "168/2024/NĐ-CP:Điều6.Khoản1"
    assert "Phạt tiền từ 400.000 đồng đến 600.000 đồng" in chunk["header"]
    # cả cây con của Khoản nằm trong thân chunk này (một Điểm cũng không bị tách)
    assert chunk["body"].startswith("a) ")
    assert "b) " in chunk["body"]
    assert not [
        c for c in chunks if c["provision_id"].startswith(chunk["chunk_id"] + ".")
    ]


def test_clause_split_into_items_still_carries_lead_in(corpus):
    """Khoản 3 Điều 6 vượt trần → tách thành chunk từng Điểm, mỗi chunk vẫn mang
    Lời dẫn của Khoản (mức phạt chung) — đây là lý do tồn tại của ADR-0016."""
    chunks = corpus["chunks"]
    rows = {row["id"]: row for row in corpus["rows"] if row["id"]}
    items = [
        c
        for c in chunks
        if c["provision_id"].startswith("168/2024/NĐ-CP:Điều6.Khoản3.Điểm")
    ]
    assert len(items) > 1
    for chunk in items:
        assert chunk["kind"] == "item"
        assert chunk["clause_id"] == "168/2024/NĐ-CP:Điều6.Khoản3"
        assert "3. Phạt tiền" in chunk["header"]
        assert chunk["body"] == rows[chunk["provision_id"]]["text"]


def test_khoan16_points_reference_not_repeated(corpus):
    """Điều 6 Khoản 16 (trừ điểm) là tham chiếu, không lặp lại mức phạt: chunk của
    nó là `Khoản16`, Lời dẫn của Khoản ở header, thân là các Điểm tham chiếu."""
    chunks = corpus["chunks"]
    khoan16 = by_provision(chunks, "168/2024/NĐ-CP:Điều6.Khoản16")
    assert len(khoan16) == 1
    chunk = khoan16[0]
    assert chunk["chunk_id"] == "168/2024/NĐ-CP:Điều6.Khoản16"
    assert "16. Ngoài việc bị áp dụng hình thức xử phạt" in chunk["header"]
    assert "trừ điểm giấy phép lái xe" in chunk["header"]
    assert chunk["body"].startswith("a) Thực hiện hành vi quy định tại điểm h")
    assert "Phạt tiền từ 400.000 đồng" not in chunk["text"]


def test_short_article_is_not_split(corpus):
    """Điều đủ ngắn là một chunk duy nhất, id = Điều (không tách Khoản)."""
    chunks = corpus["chunks"]
    dieu55 = by_provision(chunks, "168/2024/NĐ-CP:Điều55")
    assert len(dieu55) == 1
    assert dieu55[0]["chunk_id"] == "168/2024/NĐ-CP:Điều55"
    assert dieu55[0]["kind"] == "article"
    assert dieu55[0]["clause_id"] is None
    # nội dung Điều 55 (Trách nhiệm thi hành) nằm trong chunk, không có footer
    assert "Trách nhiệm thi hành" in dieu55[0]["text"]
    assert "CƠ SỞ DỮ LIỆU QUỐC GIA" not in dieu55[0]["text"]


def test_tail_chunk_only_when_clause_split(corpus):
    """Đoạn kết của Khoản bị tách thành chunk `Khoản#tail` mang Lời dẫn của Khoản;
    Khoản không bị tách thì đoạn kết nằm luôn trong chunk của Khoản."""
    chunks = corpus["chunks"]
    tails = [c for c in chunks if c["part"] == "tail"]
    assert [c["chunk_id"] for c in tails] == ["168/2024/NĐ-CP:Điều3.Khoản4#tail"]
    tail = tails[0]
    assert tail["provision_id"] == "168/2024/NĐ-CP:Điều3.Khoản4"
    assert "4. Thủ tục thi hành biện pháp khắc phục hậu quả" in tail["header"]
    assert tail["kind"] == "clause"
    assert tail["clause_id"] == "168/2024/NĐ-CP:Điều3.Khoản4"
    assert tail["body"].startswith("Trường hợp người có thẩm quyền tạm giữ")
    assert not [
        c for c in chunks if c["chunk_id"] == "168/2024/NĐ-CP:Điều3.Khoản4"
    ]


def test_config_is_parameterised(corpus):
    """Trần, header và việc có Chương/Mục là tham số (trục ablation P2/P3)."""
    rows, label = corpus["rows"], corpus["label"]
    default = chunk_document(rows, label)
    small = chunk_document(rows, label, config=ChunkConfig(max_tokens=256))
    assert len(small) > len(default)
    assert max(c["n_tokens"] for c in small) <= 768
    with_chapter = chunk_document(
        rows, label, config=ChunkConfig(include_chapter_in_text=True)
    )
    assert any(c["chapter_title"] in c["text"] for c in with_chapter)
    no_title = chunk_document(
        rows, label, config=ChunkConfig(include_article_title=False)
    )
    assert all(
        not c["header"].splitlines()[1].startswith("Điều ")
        for c in no_title
        if len(c["header"].splitlines()) > 1
    )
    no_lead_in = chunk_document(rows, label, config=ChunkConfig(carry_lead_in=False))
    # biến thể ADR-0016 đã loại: chunk Điểm mất mức phạt ở Lời dẫn của Khoản
    item_chunks = [c for c in no_lead_in if c["kind"] == "item"]
    assert item_chunks
    assert all("3. Phạt tiền" not in c["header"] for c in item_chunks)
    no_label = chunk_document(rows, label, config=ChunkConfig(include_doc_label=False))
    assert all(not c["text"].startswith(label) for c in no_label)


def test_chunk_ids_unique_and_tokens_counted_with_real_tokenizer(corpus):
    chunks = corpus["chunks"]
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))
    for chunk in chunks:
        assert chunk["n_tokens"] == count_tokens(chunk["text"])
        assert chunk["n_tokens"] <= 768


# --- Ticket 12: lá quá cỡ, annex_extracted, footnote, cổng văn bản index=true ---


def _rows_and_chunks(doc_id: str) -> tuple[list[dict], list[dict], str]:
    doc = next(d for d in registry.load_documents() if d.doc_id == doc_id)
    rows = build.build_rows(doc, built_at=BUILT_AT, commit=COMMIT)
    return rows, chunk_document(rows, doc.label), doc.label


def test_oversized_amendment_leaf_splits_at_quoted_clauses():
    """Hai lá quá cỡ thật của 16 văn bản index=true (đo 07/10/2026):
    105/2026/TT-BCA Điều 2 (1.429 token) và 236/2026/NĐ-CP Điều 13 (1.289 token).
    Chúng là Điều sửa đổi trích nguyên một Điều mới (các node `content` phẳng,
    không có con cấu trúc) nên phải tách `~n` theo ranh giới khoản trích dẫn."""
    for doc_id, article, expected_parts in (
        ("105/2026/TT-BCA", "Điều2", 4),
        ("236/2026/NĐ-CP", "Điều13", 4),
    ):
        rows, chunks, _label = _rows_and_chunks(doc_id)
        provision_id = f"{doc_id}:{article}"
        parts = [c for c in chunks if c["provision_id"] == provision_id]
        assert len(parts) == expected_parts, doc_id
        assert [c["chunk_id"] for c in parts] == [
            f"{provision_id}~{i}" for i in range(1, expected_parts + 1)
        ]
        assert all(c["part"] == "split" for c in parts)
        assert all(c["n_tokens"] <= 512 for c in parts)
        # Không mất chữ: nối các phần (chuẩn hoá khoảng trắng) đúng bằng payload.
        payload = "\n".join(
            row["text"] for row in rows if row["parent"] == provision_id
        )
        joined = "\n".join(c["body"] for c in parts)
        normalize = lambda text: " ".join(text.split())  # noqa: E731
        assert normalize(joined) == normalize(payload)
        # Mỗi phần (trừ phần đầu) mở đầu ở một khoản được trích dẫn.
        for part in parts[1:]:
            assert part["body"].lstrip()[0].isdigit(), part["chunk_id"]


def test_oversized_single_clause_falls_back_to_sentences():
    """Đơn vị khoản trích dẫn vẫn quá lớn thì cắt theo câu (không cắt giữa câu khi
    còn cách khác), và không mất chữ."""
    sentences = [
        f"{index}. Điều khoản thử nghiệm số {index} quy định về xử phạt vi phạm "
        f"hành chính trong lĩnh vực giao thông đường bộ đối với hành vi thứ {index};"
        for index in range(1, 31)
    ]
    rows = [
        {
            "id": "XX/2024/TEST:Điều1",
            "doc_id": "XX/2024/TEST",
            "kind": "article",
            "address": "Điều 1",
            "parent": None,
            "order": 0,
            "text": "Điều 1. Sửa đổi, bổ sung Điều 7",
            "index": True,
            "chapter": None,
            "chapter_title": None,
            "section": None,
            "section_title": None,
        },
        {
            "id": None,
            "doc_id": "XX/2024/TEST",
            "kind": "content",
            "address": "Điều 1",
            "parent": "XX/2024/TEST:Điều1",
            "order": 1,
            "text": " ".join(sentences),
            "index": True,
            "chapter": None,
            "chapter_title": None,
            "section": None,
            "section_title": None,
        },
    ]
    chunks = chunk_document(rows, "Văn bản thử")
    assert len(chunks) > 1
    assert all(c["part"] == "split" for c in chunks)
    assert all(c["n_tokens"] <= 768 for c in chunks)
    joined = " ".join(c["body"] for c in chunks)
    assert " ".join(joined.split()) == " ".join(rows[1]["text"].split())


def test_extracted_annex_is_its_own_chunk_with_label_and_metadata():
    """ADR-0015: node `annex_extracted` `auto_check: pass` thành chunk riêng, gắn
    provision cha, header có nhãn "Bảng trích bằng model" và số trang; node
    `needs-review` không index. Lấy front-matter thật của artifact Ticket 08."""
    extracted = (
        Path(__file__).resolve().parent.parent
        / "docs"
        / "corpus"
        / "extracted"
        / "74-VBHN-TT-BXD.congbao.dieu6-p4-5.md"
    ).read_text(encoding="utf-8")
    front, body = extracted.split("---", 2)[1], extracted.split("---", 2)[2].strip()
    assert "auto_check: pass" in front and "source_pages: 4-5" in front
    rows = [
        {
            "id": "74/2026/VBHN-TT-BXD:Điều6",
            "doc_id": "74/2026/VBHN-TT-BXD",
            "kind": "article",
            "address": "Điều 6",
            "parent": None,
            "order": 0,
            "text": "Điều 6. Tốc độ khai thác tối đa cho phép xe cơ giới",
            "index": True,
            "chapter": "Chương II",
            "chapter_title": "QUY ĐỊNH VỀ TỐC ĐỘ",
            "section": None,
            "section_title": None,
        },
        {
            "id": "74/2026/VBHN-TT-BXD:Điều6.Khoản1",
            "doc_id": "74/2026/VBHN-TT-BXD",
            "kind": "clause",
            "address": "Khoản 1",
            "parent": "74/2026/VBHN-TT-BXD:Điều6",
            "order": 1,
            "text": "1. Tốc độ khai thác tối đa cho phép xe cơ giới.",
            "index": True,
            "chapter": "Chương II",
            "chapter_title": "QUY ĐỊNH VỀ TỐC ĐỘ",
            "section": None,
            "section_title": None,
        },
        {
            "id": "74/2026/VBHN-TT-BXD:Điều6.Khoản1#bang1",
            "doc_id": "74/2026/VBHN-TT-BXD",
            "kind": "annex_extracted",
            "address": "Khoản 1",
            "parent": "74/2026/VBHN-TT-BXD:Điều6.Khoản1",
            "order": 2,
            "text": body,
            "title": "Bảng 1 + Bảng 2 - tốc độ khai thác tối đa",
            "source_pages": "4-5",
            "extracted_by": "opencode-go/muse-spark-1.3-contributor#xhigh",
            "auto_check": "pass",
            "index": True,
            "chapter": "Chương II",
            "chapter_title": "QUY ĐỊNH VỀ TỐC ĐỘ",
            "section": None,
            "section_title": None,
        },
    ]
    label = "Thông tư 38/2024/TT-BGTVT (VBHN 74/2026/VBHN-TT-BXD, 15/09/2026)"
    chunks = chunk_document(rows, label)
    extracted_chunks = [c for c in chunks if c["kind"] == "annex_extracted"]
    assert len(extracted_chunks) == 1
    chunk = extracted_chunks[0]
    assert chunk["provision_id"] == "74/2026/VBHN-TT-BXD:Điều6.Khoản1"
    assert chunk["attached_chunk_id"] == "74/2026/VBHN-TT-BXD:Điều6"
    assert "Bảng trích bằng model" in chunk["header"]
    assert "trang 4-5" in chunk["header"]
    assert chunk["auto_check"] == "pass"
    assert chunk["body"] == body
    # Chunk của provision vẫn giữ nguyên văn Lời dẫn (bảng text layer nếu có).
    dieu = next(c for c in chunks if c["kind"] == "article")
    assert "1. Tốc độ khai thác tối đa cho phép xe cơ giới." in dieu["body"]
    # needs-review không được index.
    next(r for r in rows if r["kind"] == "annex_extracted")["auto_check"] = (
        "needs-review"
    )
    assert not [
        c
        for c in chunk_document(rows, label)
        if c["kind"] == "annex_extracted"
    ]


def test_footnote_is_metadata_not_chunk_text():
    """Footnote VBHN (ADR-0016): nằm ở metadata `footnotes`, không vào chữ chunk."""
    rows, chunks, _label = _rows_and_chunks("41/VBHN-BCA@2025-09-11")
    with_notes = [c for c in chunks if c["footnotes"]]
    assert with_notes
    for chunk in with_notes:
        for note in chunk["footnotes"]:
            assert note["anchor"] and note["text"]
            assert note["text"] not in chunk["text"]
    for row in rows:
        if row["kind"] != "footnote":
            continue
        assert all(row["text"] not in c["text"] for c in chunks)


def test_index_false_provisions_are_never_chunked():
    """Chunker chỉ nhận provision `index = true` (ticket 11): văn bản chỉ lưu
    (72/2025/TT-BXD, 158/2024/NĐ-CP) không sinh chunk nào."""
    for doc_id in ("72/2025/TT-BXD", "158/2024/NĐ-CP"):
        doc = next(d for d in registry.load_documents() if d.doc_id == doc_id)
        assert doc.index is False
        rows = build.build_rows(doc, built_at=BUILT_AT, commit=COMMIT)
        assert chunk_document(rows, doc.label) == []


def test_table_of_provision_stays_in_its_chunk():
    """Bảng gắn vào provision (node `table`, ticket 09) đi theo chunk của provision
    chứa nó, giữ nguyên văn text layer (ADR-0016) — kể cả khi Điều bị tách Điểm."""
    rows = [
        {
            "id": "XX/2024/TEST:Điều1",
            "doc_id": "XX/2024/TEST",
            "kind": "article",
            "address": "Điều 1",
            "parent": None,
            "order": 0,
            "text": "Điều 1. Giờ học",
            "index": True,
            "chapter": "Chương I",
            "chapter_title": "QUY ĐỊNH CHUNG",
            "section": None,
            "section_title": None,
        },
        {
            "id": "XX/2024/TEST:Điều1.Khoản1",
            "doc_id": "XX/2024/TEST",
            "kind": "clause",
            "address": "Khoản 1",
            "parent": "XX/2024/TEST:Điều1",
            "order": 1,
            "text": "1. Khung giờ học:",
            "index": True,
            "chapter": "Chương I",
            "chapter_title": "QUY ĐỊNH CHUNG",
            "section": None,
            "section_title": None,
        },
        {
            "id": None,
            "doc_id": "XX/2024/TEST",
            "kind": "table",
            "address": "Khoản 1",
            "parent": "XX/2024/TEST:Điều1.Khoản1",
            "order": 2,
            "text": "STT Nội dung Số giờ 1 Lý thuyết 40",
            "index": True,
            "chapter": "Chương I",
            "chapter_title": "QUY ĐỊNH CHUNG",
            "section": None,
            "section_title": None,
        },
    ]
    chunks = chunk_document(rows, "Văn bản thử")
    assert any("STT Nội dung Số giờ 1 Lý thuyết 40" in c["body"] for c in chunks)


def test_config_has_only_the_ablation_axes_of_adr0016():
    """Không thêm tham số cấu hình mới ngoài các trục ablation ADR-0016."""
    assert [field.name for field in dataclasses.fields(ChunkConfig)] == [
        "max_tokens",
        "leaf_max_tokens",
        "max_len",
        "include_doc_label",
        "include_article_title",
        "carry_lead_in",
        "include_chapter_in_text",
    ]


def test_snapshot_amendment_directive_of_238():
    """Snapshot một chỉ thị sửa đổi của 238/2026 (Điều 2 sửa Điều 6 NĐ 168)."""
    _rows, chunks, label = _rows_and_chunks("238/2026/NĐ-CP")
    chunk = next(
        c for c in chunks if c["provision_id"] == "238/2026/NĐ-CP:Điều2"
    )
    assert chunk["header"].startswith(
        f"{label}\nĐiều 2. Sửa đổi, bổ sung một số điểm, khoản của Điều 6"
    )
    assert chunk["body"].startswith("1. Bổ sung khoản 1a vào trước khoản 1 như sau:")
    assert "1a. Phạt cảnh cáo" in chunk["text"]
    assert chunk["n_tokens"] <= 512


def test_tail_only_when_clause_is_split_and_carries_lead_in():
    """Cổng `#tail`: 94/2026 Điều 19 Khoản 1 vừa trần nên **không** có `#tail`
    (header của chunk Khoản mang Lời dẫn "1. Hồ sơ bao gồm:"); các `#tail` thật
    của văn bản này phải nằm trong Khoản bị tách."""
    _rows, chunks, _label = _rows_and_chunks("94/2026/NĐ-CP")
    tails = [c for c in chunks if c["part"] == "tail"]
    assert [c["chunk_id"] for c in tails] == ["94/2026/NĐ-CP:Điều12.Khoản2#tail"]
    khoan1 = next(
        c for c in chunks if c["chunk_id"] == "94/2026/NĐ-CP:Điều19.Khoản1"
    )
    assert "1. Hồ sơ bao gồm:" in khoan1["header"]
    assert khoan1["part"] is None


def test_chunk_stats_shape_and_caps():
    """Thống kê token (báo cáo so với ADR-0016) và trần: p90 ≤ p99 ≤ max ≤ 768."""
    _rows, chunks, _label = _rows_and_chunks("168/2024/NĐ-CP")
    stats = chunk_stats(chunks)
    assert stats["n_chunks"] == len(chunks) == 565
    assert stats["median"] <= stats["p90"] <= stats["p99"] <= stats["max"] <= 768
    assert stats["empty_bodies"] == 0
    assert stats["split_parts"] == 0 and stats["tails"] == 1
