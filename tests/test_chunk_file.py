"""Tệp chunk sẵn sàng index: artifact của Bản corpus (ADR-0008, addendum 08/10/2026).

Hợp đồng ở biên artifact (không test từng hàm bên trong):

1. dựng tệp từ `provisions.jsonl` + `documents.jsonl` cho đúng chunk đã áp trạng thái,
   mang mã Bản corpus, và dựng hai lần cho cùng từng byte;
2. tệp hỏng hoặc lẫn hai Bản corpus thì báo to, không trả dữ liệu lẫn;
3. tệp đã commit đúng bằng việc chunk hoá lại Bản corpus đã commit (chunker hay luật
   trạng thái đổi mà quên dựng lại tệp thì test này đỏ).
"""

import json

import pytest

from traffic_law_chatbot.corpus import build
from traffic_law_chatbot.retrieval import chunk_file as CF

CODE = "2026-10-08@deadbeef"


def _row(pid, kind, parent, order, text, *, status="con_hieu_luc", via=(), code=CODE):
    return {
        "id": pid,
        "doc_id": "D",
        "kind": kind,
        "address": None,
        "parent": parent,
        "order": order,
        "text": text,
        "index": True,
        "status": status,
        "status_via": list(via),
        "status_inherited_from": None,
        "chapter": None,
        "chapter_title": None,
        "section": None,
        "section_title": None,
        "corpus": code,
    }


def _rows(code=CODE):
    return [
        _row("D:Điều1", "article", None, 0, "Điều 1. Vượt đèn đỏ", code=code),
        _row(
            "D:Điều1.Khoản1", "clause", "D:Điều1", 1,
            "1. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng.", code=code,
        ),
        _row(
            "D:Điều1.Khoản2", "clause", "D:Điều1", 2,
            "2. Tước quyền sử dụng giấy phép lái xe 02 tháng.",
            status="bi_sua_doi", via=["E:Điều9"], code=code,
        ),
        _row("D:Điều2", "article", None, 3, "Điều 2. Mũ bảo hiểm", code=code),
        _row(
            "D:Điều2.Khoản1", "clause", "D:Điều2", 4,
            "1. Không đội mũ bảo hiểm khi đi xe máy.",
            status="bi_bai_bo", code=code,
        ),
    ]


def _write_artifacts(directory, rows, doc_code=CODE):
    (directory / "provisions.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    (directory / "documents.jsonl").write_text(
        json.dumps({"doc_id": "D", "corpus": doc_code}) + "\n", encoding="utf-8"
    )


def test_build_writes_applied_status_chunks_deterministically(tmp_path):
    _write_artifacts(tmp_path, _rows())

    info = CF.build_chunk_file(tmp_path)
    first_bytes = (tmp_path / CF.CHUNKS_FILENAME).read_bytes()
    CF.build_chunk_file(tmp_path)

    assert (tmp_path / CF.CHUNKS_FILENAME).read_bytes() == first_bytes
    chunks, code = CF.read_chunks(tmp_path / CF.CHUNKS_FILENAME)
    assert code == CODE == info["corpus_code"]
    # Điều 1 vừa trần nên là một chunk mang `bi_sua_doi` + `via` (ADR-0016);
    # Điều 2 mọi con bị bãi bỏ nên rơi khỏi tệp.
    assert [chunk["provision_id"] for chunk in chunks] == ["D:Điều1"]
    assert chunks[0]["status"] == "bi_sua_doi" and chunks[0]["via"] == ["E:Điều9"]
    assert chunks == CF.prepare_chunks(_rows())[0]
    assert info["chunks"] == len(chunks)


@pytest.mark.parametrize(
    "document_code, provision_code",
    [(CODE, "2026-10-09@cafebabe"), ("2026-10-09@cafebabe", CODE)],
)
def test_build_refuses_when_provisions_and_documents_disagree_on_corpus_code(
    tmp_path, document_code, provision_code
):
    _write_artifacts(tmp_path, _rows(provision_code), doc_code=document_code)

    with pytest.raises(ValueError, match="mã Bản corpus"):
        CF.build_chunk_file(tmp_path)
    assert not (tmp_path / CF.CHUNKS_FILENAME).exists()


def test_read_rejects_missing_empty_and_mixed_corpus_files(tmp_path):
    path = tmp_path / CF.CHUNKS_FILENAME
    with pytest.raises(FileNotFoundError, match="chunk_file"):
        CF.read_chunks(path)

    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="rỗng"):
        CF.read_chunks(path)

    lines = [
        json.dumps({"corpus": "a@1", "chunk_id": "x", "text": "x"}),
        json.dumps({"corpus": "b@2", "chunk_id": "y", "text": "y"}),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mã Bản corpus"):
        CF.read_chunks(path)


def test_committed_chunk_file_is_the_current_chunking_of_the_committed_corpus():
    rows = build.read_jsonl(build.COMMITTED / "provisions.jsonl")
    document_code = build.read_jsonl(build.COMMITTED / "documents.jsonl")[0]["corpus"]

    committed, code = CF.read_chunks(build.COMMITTED / CF.CHUNKS_FILENAME)
    fresh, _ = CF.prepare_chunks(rows)

    assert code == document_code
    assert [c["chunk_id"] for c in committed] == [c["chunk_id"] for c in fresh]
    assert committed == fresh
