"""Test chunker lõi (ADR-0016) trên NĐ 168 — cổng qua của P1.

Bất biến đầy đủ ở `tests/test_chunk_invariants.py`; ở đây là snapshot trên
provision đã biết + quy tắc cấu trúc (header không có Chương/Mục, Lời dẫn được
mang, `Khoản#tail`, tham số cấu hình).
"""

from datetime import date

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.corpus.chunker import ChunkConfig, chunk_document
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
