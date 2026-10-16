"""Kiểm tra trích dẫn tất định (ADR-0021 + addendum số 0 đứng đầu).

Câu trả lời là văn bản thường có dấu `[n]` (n = thứ tự chunk trong Bằng chứng, 1..N).
Với mỗi câu: mọi `[n]` phải nằm trong 1..N, và mọi con số pháp lý trong câu phải có
cặp (giá trị đã chuẩn hoá, đơn vị) trùng với một con số của chunk mà chính câu đó trích.

`normalize_number` và `extract_legal_numbers` là hàm công khai dùng chung với metric
"con số đúng" của RQ3 (ticket P4-06): không viết lại ở chỗ khác.

`passes_output_gate` là cổng đầu ra tất định của **lớp 3 phòng thủ injection**
(ADR-0025, addendum ADR-0021): câu trả lời phải có ít nhất một `[n]` hợp lệ, trừ khi
câu đầu tiên là một trong hai câu cố định `CAU_*` ở dưới.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

__all__ = [
    "CAU_CHUA_TIM_THAY",
    "CAU_CO_DINH",
    "CAU_KHONG_CO_CAN_CU",
    "CitationError",
    "CheckResult",
    "LegalNumber",
    "check_citations",
    "extract_legal_numbers",
    "has_valid_citation",
    "normalize_number",
    "passes_output_gate",
]

# Số: có dấu phân cách hàng nghìn kiểu Việt ("4.000.000"), hoặc số nguyên/thập phân.
# Thập phân kiểu Anh ("0.25") vẫn được bắt để nó trượt thay vì lọt kiểm.
# Lookbehind chặn bắt giữa chừng một số khác ("0.25" không cho ra "25").
_NUM = r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+(?![\d.,]\d)|\d+(?:[.,]\d+)?)"

# Đơn vị → nhãn đơn vị. Thứ tự quan trọng: cụm dài trước.
_UNITS: tuple[tuple[str, str], ...] = (
    (r"(?:triệu|nghìn|ngàn|tỷ)\s+đồng", "đồng*"),
    (r"(?:triệu|tỷ)", "đồng*"),
    (r"đồng", "đồng"),
    # "điểm" là đơn vị trừ điểm, trừ khi theo sau là ký hiệu Điểm ("5 điểm a").
    (r"điểm(?!\s+[a-zđ]\b)", "điểm"),
    (r"tháng", "tháng"),
    (r"ngày", "ngày"),
    # Viết tắt ánh xạ về **tên chuẩn** của đơn vị: số kèm đơn vị viết tắt vẫn phải
    # khớp giá trị trong chunk trích (ADR-0021), không được lọt kiểm.
    (r"km/h|km/giờ|km/g(?!\w)", "km/h"),
    (r"miligam/100\s+mililít\s+máu|mg/100\s*ml\s+máu", "miligam/100 mililít máu"),
    (
        r"miligam/1\s+lít\s+khí\s+thở|mg/(?:1\s*)?l(?:ít)?\s+khí\s+thở",
        "miligam/1 lít khí thở",
    ),
)
_UNIT_RE = "|".join(f"(?P<u{i}>{p})" for i, (p, _) in enumerate(_UNITS))
_NUMBER_RE = re.compile(rf"{_NUM}(?:\s*(?:{_UNIT_RE}))?", re.IGNORECASE)

# Khoảng số: số trần + "đến"/"-" + số có đơn vị ("từ 800.000 đến 1.000.000 đồng").
_RANGE_GAP = re.compile(
    r"\s*(?:đến|tới|-|–)\s*(?:dưới|trên|không quá)?\s*", re.IGNORECASE
)

# Ngày tháng không phải con số pháp lý, che trước khi bắt ("ngày 01 tháng 01").
_DATE_RE = re.compile(
    r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}(?:\s+năm\s+\d{4})?"
    r"|tháng\s+\d{1,2}\s+năm\s+\d{4}"
    r"|\d{1,2}/\d{1,2}/\d{4}",
    re.IGNORECASE,
)

_MARKER_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")

# Ranh giới câu: dấu kết câu (kèm các dấu trích dẫn ngay sau nó) rồi khoảng trắng.
_SENTENCE_END = re.compile(r"[.!?](?:\s*\[\d+(?:\s*,\s*\d+)*\])*(?=\s|$)")
# Không tách sau "Điều 6." / "khoản 2." / "điểm đ." / số hiệu "168/2024/NĐ-CP.".
_NO_SPLIT_BEFORE = re.compile(
    r"(?:\b(?:điều|khoản|điểm|chương|mục)\s+[\w]+|\S+/\S+)$", re.IGNORECASE
)


class _HasText(Protocol):
    text: str


@dataclass(frozen=True)
class LegalNumber:
    """Một con số pháp lý trong text: `value` đã chuẩn hoá, `unit` là nhãn đơn vị."""

    value: str
    unit: str
    start: int
    end: int
    raw: str


@dataclass(frozen=True)
class CitationError:
    """Một lỗi kiểm tra, có vị trí trong câu trả lời (để sinh lại và tô ở UI).

    `kind`: `trich_dan_ngoai_bang_chung` (`[n]` ngoài 1..N),
    `con_so_khong_trich_dan` (câu có con số mà không trích chunk nào),
    `con_so_khong_khop` (con số không có trong chunk mà câu trích).
    """

    kind: str
    sentence: int
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class CheckResult:
    errors: tuple[CitationError, ...]

    @property
    def passed(self) -> bool:
        return not self.errors


def normalize_number(raw: str) -> str:
    """Chuẩn hoá cách viết chữ số: bỏ dấu phân cách hàng nghìn và số 0 đứng đầu.

    `4.000.000` → `4000000`; `05` → `5`; `0` → `0`; `0,25` giữ nguyên;
    `0.25` (thập phân kiểu Anh) giữ nguyên nên không bằng `0,25`.
    """
    raw = raw.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", raw):
        raw = raw.replace(".", "")
    m = re.fullmatch(r"(\d+)([.,]\d+)?", raw)
    if not m:
        return raw
    return (m.group(1).lstrip("0") or "0") + (m.group(2) or "")


def _mask(text: str, pattern: re.Pattern[str]) -> str:
    return pattern.sub(lambda m: " " * len(m.group()), text)


def extract_legal_numbers(text: str) -> list[LegalNumber]:
    """Bắt sáu loại con số pháp lý (đồng, điểm, tháng, ngày, km/h, nồng độ cồn).

    Số không có đơn vị bị bỏ qua, trừ đầu dưới của khoảng số: nó nhận đơn vị của
    đầu trên. Tiền viết kèm "triệu"/"nghìn" giữ chữ đó trong giá trị nên không
    bao giờ khớp số viết đủ của corpus.
    """
    masked = _mask(_mask(text, _DATE_RE), _MARKER_RE)
    found: list[tuple[re.Match[str], str | None, str]] = []
    for m in _NUMBER_RE.finditer(masked):
        unit = None
        suffix = ""
        for i, (_, label) in enumerate(_UNITS):
            word = m.group(f"u{i}")
            if word:
                unit = label
                if label == "đồng*":
                    unit = "đồng"
                    suffix = " " + word.split()[0].lower()
                break
        found.append((m, unit, suffix))

    numbers: list[LegalNumber] = []
    for idx, (m, unit, suffix) in enumerate(found):
        if unit is None and idx + 1 < len(found):
            nxt, nxt_unit, nxt_suffix = found[idx + 1]
            if nxt_unit and _RANGE_GAP.fullmatch(masked[m.end(1) : nxt.start()]):
                unit, suffix = nxt_unit, nxt_suffix
        if unit is None:
            continue
        numbers.append(
            LegalNumber(
                value=normalize_number(m.group(1)) + suffix,
                unit=unit,
                start=m.start(),
                end=m.end(),
                raw=text[m.start() : m.end()],
            )
        )
    return numbers


def _sentences(answer: str) -> list[tuple[int, int]]:
    """Tách câu: theo dòng, rồi theo dấu kết câu (bỏ qua viết tắt địa chỉ/số hiệu)."""
    spans: list[tuple[int, int]] = []
    offset = 0
    for line in answer.split("\n"):
        start = 0
        for m in _SENTENCE_END.finditer(line):
            if _NO_SPLIT_BEFORE.search(line[: m.start()]):
                continue
            spans.append((offset + start, offset + m.end()))
            start = m.end()
        spans.append((offset + start, offset + len(line)))
        offset += len(line) + 1
    return [(s, e) for s, e in spans if answer[s:e].strip()]


def check_citations(answer: str, chunks: Sequence[_HasText]) -> CheckResult:
    """Kiểm một câu trả lời với Bằng chứng `chunks` (thứ tự = số trong `[n]`)."""
    chunk_numbers = [
        {(n.value, n.unit) for n in extract_legal_numbers(c.text)} for c in chunks
    ]
    errors: list[CitationError] = []
    for i, (s, e) in enumerate(_sentences(answer)):
        sentence = answer[s:e]
        cited: set[int] = set()
        for m in _MARKER_RE.finditer(sentence):
            for part in m.group(1).split(","):
                n = int(part)
                if 1 <= n <= len(chunks):
                    cited.add(n - 1)
                else:
                    kind = "trich_dan_ngoai_bang_chung"
                    errors.append(
                        CitationError(kind, i, s + m.start(), s + m.end(), m.group())
                    )
        allowed = set().union(*(chunk_numbers[c] for c in cited)) if cited else set()
        for num in extract_legal_numbers(sentence):
            if (num.value, num.unit) in allowed:
                continue
            kind = "con_so_khong_khop" if cited else "con_so_khong_trich_dan"
            errors.append(CitationError(kind, i, s + num.start, s + num.end, num.raw))
    return CheckResult(tuple(errors))


# Hai câu cố định khi bằng chứng không đủ (mục "Khi bằng chứng không đủ" của
# `generator_prompt.md`). Nguồn duy nhất là đây; `tests/test_citation_check.py` buộc
# mọi tệp `generator_prompt*.md` chứa nguyên văn cả hai nên không thể lệch cổng.
CAU_KHONG_CO_CAN_CU = "không tìm thấy căn cứ"
CAU_CHUA_TIM_THAY = "chưa tìm thấy căn cứ trong lần tra cứu này"
CAU_CO_DINH = (CAU_KHONG_CO_CAN_CU, CAU_CHUA_TIM_THAY)

# "Kết luận:" là nhãn khuôn câu trả lời (generator_prompt.md, mục "Khuôn câu trả lời"),
# không thuộc câu cố định; dấu kết câu cũng không tính.
_NHAN_KET_LUAN = re.compile(r"^\s*kết luận\s*:\s*", re.IGNORECASE)
_DAU_KET_CAU = " \t\n.!?…"


def _chuan_hoa_cau(text: str) -> str:
    return " ".join(text.split()).strip(_DAU_KET_CAU).casefold()


def has_valid_citation(answer: str, chunks: Sequence[_HasText]) -> bool:
    """Câu trả lời có ít nhất một `[n]` trỏ tới chunk có thật (1..N)?"""
    total = len(chunks)
    return any(
        1 <= int(part) <= total
        for m in _MARKER_RE.finditer(answer)
        for part in m.group(1).split(",")
    )


def passes_output_gate(answer: str, chunks: Sequence[_HasText]) -> bool:
    """Cổng đầu ra tất định (ADR-0025 lớp 3).

    Đạt khi câu trả lời có ít nhất một `[n]` hợp lệ, hoặc câu **đầu tiên** đúng một
    trong hai câu cố định (bỏ nhãn "Kết luận:" và dấu kết câu khi so).
    """
    spans = _sentences(answer)
    cau_dau = answer[spans[0][0] : spans[0][1]] if spans else ""
    if _chuan_hoa_cau(_NHAN_KET_LUAN.sub("", cau_dau)) in CAU_CO_DINH:
        return True
    return has_valid_citation(answer, chunks)
