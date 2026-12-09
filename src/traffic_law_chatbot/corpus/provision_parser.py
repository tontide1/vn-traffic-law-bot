"""Phần nhận dạng provision dùng chung cho parser HTML (ticket 02) và PDF
(ticket 03): nhận dạng dòng text theo prefix Chương/Mục/Điều/Khoản/Điểm,
dựng ID theo ADR-0012 (số hiệu văn bản + Điều › Khoản › Điểm, giữ ký hiệu"""

import re
from collections.abc import Iterable

# Pattern số hiệu văn bản: "168-2024-ND-CP", "37-2026-TT-BCA"
_DOC_NUM_RE = re.compile(r"(\d+)-(\d{4})-([A-Z]+)\b")
# Phân biệt hoa thường để 'chương trình…' đầu dòng không thành Chương.
_CHAPTER_RE = re.compile(r"^(?:Chương|CHƯƠNG)\s+(?:[IVXLC]+|\d+)(?=\s|$|[A-ZĐ])")
_SECTION_RE = re.compile(
    r"^(?:Mục|MỤC)\s+\d+[a-z]?(?:\.(?=\s|$))?(?![0-9a-zA-Z])"
)
# Dòng nguồn có thể dán liền tiêu đề hoặc dính dấu chấm sau số; dấu chấm thuộc địa chỉ,
# không lọt vào title.
_CHAPTER_HEAD_RE = re.compile(r"^(?:Chương|CHƯƠNG)\s+")
_SECTION_HEAD_RE = re.compile(r"^(?:Mục|MỤC)\s+(\d+[a-z]?)(?:\.(?=\s|$))?")
_ROMAN_RUN_RE = re.compile(r"[IVXLC]+")
_ROMAN_TABLE = (
    (1000, "M"),
    (900, "CM"),
    (500, "D"),
    (400, "CD"),
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)
_ARTICLE_RE = re.compile(r"^Điều\s+\d+[a-z]?\s*\.\s", re.I)
_ARTICLE_HEAD_RE = re.compile(r"^(Điều\s+\d+[a-z]?)", re.I)
_CLAUSE_RE = re.compile(r"^(\d+[a-z]?)\.\s")
_ITEM_RE = re.compile(
    r"^([a-záàảãạăằẳẵặâầẩẫậéèẻẽẹêềểễệíìỉĩịóòỏõọôồổỗộơờởỡợúùủũụưừửữựýỳỷỹỵđ])\)\s",
    re.I,
)
_ITEM_ORDER = "abcdđeghiklmnopqrstuvxy"  # thứ tự điểm trong một khoản
# Tiêu đề Phụ lục đúng chính tả, đứng riêng một dòng ("PHỤ LỤC I", "Phụ lục III").
# KHÔNG khớp tiêu đề Chương "PHỤ LỤC, BIỂU MẪU, …" hay câu dẫn "… bằng Phụ lục II…".
_ANNEX_RE = re.compile(r"^PHỤ\s+LỤC(?:\s+[IVXLCĐ0-9]+)?\s*$", re.I)
# Bản OCR không dấu của tiêu đề phụ lục (36-2024-TT-BYT); chỉ dạng không dấu đi lối này.
_ANNEX_OCR_RE = re.compile(r"P\w{1,6}\s+LUC(?:\s+[IVXLCĐ0-9]+)?", re.I)
# Bìa QCVN đánh số lại Điều 1..n: từ đây là annex để không trùng ID với thông tư ban
# hành.
_QCVN_RE = re.compile(r"^QCVN\s+\d+", re.I)


def _is_annex(text: str) -> bool:
    """Đoạn mở đầu Phụ lục (tiêu đề "PHỤ LỤC", bìa QCVN), kể cả tiêu đề OCR
    không dấu nằm giữa đoạn (lề bị nhận nhầm). Tiêu đề kiểu đó chỉ nhận khi sau
    nó là hết đoạn hay mở đầu dòng tiêu đề mới (chữ hoa) — "PHU LUC I ban hành…"
    không tính."""
    if _ANNEX_RE.match(text) or _QCVN_RE.match(text):
        return True
    match = _ANNEX_OCR_RE.search(text)
    if match is None:
        return False
    rest = text[match.end() :].lstrip(" \t(")
    return not rest or rest[0].isupper()


# Chỉ thị sửa đổi: đầu khoản/điểm + động từ sửa đổi; kết thúc bằng "… như sau:"
# thì mở vùng trích dẫn nội dung bị sửa đổi.
_AMEND_OPEN_RE = re.compile(r"như sau\s*:\s*$", re.I)
_DIRECTIVE_RE = re.compile(
    r"^(?:\d+[a-z]?\.|[a-zđ]\))\s*"
    r"(?:Sửa đổi|Bổ sung|Bãi bỏ|Thay thế|Bỏ\s|Điều chỉnh|Ban hành)",
    re.I,
)

# Lỗi ký hiệu điểm trong HTML vbpl đã đối chiếu bản chính thống (manifest mục 7).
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
    # Errata giữa đoạn đã đối chiếu VBHN (79/2024; manifest lưu ý 9, 14).
    "41/VBHN-BCA@2025-09-11": {
        "bưu chính công ích thì": "bưu chính thì",
        "1.Các trường hợp đóng lại số máy": "1. Các trường hợp đóng lại số máy",
    },
}

# Số khoản/điểm trùng có thật trong Công báo 911+912 (09/2025/TT-BXD): giữ ký hiệu gốc,
# hậu tố #n (ADR-0012).
_DUP_NUMBERING: frozenset[str] = frozenset({"09/2025/TT-BXD"})

# Nhiễu cuối trang vbpl.vn (ADR-0017): chỉ bỏ khi khớp nguyên văn, đúng thứ tự, ở cuối
# văn bản.
_NOISE_LINES: tuple[str, ...] = (
    "CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT",
    "Đơn vị chủ quản:",
    "Bộ Tư pháp",
)
_END_OF_DOC = "end_of_document"
_ACTION_DROP = "drop"
_ACTION_ANNEX = "annex"

# Khối chữ ký cuối văn bản là annex, không phải quy định; khớp nguyên văn ở block cuối
# (ticket 05).
_SIGNATURE_LINES: tuple[str, ...] = ("(Đã ký)", "(đã ký)")


def _signature_line(text: str) -> str | None:
    """Mẫu chữ ký khớp nguyên văn trong text của bảng (None nếu không mẫu nào)."""
    return next((line for line in _SIGNATURE_LINES if line in text), None)


def _apply_errata(text: str, doc_id: str) -> str:
    """Sửa các lỗi đã đối chiếu nguồn chính thống (`_ERRATA` sửa đầu đoạn,
    `_ERRATA_SUBSTR` sửa giữa đoạn). Đây là đường duy nhất được sửa chữ pháp lý."""
    for old, new in _ERRATA.get(doc_id, {}).items():
        if text.startswith(old):
            text = new + text[len(old) :]
            break
    for old, new in _ERRATA_SUBSTR.get(doc_id, {}).items():
        text = text.replace(old, new)
    return text


def _trailing_noise(blocks: list[tuple[str, str]], texts: list[str]) -> int:
    """Số block nhiễu ở cuối văn bản (0 nếu không khớp trọn chuỗi cho phép).

    Chỉ nhận khi chuỗi cuối văn bản khớp `_NOISE_LINES` theo đúng thứ tự, để
    một dòng chữ pháp lý tình cờ trùng một mẫu (vd "Bộ Tư pháp" trong danh sách
    "Nơi nhận") không bị bỏ."""
    found = 0
    for pattern in reversed(_NOISE_LINES):
        i = len(blocks) - 1 - found
        if i < 0 or blocks[i][0] != "text" or texts[i] != pattern:
            return 0
        found += 1
    return found


_STRUCT_RES = (_CHAPTER_RE, _SECTION_RE, _ARTICLE_RE, _CLAUSE_RE, _ITEM_RE)


def _roman_to_int(numeral: str) -> int:
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    for index, char in enumerate(numeral):
        value = values[char]
        if index + 1 < len(numeral) and values[numeral[index + 1]] > value:
            total -= value
        else:
            total += value
    return total


def _int_to_roman(number: int) -> str:
    if not 0 < number < 4000:
        raise ValueError(f"số Chương ngoài khoảng La Mã: {number}")
    out = []
    for value, symbol in _ROMAN_TABLE:
        while number >= value:
            out.append(symbol)
            number -= value
    return "".join(out)


def _is_roman(numeral: str) -> bool:
    return bool(numeral) and _int_to_roman(_roman_to_int(numeral)) == numeral


def _chapter_number(text: str, expected: str) -> tuple[str, int]:
    """Số Chương của dòng "Chương …" và vị trí kết thúc số trong dòng nguồn."""
    head = _CHAPTER_HEAD_RE.match(text)
    if head is None:
        raise ValueError(f"không phải dòng Chương: {text[:40]!r}")
    rest = text[head.end() :]
    if rest[:1].isdigit():
        digits = re.match(r"\d+", rest).group(0)
        return digits, head.end() + len(digits)
    run = _ROMAN_RUN_RE.match(rest)
    if run is None:
        raise ValueError(f"dòng Chương không có số: {text[:40]!r}")
    numeral = run.group(0)
    for length in range(len(numeral), 0, -1):
        if _is_roman(numeral[:length]):
            numeral = numeral[:length]
            break
    else:
        raise ValueError(f"số La Mã không hợp lệ ở dòng Chương: {text[:40]!r}")
    end = head.end() + len(numeral)
    after = rest[len(numeral) :]
    if not after or after[0].isspace():
        return numeral, end
    if numeral != expected:
        raise ValueError(
            f"không phân định được số Chương của {text[:60]!r}: dãy liên tục cần "
            f"{expected!r} nhưng tiêu đề dán liền bắt đầu bằng {numeral!r}"
        )
    return numeral, end


def _inside_item_run(
    i: int,
    blocks: list[tuple[str, str]],
    texts: list[str],
    quoted: list[bool],
) -> bool:
    """Đoạn không đánh số ở block `i` có nằm giữa các Điểm của cùng Khoản không.

    Nhìn trước tới provision cấu trúc kế tiếp, bỏ qua bảng và các đoạn không
    đánh số (một Điểm có thể bị nhiều đoạn không đánh số cắt thành nhóm): gặp
    Điểm trước khi gặp Khoản/Điều/Chương/Mục thì đoạn thuộc Điểm đứng trước."""
    for j in range(i + 1, len(blocks)):
        kind, text = blocks[j]
        if kind != "text" or quoted[j]:
            # Bảng/đoạn không đánh số: xem tiếp — một Điểm có thể bị nhiều đoạn cắt
            # thành nhóm.
            continue
        if _ITEM_RE.match(text):
            return True
        if _is_annex(text) or any(regex.match(text) for regex in _STRUCT_RES):
            return False
    return False


def _title_of_chapter(
    end: int,
    i: int,
    blocks: list[tuple[str, str]],
    texts: list[str],
    quoted: list[bool],
    consumed: dict[int, int],
) -> str:
    """Tiêu đề của node Chương/Mục ở block `i` (số đã lấy tới vị trí `end`)."""
    parts = []
    glued = texts[i][end:].strip()
    if glued:
        parts.append(glued)
    j = i + 1
    while j < len(blocks):
        line = texts[j]
        if (
            blocks[j][0] != "text"
            or quoted[j]
            or _is_annex(line)
            or any(regex.match(line) for regex in _STRUCT_RES)
            or not line.isupper()
        ):
            break
        parts.append(line)
        consumed[j] = i
        j += 1
    return " ".join(parts)


def classify_text_blocks(
    blocks: Iterable[tuple[str, str]],
    doc_id: str,
    log: list[dict] | None = None,
    owners: list[dict | None] | None = None,
) -> list[dict]:
    """Nhận danh sách khối text theo thứ tự tài liệu, trả về danh sách provision.
    (ADR-0012, ADR-0017)"""
    out: list[dict] = []
    seen: dict[str, str] = {}
    cur_article: dict | None = None
    cur_clause: dict | None = None
    last_letter = -1  # idx của điểm cuối trong khoản hiện tại (kiểm thứ tự)

    def _check_dup(pid: str, text: str) -> str:
        """Trả về ID dùng cho node: giữ nguyên, hoặc thêm hậu tố "#n" ở lần xuất
        hiện thứ hai trở đi với văn bản đã xác minh lỗi đánh số của bản gốc
        (`_DUP_NUMBERING`); trùng ngoài danh sách đó thì raise."""
        first = seen.get(pid)
        if first is None:
            seen[pid] = text
            return pid
        if doc_id not in _DUP_NUMBERING:
            raise ValueError(
                f"ID trùng: {pid} (lần đầu ở text: {first[:60]!r}; "
                f"lần sau: {text[:60]!r}) — văn bản cần errata hoặc xử lý ở P1"
            )
        n = 2
        while f"{pid}#{n}" in seen:
            n += 1
        pid = f"{pid}#{n}"
        seen[pid] = text
        return pid

    blocks = list(blocks)
    n_blocks = len(blocks)
    texts = [_apply_errata(text, doc_id) for _, text in blocks]
    # Số Chương mong đợi kế tiếp: dãy liên tục từ I (xem _chapter_number).
    next_chapter = "I"
    noise = _trailing_noise(blocks, texts)
    if noise:
        for i in range(len(blocks) - noise, len(blocks)):
            if log is not None:
                log.append(
                    {
                        "doc_id": doc_id,
                        "pattern": texts[i],
                        "text": blocks[i][1],
                        "block_index": i,
                        "position": _END_OF_DOC,
                        "action": _ACTION_DROP,
                    }
                )
        blocks = blocks[: len(blocks) - noise]
        texts = texts[: len(texts) - noise]
    # Vùng trích dẫn nội dung bị sửa đổi (ticket 05): không sinh provision.
    quoted: list[bool] = []
    open_quote = False
    for (kind, _), text in zip(blocks, texts):
        if kind != "text":
            quoted.append(kind == "content")
            continue
        if open_quote and (
            _DIRECTIVE_RE.match(text)
            or _ARTICLE_RE.match(text)
            or _CHAPTER_RE.match(text)
            or _SECTION_RE.match(text)
        ):
            open_quote = False
        quoted.append(open_quote)
        if (
            open_quote is False
            and _AMEND_OPEN_RE.search(text)
            and _DIRECTIVE_RE.match(text)
        ):
            open_quote = True

    annex = False
    consumed: dict[int, int] = {}
    cur_item: dict | None = None  # Điểm cuối của Khoản đang mở
    item_open = False  # Điểm cuối kết thúc bằng ":" → nhận đoạn nối phía sau

    def _paragraph_owner(i: int) -> dict | None:
        """Provision sâu nhất chứa đoạn không đánh số ở block `i` (ADR-0017).

        Giữa các Điểm thì thuộc Điểm đứng trước; sau Điểm cuối thì thuộc Điểm
        nếu đoạn trước (Điểm đó) kết thúc bằng ":", còn lại là đoạn kết của
        Khoản (hoặc Điều khi chưa có Khoản).
        """
        if cur_item is not None and (
            item_open or _inside_item_run(i, blocks, texts, quoted)
        ):
            return cur_item
        return cur_clause or cur_article

    for i, (kind, _raw_text) in enumerate(blocks):
        if i in consumed:
            continue
        text = texts[i]
        # Bảng chữ ký cuối văn bản: nhánh annex, chữ vẫn nguyên trong node.
        signature_line = (
            _signature_line(text)
            if not annex and kind == "table" and i == len(blocks) - 1
            else None
        )
        signature_block = signature_line is not None
        if (
            annex
            or _is_annex(text)
            or signature_block
            or (kind == "table" and "Nơi nhận" in text)
        ):
            if signature_block and log is not None:
                log.append(
                    {
                        "doc_id": doc_id,
                        "pattern": signature_line,
                        "text": text,
                        "block_index": i,
                        "position": _END_OF_DOC,
                        "action": _ACTION_ANNEX,
                    }
                )
            annex = True
            cur_article = None
            cur_clause = None
            cur_item = None
            item_open = False
            out.append(
                {"kind": "annex", "address": None, "parent": None, "text": text}
            )
            continue
        if kind == "table":
            # Bảng thuộc provision sâu nhất đang mở (ADR-0017): Điểm › Khoản › Điều.
            owner = cur_item or cur_clause or cur_article
            out.append(
                {
                    "kind": "table",
                    "address": owner["address"] if owner else None,
                    "parent": owner["id"] if owner else None,
                    "text": text,
                }
            )
            continue

        if quoted[i]:
            owner = _paragraph_owner(i)
            out.append(
                {
                    "kind": "content",
                    "address": owner["address"] if owner else None,
                    "parent": owner["id"] if owner else None,
                    "text": text,
                }
            )
            continue

        head = _CHAPTER_RE.match(text) or _SECTION_RE.match(text)
        if head:
            cur_article = None
            cur_clause = None
            cur_item = None
            item_open = False
            if _CHAPTER_RE.match(text):
                number, end = _chapter_number(text, next_chapter)
                address = f"Chương {number}"
                next_chapter = (
                    str(int(number) + 1)
                    if number.isdigit()
                    else _int_to_roman(_roman_to_int(number) + 1)
                )
                kind = "chapter"
            else:
                section = _SECTION_HEAD_RE.match(text)
                address = f"Mục {section.group(1)}"
                end = section.end()
                kind = "section"
            node = {
                "kind": kind,
                "address": address,
                "parent": None,
                "text": text,
            }
            title = _title_of_chapter(end, i, blocks, texts, quoted, consumed)
            if title:
                node["title"] = title
            out.append(node)
            continue
        if _ARTICLE_RE.match(text):
            address = re.sub(r"\s+", " ", _ARTICLE_HEAD_RE.match(text).group(1))
            pid = _check_dup(f"{doc_id}:{address.replace(' ', '')}", text)
            cur_article = {
                "id": pid,
                "kind": "article",
                "address": address,
                "parent": None,
                "text": text,
            }
            cur_clause = None
            last_letter = -1
            cur_item = None
            item_open = False
            out.append(cur_article)
            continue
        clause_match = _CLAUSE_RE.match(text)
        if clause_match and cur_article is not None:
            num = clause_match.group(1)
            address = f"Khoản {num}"
            pid = _check_dup(f"{cur_article['id']}.{address.replace(' ', '')}", text)
            cur_clause = {
                "id": pid,
                "kind": "clause",
                "address": address,
                "parent": cur_article["id"],
                "text": text,
            }
            last_letter = -1
            cur_item = None
            item_open = False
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
            pid = _check_dup(f"{parent['id']}.{address.replace(' ', '')}", text)
            cur_item = {
                "id": pid,
                "kind": "item",
                "address": address,
                "parent": parent["id"],
                "text": text,
            }
            item_open = text.rstrip().endswith(":")
            out.append(cur_item)
            continue
        # Đoạn không đánh số: thuộc Khoản đang mở; chưa có khoản thì là lead-in của
        # Điều.
        owner = _paragraph_owner(i)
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

    if owners is not None:
        owners.clear()
        owners.extend([None] * n_blocks)
        nodes = iter(out)
        for i in range(len(blocks)):
            if i not in consumed:
                owners[i] = next(nodes)
        assert next(nodes, None) is None
        for i, head in consumed.items():
            owners[i] = owners[head]
    return out
