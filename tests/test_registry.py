"""Registry đơn vị index (ticket 11): registry khớp `candidates.md`, file nguồn và
chính văn bản (tiêu đề, ngày ban hành, ngày hiệu lực).

Registry là dữ liệu người duy trì, nên mọi trường suy được từ nguồn đều được đối
chiếu lại ở đây: lệch thì test đỏ chứ không âm thầm sai.
"""

import re
import tomllib
from datetime import date
from pathlib import Path

import pytest

from traffic_law_chatbot.corpus import registry as reg
from traffic_law_chatbot.corpus.document_meta import (
    chapter_number,
    effective_date,
    effective_date_in_text,
    issued_date,
    issued_date_in_text,
    title_of_document,
)
from traffic_law_chatbot.corpus.vbpl_html_parser import parse_vbpl_html

REPO = Path(__file__).resolve().parent.parent
CANDIDATES = REPO / "docs" / "corpus" / "candidates.md"
CANDIDATE_TEXT = CANDIDATES.read_text(encoding="utf-8")
EXPLICIT_IDS = {"41-VBHN-BCA.bocongan.html": "41/VBHN-BCA@2025-09-11"}

DOCUMENTS = reg.load_documents()
LOADED = tuple(d for d in DOCUMENTS if d.loaded)
# Nhóm HTML và nhóm PDF có hai đường trích metadata khác nhau (parser HTML vs
# `pdftotext` trang đầu), nên các test "đối chiếu chính văn bản" tách theo parser.
HTML_LOADED = tuple(d for d in LOADED if d.parser == "vbpl_html")
PDF_LOADED = tuple(d for d in LOADED if d.parser == "vbpl_pdf")
UNITS = reg.load_registry()
RELATIONS = reg.load_relations()


def _html_nodes(document: reg.Document) -> list[dict]:
    return parse_vbpl_html(
        document.source.read_text(encoding="utf-8"), document.doc_id
    )


def _candidates_rows(number: str) -> list[str]:
    # Bảng "Thông tư" bọc số hiệu trong **…** và có số hiệu nằm trong ô VBHN,
    # nên bỏ dấu nhấn mạnh trước khi dò.
    return [
        line
        for line in (raw.replace("**", "") for raw in CANDIDATE_TEXT.splitlines())
        if f"| {number} " in line and line.count("|") >= 4
    ]


def test_registry_declares_every_html_source_once():
    """25 file HTML trong `docs/corpus/sources/` được khai đúng một lần, và mọi
    nguồn khai báo đều có thật (checklist: registry khớp danh sách file nguồn)."""
    declared = [d.source.name for d in HTML_LOADED]
    on_disk = sorted(p.name for p in reg.sources_dir().glob("*.html"))
    assert sorted(declared) == on_disk
    assert len(declared) == len(set(declared)) == 25
    for document in HTML_LOADED:
        assert document.source.exists(), document.source
        assert document.source.parent == reg.sources_dir()


def test_registry_parses_with_tomllib_alone():
    """Registry là TOML chuẩn: `tomllib` đọc thẳng, không cần loader."""
    data = tomllib.loads(reg.registry_path().read_text(encoding="utf-8"))
    assert data["version"] == 2
    assert len(data["document"]) == len(DOCUMENTS) == 50
    assert [unit["id"] for unit in data["unit"]] == [str(i) for i in range(1, 20)]
    assert {r["kind"] for r in data["relation"]} <= {
        "consolidate",
        "amend",
        "repeal",
        "guide",
    }


def test_indexed_units_have_verified_documents_in_candidates():
    """Mỗi đơn vị index phải có ít nhất một văn bản được chủ dự án đánh ✅ trong
    `candidates.md`; không văn bản index=true nào chỉ nằm ở hàng ❌."""
    for unit in UNITS:
        verified = [
            d.number
            for d in unit.documents
            if any("✅" in row for row in _candidates_rows(d.number))
        ]
        assert verified, f"đơn vị {unit.id} không có văn bản nào được ✅"
    # Văn bản +P (105/2026, 62/2026, 24/2026, …) có thể được xác minh bằng
    # footnote chứ không nằm ở hàng có ✅; chỉ cần không bị đánh ❌.
    for document in DOCUMENTS:
        if not document.index:
            # 160/2024 bị ❌ là đúng: văn bản đã bị bãi bỏ, chỉ khai để nối quan hệ
            continue
        rows = _candidates_rows(document.number)
        assert not (rows and all("❌" in row for row in rows)), document.number


def test_loaded_documents_appear_in_candidates():
    """Không có văn bản nào được nạp mà `candidates.md` không nhắc tới."""
    for document in LOADED:
        assert document.number in CANDIDATE_TEXT, document.number


@pytest.mark.parametrize("document", HTML_LOADED, ids=lambda d: d.doc_id)
def test_issued_date_matches_the_document_itself(document: reg.Document):
    """Ngày ban hành phải bằng dòng "Hà Nội, ngày …" của chính văn bản (25/25)."""
    html = document.source.read_text(encoding="utf-8")
    assert issued_date(html) == document.issued


@pytest.mark.parametrize("document", HTML_LOADED, ids=lambda d: d.doc_id)
def test_effective_date_derives_from_the_document_itself(document: reg.Document):
    """Ngày hiệu lực suy từ câu "… có hiệu lực … ngày …" của Điều hiệu lực: văn bản
    thường là ngày sớm nhất không sớm hơn ngày ban hành; VBHN (không phải văn bản
    pháp lý độc lập, ADR-0002) lấy ngày hiệu lực của văn bản gốc."""
    nodes = _html_nodes(document)
    expected = effective_date(
        nodes, document.issued, consolidated=document.type == "vbhn"
    )
    assert expected == document.effective


@pytest.mark.parametrize("document", HTML_LOADED, ids=lambda d: d.doc_id)
def test_title_matches_the_document_itself(document: reg.Document):
    """Tiêu đề chép từ nguồn, không bịa: phải là chuỗi con của chữ văn bản.

    VBHN 41/VBHN-BCA là ngoại lệ có lý do: HTML do LibreOffice chuyển hỏng dòng
    loại văn bản ("T HÔNG TƯ") và cả một chữ trong tiêu đề ("b iển"), nên lấy
    tiêu đề của văn bản gốc đã hợp nhất.
    """
    nodes = _html_nodes(document)
    text = re.sub(r"[\s\u00a0\u202f]+", " ", " ".join(n["text"] for n in nodes))
    if document.doc_id == "41/VBHN-BCA@2025-09-11":
        assert document.title == (
            "Quy định về cấp, thu hồi chứng nhận đăng ký xe, biển số xe cơ giới,"
            " xe máy chuyên dùng"
        )
        return
    assert title_of_document(nodes) == document.title
    assert document.title in text


def test_vbhn_labels_show_original_number_and_consolidation_date():
    """ADR-0002: nhãn VBHN ghi số hiệu gốc kèm số hiệu VBHN và ngày, vì người dùng
    gọi theo số hiệu gốc."""
    vbhn = [d for d in DOCUMENTS if d.type == "vbhn"]
    assert len(vbhn) == 11
    for document in vbhn:
        assert document.number in document.label
        consolidates = [r for r in RELATIONS if r.source == document.doc_id]
        assert consolidates, document.doc_id
        goc = next(d for d in DOCUMENTS if d.doc_id == consolidates[0].target)
        assert document.label.startswith(f"{goc.kind} {goc.number}"), document.label
    luat = next(d for d in vbhn if d.doc_id == "55/VBHN-VPQH@2026-03-23")
    assert luat.label == "Luật 36/2024/QH15 (VBHN 55/VBHN-VPQH, 23/03/2026)"


def test_status_is_machine_readable_with_note():
    """Trường `status` là giá trị máy đọc được; câu chữ của vbpl nằm ở
    `status_note`. NĐ 168: bản sửa nội dung là 238/2026, còn 336/2025 chỉ bãi bỏ
    một phần NĐ 100/2019 nên không được ghi thành "168 bị 336 sửa"."""
    for document in LOADED:
        assert document.status in reg.STATUSES, document.doc_id
        if document.status != "in-force":
            assert document.status_note, document.doc_id
    nd168 = next(d for d in DOCUMENTS if d.doc_id == "168/2024/NĐ-CP")
    assert nd168.status == "in-force-amended"
    assert "238/2026/NĐ-CP" in nd168.status_note
    assert "336/2025/NĐ-CP" in nd168.status_note
    assert "100/2019" in nd168.status_note
    assert "Hết hiệu lực một phần" not in nd168.status
    assert "Hết hiệu lực một phần" not in nd168.status_note


def test_relations_are_well_formed():
    """Quan hệ cấp văn bản: loại hợp lệ, hai đầu là văn bản đã khai, và 336/2025
    KHÔNG được nối trực tiếp vào 168 (chuỗi thật là 336 → 100/2019)."""
    known = {d.doc_id for d in DOCUMENTS}
    for relation in RELATIONS:
        assert relation.kind in reg.RELATION_KINDS
        assert {relation.source, relation.target} <= known
        assert relation.source != relation.target
    pairs = {(r.source, r.target) for r in RELATIONS}
    assert ("336/2025/NĐ-CP", "100/2019/NĐ-CP") in pairs
    assert ("336/2025/NĐ-CP", "168/2024/NĐ-CP") not in pairs
    assert ("238/2026/NĐ-CP", "168/2024/NĐ-CP") in pairs
    assert ("94/2026/NĐ-CP", "160/2024/NĐ-CP") in pairs


def test_units_thirteen_sixteen_seventeen_use_constituent_documents():
    """Đơn vị 13/16/17: file VBHN 14/18/19-VBHN-BCA không lấy được (manifest lưu ý
    3) nên dựng từ văn bản gốc cộng 13/2025/TT-BCA."""
    expected = {
        "13": {
            "14/VBHN-BCA@2025-04-26",
            "65/2024/TT-BCA",
            "13/2025/TT-BCA",
            "105/2026/TT-BCA",
        },
        "16": {"19/VBHN-BCA@2025-04-26", "73/2024/TT-BCA", "13/2025/TT-BCA"},
        "17": {"18/VBHN-BCA@2025-04-26", "72/2024/TT-BCA", "13/2025/TT-BCA"},
    }
    for unit_id, doc_ids in expected.items():
        unit = next(u for u in UNITS if u.id == unit_id)
        assert {d.doc_id for d in unit.documents} == doc_ids
        vbhn = [d for d in unit.documents if d.type == "vbhn"]
        assert vbhn and all(not d.loaded for d in vbhn)
        assert {d.parser for d in unit.loaded_documents} == {"vbpl_html"}


def test_filtered_documents_declare_their_rule():
    """Bốn văn bản sửa đổi nhiều văn bản khai bộ lọc theo Điều (ticket 11)."""
    rules = {d.doc_id: d.filter for d in DOCUMENTS if d.filter.active}
    assert set(rules) == {
        "184/2025/NĐ-CP",
        "13/2025/TT-BCA",
        "37/2026/TT-BCA",
        "24/2026/TT-BXD",
    }
    assert rules["24/2026/TT-BXD"].chapters == ("III",)
    assert rules["37/2026/TT-BCA"].targets_in_corpus is True
    assert rules["184/2025/NĐ-CP"].pattern == "filter:targets-in-corpus"


def test_document_numbers_are_full_numbers():
    """Bộ lọc khớp **số hiệu đầy đủ**, không khớp phần số trần: "36/2024" có ở cả
    Luật 36/2024/QH15 lẫn Thông tư 36/2024/TT-BGTVT."""
    numbers = {d.number for d in LOADED}
    assert "72/2024/TT-BCA" in numbers and "36/2024/TT-BGTVT" in numbers
    assert all("/" in number and "-" in number.split("/")[-1] for number in numbers)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Chương I", "I"),
        ("CHƯƠNG III", "III"),
        ("Chương INHỮNG QUY ĐỊNH CHUNG", "I"),
        ("Chương IIITHẨM QUYỀN, THỦ TỤC XỬ PHẠT", "III"),
        ("Chương IVĐIỀU KHOẢN THI HÀNH", "IV"),
        ("Mục 1 QUY ĐỊNH CHUNG", None),
    ],
)
def test_chapter_number_survives_glued_titles(text: str, expected: str | None):
    """Dòng Chương dán liền tiêu đề (158, 336) vẫn phải ra đúng số Chương — bộ lọc
    Chương của 24/2026 dựa vào đây."""
    assert chapter_number(text) == expected


def test_load_registry_is_cached_and_stable():
    """Hai lần gọi cho cùng dữ liệu (dùng cho build tất định)."""
    assert reg.load_registry() == reg.load_registry()
    assert reg.load_documents() == reg.load_documents()


def test_nd168_belongs_to_unit_seven():
    """168 nằm ở đơn vị 7 cùng 238/2026 (văn bản sửa nó)."""
    unit = next(u for u in UNITS if u.id == "7")
    assert {d.doc_id for d in unit.documents} == {
        "168/2024/NĐ-CP",
        "238/2026/NĐ-CP",
    }
    assert date(2024, 12, 26) == next(
        d for d in DOCUMENTS if d.doc_id == "168/2024/NĐ-CP"
    ).issued


# --- Ticket 17 (phần Ubuntu): registry nhóm PDF + ngày trích từ chính văn bản ---

PDF_DOC_IDS = (
    "49/VBHN-VPQH@2026-03-17",
    "55/VBHN-VPQH@2026-03-23",
    "58/VBHN-BXD@2026-07-02",
    "65/2026/VBHN-BXD@2026-08-27",
    "74/2026/VBHN-TT-BXD@2026-09-15",
    "27/VBHN-BXD@2026-06-12",
    "29/VBHN-BXD@2026-06-12",
    "51/2024/TT-BGTVT",
    "36/2024/TT-BYT",
    "62/2026/TT-BCA",
    "47/2024/TT-BGTVT",
    "71/2025/TT-BXD",
)
# Ngày KHÔNG trích được từ lớp text trang 1 mà phải đọc từ ẢNH (QA vision omp
# 08/10/2026): trang ký/ảnh trang ký, bìa Công báo, hoặc Điều hiệu lực nằm ở trang
# sau. Giá trị dưới đây là số đã QA; `status_note` phải ghi rõ nguồn ảnh.
PDF_DATES_FROM_IMAGE = {
    "49/VBHN-VPQH@2026-03-17": {"issued": date(2026, 3, 17)},
    "55/VBHN-VPQH@2026-03-23": {"issued": date(2026, 3, 23)},
    "58/VBHN-BXD@2026-07-02": {
        "issued": date(2026, 7, 2),
        "effective": date(2025, 1, 1),
    },
    "27/VBHN-BXD@2026-06-12": {
        "issued": date(2026, 6, 12),
        "effective": date(2025, 9, 1),
    },
    "29/VBHN-BXD@2026-06-12": {
        "issued": date(2026, 6, 12),
        "effective": date(2025, 1, 1),
    },
    "36/2024/TT-BYT": {
        "issued": date(2024, 11, 16),
        "effective": date(2025, 1, 1),
    },
    "62/2026/TT-BCA": {"effective": date(2026, 5, 18)},
    "47/2024/TT-BGTVT": {"effective": date(2025, 1, 1)},
    "71/2025/TT-BXD": {"effective": date(2025, 12, 31)},
    "218/2026/NĐ-CP": {"effective": date(2026, 8, 10)},
}


def _pdf_page_one(document: reg.Document) -> str:
    import shutil
    import subprocess

    if shutil.which("pdftotext") is None:  # pragma: no cover
        pytest.skip("thiếu pdftotext")
    pdf = document.source or document.sources[0]
    return subprocess.run(
        ["pdftotext", "-f", "1", "-l", "1", "-layout", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_pdf_documents_are_loaded_with_source_and_parser():
    """12 văn bản PDF (ticket 17) đã `loaded = true`, có file nguồn và parser
    `vbpl_pdf`; `218/2026` giữ `loaded = false` vì `index = false`."""
    by_id = {document.doc_id: document for document in DOCUMENTS}
    assert {d.doc_id for d in PDF_LOADED} == set(PDF_DOC_IDS) | {
        "218/2026/NĐ-CP"
    }
    for doc_id in PDF_DOC_IDS:
        document = by_id[doc_id]
        assert document.parser == "vbpl_pdf", doc_id
        assert document.loaded is True, doc_id
        files = list(document.sources) or [document.source]
        assert files and all(path is not None and path.exists() for path in files)
        assert all(path.parent == reg.sources_dir() for path in files)
        assert document.issued and document.effective and document.title, doc_id
    not_loaded = by_id["218/2026/NĐ-CP"]
    assert not_loaded.parser == "vbpl_pdf"
    # 218 nạp để quan hệ sửa đổi lan trạng thái sang 58/VBHN nhưng `index = false`
    # nên không sinh chunk.
    assert not_loaded.loaded is True and not_loaded.index is False
    assert not_loaded.effective == date(2026, 8, 10)
    assert "lan trạng thái" in not_loaded.status_note


@pytest.mark.parametrize("document", PDF_LOADED, ids=lambda d: d.doc_id)
def test_pdf_title_is_verbatim_in_the_document(document: reg.Document):
    """Tiêu đề nhóm PDF chép nguyên văn từ trang 1 của chính văn bản.

    Không dùng `title_of_document` cho nhánh PDF: bìa VBHN gộp khối lịch sử hợp
    nhất vào cùng đoạn nên hàm đó trả về cả câu "… được sửa đổi, bổ sung bởi:".
    Cổng ở đây là chuỗi con nguyên văn trên `pdftotext` trang 1 — nguồn độc lập
    với parser.
    """
    text = re.sub(r"\s+", " ", _pdf_page_one(document))
    assert document.title, document.doc_id
    assert document.title in text, document.doc_id


def test_pdf_sources_are_named_in_manifest():
    """Mọi file nguồn PDF khai báo phải có tên trong `manifest.md`."""
    manifest = (REPO / "docs" / "corpus" / "manifest.md").read_text(
        encoding="utf-8"
    )
    for document in DOCUMENTS:
        if document.parser != "vbpl_pdf":
            continue
        for path in document.sources or (document.source,):
            stem = path.name.split(".")[0]
            assert path.name in manifest or stem in manifest, path.name


@pytest.mark.parametrize("doc_id", PDF_DOC_IDS + ("218/2026/NĐ-CP",))
def test_pdf_dates_come_from_the_document_page_one(doc_id: str):
    """Ngày ban hành/hiệu lực ghi trong registry phải trích lại được từ **trang đầu**
    của chính văn bản (`document_meta`), hoặc là giá trị đã QA bằng ẢNH (ghi rõ
    trong `status_note`) khi trang 1 không mang ngày."""
    document = next(d for d in DOCUMENTS if d.doc_id == doc_id)
    text = _pdf_page_one(document)
    issued = issued_date_in_text(text)
    effective = effective_date_in_text(
        text, issued, consolidated=document.type == "vbhn"
    )
    from_image = PDF_DATES_FROM_IMAGE.get(doc_id, {})
    for field, expected_text in (("issued", issued), ("effective", effective)):
        value = getattr(document, field)
        if field in from_image:
            assert value == from_image[field], (doc_id, field, value)
            assert "ẢNH" in document.status_note, doc_id
            continue
        assert value == expected_text, (doc_id, field, value, expected_text)


def test_pdf_dates_do_not_contradict_candidates_md():
    """Đối chiếu cột "Ban hành / hiệu lực" của `candidates.md` (bảng Thông tư) cho
    những văn bản có mặt ở đó: ngày trong registry không được trái."""
    patterns = {
        "51/2024/TT-BGTVT": ("15/11/2024", "01/01/2025"),
        "36/2024/TT-BYT": ("16/11/2024", "01/01/2025"),
        "62/2026/TT-BCA": ("18/5/2026", "18/05/2026"),
        "47/2024/TT-BGTVT": ("15/11/2024", "01/01/2025"),
        "71/2025/TT-BXD": ("31/12/2025", "31/12/2025"),
    }

    def same_day(value, written: str) -> bool:
        day, month, year = (int(part) for part in re.findall(r"\d+", written))
        return value == date(year, month, day)

    for doc_id, (issued, effective) in patterns.items():
        document = next(d for d in DOCUMENTS if d.doc_id == doc_id)
        if document.issued is not None:
            assert same_day(document.issued, issued), doc_id
        if document.effective is not None:
            assert same_day(document.effective, effective), doc_id
        assert issued in CANDIDATE_TEXT or effective in CANDIDATE_TEXT, doc_id


def test_unloaded_documents_have_no_dates_without_extraction():
    """Mọi hàng `loaded = false` mà registry có ngày đều phải trích lại được từ nguồn
    (nhóm PDF ở test trên); nhóm không có file nguồn (VBHN-BCA, 35/36-QH15, …) để
    trống ngày và ghi lý do trong `status_note`."""
    for document in DOCUMENTS:
        if document.loaded or document.source or document.sources:
            continue
        assert document.issued is None and document.effective is None, document.doc_id
        assert document.status_note, document.doc_id
