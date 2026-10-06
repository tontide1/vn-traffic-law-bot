"""Parser HTML toàn văn vbpl.vn → provision (cây Chương › Mục › Điều › Khoản › Điểm).

Chiến lược (ticket 02): chạy regex trên các đoạn <p> theo thứ tự DOM; class
`prov-*` trong HTML chỉ dùng để đối chiếu (nhiều file markup yếu, không có
prov-*). Bảng <table> giữ nguyên dạng text (kind="table").

Phần nhận dạng provision nằm ở `provision_parser` (dùng chung với parser PDF,
ticket 03); ID theo ADR-0012.
"""

import html as html_mod
import re
from collections.abc import Iterator

from traffic_law_chatbot.corpus.provision_parser import (
    _DOC_NUM_RE,
    classify_text_blocks,
)

__all__ = ["parse_document_id", "parse_vbpl_html"]


def _strip_tags(fragment: str) -> str:
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return html_mod.unescape(fragment).strip()


def _walk_blocks(html: str) -> Iterator[tuple[str, str]]:
    """Duyệt DOM theo thứ tự, yield ("text"|"table", text)."""
    pattern = re.compile(r"(<p\b[^>]*>(.*?)</p>)|(<table\b.*?</table>)", re.S)
    for match in pattern.finditer(html):
        if match.group(2) is not None:
            text = _strip_tags(match.group(2))
            if text:
                yield "text", text
        else:
            yield "table", _strip_tags(match.group(3))


def _legal_body(html: str) -> str:
    """Cắt template/noise của portal: thân văn bản bắt đầu từ header
    'CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM' (có trong mọi văn bản). Phần trước
    đó (modal cookie, nav,iloader script) bị bỏ.
    Nếu không thấy header thì dùng nguyên html (đã thêm 1 lần scan fallback)."""
    idx = html.find("CỘNG HÒA")
    return html[idx:] if idx != -1 else html


def parse_document_id(html: str) -> str:
    """Suy ra số hiệu văn bản từ metadata ld+json (ADR-0012: ID theo số hiệu)."""
    match = re.search(r'"legislationIdentifier"\s*:\s*"([^"]+)"', html)
    if match:
        return match.group(1)
    m = _DOC_NUM_RE.search(html)
    if not m:
        raise ValueError("Không suy ra được số hiệu văn bản từ HTML")
    return f"{m.group(1)}/{m.group(2)}/{m.group(3)}"


def parse_vbpl_html(html: str) -> list[dict]:
    """Parser HTML: trả về danh sách provision (schema xem `provision_parser`)."""
    return classify_text_blocks(
        _walk_blocks(_legal_body(html)), parse_document_id(html)
    )
