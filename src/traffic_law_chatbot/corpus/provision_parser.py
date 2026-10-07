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
_SECTION_RE = re.compile(
    r"^(?:Mục|MỤC)\s+\d+[a-z]?(?:\.(?=\s|$))?(?![0-9a-zA-Z])"
)
# Đầu dòng Chương/Mục và phần số tách riêng để lấy được địa chỉ sạch: dòng nguồn
# có thể dán liền tiêu đề ("Chương INHỮNG QUY ĐỊNH CHUNG", "Mục 1\xa0VI PHẠM…")
# hoặc có dấu chấm sau số ("Mục 1. YÊU CẦU CHUNG" — Công báo PDF 29/58/65): dấu
# chấm thuộc địa chỉ, không được lọt vào `title`.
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
    #
    # HTML do LibreOffice chuyển mất dấu cách ở số khoản Điều 31: "1.Các trường
    # hợp đóng lại số máy…" — 79/2024/TT-BCA (văn bản gốc mà VBHN hợp nhất) viết
    # đúng "1. Các trường hợp đóng lại số máy…" nên thiếu dấu cách ở đây là lỗi
    # chuyển đổi; chỉ thêm một dấu cách, không đổi chữ luật (manifest lưu ý 14).
    "41/VBHN-BCA@2025-09-11": {
        "bưu chính công ích thì": "bưu chính thì",
        "1.Các trường hợp đóng lại số máy": "1. Các trường hợp đóng lại số máy",
    },
}

# Văn bản gốc đánh số trùng khoản/điểm (không phải lỗi parser): đã đối chiếu Công
# báo số 911 + 912 ngày 17-7-2025 — 09/2025/TT-BXD Điều 2 in "5." hai lần và
# Điều 16 in "11." hai lần. ID giữ ký hiệu gốc theo ADR-0012, lần xuất hiện thứ
# hai trở đi thêm hậu tố "#n"; văn bản khác vẫn raise khi ID trùng.
_DUP_NUMBERING: frozenset[str] = frozenset({"09/2025/TT-BXD"})

# Danh sách nhiễu cho phép (ADR-0017): footer của portal vbpl.vn bị nhúng vào
# cuối trang nên dính vào provision cuối của 12 file HTML. Chỉ bỏ khi các dòng
# này khớp NGUYÊN VĂN, đúng thứ tự và đứng ở cuối văn bản; mọi lần bỏ ghi vào
# nhật ký làm sạch. KHÔNG dùng regex quét text phẳng (đã khớp nhầm điều khoản
# thật, xem `_apply_errata`/ADR-0017).
_NOISE_LINES: tuple[str, ...] = (
    "CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT",
    "Đơn vị chủ quản:",
    "Bộ Tư pháp",
)
_END_OF_DOC = "end_of_document"
_ACTION_DROP = "drop"
_ACTION_ANNEX = "annex"

# Khối chữ ký cuối văn bản: bảng ở block cuối cùng có một trong các dòng "(Đã ký)"
# (36/2024/TT-BGTVT, 72/2024/TT-BCA) hay "(đã ký)" (336/2025/NĐ-CP) là khối chữ ký,
# không phải quy định → node annex như bảng "Nơi nhận" (ticket 05). Khớp nguyên văn
# một mẫu trong danh sách cho phép, chỉ ở block cuối, không quét text phẳng.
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


# Một dòng mở đầu provision khác thì dứt vùng tiêu đề Chương/Mục.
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
    """Số Chương của dòng "Chương …" và vị trí kết thúc số trong dòng nguồn.

    Dòng rời ("Chương III", "Chương I QUY ĐỊNH CHUNG") lấy số ngay sau chữ
    Chương. Dòng dán liền tiêu đề ("Chương INHỮNG QUY ĐỊNH CHUNG",
    "Chương IIITHẨM QUYỀN, THỦ TỤC XỬ PHẠT" — 336/2025/NĐ-CP) phải giải theo
    **dãy liên tục**: số kế tiếp bằng số Chương trước cộng một, Chương đầu là I;
    số dán liền lấy tiền tố La Mã dài nhất còn hợp lệ ("IIIC" → "III", "IC" →
    "I", vì "IC" không phải số La Mã hợp lệ) rồi bắt buộc khớp số mong đợi.
    Không đủ căn cứ thì raise thay vì đoán.
    """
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
            # Bảng và đoạn không đánh số (kể cả đoạn trích văn bản bị sửa đổi):
            # xem tiếp, một Điểm có thể bị nhiều đoạn cắt thành nhóm.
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
    """Tiêu đề của node Chương/Mục ở block `i` (số đã lấy tới vị trí `end`).

    Tiêu đề hoặc dán liền vào dòng Chương/Mục ("Chương INHỮNG QUY ĐỊNH CHUNG",
    158/336) hoặc là các dòng ngay sau đó. Chỉ gom dòng tiêu đề (có chữ cái viết
    hoa, không mở đầu provision khác) và dừng ở dòng có chữ thường hay dòng chỉ
    gồm số/ký hiệu (`"123".isupper()` là False) — dòng "Căn cứ …" của preamble
    thật không bị nuốt. Các block đã gom được ghi vào `consumed` (block → block
    của node Chương/Mục) để không sinh node `preamble`."""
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

    blocks: cặp (kind, text) — kind là "text", "table" hoặc "content" (đoạn
    parser HTML đánh dấu là nội dung, vd class `prov-content` của vbpl). Mỗi
    block sinh đúng một node, cùng thứ tự (parser PDF dựa vào đây để gắn
    footnote). node kind="annex" (từ tiêu đề Phụ lục trở đi) cũng giữ đúng một
    node mỗi block.

    log: nhật ký làm sạch (ADR-0017) — nếu truyền vào, mỗi dòng nhiễu bị bỏ
    được ghi thêm một mục {"doc_id", "pattern", "text", "block_index",
    "position", "action"} (`action` = "drop" khi bị bỏ, "annex" khi chuyển
    thành node `annex` như bảng chữ ký cuối văn bản) để cổng "danh sách cho
    phép" đối chiếu được.

    owners: nếu truyền vào, được ghi lại để `owners[i]` là node chứa đoạn của
    block i (None với block nhiễu bị bỏ ở cuối văn bản). Dùng để gắn footnote
    theo số chỉ nằm trong thân, vì tiêu đề Chương/Mục gộp block nên blocks và
    node không còn tương ứng 1:1.

    Schema (mỗi phần tử):
      id      — "số hiệu:ĐiềuN.Khoảnn.Điểmx"
                (ADR-0012); chỉ article/clause/item mới có id
      kind    — chapter | section | article | clause | item
                | table | content | preamble | annex
      address — địa chỉ pháp lý của node ("Điều 5", "Khoản 2", "Điểm đ");
                chapter/section không ID
      parent  — id của provision sâu nhất chứa node (ADR-0017): với
                article/clause/item là provision cha; với content/table là
                Điểm, Khoản hay Điều đang mở sâu nhất; None nếu
                chapter/section/preamble
      text    — nguyên văn đoạn text (bảng giữ nguyên dạng text)
      title   — riêng chapter/section: tiêu đề Chương/Mục; **không có key** nếu
                văn bản không có dòng tiêu đề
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

    blocks = list(blocks)
    n_blocks = len(blocks)
    texts = [_apply_errata(text, doc_id) for _, text in blocks]
    # Số Chương mong đợi của dòng kế tiếp: dãy liên tục bắt đầu từ I (để giải dòng
    # Chương dán liền tiêu đề; xem `_chapter_number`).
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
            # Block là dòng tiêu đề Chương/Mục đã gắn vào node Chương/Mục.
            continue
        text = texts[i]
        # Bảng chữ ký ở block cuối văn bản (sau provision cuối) không phải quy
        # định: cùng nhánh annex với bảng "Nơi nhận", chữ vẫn nguyên trong node.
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
            # Phụ lục / mẫu biểu / bảng chữ ký–nơi nhận: node riêng, không sinh
            # provision và không dính vào Điều cuối.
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
            # Bảng giữ nguyên dạng text, thuộc provision sâu nhất đang mở
            # (ADR-0017): Điểm › Khoản › Điều.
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

        # Đoạn không đánh số (kể cả đoạn trích nội dung văn bản bị sửa đổi)
        # thuộc provision sâu nhất đang chứa nó.
        if quoted[i]:
            # Nội dung văn bản bị sửa đổi (trích dẫn trong chỉ thị sửa đổi): gắn
            # vào provision đang mở, không sinh ID.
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
        # Đoạn không đánh số không nằm trong nhóm Điểm: thuộc Khoản đang mở
        # (đoạn tiếp của khoản, câu kết sau các điểm); chưa có khoản thì là
        # lead-in của Điều; ngoài Điều là preamble.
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
        # Mỗi block (trừ block tiêu đề đã gộp và block nhiễu ở cuối) sinh đúng
        # một node theo thứ tự, nên ánh xạ được dựng bằng cách duyệt song song.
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
