"""Đối chiếu hai nguồn độc lập của cùng một văn bản (cổng kiểm chứng ADR-0017 mục 3).

Với văn bản có **cả** HTML toàn văn vbpl **và** PDF Công báo/ký số (manifest), parse
hai nguồn bằng đúng parser đã làm sạch (`parse_vbpl_html`, `parse_vbhn_pdf`) rồi so
**từng provision theo ID**: provision chỉ có ở một nguồn (kèm lý do nếu chữ nằm ở
nguồn kia dưới dạng node khác — `prov-content`, `annex`, `preamble`), provision khác
nội dung sau chuẩn hoá khoảng trắng/dấu câu, và khác biệt **con số**.

Vì sao "cổng hạ" (coarse): parser PDF raise trên một số PDF thật — văn bản sửa đổi
nhiều văn bản (vùng trích `prov-content` chỉ HTML mới có class), biểu mẫu Phụ lục
chưa nhận được `annex`, lớp OCR hỏng. Khi parse provision không chạy hết, công cụ
hạ xuống so cấp văn bản (tập số Điều + **đa tập con số**) trên text thô đã lọc
nhiễu, ghi rõ lý do hạ và số trang/đoạn của từng con số lệch. Không tự sửa chữ
pháp lý (ADR-0017).

Nguồn file lấy từ registry (`docs/corpus/units.toml`) + quét thư mục `sources/`,
không hardcode đường dẫn.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from traffic_law_chatbot.corpus import registry
from traffic_law_chatbot.corpus.build import _pdf_page_count
from traffic_law_chatbot.corpus.vbpl_html_parser import (
    _cut_signature,
    _legal_body,
    _split_footnotes,
    _walk_blocks,
    parse_vbpl_html,
)
from traffic_law_chatbot.corpus.vbpl_pdf_parser import (
    _MIN_VI_MARK_RATIO,
    _PAGE_ERRATA,
    _VI_MARK_RE,
    _noise_pattern,
    _pages,
    _plain,
    parse_vbhn_pdf,
)

__all__ = [
    "CoarseDiff",
    "PartNodes",
    "PartsComparison",
    "ProvisionDiff",
    "SourcePair",
    "compare_coarse",
    "compare_parts",
    "compare_provisions",
    "discover_pairs",
    "html_units",
    "join_units",
    "normalize",
    "numeric_tokens",
    "parse_parts",
    "pdf_units",
    "slug",
]

_WHITESPACE_RE = re.compile(r"[\s\u00a0]+")
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
# Lớp text OCR/ABBYY của PDF Công báo chèn khoảng trắng giữa nhóm nghìn:
# "4.000. 000 đồng" (bản gốc "4.000.000 đồng"). Dính lại, nhưng chỉ khi nhóm sau
# đúng 3 chữ số và không nối tiếp: "1. 2" (số câu) không bị dính.
_SPLIT_NUMBER_RE = re.compile(r"(\d[.,]\d{3}[.,]|\d[.,])\s+(?=\d{3}(?!\d))")
# Nhãn Điều trong lớp text PDF có thể hỏng dấu ("Diều 45", "Điêu 13" — NĐ 168 OCR):
# cổng hạ đọc cả biến thể hỏng dấu, và báo số Điều nào nguồn PDF không đọc được.
_ARTICLE_RE = re.compile(r"\b(?:Điều|Điêu|Điếu|Điểu|Diều)\s+(\d+[a-z]?)\b")
_CONTEXT_LIMIT = 3


def normalize(text: str) -> str:
    """Chuẩn hoá so sánh: gộp khoảng trắng (kể cả \\xa0), thống nhất dấu câu,
    bỏ khoảng trắng thừa trước dấu câu và sau mở ngoặc.

    Không đổi chữ và không bỏ dấu tiếng Việt: "khoẻ"/"khỏe" là **khác biệt chữ**
    có thật giữa hai bản, công cụ phải báo chứ không che.
    """
    text = _WHITESPACE_RE.sub(" ", text)
    for bad, good in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'")):
        text = text.replace(bad, good)
    text = re.sub(r"\s+([,.;:!?)])", r"\1", text)
    text = re.sub(r"(\()\s+", r"\1", text)
    return text.strip()


def numeric_tokens(text: str) -> list[str]:
    """Mọi con số trong text, giữ dấu phân cách nghìn/thập phân ("1.000.000").

    Khoảng trắng giữa nhóm nghìn của lớp text PDF được gỡ trước khi đọc số
    (`_SPLIT_NUMBER_RE`): "4.000. 000" phải đếm là một số, không phải hai.
    """
    return _NUMBER_RE.findall(_SPLIT_NUMBER_RE.sub(r"\1", text))


def join_units(units: list[str]) -> str:
    """Nối các đơn vị text thành một khối để đếm số (một khoảng trắng, không dính).

    KHÔNG dính số cuối dòng với số đầu dòng sau: bảng nhiều cột cho mỗi ô một dòng
    ("0,25" rồi "0,110") nên dính lại thành "0,250,110" — số sai (72/2025/TT-BXD).
    """
    return " ".join(units)


def slug(number: str) -> str:
    """Số hiệu → tiền tố tên file trong `docs/corpus/sources/` ("168-2024-ND-CP")."""
    text = unicodedata.normalize("NFD", number).replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.replace("/", "-")


def html_units(html: str) -> list[str]:
    """Đoạn text thô của HTML vbpl (chưa phân provision): dùng cho cổng hạ."""
    body, _ = _split_footnotes(_legal_body(html))
    units: list[str] = []
    for _, text, _ in _walk_blocks(_cut_signature(body)):
        text = normalize(text)
        if text:
            units.append(text)
    return units


def pdf_units(path: str | Path, doc_id: str) -> tuple[list[tuple[int, str]], list[int]]:
    """Dòng text (kèm số trang) đã lọc nhiễu của PDF + số trang lớp text hỏng.

    Lọc theo đúng luật của parser (`_noise_pattern`, `_PAGE_ERRATA`), vì cổng hạ vẫn
    phải so trên text sạch đã ghi nhận, không so trên nhiễu trang Công báo. Giữ số
    trang để báo cáo ghi được tham chiếu trang cho mỗi khác biệt con số.
    """
    errata = _PAGE_ERRATA.get(doc_id, {})
    units: list[tuple[int, str]] = []
    bad_pages: list[int] = []
    for page_no, (height, rows) in enumerate(_pages(path), start=1):
        if page_no in errata:
            units.extend((page_no, _plain(t)) for t in errata[page_no] if _plain(t))
            continue
        letters = sum(ch.isalpha() for row in rows for ch in row[4])
        marks = sum(len(_VI_MARK_RE.findall(row[4])) for row in rows)
        if not letters or marks / letters < _MIN_VI_MARK_RATIO:
            bad_pages.append(page_no)
            continue
        for x0, y0, y1, _size, raw in rows:
            text = _plain(raw)
            if not text or _noise_pattern(page_no, height, y0, y1, text):
                continue
            units.append((page_no, text))
    return units, bad_pages


@dataclass(frozen=True)
class SourcePair:
    """Một văn bản có cả hai nguồn. `pdfs` là các part theo thứ tự (đã bỏ bản trùng)."""

    doc_id: str
    number: str
    html: Path
    pdfs: tuple[Path, ...]


def discover_pairs(
    documents: tuple[registry.Document, ...] | None = None,
    sources_dir: Path | None = None,
) -> list[SourcePair]:
    """Văn bản HTML trong registry có ít nhất một PDF cùng số hiệu trong `sources/`.

    Bản PDF trùng nội dung (Công báo và ký số của cùng văn bản) chỉ giữ một; nhiều
    part giữ theo thứ tự `...-pN.pdf` trùng với cách `build._parse` đánh hậu tố `#pN`.
    """
    docs = documents if documents is not None else registry.load_documents()
    directory = sources_dir if sources_dir is not None else registry.sources_dir()
    pairs = []
    for document in docs:
        if document.source is None or document.parser != "vbpl_html":
            continue
        candidates = sorted(directory.glob(f"{slug(document.number)}.*.pdf"))
        keep: list[Path] = []
        seen: set[str] = set()
        for path in candidates:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            keep.append(path)
        if keep:
            pairs.append(
                SourcePair(
                    document.doc_id, document.number, document.source, tuple(keep)
                )
            )
    return pairs


def _strip_part(doc_id: str) -> str:
    """Bỏ hậu tố part `#pN` khỏi ID để so hai nguồn trên cùng không gian tên."""
    return re.sub(r"#p\d+$", "", doc_id)


def _id_of(node: dict) -> str | None:
    pid = node.get("id")
    if not pid:
        return None
    prefix, _, address = pid.partition(":")
    return f"{_strip_part(prefix)}:{address}"


@dataclass
class ProvisionDiff:
    """Khác biệt mức provision giữa hai nguồn (ID đã bỏ hậu tố part)."""

    only_html: list[tuple[str, str]] = field(default_factory=list)
    only_pdf: list[tuple[str, str]] = field(default_factory=list)
    text_differs: list[tuple[str, str, str]] = field(default_factory=list)
    number_differs: list[tuple[str, list[str], list[str]]] = field(default_factory=list)
    # ID chỉ có một nguồn nhưng chữ nằm ở nguồn kia dưới dạng node không ID
    # (prov-content / annex / preamble) → khác biệt phân loại, không phải thiếu chữ.
    reclassified: list[tuple[str, str]] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not (
            self.only_html
            or self.only_pdf
            or self.text_differs
            or self.number_differs
        )


def _text_index(nodes: list[dict]) -> dict[str, str]:
    index: dict[str, str] = {}
    for node in nodes:
        key = normalize(node["text"])
        if key:
            index.setdefault(key, node["kind"])
    return index


def compare_provisions(html_nodes: list[dict], pdf_nodes: list[dict]) -> ProvisionDiff:
    """So từng provision theo ID; phân loại provision chỉ có ở một nguồn.

    Node không ID ở nguồn kia (`content` — vùng trích nội dung bị sửa đổi mà HTML
    đánh class `prov-content`, `annex`, `preamble`) được coi là **cùng chữ, khác
    phân loại**, không phải mất chữ.
    """
    html_by_id: dict[str, str] = {}
    for node in html_nodes:
        pid = _id_of(node)
        if pid:
            html_by_id[pid] = normalize(node["text"])
    pdf_by_id: dict[str, str] = {}
    for node in pdf_nodes:
        pid = _id_of(node)
        if pid:
            pdf_by_id[pid] = normalize(node["text"])
    html_text = _text_index(html_nodes)
    pdf_text = _text_index(pdf_nodes)

    diff = ProvisionDiff()
    for pid in sorted(set(pdf_by_id) - set(html_by_id)):
        text = pdf_by_id[pid]
        if text in html_text:
            diff.reclassified.append((pid, f"html:{html_text[text]}"))
        else:
            diff.only_pdf.append((pid, text))
    for pid in sorted(set(html_by_id) - set(pdf_by_id)):
        text = html_by_id[pid]
        if text in pdf_text:
            diff.reclassified.append((pid, f"pdf:{pdf_text[text]}"))
        else:
            diff.only_html.append((pid, text))
    for pid in sorted(set(html_by_id) & set(pdf_by_id)):
        left, right = html_by_id[pid], pdf_by_id[pid]
        if left != right:
            diff.text_differs.append((pid, left, right))
        left_numbers = Counter(numeric_tokens(left))
        right_numbers = Counter(numeric_tokens(right))
        if left_numbers != right_numbers:
            only_left = sorted((left_numbers - right_numbers).elements())
            only_right = sorted((right_numbers - left_numbers).elements())
            diff.number_differs.append((pid, only_left, only_right))
    return diff


@dataclass
class CoarseDiff:
    """Khác biệt mức văn bản khi parser không chạy hết: số Điều + đa tập con số."""

    articles_only_html: list[str] = field(default_factory=list)
    articles_only_pdf: list[str] = field(default_factory=list)
    numbers_only_html: list[tuple[str, int]] = field(default_factory=list)
    numbers_only_pdf: list[tuple[str, int]] = field(default_factory=list)
    # token → các lần xuất hiện (trang + đoạn) để giải thích khác biệt số
    contexts: dict[str, list[str]] = field(default_factory=dict)
    # con số chỉ có ở HTML mà nguồn PDF viết tách ký tự ("4 5" thay "45" — OCR):
    # token → dạng đã gặp trong PDF
    spaced_digits: dict[str, str] = field(default_factory=dict)
    numbers_common: int = 0
    numbers_html_total: int = 0
    bad_pages: list[int] = field(default_factory=list)
    empty_side: str | None = None  # "pdf": không có lớp text (scan)

    @property
    def empty(self) -> bool:
        return not (
            self.articles_only_html
            or self.articles_only_pdf
            or self.numbers_only_html
            or self.numbers_only_pdf
            or self.empty_side
        )


def _article_numbers(units: list[str]) -> set[str]:
    return {match.group(1) for match in _ARTICLE_RE.finditer(join_units(units))}


def compare_coarse(
    units_html: list[str],
    units_pdf: list[tuple[int, str]],
    bad_pages: list[int] | None = None,
) -> CoarseDiff:
    """So cấp văn bản: tập số Điều hai nguồn phải khớp, đa tập con số phải khớp.

    `units_pdf` là (số trang, dòng text); mỗi con số lệch được ghi kèm số trang và
    đoạn chứa nó để người đọc phân loại được lỗi lớp text / phụ lục / nhiễu đầu văn bản.
    """
    diff = CoarseDiff(bad_pages=list(bad_pages or ()))
    if not units_pdf:
        diff.empty_side = "pdf"
        return diff
    pdf_texts = [text for _, text in units_pdf]
    html_articles = _article_numbers(units_html)
    pdf_articles = _article_numbers(pdf_texts)
    diff.articles_only_html = sorted(html_articles - pdf_articles, key=_article_key)
    diff.articles_only_pdf = sorted(pdf_articles - html_articles, key=_article_key)
    html_numbers = Counter(numeric_tokens(join_units(units_html)))
    pdf_numbers = Counter(numeric_tokens(join_units(pdf_texts)))
    diff.numbers_common = sum((html_numbers & pdf_numbers).values())
    diff.numbers_html_total = sum(html_numbers.values())
    diff.numbers_only_html = sorted((html_numbers - pdf_numbers).items())
    diff.numbers_only_pdf = sorted((pdf_numbers - html_numbers).items())
    diff.contexts = _contexts(
        [(0, unit) for unit in units_html],
        [token for token, _ in diff.numbers_only_html],
    )
    diff.contexts.update(
        _contexts(units_pdf, [token for token, _ in diff.numbers_only_pdf])
    )
    diff.spaced_digits = _spaced_digits(
        units_pdf, [token for token, _ in diff.numbers_only_html]
    )
    return diff


def _spaced_digits(
    units: list[tuple[int, str]], tokens: list[str]
) -> dict[str, str]:
    """Con số chỉ có ở HTML mà lớp text PDF viết tách từng chữ số.

    Lớp OCR (ABBYY, PDF Bộ Công an của NĐ 168) tách rời ký tự ở một số dòng tiêu
    đề ("đ iề u 3 0", "0 1") nên "45" đọc thành "4 5". Ghi lại dạng đã gặp để người
    đọc biết chênh lệch này là lỗi lớp text, không phải hai bản khác số.
    """
    text = join_units([unit for _, unit in units])
    found: dict[str, str] = {}
    for token in tokens:
        if not token.isdigit() or len(token) < 2:
            continue
        match = re.search(r"\b" + r"\s+".join(token) + r"\b", text)
        if match:
            found[token] = match.group(0)
    return found


def _contexts(units: list[tuple[int, str]], tokens: list[str]) -> dict[str, list[str]]:
    """Các lần xuất hiện đầu của mỗi con số lệch, kèm số trang và đoạn chứa nó."""
    wanted = set(tokens)
    found: dict[str, list[str]] = {token: [] for token in wanted}
    for page_no, unit in units:
        for token in numeric_tokens(unit):
            if token in wanted and len(found[token]) < _CONTEXT_LIMIT:
                where = f"tr.{page_no} " if page_no else ""
                found[token].append(f"{where}{unit[:130]}")
        if all(len(rows) >= _CONTEXT_LIMIT for rows in found.values()):
            break
    return found


def _article_key(number: str) -> tuple[int, str]:
    digits = re.match(r"\d+", number)
    return (int(digits.group(0)) if digits else 0, number)


@dataclass
class PartNodes:
    """Kết quả parse một part PDF: node, hoặc lý do raise."""

    part_id: str
    nodes: list[dict] = field(default_factory=list)
    error: str | None = None


def parse_parts(pair: SourcePair) -> tuple[list[dict], list[PartNodes]]:
    """Parse HTML và **từng part** PDF bằng parser đã làm sạch.

    Part là đơn vị đối chiếu đúng: PDF Công báo nhiều part thường có part đầu là thân
    văn bản và part sau là Phụ lục/biểu mẫu (12/2025/TT-BCA: p1 thân, p2 phụ lục
    VIII). Gộp part trước khi so sẽ để ID biểu mẫu trùng với ID của thân.
    """
    html_nodes = parse_vbpl_html(pair.html.read_text(encoding="utf-8"), pair.doc_id)
    parts: list[PartNodes] = []
    for index, path in enumerate(pair.pdfs, start=1):
        part_id = f"{pair.doc_id}#p{index}" if len(pair.pdfs) > 1 else pair.doc_id
        try:
            nodes = parse_vbhn_pdf(
                path, part_id, expected_pages=_pdf_page_count(path)
            )
            parts.append(PartNodes(part_id, nodes))
        except (ValueError, IndexError) as error:
            parts.append(PartNodes(part_id, [], f"{path.name}: {error}"))
    return html_nodes, parts


@dataclass
class PartsComparison:
    """Đối chiếu HTML với từng part PDF (part thân = part khớp nhiều ID nhất)."""

    parts: list[tuple[str, ProvisionDiff | None, str | None]] = field(
        default_factory=list
    )
    primary: str | None = None
    # ID HTML không có ở **bất kỳ** part nào (thiếu thật, không phải do gộp part)
    only_html_union: list[tuple[str, str]] = field(default_factory=list)
    # ID chỉ có ở PDF, kèm part (biểu mẫu Phụ lục nằm ở part riêng)
    only_pdf_union: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def text_differs(self) -> list[tuple[str, str, str]]:
        return self._primary_diff().text_differs

    @property
    def number_differs(self) -> list[tuple[str, list[str], list[str]]]:
        return self._primary_diff().number_differs

    @property
    def reclassified(self) -> list[tuple[str, str]]:
        return self._primary_diff().reclassified

    def _primary_diff(self) -> ProvisionDiff:
        for part_id, diff, _ in self.parts:
            if part_id == self.primary and diff is not None:
                return diff
        return ProvisionDiff()


def compare_parts(html_nodes: list[dict], parts: list[PartNodes]) -> PartsComparison:
    """So HTML với từng part; chọn part thân và gom ID thiếu ở mọi part."""
    comparison = PartsComparison()
    html_text = {
        _id_of(node): normalize(node["text"])
        for node in html_nodes
        if _id_of(node)
    }
    html_ids = set(html_text)
    best = (-1, None)
    for part in parts:
        if part.error is not None:
            comparison.parts.append((part.part_id, None, part.error))
            continue
        diff = compare_provisions(html_nodes, part.nodes)
        shared = len(html_ids) - len(diff.only_html)
        if len(diff.only_html) < len(html_ids) and shared > best[0]:
            best = (shared, part.part_id)
        comparison.parts.append((part.part_id, diff, None))
        for pid, text in diff.only_pdf:
            comparison.only_pdf_union.append((pid, text, part.part_id))
    comparison.primary = best[1]
    comparison.only_html_union = sorted(
        ((pid, html_text[pid]) for pid in html_ids - _pdf_ids(parts)),
        key=lambda row: row[0],
    )
    return comparison


def _pdf_ids(parts: list[PartNodes]) -> set[str]:
    return {
        pid
        for part in parts
        for pid in (_id_of(node) for node in part.nodes)
        if pid
    }
