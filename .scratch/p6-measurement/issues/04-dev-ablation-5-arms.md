# 04: Dev A0–A3 + A3b × 2 ngân sách + cổng đổi mặc định (RQ4)

**What to build:** index **bốn arm đăng ký trước (A0, A1, A2, A3)** cộng **lượt nhạy cảm A3b** rồi chạy bảng ablation RQ4 trên
**dev set** — cùng variant, cùng model nhúng, cùng tokenizer BM25, **retrieval-only**.

Cách gọi tên phải giữ đúng đăng ký trước: ADR-0029 ghi "**bốn arm** A0–A3" và A3b là "lượt nhạy cảm của A3, **không phải
arm thứ năm**". Ticket này và các ticket sau không được gọi A3b là arm thứ năm — cổng đổi mặc định chỉ xét **A1 hoặc A3**.

- **Index mỗi arm:** `python -m traffic_law_chatbot.retrieval.embed_index --artifacts <dir> --collection <arm> index
  --recreate`, cộng một `ChunkIndex` BM25 riêng (BM25 không đi Qdrant). **Gotcha 05/11/2026 (dev gặp thật):**
  `--artifacts`/`--collection`/`--url`/`--device`/`--batch-size` là cờ **toàn cục** ⇒ phải đứng **trước** subcommand
  `index`; đặt sau thì argparse nổ. Mã Bản corpus lệch ⇒ cần `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1` (P6-04 không cần vì cả
  5 arm cùng mã). RQ4 **không** đụng PG.
- **Eval:** `scripts/eval_retrieval.py --artifacts <dir> --collection <arm> --variant b2` (ADR-0029: cả bốn arm chạy `b2`), trên
  **hai ngân sách**: `N = 10` chunk (ngân sách sản phẩm, ADR-0018) và equal-token ~2.000 vì ADR-0018 buộc so theo token khi
  đổi trần. Equal-token: `k_arm = max(5, floor(2000 / token trung vị của arm))` — **làm tròn xuống**, sàn 5 để metric còn nghĩa;
  ghi rõ công thức này vào Comments **trước** lượt đo đầu. Ở ngân sách equal-token metric báo là **Recall@k_arm** (k khác nhau
  giữa các arm) — **không** dán nhãn "Recall@10".
- **Báo:** Recall@10 (chính), Recall@5, MRR, nDCG ở `X = 1,0` và `X = 0,5`; Δ so **A0** kèm khoảng tin cậy 95% (paired
  bootstrap); p50/p95 độ trễ; token trung vị mỗi chunk của từng arm (bất đối xứng A3: header ngoài trần 512).
- **Cổng đăng ký trước (ADR-0029):** A1 hoặc A3 chỉ được **đề xuất** làm mặc định mới khi, trên dev set, **cận dưới** CI 95%
  của ΔRecall@10 so A0 **lớn hơn 0** **và** `money_kept` **không giảm**. **A2 không bao giờ là mặc định** (không có địa chỉ pháp
  lý thì không trích dẫn được — ADR-0012, ADR-0021). Kết quả âm vẫn nằm trong bảng và được báo cáo (ADR-0019).
- **Chưa chạy A3b thì** mọi kết luận về A3 chỉ được nêu ở ngân sách equal-token.

**Đọc trước:** ADR-0029 (toàn bộ), ADR-0018, ADR-0019, ADR-0020, ADR-0009, `PLAN.md` khối "P6 — ràng buộc kỹ thuật".

**Tiêu chí:**

- [x] 4 collection Qdrant (+1 cho A3b) và 4 ChunkIndex BM25 (+1) dựng lại được bằng lệnh, ghi `config_hash` + mã corpus từng arm
- [x] Bảng đủ A0/A1/A2/A3 + A3b × 2 ngân sách, mỗi ô có Δ + CI 95% → Comments (và `artifacts/`, không commit); cột equal-token ghi `k_arm` của từng arm
- [x] Bảng `money_kept` cho A0–A3 + A3b, baseline A0 đặt cạnh
- [x] Kết luận cổng ghi rõ **đề xuất hay không**, kèm lý do theo ba điều kiện; dòng A2 ghi "không bao giờ là mặc định"
- [x] Không số nào của arm nào bị trích từ probe cũ (`/tmp/a1-probe`) hay từ ADR-0016 (p50 `n_tokens` của A1 lấy từ ticket 03 — đã ghi ở mục "còn nợ")

**Blocked by:** 01 (luật trúng), 02 (artifact A2/A3/A3b), 03 (artifact A1)

**Chạy trên:** Arch (dense thật + Qdrant).

**Status:** done (04/11/2026 — bảng dev 255 câu × 5 arm × 2 ngân sách, `money_kept`, kết luận cổng ở Comments §"Lượt đo RQ4 đầu tiên"; số gold thuộc ticket 05)

## Comments

### 04/11/2026 — Bước 0: sửa đường đo cho hạng mang độ phủ, chứng minh A0 không đổi số

**Chưa index arm, chưa chạy ablation** — đúng phạm vi Bước 0. Chỉ sửa `scripts/eval_retrieval.py` + test;
**không sửa `src/`**, không đụng `scripts/build_window_artifacts.py`, ticket 01/02/03.

**File sửa:**

- `scripts/eval_retrieval.py:54` — `INDEXED_COVERAGE = 0.5` (guard mẫu số, ADR-0029 addendum 03/11/2026).
- `scripts/eval_retrieval.py:122-161` — `_chunk_span` parse `chunk_id` dạng `<doc_id>:w<start>-<end>`;
  `_coverage(chunk_start, chunk_end, start, end) = |[start,end) ∩ [chunk_start,chunk_end)| / (end-start)`;
  `_span_map` nạp **một lần** `chunk_id → provision_spans` từ `<artifacts>/chunks.jsonl` (chỉ dòng có trường);
  `_ranked_item` dựng `RankedItem` từ độ phủ, bỏ entry `phủ <= 0`, fallback `((provision_id, 1.0),)` cho A0/A1.
- `scripts/eval_retrieval.py:216-221` — `via_retriever` dùng `_span_map` + `_ranked_item` thay
  `((chunk.provision_id, 1.0),)`.
- `scripts/eval_retrieval.py:244-264` — `indexed_provisions`: artifact cửa sổ hợp provision có phủ
  `>= 0.5 - 1e-9`; artifact không có `provision_spans` giữ nguyên `provision_id` (A0/A1).
- `tests/test_eval_retrieval.py:712-792` — 2 test mới: `test_via_retriever_dung_do_phu_tu_provision_spans`
  (mục hạng ≥ 2 provision, mọi phủ trong (0,1], có entry < 1,0, chunk A0 fallback `(id, 1.0)`);
  `test_indexed_provisions_dung_guard_phu_0_5_cho_cua_so` (phủ 1,0 vào; phủ 1/3 bị loại; chunk A0 giữ nguyên).

**Cách tính phủ:** span chunk lấy từ chính `chunk_id` (`<doc_id>:w<start>-<end>`); extent của provision
lấy từ `provision_spans = [[provision_id, extent_start, extent_end]]` (dựng lúc cắt, ticket 02). Phủ =
độ dài giao / `(extent_end - extent_start)`, không suy bằng so chuỗi; entry giao ≤ 0 bị bỏ. Không thêm
lọc phòng thủ cho mục rỗng (script dựng artifact đã abort nếu chunk phủ 0 provision).

**Bất biến A0 — XANH, khớp từng chữ số** (Arch, Qdrant `traffic_law_chunks` 3.190 điểm, 04/11/2026):

Lệnh (đúng lệnh đăng ký trong ticket):

```bash
uv run python scripts/eval_retrieval.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl \
  --variant b2 --k 5,10 --out /tmp/p6-04-buoc0-b2.json
```

Kết quả: **255 câu tính điểm**, `recall@5 0.37254901960784315`, `recall@10 0.4666666666666667`,
`mrr 0.31491907874260816`, `ndcg@10 0.34016956893677147`, `config_hash da7cd78817744376`.
So `artifacts/p6-pool/b2-pool20.json`: **5/5 metric bằng đúng bit** (`==`, không `approx`) và
**0 lệch** trên toàn bộ `per_question` (255 câu × 5 khoá); 5 khoá `@0.5` mới bằng đúng khoá X=1,0
vì A0 mỗi mục một provision phủ 1,0. `degraded = False`, `dense candidates = 20` (kiểm bằng trace một
câu dev trên cùng artifact/cấu hình; nếu dense hạ cấp thì số b2 sẽ rơi về b0).

**Test/ruff:**

```bash
uv run pytest tests/test_eval_retrieval.py -q   # 37 passed in 57.14s (gồm parity 127 câu)
uv run pytest tests/test_eval_retrieval.py::test_cli_parity_union_b2_b2s1_tren_devset -q  # 1 passed, không sửa số kỳ vọng
uv run ruff check scripts/eval_retrieval.py tests/test_eval_retrieval.py  # All checks passed
uv run ruff format --check scripts/eval_retrieval.py tests/test_eval_retrieval.py  # 2 files already formatted
```

**Kiểm thêm trên artifact cửa sổ thật (chưa index/eval):** `indexed_provisions` của A2/A3 tăng
1.042 → **9.106** provision, A3b 1.271 → **9.104**; mẫu `_ranked_item` trên A2/A3 cho 2 entry với
phủ `[1.0, 0.0408]` (A3b `[1.0, 0.0267]`), mọi phủ trong (0,1] — đúng hợp đồng, nhưng **chưa có số
Recall của arm cửa sổ** vì chưa dựng collection.

**Chưa kiểm:** chưa index Qdrant/BM25 cho A1/A2/A3/A3b; chưa chạy ablation/equal-token/gold; chưa đo
`money_kept` của arm; `degraded`/dense candidates kiểm trên 1 câu (toàn bộ 255 câu chỉ so số, không
lưu trace). Kết luận RQ4 vẫn phải chờ bước sau.

### 04/11/2026 — Ghi TRƯỚC lượt đo đầu: mẫu số vẫn lệch giữa arm (đóng băng sau mục này)
QA P6-04 bắt; tôi **đo lại bằng `indexed_provisions` + `unretrievable_golds` + `scored_golds`** trên đúng
6 tệp dev, không chép số báo cáo. Đơn vị ghi rõ: **gold tuple** (mỗi câu giữ danh sách gold) và **gold
provision duy nhất**.

| Arm | Câu tính điểm | Gold tuple | Gold duy nhất | Gold duy nhất trúng được ở X=1,0 |
|---|---:|---:|---:|---:|
| A0 | 255 | 334 | 237 | 237/237 |
| A1 | 256 | 335 | 238 | 238/238 |
| A2 | 256 | 335 | 238 | 238/238 |
| A3 | 256 | 335 | 238 | 238/238 |
| A3b | 256 | 335 | 238 | 237/238 |

- **Gold thêm:** `151/2024/NĐ-CP:Điều25.Khoản1`, `status = bi_bai_bo` (cha `Điều25` còn hiệu lực). A0 chỉ
  có chunk Khoản 2/4/5 của Điều 25 nên gold này **không cùng nhánh** ⇒ bị loại; A1 có chunk gốc
  `Điều25`, arm cửa sổ có span `Điều25` phủ ≥ 0,5 ⇒ `branch_hit` coi là truy hồi được. Đây là hệ quả
  của luật con cháu ADR-0013 + guard X=0,5, **không phải chunk chứa text provision đã bãi bỏ**.
- **Câu lệch mẫu số:** `devset-v1-llm-addr:4` chỉ có **1** gold (đính chính báo cáo QA ghi "2 vs 3"):
  A0 loại gold đó nên loại **cả câu** (255 câu); A1/A2/A3/A3b giữ câu (256 câu). `paired_bootstrap` lấy
  **giao qid** nên chỉ ghép 255 câu chung; câu 4 không vào CI. Recall trung bình thì vẫn chia trên hai
  tập câu khác nhau (255 vs 256) ⇒ đọc Δ phải biết điều này; ở câu 4 arm cửa sổ/A1 được tính "truy hồi
  được" cho một provision đã bãi bỏ, tức thiên nhẹ về phía các arm đó.
- **Chi phí của X=0,5 lên mẫu số ≈ 0:** trong chính mẫu số, X=1,0 phủ được 237/237 (A0), 238/238
  (A1/A2/A3), 237/238 (A3b — thiếu `236/2026/NĐ-CP:Điều6`, 0,42%). Luật (b) "span nằm trọn trong nhánh"
  cứu gần hết; X=0,5 không tạo bất đối xứng lớn.
- **NIT (không sửa):** `_chunk_span`/`_coverage` trong `eval_retrieval.py` trùng ý với
  `build_window_artifacts.py` nhưng khác chữ ký/kiểu lỗi; giữ tách để harness không import script dựng
  artifact — nếu đổi công thức phủ phải sửa **cả hai** và chạy lại test.

### 04/11/2026 — Chủ dự án chốt: ÉP MẪU SỐ CHUNG cho bảng RQ4 (đóng băng, ghi trước lượt đo đầu)

Mục ngay trên ghi nhận mẫu số lệch; chủ dự án đã chốt **không giữ cách đó** cho bảng RQ4. Từ đây, mọi số
RQ4 dùng **một** mẫu số cho cả năm arm:

- **Loại khỏi MỌI arm:** câu `devset-v1-llm-addr:4` cùng gold `151/2024/NĐ-CP:Điều25.Khoản1` ⇒ **255 câu /
  334 gold tuple / 237 provision gold duy nhất** cho A0, A1, A2, A3, A3b.
- **Cách làm (phải xong trước lượt đo đầu):** thêm cờ `--drop-gold <qid> <provision_id>` — **hai tham số**, lặp được
  (không dùng dạng ghép một chuỗi: cả `qid` lẫn `provision_id` đều chứa `:` nên không parse chắc chắn được) — vào
  `scripts/eval_retrieval.py`, áp **sau** `scored_golds`; câu hết gold thì loại hẳn (luật `scored_golds`
  sẵn có). Cờ này **không** được dùng cho RQ1/RQ2/RQ3 — số đã công bố của các RQ đó giữ nguyên; trọng
  `--help`/docstring của cờ phải ghi cảnh báo đó.
- **Lệnh đăng ký cho bảng RQ4:** `--drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1` trên
  cùng 6 tệp dev. Bảng phải ghi rõ mẫu số 255/334/237 và việc loại câu này.
- **Mốc đã đo 04/11/2026 (`--variant b0`, ba nguồn độc lập: SA, tester, và bản HEAD `855f842`):** không cờ ⇒ A0 =
  255/334/237, A1–A3b = 256/335/238 (khớp bảng ở mục trước); có cờ ⇒ **cả 5 arm** 255/334/237. Cờ là **no-op với A0**
  (A0 vốn đã tự loại câu đó) ⇒ nếu số A0 đổi khi bật cờ thì là bug. Mốc b0 để đối chiếu: A0 `recall@10=
  0.4765`, `mrr=0.3298`, `ncdg@10=0.3531`, `recall@5=0.3941`, 121 câu không trúng gold.
- **Đây là lệch so với ADR-0013** (luật "bỏ gold không thể trúng **theo từng** arm"): cần **addendum
  ADR-0013** ghi phép so nhiều arm phải cùng mẫu số, và ghi rõ ngoại lệ này **chỉ** cho bảng RQ4. Chưa
  viết addendum ⇒ chưa được chạy lượt đo RQ4 nào.
- **Giữ nguyên, KHÔNG sửa** ở bảng RQ4:
  - `paired_bootstrap` vốn ghép theo giao `qid`; với mẫu số chung thì giao = toàn bộ 255 câu.
  - A3b vẫn chỉ phủ tối đa **0,613** ở `236/2026/NĐ-CP:Điều6` ⇒ **không trúng được ở X=1,0** dù vẫn nằm
    trong mẫu số. Ghi chú ngay dưới bảng: A3b bị phạt ở metric chính, không phải lỗi retriever.
  - Báo **cả** X=1,0 và X=0,5 như ADR-0029; A3b trúng gold đó ở X=0,5.




### 04/11/2026 — Bước 0b: cờ `--drop-gold` (hai tham số) đã xong, mẫu số chung 255/334/237

**File sửa:** `scripts/eval_retrieval.py` (`drop_golds`, `--drop-gold` trong `main`, khoá `--out`), `tests/test_eval_retrieval.py`.
**Không sửa `src/`** — `eval.py`/`scored_golds` giữ nguyên; cờ áp **sau** `scored_golds`, câu hết gold bị loại hẳn.

- Dạng gọi: `--drop-gold <qid> <provision_id>`, **hai tham số tách rời**, `action="append"` + `nargs=2` ⇒ lặp được. Không làm
  dạng ghép `qid:provision_id` (xem mục chốt ngay trên).
- Cặp gõ sai ⇒ `SystemExit` (`--drop-gold: câu '…' không có gold '…'`), kiểm trên gold **đã nạp**, nên vẫn qua được khi
  `scored_golds` đã bỏ gold đó ở arm đang chạy (đúng ca A0).
- Không có cờ ⇒ không thêm dòng in nào, không thêm khoá JSON nào. Có cờ ⇒ in danh sách `qid:provision_id` đã bỏ và dòng
  `mẫu số: <số câu> câu / <gold tuple> gold tuple / <provision> provision gold duy nhất`; `--out` thêm `drop_gold`,
  `gold_tuples`, `unique_gold_provisions`.

**Lệnh đăng ký RQ4 (đúng lệnh phải dùng cho cả 5 arm), chạy `--variant b0`:**

```bash
uv run python scripts/eval_retrieval.py \
  --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl \
  --variant b0 --k 5,10 --drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1
```

| Lần chạy b0 | Câu tính điểm | Gold tuple | Provision gold duy nhất | recall@5 | recall@10 | mrr | ndcg@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Không cờ | 255 | 334 | 237 | 0,3941 | 0,4765 | 0,3298 | 0,3531 |
| Có cờ | 255 | 334 | 237 | 0,3941 | 0,4765 | 0,3298 | 0,3531 |

- **Xác nhận điều kiện A0:** không cờ A0 **đã** tự ra 255 câu — `scored_golds` loại `devset-v1-llm-addr:4` vì gold
  `151/2024/NĐ-CP:Điều25.Khoản1` không cùng nhánh với chunk nào của A0 (`excluded_unretrievable` ghi đúng 1 provision /
  1 câu). Cờ vì thế **no-op với A0**: cùng 255 câu và **cùng từng bit metric**, chỉ thêm 3 khoá JSON (`per_question`,
  `results` trùng khít). Với A1–A3b cờ mới có tác dụng (256→255); **chưa chạy** các arm đó ở lượt này.
- **Bất biến "không cờ ⇒ y như cũ":** chạy bản `HEAD 855f842` (`git show HEAD:scripts/eval_retrieval.py`) và bản mới trên
  cùng 6 tệp dev, `--variant b0`: stdout **trùng từng dòng** (trừ đường dẫn `--out`), JSON trùng **từng giá trị** ở mọi khoá
  (trừ `latency_ms` là số đo đồng hồ tường), 0 khoá lạ.

**Test hợp đồng ở biên CLI** (`tests/fixtures/p3-artifacts`, 2 câu, ~0,9 s):
`test_cli_drop_gold_bo_gold_va_loai_cau_het_gold` — (a) có cờ: gold bị bỏ đúng câu (câu 1 `recall@10` 0,5 → 1,0 vì gold
`Điều21` không trúng), câu 2 hết gold biến mất khỏi `per_question`/`tiers`, mẫu số 2→1 câu, `gold_tuples`/
`unique_gold_provisions` = 1, các khoá còn lại (`corpus`, `configs`, `excluded_unretrievable`, …) không đổi; (b) không cờ:
hai lần chạy cho **hai dict bằng nhau** (bỏ `latency_ms`) và **không** có khoá `drop_gold`/`gold_tuples`.
`test_cli_drop_gold_tu_choi_cap_khong_ton_tai` — cặp gõ sai nổ `SystemExit`.

**Kiểm:** `uv run pytest tests/ -q` → **1032 passed** (18:02); `uv run ruff check` → All checks passed;
`uv run ruff format --check scripts/eval_retrieval.py tests/test_eval_retrieval.py` → 2 files already formatted.

**Chưa kiểm (ghi lại):** chưa chạy A1/A2/A3/A3b với cờ (cần collection/dense — lưới P6-04); chi phí của cờ khi **mọi** câu
bị loại hết (`--drop-gold` xoá sạch gold) chỉ có nhánh `SystemExit`, không có test riêng. Cờ **cấm** dùng cho
RQ1/RQ2/RQ3 — số đã công bố giữ nguyên.

**Kiểm lần ba (SA, 04/11/2026) — đã chạy A0–A3b ở `b0` với bản code mới:** cả 5 arm ra đúng **255 câu / 334 gold tuple /
237 provision**; A0 có cờ trùng **từng khoá** với baseline không cờ (chỉ thêm `drop_gold`/`gold_tuples`/`unique_gold_provisions`);
A1–A3b mất **đúng** câu `devset-v1-llm-addr:4`, mọi dòng `per_question` còn lại **y hệt** baseline của tester
(`/tmp/p7-baseline/*.json`); không cờ thì bản mới trùng hoàn toàn bản HEAD `855f842`. `pytest tests/test_eval_retrieval.py`
→ 39 passed; `ruff check` + `ruff format --check` sạch. Số `b0` có cờ (để đối chiếu sau): A1 `recall@10=0.5059`,
A2 `0.4706`, A3 `0.6373`, A3b `0.6353`.

### 04/11/2026 — Lượt đo RQ4 đầu tiên: b2 × 5 arm × 2 ngân sách, mẫu số chung 255/334/237

Máy Arch (Omarchy), GPU GTX 1660 SUPER 6 GB (chỉ browser + VS Code giữ ~1 GB, không có workload tính toán khác),
Qdrant `v1.19.2` healthy. **Không** commit gì trong mục này; `artifacts/p6-rq4/` là nơi để số (gitignored).

**Pre-flight (đã qua):** `traffic_law_chunks` = **3.190** điểm, mọi điểm mang `corpus = 2026-10-08@bfc575b04422`;
bốn artifact arm dùng **chung** `provisions.jsonl` (`sha256 ce1e0f43…d494`), `chunks.jsonl` khác nhau:
A1 1.676, A2 1.051, A3 1.051, A3b 1.290 chunk — trùng số ticket 02/03 đưa ra.

**Lệnh index (đã sửa vị trí cờ):** cờ chung `--artifacts/--collection` phải đứng **trước** subcommand `index`, đặt sau như
ticket ghi thì argparse báo `unrecognized arguments`:

```bash
uv run python -m traffic_law_chatbot.retrieval.embed_index \
  --artifacts artifacts/p6-a1 --collection a1 index --recreate     # 1.676 điểm, embed 716 s
uv run python -m traffic_law_chatbot.retrieval.embed_index \
  --artifacts artifacts/p6-window/A2 --collection a2 index --recreate   # 1.051 điểm, 611 s
# A3 → a3 (1.051, 790 s); A3b → a3b (1.290, 781 s). A0 dùng lại traffic_law_chunks, KHÔNG --recreate.
```

Số điểm từng collection sau khi nạp = số chunk của arm (**1.676 / 1.051 / 1.051 / 1.290**, đều `green`).
Tổng thời gian index 4 arm: **51 phút** (1660 SUPER không có tensor core, batch 32, `max_seq_length 2048`).

**Lượt eval (10 lượt, mỗi lượt 44–57 s):** `--variant b2`, luôn có
`--drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1`, trên 6 tệp dev. Mọi lượt in
`mẫu số: 255 câu / 334 gold tuple / 237 provision gold duy nhất` và `dense: hạ cấp 0/255 câu` (**dense chạy thật, không
lượt nào rơi về BM25**).

```bash
GOLD=docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl
DROP="--drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1"
# N = 10 (ngân sách sản phẩm, ADR-0018)
uv run python scripts/eval_retrieval.py --gold $GOLD --artifacts <DIR> --collection <ARM> \
    --variant b2 --k 5,10 $DROP --out artifacts/p6-rq4/<arm>-n10.json
# equal-token ~2.000: --k <k_arm>, k_arm = max(5, floor(2000 / p50 n_tokens)) = A0 12, A1 7, A2 5, A3 5, A3b 5
uv run python scripts/eval_retrieval.py --gold $GOLD --artifacts <DIR> --collection <ARM> \
    --variant b2 --k <k_arm> $DROP --out artifacts/p6-rq4/<arm>-eq.json
# <DIR>/<ARM>: docs/corpus/artifacts+traffic_law_chunks | artifacts/p6-a1+a1 | artifacts/p6-window/{A2,A3,A3b}+{a2,a3,a3b}
```

**Bảng — ngân sách N = 10 chunk (mỗi arm một lượt, `b2`):**

| Arm | Câu | R@5 | **R@10** | MRR | nDCG@10 | ΔR@10 so A0 [CI 95%] | p | `config_hash` |
|---|---:|---:|---:|---:|---:|---|---:|---|
| A0 | 255 | 0,3725 | **0,4667** | 0,3149 | 0,3402 | mốc | — | `da7cd78817744376` |
| A1 | 255 | 0,4176 | **0,5216** | 0,3427 | 0,3816 | **+0,0549** [+0,0216, +0,0922] | 0,000 | `da7cd78817744376` |
| A2 | 255 | 0,3529 | **0,4608** | 0,2820 | 0,3218 | −0,0059 [−0,0549, +0,0392] | 0,792 | `da7cd78817744376` |
| A3 | 255 | 0,4882 | **0,6216** | 0,3773 | 0,4286 | **+0,1549** [+0,1039, +0,2118] | 0,000 | `da7cd78817744376` |
| A3b | 255 | 0,4569 | **0,6059** | 0,3641 | 0,4136 | **+0,1392** [+0,0941, +0,1863] | 0,000 | `da7cd78817744376` |

**Bảng — equal-token ~2.000 (k_arm: A0 12, A1 7, A2 5, A3 5, A3b 5; metric là Recall@k_arm, KHÔNG phải Recall@10):**

| Arm | k_arm | Câu | R@k_arm | MRR | nDCG@10 | ΔR@k_arm so A0 [CI 95%] | p | `config_hash` |
|---|---:|---:|---:|---:|---:|---|---:|---|
| A0 | 12 | 255 | 0,4980 | 0,3178 | 0,3403 | mốc | — | `7c2aadea4b3dd796` |
| A1 | 7 | 255 | 0,4745 | 0,3371 | 0,3668 | −0,0235 [−0,0569, +0,0098] | 0,192 | `5ac4e24efcea96d7` |
| A2 | 5 | 255 | 0,3510 | 0,2657 | 0,2845 | −0,1471 [−0,2000, −0,1000] | 0,000 | `c70527e136a0be95` |
| A3 | 5 | 255 | 0,4941 | 0,3591 | 0,3852 | −0,0039 [−0,0549, +0,0471] | 0,906 | `c70527e136a0be95` |
| A3b | 5 | 255 | 0,4549 | 0,3416 | 0,3618 | −0,0431 [−0,0980, +0,0020] | 0,074 | `c70527e136a0be95` |

**Bảng `money_kept` (607 con số tiền ở mức Khoản = mẫu số chung; A0 làm baseline, tính trên artifact A0 hiện tại):**

| Arm | money_kept | tỷ lệ | nguồn |
|---|---:|---:|---|
| A0 | 607/607 | 1,0000 | `artifacts/p6-window/report.json` (baseline, đúng artifact đã commit) |
| A1 | 607/607 | 1,0000 | **đo bổ sung** bằng chính `_diagnose_a0` của `build_window_artifacts.py` trên `artifacts/p6-a1/chunks.jsonl`; phép kiểm là A0 tính lại ra đúng 607/607 trùng `report.json` |
| A2 | 603/607 | 0,9934 | `report.json` |
| A3 | 607/607 | 1,0000 | `report.json` |
| A3b | 607/607 | 1,0000 | `report.json` |

**CỔNG 1 — dense chạy thật:** 10/10 lượt `dense: hạ cấp 0/255 câu`, ứng viên dense ≥ 20 mỗi câu (multi-part cộng dồn:
20/26…40). **A0 khớp `artifacts/p6-pool/b2-pool20.json` từng bit**: 5/5 metric bằng `==` (R@5 0,37254901960784315,
R@10 0,4666666666666667, MRR 0,31491907874260816, nDCG@10 0,34016956893677147) và **0 lệch / 1.275 giá trị** của
`per_question` (255 câu × 5 khoá X=1,0). Tệp pool20 cũ **không có** 5 khoá `@0,5` (đo trước Bước 0) ⇒ phần dư trong
diff là khoá mới, không phải số đổi; ở A0 chúng bằng đúng khoá X=1,0. `config_hash` `da7cd78817744376` trùng.

**CỔNG 2 — cổng đổi mặc định (ADR-0029, chỉ xét A1 hoặc A3):** **QUA CỔNG cho A3, được chạy gold một lượt (P6-05).**
A3: ΔR@10 = +0,1549, **cận dưới CI 95% +0,1039 > 0** ✔ và `money_kept` 607/607 = baseline ⇒ **không giảm** ✔.
A1 cũng qua cả hai điều kiện (cận dưới +0,0216; money_kept 1,0000) nhưng **bị A3 trội ở mọi metric** ở N = 10 ⇒
đề xuất A3, A1 ghi là phương án qua cổng nhưng không được chọn. A2 **không bao giờ là mặc định** (ADR-0012, ADR-0021)
và còn giảm `money_kept` (603/607 = 0,9934). A3b **không phải arm thứ năm** nên không vào cổng.

**Đọc đúng bảng — hai điều bắt buộc ghi cạnh số:**

1. **Ở N = 10, A3 thắng lớn; ở equal-token, lợi thế biến mất** (R@5 0,4941 vs R@12 0,4980 ⇒ Δ −0,0039, p = 0,906):
   cùng ~2.000 token, A3 **không** truy hồi tốt hơn A0. Chênh ở N = 10 là do chunk A3 mang 585 token trung vị (A0: 164) —
   10 chunk của A3 ≈ 5.850 token so ≈ 1.640 token của A0, tức A3 "mua" Recall bằng ngân sách token, đúng cái confound
   ADR-0018 buộc phải tách. MRR/nDCG của A3 vẫn cao hơn ở equal-token (nDCG +0,0449, cận dưới +0,0068 > 0) ⇒ A3 xếp
   hạng **tốt hơn**, không nhiều hơn.
2. **A3b bị phạt ở X = 1,0 tại `236/2026/NĐ-CP:Điều6`** — span của A3b chỉ phủ tối đa **0,613** provision đó nên không
   trúng được ở X = 1,0 (trúng ở X = 0,5). Đây là **giới hạn của arm, không phải lỗi retriever**; A3b vẫn cao hơn A0
   (+0,1392) nên kết luận "A3 không chỉ thắng nhờ header ngoài trần" đứng vững.

**File/việc phát sinh trong lượt này:**

- `scripts/eval_retrieval.py` — thêm **một dòng in** `dense: hạ cấp <n>/<m> câu, ứng viên {...}` khi biến thể có bước
  dense. Lý do: cổng 1 cần chứng minh dense chạy thật, mà harness trước đó **không in** gì về `degraded`; một lượt OOM
  sẽ lặng lẽ rơi về BM25 và số vẫn ra. Chỉ in, không đổi metric.
- `scripts/compare_arms.py` (mới, thuần, có `--help`) — so Δ từng câu giữa các tệp `--out` bằng
  `eval.paired_bootstrap`, in k/`config_hash`/mẫu số, **thoát mã 1** khi mẫu số hoặc tập câu lệch, `--recall-at-k` cho
  cột equal-token. `tests/test_compare_arms.py` — 2 test biên CLI (Δ + CI in đúng; mẫu số lệch ⇒ mã 1).
- `artifacts/p6-rq4/{a0,a1,a2,a3,a3b}-{n10,eq}.json` + `.log` (gitignored) — số thô và stdout từng lượt.

**Chưa kiểm / còn nợ:** chưa chạy **gold** (`docs/gold/gold-100.md`) — chờ quyết định P6-05; chưa đo `cat_provision`/
`missing_lead_in` cho A1 (A2/A3/A3b đã có trong `report.json`); p50 n_tokens của A1 dùng lại số ticket 03 (253) chứ không
đo lại trong lượt này; `money_kept` của A1 là số **đo bổ sung bằng script phụ** (không nằm trong report artifact).
