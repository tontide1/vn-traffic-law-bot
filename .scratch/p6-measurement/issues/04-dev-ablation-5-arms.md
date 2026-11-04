# 04: Dev A0–A3 + A3b × 2 ngân sách + cổng đổi mặc định (RQ4)

**What to build:** index **bốn arm đăng ký trước (A0, A1, A2, A3)** cộng **lượt nhạy cảm A3b** rồi chạy bảng ablation RQ4 trên
**dev set** — cùng variant, cùng model nhúng, cùng tokenizer BM25, **retrieval-only**.

Cách gọi tên phải giữ đúng đăng ký trước: ADR-0029 ghi "**bốn arm** A0–A3" và A3b là "lượt nhạy cảm của A3, **không phải
arm thứ năm**". Ticket này và các ticket sau không được gọi A3b là arm thứ năm — cổng đổi mặc định chỉ xét **A1 hoặc A3**.

- **Index mỗi arm:** `python -m traffic_law_chatbot.retrieval.embed_index index --artifacts <dir> --collection <arm>
  --recreate`, cộng một `ChunkIndex` BM25 riêng (BM25 không đi Qdrant). Mã Bản corpus lệch ⇒ cần
  `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1`. RQ4 **không** đụng PG.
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

- [ ] 4 collection Qdrant (+1 cho A3b) và 4 ChunkIndex BM25 (+1) dựng lại được bằng lệnh, ghi `config_hash` + mã corpus từng arm
- [ ] Bảng đủ A0/A1/A2/A3 + A3b × 2 ngân sách, mỗi ô có Δ + CI 95% → Comments (và `artifacts/`, không commit); cột equal-token ghi `k_arm` của từng arm
- [ ] Bảng `money_kept` cho A0–A3 + A3b, baseline A0 đặt cạnh
- [ ] Kết luận cổng ghi rõ **đề xuất hay không**, kèm lý do theo ba điều kiện; dòng A2 ghi "không bao giờ là mặc định"
- [ ] Không số nào của arm nào bị trích từ probe cũ (`/tmp/a1-probe`) hay từ ADR-0016

**Blocked by:** 01 (luật trúng), 02 (artifact A2/A3/A3b), 03 (artifact A1)

**Chạy trên:** Arch (dense thật + Qdrant).

**Status:** needs-triage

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
- **Cách làm (phải xong trước lượt đo đầu):** thêm cờ `--drop-gold <qid>:<provision_id>` (lặp được) vào
  `scripts/eval_retrieval.py`, áp **sau** `scored_golds`; câu hết gold thì loại hẳn (luật `scored_golds`
  sẵn có). Cờ này **không** được dùng cho RQ1/RQ2/RQ3 — số đã công bố của các RQ đó giữ nguyên.
- **Lệnh đăng ký cho bảng RQ4:** `--drop-gold devset-v1-llm-addr:4:151/2024/NĐ-CP:Điều25.Khoản1` trên
  cùng 6 tệp dev. Bảng phải ghi rõ mẫu số 255/334/237 và việc loại câu này.
- **Đây là lệch so với ADR-0013** (luật "bỏ gold không thể trúng **theo từng** arm"): cần **addendum
  ADR-0013** ghi phép so nhiều arm phải cùng mẫu số, và ghi rõ ngoại lệ này **chỉ** cho bảng RQ4. Chưa
  viết addendum ⇒ chưa được chạy lượt đo RQ4 nào.
- **Giữ nguyên, KHÔNG sửa** ở bảng RQ4:
  - `paired_bootstrap` vốn ghép theo giao `qid`; với mẫu số chung thì giao = toàn bộ 255 câu.
  - A3b vẫn chỉ phủ tối đa **0,613** ở `236/2026/NĐ-CP:Điều6` ⇒ **không trúng được ở X=1,0** dù vẫn nằm
    trong mẫu số. Ghi chú ngay dưới bảng: A3b bị phạt ở metric chính, không phải lỗi retriever.
  - Báo **cả** X=1,0 và X=0,5 như ADR-0029; A3b trúng gold đó ở X=0,5.



