# 05: Arm A9 contextual — prompt đóng băng, cache, probe giá

**Status:** done
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (gọi API, không cần GPU). Luật dừng đã đủ để tự chạy: vượt ước tính 20 % **hoặc** tổng dự kiến > $1,0 thì **dừng, báo chủ dự án**.

**What to build:** arm contextual: LLM **ghim đúng model của ADR-0033 §1** (`deepseek/deepseek-v4.1-flash-1017`, không đọc `LLM_MODEL` sống),
effort thấp, tối đa 96 token, 1 lần thử lại; viết 1–2 câu bồi cảnh cho mỗi chunk A0. **Tệp prompt commit cùng ticket**, hash ghi vào cache;
cache khoá theo `(chunk_id, prompt_hash)`; lỗi/timeout/rỗng ⇒ dùng text trần, đếm `ctx_failed`. Text dùng cho cả BM25 và dense = bồi cảnh +
text chunk. **Probe 100 chunk trước** để đo giá thật rồi mới chạy toàn bộ.

**Tiêu chí:**

- [x] Tệp prompt + hash committed trước lượt chạy; cache ghi `model`, `prompt_hash`, ngày.
      *Bằng chứng:* `docs/prompts/a9-contextual.md` + `prompt_sha256 = 36e76c709f65b2…6b839` ghi trong cache
      `artifacts/p10-strategy/A9/context.jsonl` (3.190 dòng, `model` thật `deepseek/deepseek-v4.1-flash-1017`, ngày 2026-11-16);
      `tests/test_contextual_chunks.py` ghim model + khoá cache theo `prompt_hash` (xanh 19/11/2026).
- [x] Probe 100 chunk: ghi `usage.cost` thật + ngoại suy toàn bộ; nếu vượt ngưỡng thì dừng và ghi rõ trong Comments
      *Bằng chứng:* bảng §"Cổng chi phí": `usage.cost` probe **$0,009592**, ngoại suy "toàn bộ" **$0,3060 ≤ trần $0,64** ⇒ đã
      qua cổng; số thật toàn bộ **$0,348374** (gồm probe), cắt cụt 1,0 % ≤ 5 %. (không tự chạy tiếp).
- [x] Artifact: sinh lại **từ cache** ra byte-identical; `ctx_failed` khớp số dòng dùng text trần; báo tỷ lệ lỗi cạnh
      *Bằng chứng:* `materialize` hai lần cho cùng `sha256(chunks.jsonl) = ab323fee…c98ca4`; `ctx_failed` **63 = 1,97 %**
      khớp số dòng dùng text trần; test "dựng lại từ cache byte-identical" + "`ctx_failed` khớp số dòng text trần" xanh
      19/11/2026 (mutation bỏ một trong hai đều làm đỏ). bảng.
- [x] Thiếu credit/khoá (401/402) ⇒ dừng báo chủ dự án, không retry vô hạn.
      *Bằng chứng:* `MODEL` ghim hằng, **một** lần thử lại, 401/402 dừng ngay (Comments §"Ghi chú kỹ thuật đã chốt trong mã");
      test ghim model không đọc `LLM_MODEL` sống, mutation "đọc `LLM_MODEL` từ env" làm test đỏ.
- [x] Chạy toàn bộ ⇒ bảng dev hai ngân sách, mẫu số 255/334/237, `config_hash`, và câu "không tái lập từng bit" + đường
      *Bằng chứng:* Comments §"Kết quả" có bảng N=10 và equal-token (A9 `k = 7` so A0 `k = 12`), câu "bước LLM **không tái
      lập từng bit**" + đường dẫn cache `artifacts/p10-strategy/A9/context.jsonl`; phán quyết để cho ma trận cặp. dẫn cache.

## Comments

**Dev run 16/11/2026** (Arch, GTX 1660 SUPER 6 GB; một job nhúng tại một thời điểm). Artifact
`artifacts/p10-strategy/A9` (gitignored), Qdrant `a9` (**3.190 điểm**, `--recreate` trên collection riêng, không đụng
`traffic_law_chunks`), corpus `2026-10-08@bfc575b04422`, sha256 `provisions.jsonl` = `ce1e0f43…d494`. Lệnh:
`artifacts/p10-strategy/A9/chay.sh`, log `artifacts/p10-strategy/A9/run.log`, kết quả `A9-n10.json` / `A9-eq.json`.
Nhúng: **1.112 s**, index 1.132 s, `peak_vram_mb` **1.811,4**.

**Cổng chi phí (probe 100 chunk đầu, TRƯỚC khi chạy toàn bộ):**

| đo | probe 100 chunk | toàn bộ 3.190 chunk |
|---|---:|---:|
| ok / lỗi | 100 / 0 | 3.127 / 63 |
| `usage.cost` | $0,009592 | **$0,348374** (gồm probe) |
| ngoại suy / thực tế | $0,3060 | $0,348374 (**+13,9 %**) |
| cắt cụt `finish_reason=length` | 1/100 (1,0 %) | 86/3.190 (**2,70 %**) |
| `reasoning_tokens` min / p50 / p95 / max | 1 / 547 / 1 087 / 1 999 | 1 / 573 / 1 575 / **2 048** |

Cổng đã qua (ngoại suy $0,3060 ≤ trần $0,64; cắt cụt 1,0 % ≤ 5 %). Ngoại suy thấp hơn thực tế vì 100 chunk đầu là hai
văn bản đầu tệp, không phải mẫu ngẫu nhiên — đây là lý do trần đăng ký có 20 % dự phòng. Trần `max_tokens` là **2.048**,
không phải 96 như bản đăng ký đầu: **ADR-0033 addendum B13** (chủ dự án duyệt 16/11/2026) — `low` + 96 trả `content`
rỗng ở 100 % lượt vì OpenRouter tính token thinking vào trần.

**Artifact A9** (`report.json`): **3.190 chunk**, `chunk_id`/`provision_id`/`header`/`body` **y nguyên A0** (arm chỉ đổi
nội dung), 3.127 chunk có bồi cảnh, **`ctx_failed` 63 = 1,97 %** (dùng text trần), bồi cảnh dài min 32 / p50 311 / max 954
ký tự; token text (bồi cảnh + text A0) median **257**, p90 457, p99 589, max **885**, tổng 905.554 token (A0: 628.228).
Trong 86 lượt `finish_reason=length`: **63 dòng `ctx_failed`** (62 do `length` trả rỗng hoàn toàn, 1 do model trả rỗng với
`stop`) và **24 lượt `length` vẫn có bồi cảnh nhưng cắt giữa câu** (giữ nguyên, không sửa tay). Mọi tệp khác của artifact **byte-identical với A0** (`cleaning_log`, `documents`,
`provisions`, `relations`, `sources.sha256` — so bằng `read_bytes()`); `apply_status` đọc lại artifact A9 cắt **0** dòng
(`trimmed = 0`) nên `text` có bồi cảnh không bị dựng lại từ `header`+`body`.

**Dev 255 câu / 334 gold tuple / 237 provision** (`--drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1`;
`excluded_unretrievable` = 1 provision thuộc 1 câu), biến thể `b2`:

| ngân sách | k | R@k | MRR | nDCG@10 | config_hash |
|---|---:|---:|---:|---:|---|
| **N = 10 chunk** | 5, 10 | R@5 **0,4196** / R@10 **0,5275** | **0,3557** | **0,3813** | `N=10 hash=da7cd78817744376` |
| **equal-token** (~2.000 token; p50 257 ⇒ k = max(5, ⌊2000/257⌋) = 7) | 7 | **0,4647** | 0,3478 | 0,3614 | `N=7 hash=5ac4e24efcea96d7` |

Câu không trúng gold nào: 103 (N=10) / 121 (equal-token). Mốc tham chiếu đã công bố (không phải so cặp — họ Holm 66 cặp
chờ `scripts/pairwise_matrix.py`, nên **chưa** được gọi arm nào "hơn" arm nào): A0 `N=10` R@5 0,3725 / R@10 0,4667 /
MRR 0,3149 / nDCG@10 0,3402; A0 equal-token (`k = 12`) R@12 **0,4980** / MRR 0,3178 / nDCG@10 0,3403. Ở ngân sách
`N = 10` A9 cao hơn A0 ở cả bốn metric; ở ngân sách **equal-token** A9 (k = 7) **thấp hơn** A0 (k = 12) 3,3 điểm R —
bồi cảnh làm mỗi chunk dài thêm ~93 token nên cùng 2.000 token chỉ còn 7 chunk thay vì 12. Chênh lệch dưới ngưỡng đọc
(~5 điểm ở n = 255) nên cả hai chiều đều phải chờ ma trận cặp.

**Tái lập.** Bước LLM **không tái lập từng bit** (cùng prompt, model có thể trả câu khác). Cái tái lập được là artifact
dựng lại **từ cache** `artifacts/p10-strategy/A9/context.jsonl` (3.190 dòng, `model` thật
`deepseek/deepseek-v4.1-flash-1017`, khoá `(chunk_id, prompt_hash)`, `prompt_sha256` =
`36e76c709f65b2f641e151c0655f53a60a2f5b16f4a196e8336ffe2a6356b839`, ngày 2026-11-16):

```text
$ uv run python scripts/build_contextual_chunks.py materialize --out artifacts/p10-strategy/A9   # lần 1 (ngay sau all)
ab323fee95163483f78b89e7f4266dd87efaaef54a0b9230a48afe1d43c98ca4  chunks.jsonl
$ uv run python scripts/build_contextual_chunks.py materialize --out artifacts/p10-strategy/A9   # lần 2
ab323fee95163483f78b89e7f4266dd87efaaef54a0b9230a48afe1d43c98ca4  chunks.jsonl
```

Ghi chú kỹ thuật đã chốt trong mã (`scripts/build_contextual_chunks.py`):

- Model **ghim hằng** `MODEL = "deepseek/deepseek-v4.1-flash-1017"`; không đọc `LLM_MODEL` sống (test set env khác rồi
  khẳng định payload vẫn là model ghim). Effort `low`, `max_tokens = 2048`, **một** lần thử lại; 401/402 dừng ngay.
- Text dùng cho **cả BM25 và dense** = `bồi cảnh + "\n\n" + text A0`, đặt vào `chunk["text"]` (cả `ChunkIndex` lẫn
  `embed_index.index_chunks` đều token hoá đúng trường này) ⇒ không phải sửa `retriever.py`, không đụng `chunks.jsonl`
  của arm khác.
- Prompt đóng băng ở `docs/prompts/a9-contextual.md`, commit **trước** lượt chạy; sha256 đi vào từng dòng cache.
- Lượt chạy toàn bộ dùng 4 luồng (3.362 s; tuần tự đo được 3,81 s/chunk ≈ 3,4 giờ). Cache ghi từng dòng ngay khi xong nên
  resume được; trần chi phí và luật dừng 401/402 giữ nguyên.
- Test (`tests/test_contextual_chunks.py`): ghim model, khoá cache theo `prompt_hash`, `ctx_failed` khớp số dòng text trần,
  dựng lại từ cache byte-identical, chạy song song ghi đủ dòng. Mutation từng chỗ (bỏ `prompt_hash` khỏi khoá cache; không
  đếm `ctx_failed`; đọc `LLM_MODEL` từ env; không prepend bồi cảnh) đều làm test đỏ.
