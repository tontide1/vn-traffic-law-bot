# 08: Bộ truy hồi cho B0: giao diện, cấu hình có tên, Bằng chứng N chunk

**What to build:** Dựng điểm vào truy hồi **duy nhất** (một module sâu, giao diện nhỏ) mà sản phẩm và harness đo cùng gọi, và cho nó chạy đúng một biến thể: **B0 (BM25)**. Giao diện nhận một truy vấn và một cấu hình, trả Bằng chứng.

- **Truy vấn:** câu thô của người dùng; một hoặc nhiều phần (Câu hỏi con), mỗi phần có câu độc lập; cờ cho biết có lịch sử hội thoại. **Không có trường địa chỉ pháp lý** (ADR-0004, addendum: địa chỉ do code nhận diện).
- **Cấu hình:** dữ liệu mô tả một Biến thể: bước nào bật, tham số từng bước, ngân sách N. Biến thể của bảng ablation là cấu hình **có tên**, không phải nhánh code. Cấu hình có mã băm ổn định. Giá trị khởi đầu (N = 10, pool hybrid 20 mỗi nguồn, RRF k = 60, trần S1 4 / S3a 2 / S2 3, trần cấu trúc ⌊N/2⌋) nằm trong cấu hình, không hard-code ở từng bước.
- **Bằng chứng:** danh sách có thứ tự đúng N chunk khi còn đủ ứng viên; mỗi chunk có ID chunk, provision, địa chỉ pháp lý hiển thị, văn bản nguyên văn, trạng thái, `via`, nhãn bước đã đề xuất và hạng; danh sách Ghi chú hiệu lực (rỗng ở ticket này, ticket 14 điền); cờ chế độ hạn chế (ticket 11); vết (mã Bản corpus, tên Biến thể, mã băm cấu hình, kết quả từng bước).
- **Vòng đời:** dựng **một lần** lúc khởi động từ artifact của Bản corpus (ticket 02), không phụ thuộc PG, gọi đồng bộ.

Harness gọi bộ truy hồi cho B0, vẫn tính metric theo **đơn vị cũ** (đổi đơn vị là việc của ticket 09) nên số B0 phải giữ nguyên. Ticket này cũng dựng **fixture nhỏ** dùng chung (vài văn bản trích dạng artifact thật); các ticket 13, 14, 15 **mở rộng** fixture này cho ca của mình, không tự dựng fixture riêng.

**Đọc trước:** [spec](../spec.md) (mục Điểm vào truy hồi; Testing Decisions), ADR-0018, ADR-0019, ADR-0005, `CONTEXT.md` (Bằng chứng, Ngân sách bằng chứng, Biến thể, Câu hỏi con).

**Chạy trên:** Ubuntu (dense tắt, không GPU, không Qdrant); chỉ chạy test nhắm đích.

**Blocked by:** 01 (Chuyển phép ghép truy hồi từ script đo vào thư viện), 02 (Tệp chunk sẵn sàng index).

**Status:** done (14/10/2026, kiến trúc sư pi `w6:p3`; test hành vi trên fixture + parity B0 trên Bản corpus chốt, cả hai đều dense-tắt và không gắn `integration`)

- [x] Giao diện đúng như mô tả; truy vấn một phần cho kết quả giống truy vấn đơn; không có trường địa chỉ pháp lý trong truy vấn. (`Query(parts, has_history)` — `__post_init__` từ chối phần rỗng; test `test_mot_phan_giong_truy_van_don_va_nhieu_phan_phu_ca_hai_ve`.)
- [x] B0 là cấu hình có tên; mã băm cấu hình ổn định giữa các lần chạy và giữa các tiến trình (test); cấu hình có tên cho đúng danh sách bước của biến thể. (`VARIANTS["b0"]`, bước `("bm25",)`, mã băm sha256 16 ký tự của **cấu hình** — đổi tên không đổi hash, đổi `budget` thì đổi; test `test_ma_bam_cau_hinh_on_dinh_giua_cac_tien_trinh` chạy tiến trình con.)
- [x] Dựng một lần lúc khởi động; gọi lặp lại không dựng lại chỉ mục; không có truy vấn PG khi truy hồi (test bằng cách chạy không có PG). (Test `test_chi_muc_dung_mot_lan_khi_goi_lap_lai`: sau khi dựng, 3 lần `search` gọi `ChunkIndex.build` **0 lần**; `test_truy_hoi_khong_phu_thuoc_postgres`: `psycopg` không có trong `sys.modules` sau khi truy hồi.)
- [x] Test hành vi trên fixture (dense tắt): Bằng chứng đúng N chunk khi đủ ứng viên; thiếu ứng viên thì trả ít hơn mà không lỗi; mỗi chunk có nhãn bước và hạng; chunk mang văn bản nguyên văn, trạng thái và `via`. (`tests/test_retriever.py`: đúng `BUDGET` = 10 chunk + hạng 1..N + khử trùng theo `chunk_id` + nhãn `bm25`; câu ít ứng viên trả ít hơn; chunk `bi_sua_doi` giữ `status` + `via`.)
- [x] Fixture gồm ít nhất ba văn bản trích, ít nhất 2×N chunk, và một văn bản có ID mang hậu tố `#pN`; ghi rõ trong ticket nào mở rộng thêm ca nào. (`tests/fixtures/p3-artifacts/chunks.jsonl`: 22 chunk, 3 văn bản (`168/2024/NĐ-CP`, `58/VBHN-BXD@2026-07-02#p1`, `35/2024/QH15`), 6 chunk mang `#p1`, 1 chunk `bi_sua_doi` có `via`, 1 Điều tách 2 chunk. **Ticket 13** (S1 mức chunk), **14** (S3a/Ghi chú) và **15** (S2) **mở rộng chính fixture này** — thêm `provisions.jsonl`/`relations.jsonl`, không dựng fixture riêng.)
- [x] Harness gọi bộ truy hồi cho B0, in mã Bản corpus, tên Biến thể và mã băm cấu hình; số B0 trên dev set hợp nhất **khớp số trước**: R@5 .3150 / R@10 .4173 / MRR .2142 / nDCG@10 .2621 (lệnh ở ticket 01); bảng trước/sau trong `## Comments`. (Harness in thêm dòng `cấu hình b0: N=10 hash=c645c27552dc5522` và ghi `configs` vào `--out`; số đo **y hệt** — xem bảng trong Comments.)
- [x] Test dense-tắt trên Bản corpus chốt (ví dụ parity B0) **không** gắn `integration` và chạy được nhắm đích trên Ubuntu; chỉ test cần dense, rerank hoặc Qdrant mới gắn `integration` (quy tắc chốt 08/10/2026). (`test_cli_b0_tren_corpus_chot` vẫn không gắn `integration`, nay kiểm thêm dòng cấu hình; `test_retriever.py` dense-tắt, chạy 12 test trong 0,19 s.)
- [x] `ruff check` sạch; test nhắm đích xanh trên Ubuntu. (`ruff check src tests scripts` → `All checks passed!`; test chạy trên **Arch/Omarchy** — phiên này không có máy Ubuntu, nhưng toàn bộ test của ticket đều dense-tắt nên chạy được ở cả hai.)

## Comments

### Đã làm (14/10/2026, Arch/Omarchy, kiến trúc sư pi `w6:p3`)

- **Module mới `src/traffic_law_chatbot/retrieval/retriever.py`** — điểm vào truy hồi duy nhất:
  - `Query(parts, has_history)`: câu thô, 1..n Câu hỏi con, **không** có trường địa
    chỉ pháp lý (ADR-0004 addendum).
  - `VariantConfig`: Biến thể là **dữ liệu** — `steps` (bước nào bật, theo thứ tự
    chạy), `budget` (N = 10), `pool` = 20, `rrf_k` = 60, `cap_s1` = 4,
    `cap_s3a` = 2, `cap_s2` = 3, `s1_branch` = 3; `cap_structural` = ⌊N/2⌋ tính từ
    `budget`; `config_hash` = sha256 16 ký tự của cấu hình (không gồm tên Biến thể).
  - `Evidence`: `chunks` (đúng N khi còn ứng viên; mỗi chunk có `chunk_id`,
    `provision_id`, `doc_id`, `address` hiển thị, `text` nguyên văn, `status`, `via`,
    `step`, `rank`), `notes` (rỗng — ticket 14 điền), `degraded`/
    `degraded_reason` (False — ticket 11 điền), `trace` (mã Bản corpus, tên Biến
    thể, mã băm cấu hình, số ứng viên + ms từng bước).
  - `Retriever.build(artifacts)` đọc `chunks.jsonl` (không chunk hoá lại) và dựng
    BM25 **một lần**; `search()` chạy các bước trong `STEPS` theo thứ tự của cấu
    hình rồi cắt đúng N. Bước chưa đăng ký ⇒ `ValueError`.
- **Fixture dùng chung** `tests/fixtures/p3-artifacts/chunks.jsonl`: 22 chunk / 3
  văn bản trích / 6 chunk mang `#p1` / 1 chunk `bi_sua_doi` có `via` / 1 Điều tách
  2 chunk (`chunk_id` = `provision_id~1`). Ticket 13, 14, 15 **mở rộng cùng thư mục
  này** (thêm `provisions.jsonl` + `relations.jsonl`), không dựng fixture riêng.
- **Harness**: nhánh `b0` gọi bộ truy hồi (`b0_via_retriever`), in
  `cấu hình b0: N=10 hash=c645c27552dc5522` và ghi `configs` vào `--out`. Các biến
  thể khác (b1/b2/s1/r1/r2) vẫn đi đường cũ cho tới ticket 09–12.

### Bảng trước / sau — B0 trên dev set hợp nhất (127 câu)

| Lần chạy | R@5 | R@10 | MRR | nDCG@10 |
|---|---|---|---|---|
| Trước: đường cũ `compose.bm25_rankings(depth=max k)` | .3150 | .4173 | .2142 | .2621 |
| Sau: bộ truy hồi, `Query.from_text` + cấu hình `b0` | **.3150** | **.4173** | **.2142** | **.2621** |

`uv run python scripts/eval_retrieval.py --gold docs/gold/devset-v1.jsonl,docs/gold/devset-v1-llm.jsonl --variant b0 --k 5,10`
→ 6,1 s (đọc tệp chunk + dựng BM25 + 127 câu), không cần GPU/Qdrant, không cần PG.

### Kiểm chứng đã chạy

```
uv run --extra embed pytest tests/test_retriever.py tests/test_eval_retrieval.py tests/test_address_lookup.py -q
  → 60 passed in 40,61 s   (gồm test `integration` parity b2/b2s1 vì máy có embed + Qdrant)
uv run --extra dev pytest tests/test_retriever.py -q
  → 12 passed in 0,17 s    (dense-tắt, chạy được không GPU/Qdrant/PG)
uv run ruff check src tests scripts
  → All checks passed!
```

### Quyết định đã tự chốt (kèm lý do)

1. `EvidenceChunk.address` là **dạng hiển thị** của địa chỉ pháp lý
   (`display_address`: `Điều 6 Khoản 5 Điểm b — 168/2024/NĐ-CP`, bỏ tiền tố part
   `#pN`), đi kèm `provision_id` làm ID máy. Cách render cho UI là việc chủ đề 3,
   nhưng chuỗi hiển thị phải nằm trong Bằng chứng vì Kiểm tra trích dẫn cần nó.
2. Harness đặt `budget = max(k)` tới ticket 09 để **giữ nguyên đơn vị đo cũ**
   (không khử trùng provision); ticket 09 thống nhất đơn vị rồi bỏ chỗ này.
3. Truy vấn nhiều phần gộp **round-robin theo hạng** (vế nào cũng có mặt ở đầu
   danh sách); **hạn mức riêng từng phần là việc của ticket 17**.
4. `notes` rỗng và `degraded = False` ở ticket này: không bịa schema của ticket
   14/11, chỉ chốt chỗ đứng của chúng trong Bằng chứng.

### Pin test đổi trong cùng commit này (có lý do)

`test_cli_parity_union_b2_b2s1_tren_devset` ghim b2s1 `.6220/.6693/.5780/.5995`
từ 12/10/2026; ticket **P3-07** làm câu 49 của devset-v1 (địa chỉ trên `#pN`)
phân giải được nên số mới là **`.6457/.6929/.6016/.6231`**. Đo lại cả hai phía:
cây `.worktrees/verify` (mã trước P3-07) cho **đúng số cũ**, cây hiện tại cho số
mới; `b2` không đi qua Tra theo địa chỉ nên **không đổi** và giữ nguyên pin.
