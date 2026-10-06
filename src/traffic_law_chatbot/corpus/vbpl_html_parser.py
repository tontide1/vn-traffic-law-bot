"""Parser HTML toàn văn vbpl.vn → provision (cây Chương › Mục › Điều › Khoản › Điểm).

Chiến lược (ticket 02): chạy regex trên các đoạn <p> theo thứ tự DOM, phân loại
bằng prefix text; class `prov-*` trong HTML chỉ dùng để đối chiếu (nhiều file
markup yếu, không có prov-*). Bảng <table> giữ nguyên dạng text (kind="table").

Provision ID suy ra tất định từ địa chỉ pháp lý (ADR-0012): số hiệu văn bản +
Điều › Khoản › Điểm, giữ nguyên ký hiệu gốc ("Điều 5a", "điểm đ"). Chương và
Mục không vào ID vì số Điều duy nhất trong một văn bản.

HTML của vbpl có lỗi gõ ký tự (đ/d, e/c — errata ở manifest mục 7): parser
phải KHÔNG âm thầm sinh ID trùng — phát hiện ID trùng hoặc ký hiệu điểm sai
thứ tự thì raise ValueError. Errata đã kiểm chứng nằm ở `_ERRATA`.
"""

import html as html_mod
import re
from collections.abc import Iterator

__all__ = ["parse_document_id", "parse_vbpl_html"]

# Pattern số hiệu văn bản: "168-2024-ND-CP", "37-2026-TT-BCA"
_DOC_NUM_RE = re.compile(r"(\d+)-(\d{4})-([A-Z]+)\b")
_CHAPTER_RE = re.compile(r"^Chương\s+\S+\b", re.I)
_SECTION_RE = re.compile(r"^Mục\s+\d+[a-z]?\b", re.I)
_ARTICLE_RE = re.compile(r"^Điều\s+\d+[a-z]?\s*\.\s", re.I)
_CLAUSE_RE = re.compile(r"^(\d+[a-z]?)\.\s")
_ITEM_RE = re.compile(
    r"^([a-záàảãạăằẳẵặâầẩẫậéèẻẽẹêềểễệíìỉĩịóòỏõọôồổỗộơờởỡợúùủũụưừửữựýỳỷỹỵđ])\)\s",
    re.I,
)
_ITEM_ORDER = "abcdđeghiklmnopqrstuvxy"  # thứ tự điểm trong một khoản

# Lỗi gõ ký hiệu điểm trong HTML vbpl, đã đối chiếu bản chính thống (manifest mục 7).
# Khoá theo số hiệu văn bản; mỗi cặp là (đầu đoạn sai, đầu đoạn đúng).
_ERRATA: dict[str, dict[str, str]] = {
    "168/2024/NĐ-CP": {
        "đ) Điều khiển xe gắn biển số không đúng với chứng nhận": (
            "d) Điều khiển xe gắn biển số không đúng với chứng nhận"
        ),
        "đ) Sử dụng thiết bị, dụng cụ không đảm bảo": (
            "d) Sử dụng thiết bị, dụng cụ không đảm bảo"
        ),
        "c) Lưu trữ hồ sơ, tài liệu, dữ liệu chứng nhận": (
            "e) Lưu trữ hồ sơ, tài liệu, dữ liệu chứng nhận"
        ),
    },
}


def _strip_tags(fragment: str) -> str:
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return html_mod.unescape(fragment).strip()


def _walk_blocks(html: str) -> Iterator[tuple[str, str]]:
    """Duyệt DOM theo thứ tự, yield ("p"|"table", text)."""
    pattern = re.compile(r"(<p\b[^>]*>(.*?)</p>)|(<table\b.*?</table>)", re.S)
    for match in pattern.finditer(html):
        if match.group(2) is not None:
            text = _strip_tags(match.group(2))
            if text:
                yield "p", text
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
    """Parser chính: trả về danh sách provision dạng dict.

    Schema (mỗi phần tử):
      id      — "số hiệu:ĐiềuN.Khoảnn.Điểmx"
                (ADR-0012); chỉ article/clause/item mới có id
      kind    — chapter | section | article | clause | item
                | table | content | preamble
      address — địa chỉ pháp lý của node ("Điều 5", "Khoản 2", "Điểm đ");
                chapter/section không ID
      parent  — id của node cha (article/clause/item);
                None nếu chapter/section/preamble
      text    — nguyên văn đoạn text (bảng giữ nguyên dạng text)
    """
    doc_id = parse_document_id(html)
    out: list[dict] = []
    seen: dict[str, str] = {}
    cur_article: dict | None = None
    cur_clause: dict | None = None
    last_letter: int = -1  # idx của điểm cuối trong khoản hiện tại (kiểm thứ tự)

    def _check_dup(pid: str, text: str) -> None:
        first = seen.get(pid)
        if first is not None:
            raise ValueError(
                f"ID trùng: {pid} (lần đầu ở text: {first[:60]!r}; "
                f"lần sau: {text[:60]!r}) — văn bản cần errata hoặc xử lý ở P1"
            )
        seen[pid] = text

    errata = _ERRATA.get(doc_id, {})

    def _apply_errata(text: str) -> str:
        for old, new in errata.items():
            if text.startswith(old):
                return new + text[len(old) :]
        return text

    for kind, raw_text in _walk_blocks(_legal_body(html)):
        text = _apply_errata(raw_text)
        if kind == "table":
            # Bảng giữ nguyên dạng text, gắn vào Điều hiện tại (nếu có)
            out.append(
                {
                    "kind": "table",
                    "address": cur_article["address"] if cur_article else None,
                    "parent": cur_article["id"] if cur_article else None,
                    "text": text,
                }
            )
            continue

        if _CHAPTER_RE.match(text):
            cur_article = None
            cur_clause = None
            out.append(
                {"kind": "chapter", "address": text, "parent": None, "text": text}
            )
            continue
        if _SECTION_RE.match(text):
            cur_article = None
            cur_clause = None
            out.append(
                {"kind": "section", "address": text, "parent": None, "text": text}
            )
            continue
        if _ARTICLE_RE.match(text):
            m = re.match(r"^(Điều\s+\d+[a-z]?)", text, re.I)
            address = re.sub(r"\s+", " ", m.group(1))
            pid = f"{doc_id}:{address.replace(' ', '')}"
            cur_article = {
                "id": pid,
                "kind": "article",
                "address": address,
                "parent": None,
                "text": text,
            }
            cur_clause = None
            last_letter = -1
            _check_dup(pid, text)
            out.append(cur_article)
            continue
        clause_match = _CLAUSE_RE.match(text)
        if clause_match and cur_article is not None:
            num = clause_match.group(1)
            address = f"Khoản {num}"
            pid = f"{cur_article['id']}.{address.replace(' ', '')}"
            cur_clause = {
                "id": pid,
                "kind": "clause",
                "address": address,
                "parent": cur_article["id"],
                "text": text,
            }
            last_letter = -1
            _check_dup(pid, text)
            out.append(cur_clause)
            continue
        item_match = _ITEM_RE.match(text)
        if item_match and (cur_clause is not None or cur_article is not None):
            letter = item_match.group(1)
            idx = _ITEM_ORDER.find(letter)
            if 0 <= idx < last_letter:
                raise ValueError(
                    f"Điểm sai thứ tự: {letter}) sau điểm "
                    f"{_ITEM_ORDER[last_letter]}) "
                    f"— văn bản cần errata hoặc xử lý ở P1"
                )
            last_letter = idx
            address = f"Điểm {letter}"
            parent = cur_clause if cur_clause is not None else cur_article
            pid = f"{parent['id']}.{address.replace(' ', '')}"
            _check_dup(pid, text)
            out.append(
                {
                    "id": pid,
                    "kind": "item",
                    "address": address,
                    "parent": parent["id"],
                    "text": text,
                }
            )
            continue
        # Đoạn không đánh số — lead-in của Điều hiện tại (nếu có), ngược lại preamble
        if cur_article is not None:
            out.append(
                {
                    "kind": "content",
                    "address": cur_article["address"],
                    "parent": cur_article["id"],
                    "text": text,
                }
            )
            continue
        out.append({"kind": "preamble", "address": None, "parent": None, "text": text})
    return out
