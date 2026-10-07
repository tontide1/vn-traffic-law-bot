"""Bộ đếm token của model nhúng `AITeamVN/Vietnamese_Embedding` (ADR-0016).

Trần chunk (512, lá tới 768, `max_len` 1024) đo bằng **tokenizer thật của model
nhúng**, đọc bằng thư viện `tokenizers` (nhẹ, không cần torch); API theo docs
chính thức của Hugging Face (tra qua ctx7 ngày 07/10/2026): `Tokenizer.from_file`,
`encode(text)` → `Encoding.ids`, và truncation/padding **mặc định tắt** (vẫn kiểm
lại bằng assert vì file `tokenizer.json` có thể khai báo sẵn; cắt cụt thầm lặng
làm số token sai). Đếm cả token đặc biệt của template (`<s> … </s>`) vì đó là số
token model nhúng thật sự nhận.

File `tokenizer.json` (~17 MB) **không commit**; lần đầu chạy tự tải về cache:

    uv run python -m traffic_law_chatbot.corpus.embed_tokenizer

- URL: https://huggingface.co/AITeamVN/Vietnamese_Embedding/resolve/main/tokenizer.json
- SHA256: `TOKENIZER_SHA256` (ghi lúc tải, có kiểm lại mỗi lần dùng)
- Cache: `~/.cache/traffic-law-chatbot/AITeamVN-Vietnamese_Embedding.tokenizer.json`,
  đổi bằng `TRAFFIC_LAW_EMBED_TOKENIZER=/đường/dẫn/tokenizer.json`.
"""

import hashlib
import os
import urllib.request
from functools import lru_cache
from pathlib import Path

from tokenizers import Tokenizer

__all__ = [
    "TOKENIZER_SHA256",
    "TOKENIZER_URL",
    "cache_path",
    "count_tokens",
    "ensure_tokenizer_file",
    "load_tokenizer",
]

TOKENIZER_URL = (
    "https://huggingface.co/AITeamVN/Vietnamese_Embedding/resolve/main/tokenizer.json"
)
# Đo 07/10/2026 bằng `sha256sum` trên file tải từ URL trên (17.098.251 byte).
TOKENIZER_SHA256 = "b74659c780d49afad7a7b9799868f75cbd3014fb6c34956e85a793028d38094a"
_FILENAME = "AITeamVN-Vietnamese_Embedding.tokenizer.json"
_ENV_VAR = "TRAFFIC_LAW_EMBED_TOKENIZER"


def cache_path() -> Path:
    """Đường dẫn file tokenizer (biến môi trường `TRAFFIC_LAW_EMBED_TOKENIZER`)."""
    override = os.environ.get(_ENV_VAR)
    if override:
        return Path(override)
    return Path.home() / ".cache" / "traffic-law-chatbot" / _FILENAME


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_tokenizer_file(path: Path | None = None) -> Path:
    """Trả về file tokenizer trong cache, tải về nếu chưa có (hoặc sai hash)."""
    target = path or cache_path()
    if target.exists() and _sha256(target) == TOKENIZER_SHA256:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(TOKENIZER_URL) as response:  # noqa: S310 (URL cố định)
        partial.write_bytes(response.read())
    digest = _sha256(partial)
    if digest != TOKENIZER_SHA256:
        partial.unlink(missing_ok=True)
        raise ValueError(
            f"SHA256 tokenizer không khớp: {digest} != {TOKENIZER_SHA256} "
            f"({TOKENIZER_URL})"
        )
    partial.replace(target)
    return target


@lru_cache(maxsize=1)
def load_tokenizer(path: str | None = None) -> Tokenizer:
    """Tokenizer dùng để đếm token (một instance cho cả tiến trình)."""
    tokenizer = Tokenizer.from_file(str(path or ensure_tokenizer_file()))
    if tokenizer.truncation is not None or tokenizer.padding is not None:
        raise ValueError(
            "tokenizer.json khai báo truncation/padding — số token sẽ sai; "
            "bỏ khai báo đó hoặc tắt trước khi đếm"
        )
    return tokenizer


def count_tokens(text: str, tokenizer: Tokenizer | None = None) -> int:
    """Số token của `text` theo tokenizer của model nhúng (tính cả `<s>`/`</s>`)."""
    return len((tokenizer or load_tokenizer()).encode(text).ids)


if __name__ == "__main__":  # pragma: no cover - tiện tay khi cần tải file
    file = ensure_tokenizer_file()
    print(f"{file} sha256={_sha256(file)}")
    print(f"count_tokens('Điều 6') = {count_tokens('Điều 6')}")
