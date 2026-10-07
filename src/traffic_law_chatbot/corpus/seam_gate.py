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

Cả hai hàm là hàm thuần trên dữ liệu đã đo, nên kiểm được trên máy Ubuntu bằng fixture;
phần chạy trên file PDF thật vẫn thuộc máy Arch (xem `## Comments` ticket 17).
"""

import re
from collections.abc import Iterable, Sequence

__all__ = ["html_tail_cut_violations", "pdf_page_violations"]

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
