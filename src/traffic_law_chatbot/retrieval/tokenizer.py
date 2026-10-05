"""Tokenizer pháp lý: chuẩn hoá NFC, chữ thường, tách theo âm tiết.

Số hiệu (``168/2024/NĐ-CP``) và địa chỉ pháp lý (``Điều 5``, ``điểm a``)
được giữ thành một token duy nhất. Không loại stopword: "không" mang
nghĩa phủ định ("không đội mũ" ngược với "đội mũ"). Bigram do engine
BM25 đảm nhận để xấp xỉ từ ghép, không dùng thư viện tách từ.
"""

import re
import unicodedata

_SO_HIEU = r"\d+/(?:\d+/)?[a-zđ0-9]+(?:-[a-zđ0-9]+)*"
_DIA_CHI = r"(?:điều|khoản|chương|mục)\s+\d+[a-z]?|điểm\s+[a-zđ]"
_TOKEN_RE = re.compile(f"({_SO_HIEU})|({_DIA_CHI})|(\\S+)")
_STRIP = ".,;:()\"“”‘’'…!?–—-"


def tokenize(text: str) -> list[str]:
    """Tách văn bản pháp lý thành token theo âm tiết."""
    text = unicodedata.normalize("NFC", text).lower()
    tokens = []
    for so_hieu, dia_chi, raw in _TOKEN_RE.findall(text):
        if so_hieu:
            tokens.append(so_hieu)
        elif dia_chi:
            tokens.append(dia_chi.replace(" ", "_"))
        else:
            tok = raw.strip(_STRIP)
            if tok:
                tokens.append(tok)
    return tokens
