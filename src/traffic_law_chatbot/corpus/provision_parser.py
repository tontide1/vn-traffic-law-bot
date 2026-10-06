"""Phần nhận dạng provision dùng chung cho parser HTML (ticket 02) và PDF
(ticket 03): nhận dạng dòng text theo prefix Chương/Mục/Điều/Khoản/Điểm,
dựng ID theo ADR-0012 (số hiệu văn bản + Điều › Khoản › Điểm, giữ ký hiệu
gốc; Chương và Mục không vào ID), kiểm ID trùng và thứ tự điểm.

Parser phải KHÔNG âm thầm sinh ID trùng (ADR-0012): phát hiện ID trùng hoặc
ký hiệu điểm sai thứ tự thì raise ValueError. Errata đã kiểm chứng nằm ở
`_ERRATA` (sửa đầu đoạn) và `_ERRATA_SUBSTR` (sửa giữa đoạn) — manifest mục 7–9.
"""

import re
from collections.abc import Iterable

# Pattern số hiệu văn bản: "168-2024-ND-CP", "37-2026-TT-BCA"
_DOC_NUM_RE = re.compile(r"(\d+)-(\d{4})-([A-Z]+)\b")
# Phân biệt hoa thường để "chương trình…" đầu dòng không thành Chương; vbpl có
# "CHƯƠNG I" và tên chương dính liền số ("Chương INHỮNG QUY ĐỊNH CHUNG").
_CHAPTER_RE = re.compile(r"^(?:Chương|CHƯƠNG)\s+(?:[IVXLC]+|\d+)(?=\s|$|[A-ZĐ])")
_SECTION_RE = re.compile(r"^(?:Mục|MỤC)\s+\d+[a-z]?\b")
_ARTICLE_RE = re.compile(r"^Điều\s+\d+[a-z]?\s*\.\s", re.I)
_ARTICLE_HEAD_RE = re.compile(r"^(Điều\s+\d+[a-z]?)", re.I)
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

# Errata sửa giữa đoạn: thay chuỗi con (không phải đầu đoạn như `_ERRATA`).
_ERRATA_SUBSTR: dict[str, dict[str, str]] = {
    # 13/2025 khoản 10 Điều 12 bỏ cụm từ "công ích" tại điểm c, điểm d khoản 2
    # Điều 17; 79/2024 có 2 lần ở điểm c + 1 lần ở điểm d, VBHN chỉ bỏ lần thứ
    # hai (manifest lưu ý 9). File HTML gốc giữ nguyên.
    "41/VBHN-BCA@2025-09-11": {
        "bưu chính công ích thì": "bưu chính thì",
    },
}


def classify_text_blocks(blocks: Iterable[tuple[str, str]], doc_id: str) -> list[dict]:
    """Nhận danh sách khối text theo thứ tự tài liệu, trả về danh sách provision.

    blocks: cặp (kind, text) — kind là "text" hoặc "table". Mỗi block sinh đúng
    một node, cùng thứ tự (parser PDF dựa vào đây để gắn footnote).

    Schema (mỗi phần tử):
      id      — "số hiệu:ĐiềuN.Khoảnn.Điểmx"
                (ADR-0012); chỉ article/clause/item mới có id
      kind    — chapter | section | article | clause | item
                | table | content | preamble
      address — địa chỉ pháp lý của node ("Điều 5", "Khoản 2", "Điểm đ");
                chapter/section không ID
      parent  — id của node cha (article/clause; content thuộc khoản đang mở);
                None nếu chapter/section/preamble
      text    — nguyên văn đoạn text (bảng giữ nguyên dạng text)
    """
    out: list[dict] = []
    seen: dict[str, str] = {}
    cur_article: dict | None = None
    cur_clause: dict | None = None
    last_letter = -1  # idx của điểm cuối trong khoản hiện tại (kiểm thứ tự)

    def _check_dup(pid: str, text: str) -> None:
        first = seen.get(pid)
        if first is not None:
            raise ValueError(
                f"ID trùng: {pid} (lần đầu ở text: {first[:60]!r}; "
                f"lần sau: {text[:60]!r}) — văn bản cần errata hoặc xử lý ở P1"
            )
        seen[pid] = text

    errata = _ERRATA.get(doc_id, {})
    errata_substr = _ERRATA_SUBSTR.get(doc_id, {})

    def _apply_errata(text: str) -> str:
        for old, new in errata.items():
            if text.startswith(old):
                text = new + text[len(old) :]
                break
        for old, new in errata_substr.items():
            text = text.replace(old, new)
        return text

    for kind, raw_text in blocks:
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
            address = re.sub(r"\s+", " ", _ARTICLE_HEAD_RE.match(text).group(1))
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
        # Đoạn không đánh số: thuộc khoản đang mở (đoạn tiếp của khoản, câu kết sau
        # các điểm); chưa có khoản thì là lead-in của Điều; ngoài Điều là preamble.
        owner = cur_clause or cur_article
        if owner is not None:
            out.append(
                {
                    "kind": "content",
                    "address": owner["address"],
                    "parent": owner["id"],
                    "text": text,
                }
            )
            continue
        out.append({"kind": "preamble", "address": None, "parent": None, "text": text})
    return out
