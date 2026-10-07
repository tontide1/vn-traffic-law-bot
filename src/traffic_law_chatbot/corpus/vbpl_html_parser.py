"""Parser HTML toàn văn vbpl.vn → provision (cây Chương › Mục › Điều › Khoản › Điểm).

Chiến lược (ticket 02): chạy regex trên các đoạn <p> theo thứ tự DOM; class
`prov-*` chỉ dùng để đối chiếu, riêng `prov-content` được truyền xuống
`provision_parser` dưới dạng kind="content" (nội dung văn bản bị sửa đổi,
ticket 05) — nhiều file markup yếu nên không dựa hết vào class. Bảng <table>
giữ nguyên dạng text (kind="table").

Phần nhận dạng provision nằm ở `provision_parser` (dùng chung với parser PDF,
ticket 03); ID theo ADR-0012.

Đặc thù HTML do LibreOffice chuyển từ .doc (đơn vị 15, ticket 06):
- không có `ld+json` → `parse_vbpl_html` nhận `doc_id` tường minh (VBHN định
  danh kèm ngày theo ADR-0002);
- footnote nằm trong các `<div id="sdfootnoteN">` ở cuối file: phải tách khỏi
  thân trước khi phân provision (text footnote trích Điều/Khoản của văn bản sửa
  đổi nên sinh ID trùng, ADR-0012) và giữ thành node kind="footnote" như parser
  PDF; số chỉ footnote dính trong thân ("…bưu chính15;") bị bỏ khỏi text thân
  và dùng để gắn footnote với provision chứa nó;
- khối chữ ký / nơi nhận ở cuối văn bản là một <table>, không thuộc Điều cuối.
"""

import html as html_mod
import re
from collections.abc import Iterator

from traffic_law_chatbot.corpus.provision_parser import (
    _DOC_NUM_RE,
    classify_text_blocks,
)

__all__ = ["parse_document_id", "parse_vbpl_html"]

_BLOCK_RE = re.compile(r"(<p\b[^>]*>(.*?)</p>)|(<table\b.*?</table>)", re.S)
_TABLE_RE = re.compile(r"<table\b.*?</table>", re.S)
_FOOTNOTE_DIV_RE = re.compile(r'<div id="sdfootnote(\d+)"\s*>')
_FOOTNOTE_ANCHOR_RE = re.compile(r'<a class="sdfootnoteanc"[^>]*>.*?</a>', re.S)
# Đoạn vbpl đánh dấu là nội dung văn bản bị sửa đổi (không phải provision).
_PROV_CONTENT_RE = re.compile(r'class="[^"]*\bprov-content\b')
_WHITESPACE_RE = re.compile(r"[ \t\r\n\f\v]+")


def _strip_tags(fragment: str) -> str:
    """Bỏ tag, giải entity, gộp khoảng trắng.

    Xuống dòng trong HTML LibreOffice là ngắt dòng cứng của Word, không phải
    ranh giới đoạn → gộp lại. `\\xa0` giữ nguyên (không thuộc lớp `[ \\t\\r\\n]`).
    """
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return _WHITESPACE_RE.sub(" ", html_mod.unescape(fragment)).strip()


def _walk_blocks(html: str) -> Iterator[tuple[str, str, list[int]]]:
    """Duyệt DOM theo thứ tự, yield ("text"|"content"|"table", text, số chỉ footnote).

    "content" = đoạn mang class `prov-content` của vbpl: nội dung văn bản bị sửa
    đổi trích trong chỉ thị sửa đổi, không phải provision (ticket 05).
    Chữ số của anchor footnote trong thân bị bỏ khỏi text (như parser PDF bỏ số
    chỉ) vì có thể đứng ngay sau ký hiệu điểm ("c)12") làm sai `_ITEM_RE`.
    """
    for match in _BLOCK_RE.finditer(html):
        if match.group(2) is None:
            yield "table", _strip_tags(match.group(3)), []
            continue
        markers: list[int] = []

        def take(m: re.Match, markers: list[int] = markers) -> str:
            digits = re.search(r"\d+", m.group(0))
            if digits:
                markers.append(int(digits.group(0)))
            return ""

        text = _strip_tags(_FOOTNOTE_ANCHOR_RE.sub(take, match.group(2)))
        if text:
            kind = "content" if _PROV_CONTENT_RE.search(match.group(1)) else "text"
            yield kind, text, markers


def _legal_body(html: str) -> str:
    """Cắt template/noise của portal: thân văn bản bắt đầu từ header
    'CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM' (có trong mọi văn bản). Phần trước
    đó (modal cookie, nav,iloader script) bị bỏ.
    Nếu không thấy header thì dùng nguyên html (đã thêm 1 lần scan fallback)."""
    idx = html.find("CỘNG HÒA")
    return html[idx:] if idx != -1 else html


def _split_footnotes(html: str) -> tuple[str, list[tuple[int, str]]]:
    """Tách footnote LibreOffice khỏi thân văn bản → (thân, [(số, text)])."""
    divs = list(_FOOTNOTE_DIV_RE.finditer(html))
    if not divs:
        return html, []
    notes = []
    for i, div in enumerate(divs):
        end = divs[i + 1].start() if i + 1 < len(divs) else len(html)
        # text trong div bắt đầu bằng ký hiệu số (anchor sdfootnotesym)
        text = re.sub(r"^\d+\s*", "", _strip_tags(html[div.end() : end]))
        notes.append((int(div.group(1)), text))
    return html[: divs[0].start()], notes


def _cut_signature(html: str) -> str:
    """Cắt khối chữ ký / nơi nhận ở cuối văn bản (bảng <table>, không phải
    provision của Điều cuối)."""
    cut = None
    for match in _TABLE_RE.finditer(html):
        if "Nơi nhận" in _strip_tags(match.group(0)):
            cut = match.start()
    return html[:cut] if cut is not None else html


def parse_document_id(html: str) -> str:
    """Suy ra số hiệu văn bản từ metadata ld+json (ADR-0012: ID theo số hiệu)."""
    match = re.search(r'"legislationIdentifier"\s*:\s*"([^"]+)"', html)
    if match:
        return match.group(1)
    m = _DOC_NUM_RE.search(html)
    if not m:
        raise ValueError("Không suy ra được số hiệu văn bản từ HTML")
    return f"{m.group(1)}/{m.group(2)}/{m.group(3)}"


def parse_vbpl_html(
    html: str,
    doc_id: str | None = None,
    log: list[dict] | None = None,
    owners: list[dict | None] | None = None,
) -> list[dict]:
    """Parser HTML: trả về danh sách provision (schema xem `provision_parser`)
    cộng các node kind="footnote".

    doc_id bắt buộc với HTML không có metadata ld+json (LibreOffice, ticket 06);
    không truyền thì suy ra từ HTML như trước.
    log: nhật ký làm sạch, xem `classify_text_blocks` (ADR-0017).
    owners: block → node chứa đoạn, xem `classify_text_blocks`.
    """
    body, notes = _split_footnotes(_legal_body(html))
    blocks = list(_walk_blocks(_cut_signature(body)))
    if doc_id is None:
        doc_id = parse_document_id(html)
    block_owners: list[dict | None] = owners if owners is not None else []
    provisions = classify_text_blocks(
        [(kind, text) for kind, text, _ in blocks], doc_id, log, block_owners
    )
    owner = {
        num: node
        for (_, _, markers), node in zip(blocks, block_owners)
        for num in markers
        if node is not None
    }
    for num, text in notes:
        node = owner.get(num)
        provisions.append(
            {
                "kind": "footnote",
                "address": node["address"] if node else None,
                "parent": (node.get("id") or node["parent"]) if node else None,
                "text": f"{num} {text}",
            }
        )
    return provisions
