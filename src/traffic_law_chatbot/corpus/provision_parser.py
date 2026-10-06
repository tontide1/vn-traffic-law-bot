"""Phần nhận dạng provision dùng chung cho parser HTML (ticket 02) và PDF
(ticket 03): nhận dạng dòng text theo prefix Chương/Mục/Điều/Khoản/Điểm,
dựng ID theo ADR-0012 (số hiệu văn bản + Điều › Khoản › Điểm, giữ ký hiệu
gốc; Chương và Mục không vào ID), kiểm ID trùng và thứ tự điểm.

Parser phải KHÔNG âm thầm sinh ID trùng (ADR-0012): phát hiện ID trùng hoặc
ký hiệu điểm sai thứ tự thì raise ValueError. Errata đã kiểm chứng nằm ở
`_ERRATA` (sửa đầu đoạn) và `_ERRATA_SUBSTR` (sửa giữa đoạn) — manifest mục 7–9.
Ngoại lệ: văn bản gốc đánh số trùng (đã đối chiếu bản chính thống, `_DUP_NUMBERING`)
thì lần xuất hiện thứ hai trở đi thêm hậu tố "#n" thay vì raise.

Ranh giới văn bản (ticket 05):
- đoạn sau chỉ thị "… như sau:" tới chỉ thị sửa đổi / Điều / Chương / Mục kế tiếp
  là trích dẫn nội dung bị sửa đổi, không phải provision của chính văn bản sửa
  đổi → gắn vào provision đang mở dưới dạng kind="content", không sinh ID;
- từ tiêu đề "PHỤ LỤC" (phụ lục, mẫu biểu, kể cả tiêu đề OCR hỏng không dấu
  như "PlltJ LUC I") hay bìa QCVN ban hành kèm theo Thông tư trở đi, và bảng
  chữ ký/nơi nhận là kind="annex", không sinh provision và cắt khỏi Điều cuối.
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
# Tiêu đề Phụ lục đúng chính tả, đứng riêng một dòng ("PHỤ LỤC I", "Phụ lục III").
# KHÔNG khớp tiêu đề Chương "PHỤ LỤC, BIỂU MẪU, …" hay câu dẫn "… bằng Phụ lục II…".
_ANNEX_RE = re.compile(r"^PHỤ\s+LỤC(?:\s+[IVXLCĐ0-9]+)?\s*$", re.I)
# Bản OCR không dấu của tiêu đề ("PHU LUC I"; 36-2024-TT-BYT trang 6 gõ
# "PlltJ LUC I"). Parser PDF gộp dòng theo lề và với 36-BYT lề bị nhận nhầm
# thành cột bảng nên tiêu đề nằm giữa đoạn → tìm trong đoạn. Chỉ dạng KHÔNG DẤU
# đi lối này (câu dẫn "… tại Phụ lục XIII Nghị định này" còn dấu nên không lọt).
_ANNEX_OCR_RE = re.compile(r"P\w{1,6}\s+LUC(?:\s+[IVXLCĐ0-9]+)?", re.I)
# Bìa Quy chuẩn ban hành kèm theo Thông tư ("QCVN 41:2024/BGTVT" — 51/2024/TT-BGTVT;
# parser PDF tách đoạn riêng theo mốc này): QCVN đánh số lại Điều 1..n nên từ đây
# trở đi là annex, nếu không sẽ trùng ID "Điều1" với Thông tư ban hành.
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

# Văn bản gốc đánh số trùng khoản/điểm (không phải lỗi parser): đã đối chiếu Công
# báo số 911 + 912 ngày 17-7-2025 — 09/2025/TT-BXD Điều 2 in "5." hai lần và
# Điều 16 in "11." hai lần. ID giữ ký hiệu gốc theo ADR-0012, lần xuất hiện thứ
# hai trở đi thêm hậu tố "#n"; văn bản khác vẫn raise khi ID trùng.
_DUP_NUMBERING: frozenset[str] = frozenset({"09/2025/TT-BXD"})


def classify_text_blocks(blocks: Iterable[tuple[str, str]], doc_id: str) -> list[dict]:
    """Nhận danh sách khối text theo thứ tự tài liệu, trả về danh sách provision.

    blocks: cặp (kind, text) — kind là "text", "table" hoặc "content" (đoạn
    parser HTML đánh dấu là nội dung, vd class `prov-content` của vbpl). Mỗi
    block sinh đúng một node, cùng thứ tự (parser PDF dựa vào đây để gắn
    footnote). node kind="annex" (từ tiêu đề Phụ lục trở đi) cũng giữ đúng một
    node mỗi block.

    Schema (mỗi phần tử):
      id      — "số hiệu:ĐiềuN.Khoảnn.Điểmx"
                (ADR-0012); chỉ article/clause/item mới có id
      kind    — chapter | section | article | clause | item
                | table | content | preamble | annex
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

    blocks = list(blocks)
    texts = [_apply_errata(text) for _, text in blocks]
    # Nội dung văn bản bị sửa đổi (ticket 05): chỉ thị sửa đổi kết thúc bằng
    # "… như sau:" mở vùng trích dẫn, kéo dài tới chỉ thị sửa đổi kế tiếp hoặc
    # tiêu đề Điều/Chương/Mục kế tiếp. Đoạn trong vùng không sinh provision.
    # Đoạn vbpl đánh dấu `prov-content` cũng vậy (markup không phủ đủ mọi file).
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
    for i, (kind, _raw_text) in enumerate(blocks):
        text = texts[i]
        if annex or _is_annex(text) or (kind == "table" and "Nơi nhận" in text):
            # Phụ lục / mẫu biểu / bảng chữ ký–nơi nhận: node riêng, không sinh
            # provision và không dính vào Điều cuối.
            annex = True
            cur_article = None
            cur_clause = None
            out.append(
                {"kind": "annex", "address": None, "parent": None, "text": text}
            )
            continue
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

        if quoted[i]:
            # Nội dung văn bản bị sửa đổi (trích dẫn trong chỉ thị sửa đổi): gắn
            # vào provision đang mở, không sinh ID.
            owner = cur_clause or cur_article
            out.append(
                {
                    "kind": "content",
                    "address": owner["address"] if owner else None,
                    "parent": owner["id"] if owner else None,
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
