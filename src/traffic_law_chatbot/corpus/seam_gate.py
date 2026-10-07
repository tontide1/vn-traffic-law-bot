"""Cổng cho phần **cắt trước seam** của hai parser (ticket 17, việc 5).

Cổng "không mất chữ" của ticket 09 đứng ngay tại seam `classify_text_blocks`, nên nó
không thấy phần đã bị cắt **trước** seam: `_cut_signature` (HTML — bảng chữ ký/Nơi
nhận cuối văn bản) và `_is_noise`/`_PAGE_ERRATA` (PDF — nhiễu Công báo, trang trắng,
trang OCR hỏng). Module này kiểm hai chỗ đó bằng dữ liệu:

- `html_tail_cut_violations`: phần bị `_cut_signature` bỏ phải là **đuôi liền mạch**
  của luồng block và **không** chứa dòng mở đầu provision nào (Điều/Khoản/Điểm/Chương/
  Mục) — cắt lố vào thân văn bản là lỗi.
- `pdf_page_violations`: mọi trang đọc được phải **hoặc** có dòng giữ lại **hoặc** nằm
  trong nhật ký/errata trang (tiêu chí "trang đọc được = trang parse + trang trong
  errata", manifest lưu ý 10). Trang nằm trong errata mà text layer vẫn tốt cũng bị
  báo (errata thừa) để rà lại.
- `pdf_block_violations`: mức **dòng** (ticket 21) — mỗi dòng thô của từng trang phải
  được kế toán bởi một trong ba nguồn đã ghi nhận: chữ trong provision/node, dòng
  trong nhật ký làm sạch, dòng chép trong errata trang (hoặc chữ đã sửa bởi errata
  chữ đã đối chiếu). Cổng trang ở trên chỉ thấy "trang nào đó có chữ"; một dòng bị bỏ
  mà không vào nhật ký vẫn lọt qua, nên cần cổng mức dòng này.

Cả ba hàm là hàm thuần trên dữ liệu đã đo, nên kiểm được trên máy Ubuntu bằng fixture;
phần chạy trên file PDF thật vẫn thuộc máy Arch (xem `## Comments` ticket 17/21).
"""

import re
from collections.abc import Iterable, Mapping, Sequence

__all__ = [
    "html_tail_cut_violations",
    "pdf_block_violations",
    "pdf_page_violations",
]

# Ký hiệu chữ số nhỏ do `vbpl_pdf_parser._read_line` bọc lại (số chỉ footnote hoặc
# chữ số mũ). Parser xử lý hai ca khác nhau (bỏ số chỉ, giữ số mũ) nên cổng mức dòng
# bỏ ký hiệu này khi so; ca còn lại (số mũ nằm giữa chữ) được xử lý bằng lượt so thứ
# hai đã bỏ mọi chữ số (`_digit_free`).
_SMALL_DIGIT_MARKER = re.compile(r"\x00\d+\x01")
# Nhật ký nhiễu PDF ghi trang trong `position` ("page 5 margin"/"page 5 body");
# nhật ký của `classify_text_blocks` không có trang ("end_of_document", "block i").
_LOG_PAGE = re.compile(r"^page\s+(\d+)\b")

# Dòng mở đầu provision: nếu phần bị cắt chứa một trong các mẫu này thì đã cắt lố.
_PROVISION_START = re.compile(
    r"^(?:Điều\s+\d+[a-zA-Z]?\.|Khoản\s+\d+|Chương\s+[IVXLC]+\b|Mục\s+\d+\b"
    r"|\d+\.\s|\(?[a-zđ]\)\s)"
)


def html_tail_cut_violations(
    full_blocks: Sequence[str], kept_blocks: Sequence[str]
) -> list[str]:
    """Vi phạm khi cắt chữ ký ở nhánh HTML (đầu vào: block trước và sau khi cắt)."""
    problems: list[str] = []
    if len(kept_blocks) > len(full_blocks):
        return [
            f"block sau khi cắt nhiều hơn trước: "
            f"{len(kept_blocks)} > {len(full_blocks)}"
        ]
    if list(full_blocks[: len(kept_blocks)]) != list(kept_blocks):
        problems.append("phần bị cắt không phải đuôi liền mạch của luồng block")
    cut = list(full_blocks[len(kept_blocks) :])
    for block in cut:
        if _PROVISION_START.match(block.strip()):
            problems.append(f"phần bị cắt chứa dòng mở đầu provision: {block[:60]!r}")
    return problems


def pdf_page_violations(
    pages_with_text: Iterable[bool],
    logged_pages: Iterable[int],
    errata_pages: dict[int, list[str]] | None = None,
) -> list[str]:
    """Vi phạm đối chiếu trang (trang đọc được = trang có chữ + nhật ký/errata).

    `pages_with_text`: cờ theo thứ tự trang (True = trang có dòng chữ giữ lại được).
    `logged_pages`: số trang đã ghi vào nhật ký (nhiễu bị bỏ, trang trắng, trang hỏng).
    `errata_pages`: `_PAGE_ERRATA[doc_id]` — trang bị thay bằng đoạn chép từ ảnh.
    """
    errata_pages = errata_pages or {}
    flags = list(pages_with_text)
    logged = set(logged_pages)
    problems: list[str] = []
    for page_no, has_text in enumerate(flags, start=1):
        if has_text or page_no in logged or page_no in errata_pages:
            continue
        problems.append(
            f"trang {page_no}: không có chữ giữ lại và không có nhật ký/errata"
        )
    for page_no, quotes in errata_pages.items():
        if page_no < 1 or page_no > len(flags):
            problems.append(
                f"errata trang {page_no} nằm ngoài PDF ({len(flags)} trang)"
            )
        if not quotes:
            continue
        if page_no <= len(flags) and flags[page_no - 1] and page_no not in logged:
            problems.append(
                f"errata trang {page_no}: text layer vẫn tốt — rà lại xem có thừa không"
            )
    return problems


def _gate_line(text: str) -> str:
    """Dòng đã chuẩn hoá để **báo cáo**: gộp khoảng trắng, bỏ ký hiệu chữ số nhỏ."""
    return re.sub(r"\s+", " ", _SMALL_DIGIT_MARKER.sub("", text)).strip()


def _gate_forms(text: str) -> tuple[str, str]:
    """Hai dạng so của cùng một dòng, đều đã gộp khoảng trắng.

    Chữ số nhỏ do `_read_line` bọc lại được parser **giữ** khi không phải số chỉ
    footnote kế tiếp (chữ số mũ, hoặc số chỉ lệch dãy) và **bỏ** khi là số chỉ — cùng
    một dòng nguồn, hai kết cục khác nhau. Nên so hai dạng: (1) ký hiệu → chữ số,
    (2) bỏ mọi chữ số. Dạng 2 không bắt được dòng chỉ khác chữ số (việc của cổng
    provision và cổng đối chiếu hai nguồn), đổi lại không báo oan.
    """
    kept = re.sub(
        r"\s+", " ", _SMALL_DIGIT_MARKER.sub(lambda m: m.group(0)[1:-1], text)
    ).strip()
    return kept, re.sub(r"\s+", " ", re.sub(r"\d+", "", kept)).strip()


def _accounted(line_forms: Sequence[str], haystack_forms: Sequence[str]) -> bool:
    """Dòng có nằm trong một trong các đoạn đã kế toán không (so trên mọi dạng)."""
    return any(
        line and any(line in hay for hay in haystack_forms) for line in line_forms
    )


def _apply_text_errata(text: str, text_errata: Mapping[str, str]) -> str:
    """Áp errata chữ đã đối chiếu (`_ERRATA` sửa đầu đoạn, `_ERRATA_SUBSTR` giữa đoạn).

    Cùng luật với `provision_parser._apply_errata`, nhưng nhận bảng thay vì doc_id để
    module này vẫn là hàm thuần (không đọc registry/parser).
    """
    for old, new in text_errata.items():
        if text.startswith(old):
            text = new + text[len(old) :]
        else:
            text = text.replace(old, new)
    return text


def pdf_block_violations(
    pages: Sequence[tuple[int, Sequence[str]]],
    nodes: Sequence[dict],
    log: Sequence[dict],
    page_errata: dict[int, list[str]] | None = None,
    text_errata: Mapping[str, str] | None = None,
) -> list[str]:
    """Vi phạm mức **dòng** của nhánh PDF (ticket 21).

    Với mỗi trang: mọi dòng thô (đã chuẩn hoá khoảng trắng) phải được kế toán bởi
    hợp của (a) chữ trong provision/node, (b) dòng trong nhật ký làm sạch, (c) dòng
    chép trong errata trang — hoặc (d) chữ sau khi áp errata chữ đã đối chiếu.
    Trả về danh sách vi phạm kèm **số trang + dòng** để người đọc tìm lại được.

    Đầu vào:
      `pages`: `(số trang, các dòng thô của trang)` — dòng lấy từ
        `vbpl_pdf_parser._pages`, giữ nguyên ký hiệu chữ số nhỏ.
      `nodes`: output của `parse_vbhn_pdf` (đọc `text` và `title`).
      `log`: nhật ký làm sạch của chính lần parse đó; mục có `position` "page N …"
        chỉ thuộc trang N, mục không có trang (`end_of_document`) thuộc toàn văn bản.
      `page_errata`: `_PAGE_ERRATA[doc_id]` — trang bị thay bằng bản chép từ ảnh.
      `text_errata`: `{**_ERRATA[doc_id], **_ERRATA_SUBSTR[doc_id]}` — chữ đã sửa
        theo nguồn chính thống.

    Phạm vi (đọc kỹ trước khi tin):
      - Node không mang số trang (parser gộp đoạn qua trang), nên chữ của node được
        đối chiếu **toàn văn bản**, không theo trang; số trang trong báo cáo là trang
        của **dòng bị bỏ**. Hệ quả: một dòng bị bỏ mà chữ y hệt có ở đoạn khác thì
        cổng không bắt được (ca trùng chữ đã gặp ở NĐ 168).
      - Trang có **khoá** trong `page_errata` được bỏ qua toàn bộ: danh sách có nội
        dung là trang đã thay bằng bản chép từ ảnh, danh sách rỗng là trang bỏ có chủ
        đích (manifest lưu ý 10) — `pdf_page_violations` phụ trách trang đó.
      - Cổng chỉ kiểm chiều **mất chữ** (nguồn → output). Chiều ngược lại không phải
        bất biến: `_apply_errata` được phép sửa chữ đã đối chiếu, và parser chỉ ghép
        lại dòng nguồn nên không thể tự thêm chữ.
    """
    page_errata = page_errata or {}
    text_errata = text_errata or {}
    # `text` là đoạn nguyên văn; `title` là tiêu đề Chương/Mục đã tách khỏi dòng
    # nguồn (parser giữ ở key riêng, không nằm trong `text`) nên phải tính là đã giữ.
    kept_texts = [
        str(node.get(field) or "")
        for node in nodes
        for field in ("text", "title")
    ]
    kept_texts += [text for quotes in page_errata.values() for text in quotes]
    kept = [form for text in kept_texts for form in _gate_forms(text) if form]
    log_any: list[str] = []
    log_by_page: dict[int, list[str]] = {}
    for entry in log:
        forms = [form for form in _gate_forms(str(entry.get("text") or "")) if form]
        if not forms:
            continue
        match = _LOG_PAGE.match(str(entry.get("position") or ""))
        if match:
            log_by_page.setdefault(int(match.group(1)), []).extend(forms)
        else:
            log_any.extend(forms)

    problems: list[str] = []
    for page_no, lines in pages:
        if page_no in page_errata:
            continue  # trang đã ghi nhận trong errata (kể cả danh sách rỗng = trang bỏ)
        accounted = list(log_any) + log_by_page.get(page_no, [])
        for line in lines:
            normalized = _gate_line(line)
            if not normalized:
                continue
            forms = [form for form in _gate_forms(line) if form]
            if _accounted(forms, kept) or _accounted(forms, accounted):
                continue
            fixed = _apply_text_errata(line, text_errata)
            if fixed != line and _accounted(
                [form for form in _gate_forms(fixed) if form], kept
            ):
                continue
            problems.append(
                f"trang {page_no}: dòng không có trong provision/node, nhật ký "
                f"hay errata — {normalized!r}"
            )
    return problems
