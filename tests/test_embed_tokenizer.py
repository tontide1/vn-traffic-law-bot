"""Test bộ đếm token của model nhúng (ADR-0016): tokenizer thật, ghim hash.

File `tokenizer.json` (~17 MB) không commit; lần đầu chạy tải về cache
(xem `embed_tokenizer.ensure_tokenizer_file`), các lần sau dùng cache.
"""

import hashlib

from traffic_law_chatbot.corpus import embed_tokenizer as et


def test_tokenizer_file_matches_pinned_hash():
    """Ghim hash file tokenizer: đổi file thì test đỏ (số token của chunk phụ
    thuộc đúng file này)."""
    path = et.ensure_tokenizer_file()
    assert path.exists()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == et.TOKENIZER_SHA256


def test_no_silent_truncation_or_padding():
    """Trần chunk chỉ có nghĩa nếu tokenizer không tự cắt: truncation/padding
    phải là None và văn bản dài phải ra đủ token."""
    tokenizer = et.load_tokenizer()
    assert tokenizer.truncation is None
    assert tokenizer.padding is None
    assert et.count_tokens("xe " * 2000, tokenizer) > 1900


def test_counts_real_subword_tokens():
    """Số token là của tokenizer thật (Unigram tách từ thành âm tiết/mảnh), không
    phải số từ hay số ký tự; tính cả 2 token đặc biệt của template `<s> … </s>`."""
    tokenizer = et.load_tokenizer()
    assert et.count_tokens("Điều 6", tokenizer) == 4
    assert et.count_tokens("Điều 6. Xử phạt người điều khiển xe ô tô", tokenizer) == 13
    assert et.count_tokens("Điều 6", tokenizer) < et.count_tokens(
        "Điều 6. Xử phạt người điều khiển xe ô tô", tokenizer
    )
