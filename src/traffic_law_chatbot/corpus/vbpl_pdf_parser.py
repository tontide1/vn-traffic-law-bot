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

# Trang có lớp text hỏng, thay bằng các đoạn chép từ ảnh trang của chính PDF.
# 55-VBHN trang 74 (ảnh scan, OCR không dấu): khoản 4–7 Điều 89; khoản 4–6 đã
# đối chiếu khớp toàn văn Luật 36/2024 (06/10/2026). Khối chữ ký không chép.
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
    """Mỗi trang: (chiều cao, [(x0, y0, y1, size, text), …])."""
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
        pages.append((layout.height, rows))
    return pages


def _is_noise(page_no: int, height: float, y0: float, y1: float, text: str) -> bool:
    near_edge = height - y1 < 60 or y0 < 40
    if text.isdigit() and near_edge:  # số trang
        return True
    if page_no > 1 and near_edge and text.startswith(("CỘNG HÒA XÃ HỘI", "Độc lập")):
        return True
    return bool(_CB_HEADER_RE.match(text) or _CB_SIGNER_RE.match(text))


def parse_vbhn_pdf(
    path: str | Path, doc_id: str, expected_pages: int | None = None
) -> list[dict]:
    """Parser PDF: trả về danh sách provision (schema xem `provision_parser`)
    cộng các node kind="footnote".

    doc_id bắt buộc (PDF VBHN để trống ô số hiệu — manifest lưu ý 1).
    expected_pages: kiểm không mất trang (55-VBHN có lỗi flate stream).
    """
    pages = _pages(path)
    if expected_pages is not None and len(pages) != expected_pages:
        raise ValueError(
            f"Mất trang? PDF có {len(pages)} trang, kỳ vọng {expected_pages}"
        )
    rows_all = [r for _, rows in pages for r in rows]
    body_size = Counter(r[3] for r in rows_all).most_common(1)[0][0]
    margin = Counter(round(r[0]) for r in rows_all if r[3] == body_size)
    margin = margin.most_common(1)[0][0]
    page_errata = _PAGE_ERRATA.get(doc_id, {})

    paragraphs: list[list] = []  # [text, markers]
    footnotes: list[list] = []  # [số, text]
    bad_pages: list[int] = []
    next_marker = next_footnote = 1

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
            paragraphs += [[text, []] for text in page_errata[page_no]]
            continue
        letters = sum(ch.isalpha() for r in rows for ch in r[4])
        marks = sum(len(_VI_MARK_RE.findall(r[4])) for r in rows)
        if not letters or marks / letters < _MIN_VI_MARK_RATIO:
            bad_pages.append(page_no)
            continue
        floor = min((r[1] for r in rows if r[3] >= body_size - 0.5), default=0)
        for x0, y0, y1, size, raw in rows:
            if _is_noise(page_no, height, y0, y1, _plain(raw)):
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
            if not paragraphs or x0 - margin > _INDENT:
                paragraphs.append([text, list(markers)])
            else:
                paragraphs[-1][0] += " " + text
                paragraphs[-1][1] += markers
    if bad_pages:
        raise ValueError(
            f"Trang trống hoặc lớp text hỏng (OCR không dấu): {bad_pages} — "
            "cần errata trang trong _PAGE_ERRATA"
        )

    provisions = classify_text_blocks([("text", p[0]) for p in paragraphs], doc_id)
    owner = {m: node for p, node in zip(paragraphs, provisions) for m in p[1]}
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
