"""Parser PDF có text layer (VBHN/Công báo) → provision.

Chiến lược (ticket 03): trích từng dòng text kèm font size + vị trí bằng
pdfminer.six (MIT, thuần Python, không cần torch/OCR), gộp dòng thành đoạn, rồi
nạp vào `provision_parser.classify_text_blocks` dùng chung với parser HTML.

Đặc thù PDF:
- Gộp dòng: dòng đầu đoạn thụt vào so với lề trái (hoặc căn giữa); dòng nối tiếp
  sát lề. Không dựa vào "2." / "a)" đầu dòng vì dòng xuống hàng có thể trùng.
- PDF VBHN để trống ô số hiệu (manifest lưu ý 1) → doc_id truyền vào, KHÔNG đoán
  từ text. VBHN định danh kèm ngày (ADR-0002/0012), dạng "55/VBHN-VPQH@2026-03-23".
- Footnote VBHN (font nhỏ hơn thân, nằm dưới dòng thân thấp nhất của trang) tách
  thành node kind="footnote", giữ lại vì là bằng chứng quan hệ sửa đổi. Footnote
  gắn với provision chứa số chỉ (chữ số nhỏ dính vào thân, vd "đường bộ1."); số
  chỉ bị bỏ khỏi text thân. Footnote đánh số liên tục 1, 2, 3… nên chữ số nhỏ chỉ
  là số chỉ khi đúng số kế tiếp; còn lại là chữ số mũ (vd "cm3") và được giữ.
- Nhiễu bỏ: header "CÔNG BÁO/Số …/Ngày …", khối "Người ký / Cơ quan / Thời gian
  ký", dòng chỉ có số trang, header quốc hiệu lặp từ trang 2.
- Trang trống hoặc lớp text hỏng (OCR không dấu) thì raise, trừ khi có errata
  trang trong `_PAGE_ERRATA`.
"""

import re
from collections import Counter
from pathlib import Path

from pdfminer.high_level import extract_pages
from pdfminer.layout import LTChar, LTTextContainer, LTTextLine

from traffic_law_chatbot.corpus.provision_parser import classify_text_blocks

__all__ = ["parse_vbhn_pdf"]

_CB_HEADER_RE = re.compile(r"^CÔNG BÁO\s*/\s*Số\b", re.I)
_CB_SIGNER_RE = re.compile(r"^(Người ký|Email|Cơ quan|Thời gian ký):", re.I)
_SMALL_DIGITS_RE = re.compile(r"\x00(\d+)\x01")  # chữ số nhỏ, đánh dấu ở _read_line
_VI_MARK_RE = re.compile(
    r"[ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]",
    re.I,
)
_INDENT = 10  # pt lệch khỏi lề trái để coi là dòng đầu đoạn
_MIN_VI_MARK_RATIO = 0.05  # dưới mức này coi lớp text là OCR không dấu

# Mẫu nhận đoạn cấu trúc (đồng bộ với provision_parser, KHÔNG sửa file đó ở
# ticket này): dòng mở đầu Chương/Mục/Điều/Khoản/Điểm luôn tách đoạn mới, kể cả
# khi thụt đầu dòng trùng lề đoạn trước (47-2024-TT-BGTVT, 36-2024-TT-BYT).
_HEAD_CHAPTER_RE = re.compile(r"^(?:Chương|CHƯƠNG)\s+(?:[IVXLC]+|\d+)(?=\s|$|[A-ZĐ])")
_HEAD_SECTION_RE = re.compile(r"^(?:Mục|MỤC)\s+\d+[a-z]?\b")
_HEAD_ARTICLE_RE = re.compile(r"^Điều\s+\d+[a-z]?\s*\.\s", re.I)
_HEAD_CLAUSE_RE = re.compile(r"^(\d+[a-z]?)\.\s")
_HEAD_ITEM_RE = re.compile(
    r"^([a-záàảãạăằẳẵặâầẩẫậéèẻẽẹêềểễệíìỉĩịóòỏõọôồổỗộơờởỡợúùủũụưừửữựýỳỷỹỵđ])\)\s",
    re.I,
)
# Bìa Quy chuẩn ("QCVN 41:2024/…", 51-2024-TT-BGTVT): mốc ranh giới ổn định cho
# hook annex phía provision_parser (ticket 05+), luôn tách đoạn riêng.
_HEAD_QCVN_RE = re.compile(r"^QCVN\s+\d+", re.I)
# Dòng chỉ gồm ô số của bảng ("4.", "a)" — 58-p1 p21): không phải tiêu đề
# khoản/điểm, luôn gộp vào đoạn đang mở kể cả khi thụt đầu dòng.
_NUM_FRAG_RE = re.compile(
    r"^(?:\d+[a-z]?\.|[a-záàảãạăằẳẵặâầẩẫậéèẻẽẹêềểễệíìỉĩịóòỏõọôồổỗộơờởỡợúùủũụưừửữựýỳỷỹỵđ]\))"
    r"(?:\s+(?:\d+[a-z]?\.|[a-záàảãạăằẳẵặâầẩẫậéèẻẽẹêềểễệíìỉĩịóòỏõọôồổỗộơờởỡợúùủũụưừửữựýỳỷỹỵđ]\)))*\s*$",
    re.I,
)
# Trang có lớp text hỏng, thay bằng các đoạn chép từ ảnh trang của chính PDF.
# 55-VBHN trang 74 (ảnh scan, OCR không dấu): khoản 4–7 Điều 89; khoản 4–6 đã
# đối chiếu khớp toàn văn Luật 36/2024 (06/10/2026). Khối chữ ký không chép.
#
# Quy ước errata trang (ticket 07, manifest lưu ý 10): danh sách rỗng [] là
# trang trắng/bỏ có chủ đích đã ghi nhận (trang đọc được = trang parse + trang
# trong errata); danh sách có nội dung là đoạn chép từ ảnh trang. doc_id part
# PDF Công báo nhiều part dùng hậu tố #pN (mỗi part đánh số trang riêng).
_PAGE_ERRATA: dict[str, dict[int, list[str]]] = {
    "55/VBHN-VPQH@2026-03-23": {
        74: [
            "4. Người học lái xe đã được đào tạo lái xe trước ngày Luật này có hiệu"
            " lực thi hành hoặc đang được đào tạo lái xe tại ngày Luật này có hiệu"
            " lực thi hành chưa được sát hạch, cấp giấy phép lái xe thì được sát"
            " hạch, cấp giấy phép lái xe theo hạng giấy phép lái xe đổi, cấp lại"
            " quy định tại khoản 3 Điều này.",
            "5. Chứng nhận đăng ký xe, biển số xe máy chuyên dùng cấp trước ngày"
            " Luật này có hiệu lực thi hành vẫn có giá trị sử dụng.",
            "6. Chứng nhận chất lượng an toàn kỹ thuật và bảo vệ môi trường được"
            " cấp trước ngày Luật này có hiệu lực thi hành thì có giá trị sử dụng"
            " đến hết thời hạn ghi trên giấy chứng nhận đó.",
            "7. Việc đấu giá biển số xe ô tô được thực hiện trước ngày Luật này có"
            " hiệu lực thi hành và đến ngày Luật này có hiệu lực thi hành đã được"
            " cấp văn bản xác nhận biển số xe ô tô trúng đấu giá thì tiếp tục thực"
            " hiện theo Nghị quyết số 73/2022/QH15 của Quốc hội về thí điểm đấu giá"
            " biển số xe ô tô; trường hợp chưa được cấp xác nhận biển số xe ô tô"
            " trúng đấu giá thì tiếp tục thực hiện theo Nghị quyết số 73/2022/QH15"
            " của Quốc hội về thí điểm đấu giá biển số xe ô tô và quy định tại điểm"
            " d khoản 1 Điều 38 của Luật này.",
        ],
    },
    # 49/VBHN-VPQH p66 (ảnh scan, OCR không dấu): Điều 86 + khối chữ ký gõ lại
    # từ ảnh trang; khoản 1–2 đối chiếu khớp nguyên văn Điều 86 Luật 35/2024
    # (07/10/2026; ngày 17 đọc từ ảnh trang). Khối Nơi nhận không chép.
    "49/VBHN-VPQH@2026-03-17": {
        66: [
            "Điều 86. Quy định chuyển tiếp",
            "1. Đối với dự án đường cao tốc đã được quyết định chủ trương đầu tư"
            " trước ngày Luật này có hiệu lực thi hành mà chưa đáp ứng đầy đủ các"
            " yêu cầu tại Luật này thì được tiếp tục đầu tư theo quyết định chủ"
            " trương đầu tư được cấp có thẩm quyền phê duyệt.",
            "2. Đối với đường cao tốc đưa vào khai thác trước ngày Luật này có"
            " hiệu lực thi hành mà chưa đáp ứng quy định tại khoản 1 Điều 45,"
            " khoản 2 Điều 47 của Luật này và các tuyến đường cao tốc quy định"
            " tại khoản 1 Điều này thì lộ trình đầu tư xây dựng đáp ứng quy định"
            " của Luật này thực hiện theo quy định của Chính phủ.",
            "VĂN PHÒNG QUỐC HỘI",
            "Số: 49/VBHN-VPQH",
            "XÁC THỰC VĂN BẢN HỢP NHẤT",
            "Hà Nội, ngày 17 tháng 3 năm 2026",
            "CHỦ NHIỆM",
            "Lê Quang Mạnh",
        ],
    },
    # Trang trắng cuối part đã ghi nhận (0 dòng text, kèm dòng "(Xem tiếp Công
    # báo số …)" ở trang trước): bỏ qua, không mất trang.
    "47/2024/TT-BGTVT": {
        95: [],
    },
    "51/2024/TT-BGTVT#p1": {
        95: [],
    },
    "51/2024/TT-BGTVT#p2": {
        95: [],
    },
    "51/2024/TT-BGTVT#p3": {
        95: [],
    },
    "51/2024/TT-BGTVT#p4": {
        95: [],
    },
    # Trang trắng cuối part (0 dòng text) của hai văn bản HTML cũng có PDF Công báo
    # đối chiếu (ticket 13): 13/2025/TT-BCA p1 95 trang, 12/2025/TT-BCA p1 78 trang.
    "13/2025/TT-BCA#p1": {
        95: [],
    },
    "12/2025/TT-BCA#p1": {
        78: [],
    },
    # 65-VBHN p109 (kẹp giữa 2 mẫu biểu Phụ lục): chỉ có số trang.
    "65/2026/VBHN-BXD@2026-08-27": {
        109: [],
    },
    # 58-VBHN-BXD p2: p27–28 mẫu GMS tiếng Anh (vi_ratio ~0) BỎ có chủ đích
    # (chỉ dùng bản tiếng Việt của mẫu); p30–31 chỉ có số trang.
    "58/VBHN-BXD@2026-07-02#p2": {
        27: [],
        28: [],
        30: [],
        31: [],
    },
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _plain(text: str) -> str:
    return _norm(_SMALL_DIGITS_RE.sub(r"\1", text))


def _read_line(line: LTTextLine) -> tuple[float, str] | None:
    """(font size phổ biến, text) của một dòng; chữ số nhỏ hơn 0.75 × size
    (số chỉ footnote hoặc chữ số mũ) được bọc \\x00…\\x01 để xử lý sau."""
    chars = [c for c in line if isinstance(c, LTChar)]
    if not chars:
        return None
    size = Counter(round(c.size, 1) for c in chars).most_common(1)[0][0]
    parts = []
    for c in line:
        text = c.get_text()
        if isinstance(c, LTChar) and c.size < 0.75 * size and text.isdigit():
            text = f"\x00{text}\x01"
        parts.append(text)
    return size, _norm("".join(parts).replace("\x01\x00", ""))


def _pages(path: str | Path) -> list[tuple[float, list[tuple]]]:
    """Mỗi trang: (chiều cao, [(x0, y0, y1, size, text), …]).

    Dòng được sắp theo **thứ tự đọc** (trên→dưới, trái→phải), không theo thứ tự
    container của pdfminer: hai thứ tự này khác nhau trên 577/1504 trang của 17
    part (trang Công báo) và lệch thứ tự làm tiêu đề Chương/Mục đứng *trước*
    dòng "Chương …"/"Mục …" nên bị gộp vào đoạn trước rồi mất (ticket 17).
    """
    pages = []
    for layout in extract_pages(path):
        rows = []
        for element in layout:
            if not isinstance(element, LTTextContainer):
                continue
            for line in element:
                if not isinstance(line, LTTextLine):
                    continue
                read = _read_line(line)
                if read and read[1]:
                    rows.append((line.x0, line.y0, line.y1, *read))
        rows.sort(key=lambda row: (-row[2], row[0]))
        pages.append((layout.height, rows))
    return pages


def _noise_pattern(
    page_no: int, height: float, y0: float, y1: float, text: str
) -> str | None:
    """Mẫu nào khớp (tên mẫu, để ghi nhật ký) hay `None` nếu dòng không phải nhiễu.

    Cùng luật với `_is_noise`, tách ra để nhật ký làm sạch (ADR-0017) ghi được **mẫu
    đã khớp** chứ không chỉ nói "đã bỏ".
    """
    near_edge = height - y1 < 60 or y0 < 40
    if text.isdigit() and near_edge:
        return "pdf:so-trang"
    if page_no > 1 and near_edge and text.startswith(("CỘNG HÒA XÃ HỘI", "Độc lập")):
        return "pdf:tieu-de-trang"
    if _CB_HEADER_RE.match(text):
        return "pdf:header-cong-bao"
    if _CB_SIGNER_RE.match(text):
        return "pdf:nguoi-ky-cong-bao"
    return None


def _is_noise(page_no: int, height: float, y0: float, y1: float, text: str) -> bool:
    near_edge = height - y1 < 60 or y0 < 40
    if text.isdigit() and near_edge:  # số trang
        return True
    if page_no > 1 and near_edge and text.startswith(("CỘNG HÒA XÃ HỘI", "Độc lập")):
        return True
    return bool(_CB_HEADER_RE.match(text) or _CB_SIGNER_RE.match(text))


def parse_vbhn_pdf(
    path: str | Path,
    doc_id: str,
    expected_pages: int | None = None,
    log: list[dict] | None = None,
) -> list[dict]:
    """Parser PDF: trả về danh sách provision (schema xem `provision_parser`)
    cộng các node kind="footnote".

    doc_id bắt buộc (PDF VBHN để trống ô số hiệu — manifest lưu ý 1).
    expected_pages: kiểm không mất trang (55-VBHN có lỗi flate stream).
    log: nhật ký làm sạch, xem `classify_text_blocks` (ADR-0017).
    """
    pages = _pages(path)
    if expected_pages is not None and len(pages) != expected_pages:
        raise ValueError(
            f"Mất trang? PDF có {len(pages)} trang, kỳ vọng {expected_pages}"
        )
    rows_all = [r for _, rows in pages for r in rows]
    if not rows_all:
        raise ValueError(
            "PDF không có lớp text nào (bản scan?): cần OCR/vision hoặc errata trang"
        )
    body_size = Counter(r[3] for r in rows_all).most_common(1)[0][0]
    margin = Counter(round(r[0]) for r in rows_all if r[3] == body_size)
    margin = margin.most_common(1)[0][0]
    page_errata = _PAGE_ERRATA.get(doc_id, {})

    paragraphs: list[list] = []  # [text, markers]
    footnotes: list[list] = []  # [số, text]
    bad_pages: list[int] = []
    next_marker = next_footnote = 1

    def _is_head(text: str) -> bool:
        return bool(
            _HEAD_CHAPTER_RE.match(text)
            or _HEAD_SECTION_RE.match(text)
            or _HEAD_ARTICLE_RE.match(text)
            or _HEAD_CLAUSE_RE.match(text)
            or _HEAD_ITEM_RE.match(text)
            or _HEAD_QCVN_RE.match(text)
        )

    def take_markers(text: str) -> tuple[str, list[int]]:
        nonlocal next_marker
        found = []

        def repl(m: re.Match) -> str:
            nonlocal next_marker
            if int(m.group(1)) != next_marker:
                return m.group(1)  # chữ số mũ, giữ trong thân
            found.append(next_marker)
            next_marker += 1
            return ""

        return _norm(_SMALL_DIGITS_RE.sub(repl, text)), found

    for page_no, (height, rows) in enumerate(pages, start=1):
        if page_no in page_errata:
            if log is not None:
                log.append(
                    {
                        "doc_id": doc_id,
                        "pattern": "pdf:errata-trang",
                        "text": "\n".join(page_errata[page_no]),
                        "block_index": None,
                        "position": f"page {page_no}",
                        "action": "errata",
                    }
                )
            paragraphs += [[text, []] for text in page_errata[page_no]]
            continue
        letters = sum(ch.isalpha() for r in rows for ch in r[4])
        marks = sum(len(_VI_MARK_RE.findall(r[4])) for r in rows)
        if not letters or marks / letters < _MIN_VI_MARK_RATIO:
            bad_pages.append(page_no)
            continue
        floor = min((r[1] for r in rows if r[3] >= body_size - 0.5), default=0)
        for x0, y0, y1, size, raw in rows:
            noise = _noise_pattern(page_no, height, y0, y1, _plain(raw))
            if noise is not None:
                if log is not None:
                    log.append(
                        {
                            "doc_id": doc_id,
                            "pattern": noise,
                            "text": _plain(raw),
                            "block_index": None,
                            "position": f"page {page_no} margin"
                            if (height - y1 < 60 or y0 < 40)
                            else f"page {page_no} body",
                            "action": "drop",
                        }
                    )
                continue
            if size < body_size - 0.5 and y1 <= floor + 2:  # vùng footnote
                lead = re.match(r"\x00(\d+)\x01\s*", raw)
                if lead and int(lead.group(1)) == next_footnote:
                    text = _plain(raw[lead.end() :])
                    footnotes.append([next_footnote, f"{next_footnote} {text}"])
                    next_footnote += 1
                elif footnotes:  # dòng nối tiếp, kể cả footnote tràn sang trang sau
                    footnotes[-1][1] += " " + _plain(raw)
                else:
                    footnotes.append([None, _plain(raw)])
                continue
            text, markers = take_markers(raw)
            head = _is_head(text)
            if not paragraphs or (
                not _NUM_FRAG_RE.match(text) and (x0 - margin > _INDENT or head)
            ):
                paragraphs.append([text, list(markers)])
            else:
                paragraphs[-1][0] += " " + text
                paragraphs[-1][1] += markers
    if bad_pages:
        raise ValueError(
            f"Trang trống hoặc lớp text hỏng (OCR không dấu): {bad_pages} — "
            "cần errata trang trong _PAGE_ERRATA"
        )

    owners: list[dict | None] = []
    provisions = classify_text_blocks(
        [("text", p[0]) for p in paragraphs], doc_id, log, owners
    )
    owner = {
        m: node
        for p, node in zip(paragraphs, owners)
        for m in p[1]
        if node is not None
    }
    for num, text in footnotes:
        node = owner.get(num)
        provisions.append(
            {
                "kind": "footnote",
                "address": node["address"] if node else None,
                "parent": (node.get("id") or node["parent"]) if node else None,
                "text": text,
            }
        )
    return provisions
