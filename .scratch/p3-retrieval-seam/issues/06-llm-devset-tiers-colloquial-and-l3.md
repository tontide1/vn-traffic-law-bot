# 06: Tầng dev set do LLM sinh: L3 liên quan và đời thường/0-hit

**What to build:** ADR-0019 đòi cận dưới khoảng tin cậy trên **tầng câu hỏi mà bước nhắm tới**, nhưng hai tầng đó đang thiếu hoặc quá nhỏ: dev set chưa có tầng 0-hit (đời thường), còn tầng L3 template chỉ 19 câu và neo gold vào provision **nguồn** (câu cần cả hai provision nhưng gold chỉ có một), nên S2 không bao giờ được thưởng khi lấy đúng provision đích. Thêm hai tầng do LLM sinh, theo đúng quy trình dev set LLM hiện có (seed riêng, tệp `-raw` giữ prompt, model, ngày, phản hồi thô; lọc lại từ raw phải ra byte-identical):

1. **L3 liên quan:** sinh từ cặp provision nối với nhau bằng Tham chiếu chéo; câu hỏi cần cả hai; **gold gồm cả hai provision**.
2. **Đời thường / 0-hit:** câu dùng từ đời thường ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi", "GPLX", "xe máy"…) mà gold là provision mang cụm luật tương ứng. Câu không được chứa nguyên cụm luật (nếu không thì không còn là 0-hit). Provision lấy mẫu chọn theo cụm luật nằm nguyên văn trong Bản corpus.

**Đọc trước:** [spec](../spec.md) (Rủi ro số 3; Further Notes), ADR-0009, ADR-0019 (Consequences), báo cáo dev set hiện có (`docs/gold/devset-v1-report.md`) và kịch bản sinh dev set hiện có.

**Chạy trên:** máy có `.env` với khoá LLM (Arch, hoặc Ubuntu — Ubuntu đã có `.env` từ 12/10/2026). Không cần GPU: bộ lọc gần trùng của dev set dùng Jaccard, không dùng embedding.

**Blocked by:** None (can start immediately).

**Status:** done (14/10/2026; opencode `w6:pE` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: ràng buộc dữ liệu hai tầng đạt, tất định byte-identical, 24 test xanh, số harness tái lập **từng con số** trên cây sạch `.worktrees/verify`)

- [x] Hai tầng có `tier` riêng (ví dụ `L3/llm-ref` và `L2/colloquial`) để `--tier` chọn được; cỡ tương đương các bộ LLM hiện có (khoảng 40 câu mỗi tầng, ghi số thực tế); ghi rõ rằng cỡ vẫn nhỏ và không nới quy tắc ADR-0019. (Thực tế **39** câu `L3/llm-ref` và **36** câu `L2/colloquial`; kiến trúc sư đếm lại từ tệp: `Counter(tier)` đúng, không lẫn tầng cũ.)
- [x] Tầng L3 liên quan: mỗi dòng có gold gồm hai provision và cặp provision đó nối nhau bằng một Tham chiếu chéo có thật trong Bản corpus (test kiểm quan hệ tồn tại). (Kiến trúc sư kiểm độc lập bằng script riêng dựng tập cạnh từ `relations.jsonl` rồi tra `frozenset(gold_provision_ids)` trong đó: **39/39 cặp có cạnh thật**, 39/39 dòng đúng 2 provision.)
- [x] Tầng đời thường: mỗi câu không chứa nguyên cụm luật của gold (test), và gold chứa cụm luật tương ứng. (Kiến trúc sư chuẩn hoá NFD + bỏ dấu rồi kiểm trên 36 dòng: câu chứa nguyên cụm luật = **0**; gold không chứa cụm luật = **0**; provision không tồn tại = 0; provision bị bãi bỏ = 0. Bốn `surface` dùng đúng 4 cụm 0-hit: vượt đèn đỏ 8, phạt nguội 11, cà vẹt 10, bấm còi 7.)
- [x] Bằng chứng sinh nằm trong repo (tệp `-raw` có prompt, model, nhiệt độ, ngày, phản hồi thô); có lệnh lọc lại từ raw cho kết quả byte-identical (như `--verify-llm-addr` hiện có). (Kiến trúc sư chạy lại: `--verify-llm-ref` → `{"rows": 39, "verified": true}`; `--verify-llm-colloquial` → `{"rows": 36, "verified": true}`; hai tệp `-raw` có đủ `prompt`/`model`/`temperature`/`date`/`seed`/`raw`.)
- [x] Lọc: bỏ câu nêu địa chỉ pháp lý ngoài ý (S1 sẽ bắt), bỏ gần trùng các bộ dev hiện có và gold set nháp (Jaccard 0,8), bỏ tự trùng; báo cáo dev set có thêm mục cho hai tầng (seed, model, số giữ/bỏ). (Số giữ/bỏ và seed/model ghi ở mục mới của `docs/gold/devset-v1-report.md`; các tệp dev set **cũ không bị sửa** — `git status` không có tệp `devset-v1.jsonl`/`-llm`/`-llm-addr`/`-compound` nào thay đổi, đúng "đóng băng không đổi".)
- [x] Không dùng gold set để chọn provision hay chỉnh prompt (ADR-0009); harness hiện có đọc được và in số theo tầng; `ruff check` sạch. (Kiến trúc sư soát diff: gold chỉ vào **bộ lọc gần trùng**; mẫu lấy từ `relations.jsonl` (llm-ref) và nhóm `zero_hit` của bảng chuẩn hoá (colloquial). Harness chạy trên cây sạch `.worktrees/verify` với tệp gold truyền đường dẫn tuyệt đối: `--tier L3/llm-ref` → 39 câu `recall@5=0.7179 recall@10=0.8077 mrr=0.8107 ndcg@10=0.7622`; `--tier L2/colloquial` → 36 câu `recall@5=0.5000 recall@10=0.5556 mrr=0.3080 ndcg@10=0.3679` — **khớp từng con số** báo cáo. `ruff check scripts/make_devset.py tests/test_make_devset.py src tests` → `All checks passed!`; `ruff check src tests scripts` tạm đỏ vì **agent ticket 09 đang sửa dở `scripts/eval_retrieval.py`** trong cùng cây — không phải lỗi của ticket này.)

## Comments

### Kết quả (opencode `w6:pE`, 14/10/2026, máy Arch/Omarchy, không GPU)

Hai tầng sinh **một lần** bằng LLM, tái dùng pipeline sẵn có trong
`scripts/make_devset.py` (không thêm dependency). Không đổi `Status` và không
tick ô theo yêu cầu; kiến trúc sư duyệt rồi đóng.

**Trạng thái 6 ô** (ticket có **6** ô, không phải 5 — kiểm lại trên tệp này)

1. ✅ Hai `tier` riêng chọn được bằng `--tier`: `L3/llm-ref` (**39 câu**) và
   `L2/colloquial` (**36 câu**). Báo cáo ghi số thực tế và ghi rõ cỡ mẫu còn
   nhỏ, **không nới ADR-0019**.
2. ✅ Mỗi dòng `L3/llm-ref` có `gold_provision_ids` gồm 2 provision; cặp nối
   nhau bằng một `tham_chieu` (`level = provision`) có thật trong
   `relations.jsonl` — test `test_llm_ref_rows_have_two_gold_and_real_cross_reference`
   (kiểm trên quan hệ thật, không tin trường trong tệp dev).
3. ✅ Mỗi dòng `L2/colloquial` **không** chứa nguyên cụm luật của gold và gold
   chứa cụm luật nguyên văn — test
   `test_colloquial_rows_are_zero_hit_and_gold_contains_legal`.
4. ✅ Tệp `-raw` có `prompt`, `model`, `temperature`, `date`, phản hồi thô.
   Lọc lại từ raw byte-identical: `--verify-llm-ref` →
   `{"rows": 39, "verified": true}`; `--verify-llm-colloquial` →
   `{"rows": 36, "verified": true}`.
5. ✅ Lọc theo thứ tự địa chỉ pháp lý → gần trùng template → gần trùng các bộ
   dev khác → gần trùng gold nháp (Jaccard 0,8) → tự trùng; báo cáo dev set có
   **thêm mục cho cả hai tầng** với seed, model, số giữ/bỏ và số doc_id phủ.
6. ✅ Không dùng gold set để chọn provision hay chỉnh prompt (mẫu lấy từ
   `relations.jsonl` / bảng chuẩn hoá); harness đọc được và in số theo tầng;
   `ruff check src tests scripts` → **All checks passed**;
   `uv run --extra dev pytest -q tests/test_make_devset.py` → **24 passed**.

**Số câu / seed / model / nhiệt độ / ngày**

| Tầng | giữ | lấy mẫu | seed | model | temperature | ngày sinh |
|---|---|---|---|---|---|---|
| `L3/llm-ref` | 39 | 40 cặp | `20261013` | `gemini/gemini-3.5-flash-lite` | 0 | 2026-10-14 |
| `L2/colloquial` | 36 | 40 provision | `20261014` | `gemini/gemini-3.5-flash-lite` | 0 | 2026-10-14 |

**Bỏ ở mỗi bộ lọc** (thứ tự chạy)

- `L3/llm-ref`: địa chỉ 1, trùng template 0, trùng bộ dev khác 0, trùng gold 0,
  tự trùng 0.
- `L2/colloquial`: chứa nguyên cụm luật 0, địa chỉ 0, trùng template 0, trùng bộ
  dev khác 0, trùng gold 0, tự trùng 4.

**Harness `b0` (in số theo tầng, Bản corpus `2026-10-08@bfc575b04422`)**

- `--tier L3/llm-ref`: 39 câu, `recall@5=0.7179 recall@10=0.8077 mrr=0.8107
  ndcg@10=0.7622` (1 câu không trúng gold nào).
- `--tier L2/colloquial`: 36 câu, `recall@5=0.5000 recall@10=0.5556 mrr=0.3080
  ndcg@10=0.3679` (16 câu không trúng — tầng 0-hit đúng nghĩa, khó với BM25 thuần).

**Chi phí / độ trễ**: ref `02:07:33 → 02:10:52` (~3 ph 19 s cho 40 lần gọi),
colloquial `02:10:58 → 02:13:27` (~2 ph 29 s cho 40 lần gọi); 1 + 3 lần gặp lỗi
tạm thời của API, đã thử lại theo backoff sẵn có (`0/10/30/60 s`), không lần nào
thất bại. Chi phí: pipeline hiện có không lưu cost; ước tính từ spike
~`$0.0004`/câu → ~`$0.03` cho 80 lần gọi.

**Quyết định tự đưa**

- Tầng đời thường chỉ lấy **4 cụm `zero_hit`** của bảng chuẩn hoá (ticket P3-04):
  không lấy `viet_tat`/`loai_xe` vì `csgt` **không** 0-hit (5 chunk) và "xe máy"
  đụng chuỗi con "xe máy chuyên dùng" (cần quy tắc khớp của ticket 16). Nhóm
  0-hit đúng là tầng ADR-0019 gọi tên cho S3b.
- Lọc gần trùng so với 3 bộ dev (`llm`, `llm-addr`, `compound`) + template +
  gold, theo **danh sách cố định** để `--verify-*` tái lập được (không phụ thuộc
  tầng nào sinh trước).
- `L3/llm-ref` cho phép cặp **cùng văn bản** (34/40 cặp lấy mẫu) để bắt ca gold ở
  hai Khoản cùng Điều — khác bộ template L3 vốn đòi khác văn bản.
- Mở rộng `sample_pairs` bằng cờ keyword (mặc định giữ nguyên hành vi đã đóng
  băng; đã kiểm A/B `sample_pairs` + `build_rows` + `filter_llm_rows` +
  `append_*_report` **identical** so với HEAD).
- Prompt tầng đời thường **không** đưa tên văn bản (để không rò địa chỉ).

**Hạn chế**

- Cỡ mẫu nhỏ; 3 cụm 0-hit còn `ambiguous = true` trong bảng P3-04 (chưa chủ dự án
  duyệt) nên gold có thể rộng (ví dụ "đèn tín hiệu giao thông" kéo cả điều không
  về lỗi vượt đèn).
- `L2/colloquial` còn một cặp câu gần nghĩa ("…vậy em?" / "…vậy bạn?") với Jaccard
  `0,769 < 0,8` nên không bị bỏ — cùng giới hạn của Jaccard hiện có.
- `L3/llm-ref` giữ 39/40 câu (1 câu nêu địa chỉ bị bỏ, đúng luật lọc).
- Chạy trên Arch/Omarchy; **chưa chạy full suite** (theo yêu cầu).

### ⚠️ Lưu ý cuối phiên (không do ticket này)

Lúc kết thúc phiên, `scripts/eval_retrieval.py` đang bị **agent khác sửa dở** trong
cùng cây (ngoài vùng tệp ticket này được phép sửa) nên tệp đó hỏng: `ruff check
src tests scripts` báo **2 lỗi, cả hai ở `scripts/eval_retrieval.py`**
(`E501` dòng 154; `F821 COLLECTION` dòng 242), và `--help` của harness thoát 1 vì
`NameError: COLLECTION`. Bằng chứng tách bạch **lúc kết thúc phiên**:
`ruff check scripts/make_devset.py tests/test_make_devset.py` → All checks passed!
và `ruff check src tests` → All checks passed!

Số harness ở mục trên (39/36 câu, metric) **đã chụp lúc `eval_retrieval.py` còn
chạy được**. Đề nghị kiến trúc sư chạy lại `ruff check src tests scripts` và hai
lệnh harness sau khi agent song song hoàn tất.


