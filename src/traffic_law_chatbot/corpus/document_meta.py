"""Trích metadata tất định của một văn bản nguồn: tiêu đề, ngày ban hành, ngày hiệu lực.

Hai chỗ dùng: (a) sinh một lần `docs/corpus/units.toml` rồi người duy trì tay;
(b) test đối chiếu registry với chính văn bản nguồn (ticket 11) — nên dữ liệu
người khai không lệch khỏi nguồn mà không ai biết.

Không phải bộ làm sạch: module này không sửa chữ nào trong corpus.
"""

import re
from datetime import date

from traffic_law_chatbot.corpus.vbpl_html_parser import _legal_body, _strip_tags

__all__ = [
    "chapter_number",
    "effective_candidates",
    "effective_candidates_in_text",
    "effective_date",
    "effective_date_in_text",
    "issued_date",
    "issued_date_in_text",
    "title_of_document",
]

# Dòng loại văn bản trong phần đầu; tiêu đề có thể dán liền sau dòng này
# ("NGHỊ ĐỊNHQuy định…") hoặc ở các dòng kế tiếp cho tới mốc dừng.
_TYPE_KEYWORDS = ("NGHỊ ĐỊNH", "NGHỊ QUYẾT", "THÔNG TƯ", "LUẬT", "QUYẾT ĐỊNH")
_STOP_PREFIXES = ("Căn cứ", "Theo đề nghị", "Chính phủ ban hành", "Bộ trưởng", "Số:")
_TRAILING = re.compile(r"[\s_\-–—‾]+$")
_HEADER_DATE = re.compile(
    r"Hà Nội,\s*ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})"
)
_EFFECTIVE = re.compile(
    r"hiệu lực[^.]{0,140}?ngày\s*(\d{1,2})\s*(?:tháng\s*|[/-])\s*(\d{1,2})\s*"
    r"(?:năm\s*|[/-])\s*(\d{4})"
)
_SIGNED_DATE = re.compile(r"kể từ ngày ký")
_CHAPTER = re.compile(r"^\s*(?:CHƯƠNG|Chương)\s*([IVXL]+)", re.IGNORECASE)


def _normalize(text: str) -> str:
    return _TRAILING.sub("", re.sub(r"[\s\u00a0\u202f]+", " ", text)).strip()


def issued_date_in_text(text: str) -> date | None:
    """Ngày ban hành trong **text** của văn bản: dòng "Hà Nội, ngày X tháng Y năm Z".

    Bản cho nhánh PDF: chỉ cần trang đầu (`pdftotext -f 1 -l 1`) là đủ.
    """
    match = _HEADER_DATE.search(text)
    if match is None:
        return None
    day, month, year = (int(part) for part in match.groups())
    return date(year, month, day)


def issued_date(html: str) -> date | None:
    """Ngày ban hành đọc từ dòng "Hà Nội, ngày X tháng Y năm Z" của chính văn bản."""
    return issued_date_in_text(_strip_tags(_legal_body(html)))


def effective_candidates_in_text(text: str, issued: date | None) -> list[date]:
    """Mọi ngày trong câu "… có hiệu lực … ngày …" của một đoạn text.

    Bản cho nhánh PDF dùng trên text trang đầu: VBHN ghi ngày hiệu lực của văn bản
    gốc ngay ở khối lịch sử hợp nhất; văn bản thường ghi ngày hiệu lực ở Điều hiệu
    lực (không có ở trang đầu ⇒ danh sách rỗng, chờ parse đủ trên Arch).
    """
    found: set[date] = set()
    signed = False
    # Chuẩn hoá về một dòng: câu "có hiệu lực kể từ ngày 01 tháng 01 năm 2025" có thể
    # bị ngắt dòng trong text layer của PDF.
    normalized = re.sub(r"[\s\u00a0\u202f]+", " ", text)
    for match in _EFFECTIVE.finditer(normalized):
        day, month, year = (int(part) for part in match.groups())
        found.add(date(year, month, day))
    signed = bool(_SIGNED_DATE.search(normalized))
    if signed and issued is not None:
        found.add(issued)
    return sorted(found)


def effective_date_in_text(
    text: str, issued: date | None, *, consolidated: bool
) -> date | None:
    """Ngày hiệu lực suy từ text (PDF trang đầu): VBHN lấy ngày sớm nhất (ngày hiệu lực
    của văn bản gốc), văn bản thường lấy ngày sớm nhất không sớm hơn ngày ban hành."""
    candidates = effective_candidates_in_text(text, issued)
    if consolidated:
        return candidates[0] if candidates else None
    later = [day for day in candidates if issued is None or day >= issued]
    return later[0] if later else None


def title_of_document(nodes: list[dict]) -> str | None:
    """Tiêu đề thật: sau dòng loại văn bản, dừng ở mốc "Căn cứ"/"Theo đề nghị".

    Trả `None` khi không nhận ra dòng loại văn bản (HTML do LibreOffice chuyển có
    "T HÔNG TƯ" — văn bản đó lấy tiêu đề của văn bản gốc).
    """
    preambles = [n["text"] for n in nodes if n["kind"] == "preamble"]
    start = None
    head = ""
    for index, text in enumerate(preambles):
        stripped = _normalize(text)
        for keyword in _TYPE_KEYWORDS:
            if stripped.startswith(keyword):
                start, head = index, stripped[len(keyword) :]
                break
        if start is not None:
            break
    if start is None:
        return None
    parts = [head] if head else []
    for text in preambles[start + 1 :]:
        stripped = _normalize(text)
        if stripped.startswith(_STOP_PREFIXES) or stripped.startswith(_TYPE_KEYWORDS):
            break
        parts.append(stripped)
    title = _normalize(" ".join(parts))
    return title or None


def _in_effect_article(node: dict, by_id: dict[str, dict]) -> bool:
    """Node có nằm trong Điều nói về hiệu lực/điều khoản thi hành của chính văn bản?

    Điều kiện này loại các câu "… có hiệu lực kể từ ngày ký" nằm rải trong thân văn
    bản (ví dụ điều khoản về quyết định công bố bến xe của 158/2024) — chúng không
    phải ngày hiệu lực của văn bản.
    """
    seen = 0
    current = node
    while current is not None and seen < 40:
        if current["kind"] == "article":
            head = current["text"].casefold()
            # "Hiệu lực thi hành", "Điều khoản thi hành", và cả tiêu đề thiếu chữ
            # của nguồn ("Điều 31. Hiệu thi hành" — 09/2025/TT-BXD).
            return "thi hành" in head and ("hiệu" in head or "khoản" in head)
        current = by_id.get(current.get("parent"))
        seen += 1
    return False


def effective_candidates(nodes: list[dict], issued: date | None) -> list[date]:
    """Mọi ngày xuất hiện trong câu "… có hiệu lực … ngày …" của Điều hiệu lực, cộng
    ngày ban hành khi Điều đó nói "kể từ ngày ký". Sắp xếp tăng dần, đã bỏ trùng."""
    found: set[date] = set()
    signed = False
    by_id = {node["id"]: node for node in nodes if node.get("id")}
    for node in nodes:
        if not _in_effect_article(node, by_id):
            continue
        text = node["text"]
        if "hiệu lực" not in text.casefold():
            continue
        for match in _EFFECTIVE.finditer(text):
            day, month, year = (int(part) for part in match.groups())
            found.add(date(year, month, day))
        if _SIGNED_DATE.search(text):
            signed = True
    if signed and issued is not None:
        found.add(issued)
    return sorted(found)


def effective_date(
    nodes: list[dict], issued: date | None, *, consolidated: bool
) -> date | None:
    """Ngày hiệu lực suy ra từ nguồn.

    Văn bản thường: ngày hiệu lực sớm nhất không sớm hơn ngày ban hành. VBHN: ngày
    hiệu lực của văn bản gốc đã hợp nhất, tức ngày hiệu lực sớm nhất (có thể trước
    ngày ký VBHN — VBHN không phải văn bản pháp lý độc lập, ADR-0002).
    """
    candidates = effective_candidates(nodes, issued)
    if consolidated:
        return candidates[0] if candidates else None
    later = [d for d in candidates if issued is None or d >= issued]
    return later[0] if later else None


def chapter_number(text: str) -> str | None:
    """Số Chương từ dòng Chương, chịu được dòng dán liền tiêu đề ("Chương INHỮNG…")."""
    match = _CHAPTER.match(text)
    return match.group(1).upper() if match else None
