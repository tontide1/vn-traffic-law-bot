# Đăng ký trước — bảng ablation P3 (Biến thể có tên, quy tắc bật bước, lưới tune)

**Trạng thái:** đăng ký trước (pre-registration). Tài liệu này **phải đọc được như
thể viết trước khi có bất kỳ số đo hybrid nào**; nó không được định hình bởi kết quả
của ticket 12 (rerank), 15 (S2) hay 16 (S3b). Sau khi có số, **không đổi** quy tắc,
lưới tune hay tầng nhắm tới (ADR-0019).

**Mốc đăng ký trước:** commit `05424f477323d7f7df897739246351d5be0f91bb`
(2026-10-08) — commit chứa `docs/adr/0018-fixed-evidence-budget-across-variants.md`,
`docs/adr/0019-stage-ship-rule-burden-of-proof.md` và
`.scratch/p3-retrieval-seam/spec.md`. Quy tắc bật bước, lưới tune S2 và tầng nhắm
tới đã nằm trong ADR-0019 + spec ở commit đó.

**Tài liệu này bổ sung gì:** chỉ **danh sách Biến thể có tên** (tên, bước, tham số,
trần các bước, N, hạn mức Câu hỏi con) thành một tài liệu riêng, cộng bảng ánh xạ
hàng ablation → Biến thể và bước liền trước. Không thêm quy tắc mới.

**Commit chứa tài liệu này: `d465f6d`
Ngày soạn:** 2026-10-14. **Commit chứa tài liệu này:** điền sau khi kiến trúc sư
commit (phải có **trước** phép đo hybrid đầu tiên của ticket 18).

## 1. Ngân sách bằng chứng (ADR-0018)

- Mọi Biến thể xuất **đúng N = 10 chunk** khi còn đủ ứng viên; Recall@N, MRR,
  nDCG@10 tính trên danh sách đó.
- Các bước **cấu trúc** (Tra theo địa chỉ S1, Hiệu lực S3a, Mở rộng tham chiếu S2)
  **thay chỗ** ứng viên điểm thấp nhất, **không cộng thêm**; tổng ô cấu trúc
  ≤ ⌊N/2⌋ = 5; hybrid giữ ≥ N − ⌊N/2⌋ = 5 ô; ô một bước không lấp được thì trả lại
  ứng viên kế tiếp nên danh sách luôn đủ N khi còn ứng viên.
- Ghi chú hiệu lực (S3a) **không chiếm ô** trong N.
- Hạn mức **Câu hỏi con**: `part_quota = 0` ⇒ chia đều N cho các phần
  (`ceil(N / số phần)`); mỗi phần chạy pipeline riêng rồi gộp theo hạn mức, khử
  trùng theo chunk. Một phần ⇒ y hệt truy vấn đơn.

## 2. Quy tắc bật bước trong sản phẩm (ADR-0019)

Mặc định **mọi bước vượt trên baseline hybrid đều TẮT**. Một bước được bật khi, trên
**dev set** (không dùng gold, ADR-0009):

1. trên **tầng câu hỏi mà bước đó nhắm tới**, **cận dưới khoảng tin cậy 95%** (paired
   bootstrap theo câu) của **hiệu so với bước liền trước** lớn hơn 0 ở **Recall@N
   hoặc MRR**;
2. trên **toàn dev set**, khoảng tin cậy 95% của hiệu **không nằm hoàn toàn dưới 0**;
3. **độ trễ p50/p95 và chi phí** đã được ghi lại.

Bước vì **đúng đắn** (S3a: không trích provision đã bãi bỏ, ghi chú khi bị sửa đổi
hoặc chưa có hiệu lực) **không xét theo Recall** mà theo **test tất định**.

Kết quả **âm** vẫn được báo cáo trong bảng ablation; bước không qua quy tắc chỉ bị
tắt trong sản phẩm, không bị xoá khỏi bảng.

## 3. Tầng câu hỏi mà mỗi bước nhắm tới

| Bước | Tầng nhắm tới (điều kiện 1 của ADR-0019) |
|---|---|
| Tra theo địa chỉ (S1) | câu **nêu địa chỉ pháp lý** (tầng `L1`, `L1/llm-addr`, nhãn `S1` ở gold nháp) |
| Mở rộng tham chiếu (S2) | **lớp L3** (câu cần nhiều provision; gồm tầng `L3` template và `L3/llm-ref`) |
| Chuẩn hoá truy vấn (S3b) | **nhóm 0-hit / đời thường** (`L2/colloquial`; gold nháp 10 câu 0-hit) |
| Rerank (R1/R2) | **toàn dev set** (không có tầng riêng); RQ2 |
| Hiệu lực (S3a) | không theo Recall — **test tất định** (ticket 14) |

Câu chỉ nêu văn bản (không Điều) là nhánh riêng của S1: **không thêm chunk**, chỉ
phân hoạch ổn định chunk thuộc văn bản đó lên đầu, **sau rerank**.

## 4. Biến thể có tên (tại thời điểm đăng ký)

Tham số chung: `budget` N = 10, `pool` = 20 mỗi nguồn (BM25, dense), `rrf_k` = 60,
`cap_structural` = ⌊N/2⌋ = 5, `part_quota` = 0 (chia đều N), `cap_s1` = 4,
`cap_s3a` = 2, `cap_s2` = 3 (= `e`), `s1_branch` = 3 (số chunk của nhánh Điều),
`s2_seeds` = 2 (= `m`), `s3b_table` = bảng thật
`docs/corpus/query_normalization.toml`, `rerank_pool` R1 = 20 / R2 = 10.

| Biến thể | Bước (theo thứ tự chạy) | Tham số riêng | Trần áp dụng |
|---|---|---|---|
| `b0` | `bm25` | — | — |
| `b1` | `dense` | — | — |
| `b2` | `bm25` → `dense` → `rrf` | `rrf_k` = 60 | — |
| `b2r1` | `bm25` → `dense` → `rrf` → `rerank` | `rerank` = r1, `rerank_pool` = 20 | — |
| `b2r2` | `bm25` → `dense` → `rrf` → `rerank` | `rerank` = r2, `rerank_pool` = 10, `r2_weights` = `artifacts/reranker/checkpoint-4500` | — |
| `r1` | `bm25` → `dense` → `rrf` → `rerank` → `s1` | `rerank` = r1, `rerank_pool` = 20 | `cap_s1` = 4, `s1_branch` = 3 |
| `r2` | `bm25` → `dense` → `rrf` → `rerank` → `s1` | `rerank` = r2, `rerank_pool` = 10, `r2_weights` như trên | `cap_s1` = 4, `s1_branch` = 3 |
| `s1` | `s1` | — | `cap_s1` = 4, `s1_branch` = 3 |
| `b2s1` | `bm25` → `dense` → `rrf` → `s1` | — | `cap_s1` = 4, `s1_branch` = 3 |
| `b2s3a` | `bm25` → `dense` → `rrf` → `s3a` | `today` = ngày hệ thống (bảng hiệu lực tương lai) | `cap_s3a` = 2 |
| `b2s1s2` | `bm25` → `dense` → `rrf` → `s1` → `s2` | `s2_seeds` = 2 (`m`), `cap_s2` = 3 (`e`) | `cap_s1` = 4, `cap_s2` = 3, tổng ≤ 5 |
| `b2s3b` | `s3b` → `bm25` → `dense` → `rrf` | `s3b_table` = bảng thật | — (không chiếm ô) |

Ghi chú: `s3b` chạy **trước** hybrid để cùng chuỗi truy vấn đi vào **cả BM25 lẫn
dense**; nó **không** lọc theo nhãn loại phương tiện rút từ cấu trúc (ADR-0004,
addendum). `s3b` chỉ áp dòng có `status = "đã duyệt"` của bảng; dòng `đề xuất` vô
hiệu ⇒ nếu bảng chưa có dòng `đã duyệt` thì hàng S3b là **no-op** và được ghi là
**"chưa đo"**.

Biến thể của bảng ablation là **dữ liệu** (một `VariantConfig` có tên), không phải
nhánh code. Mã băm cấu hình (`config_hash`) do harness in ở mỗi lần chạy
(`cấu hình <tên>: N=… hash=…`) và được ghi lại trong báo cáo ablation.

## 5. Ánh xạ hàng ablation → Biến thể + bước liền trước

| Hàng | Biến thể | Bước liền trước (để tính hiệu) |
|---|---|---|
| B0 | `b0` | — |
| B1 | `b1` | `b0` |
| B2 | `b2` | `b1` |
| R1 | `b2r1` | `b2` |
| R2 | `b2r2` | `b2` (chưa có trọng số ⇒ ghi "chưa đo") |
| S1 | `b2s1` | `b2` |
| S2 | `b2s1s2` | `b2s1` |
| S3a | `b2s3a` | `b2` (kết luận theo **test tất định**, không theo Recall) |
| S3b | `b2s3b` | `b2` |

Hàng R1 dùng lại số đo của ticket 12 (đơn vị mới: text chunk, pool 20) cho dev hợp
nhất; ticket 18 chỉ **bổ sung** các tầng mới (câu ghép, đời thường/0-hit) bằng cùng
cấu hình, và ghi lại kết luận của R1 theo đúng quy tắc ở mục 2 — kể cả khi đó là
**kết quả âm** (âm vẫn nằm trong bảng, không bị xoá).

## 6. Lưới tune S2 (đăng ký trước)

- Lưới nhỏ, chạy trên **dev set** (không dùng gold, ADR-0009):
  `m` = `s2_seeds` ∈ **{1, 2, 3}** × `e` = `cap_s2` ∈ **{2, 3, 5}** (9 điểm).
- Chọn **một** cấu hình S2 theo quy tắc ADR-0019 ở tầng **L3** (điều kiện 1), rồi
  **đóng băng**: nếu ở hybrid không có tăng có ý nghĩa ở lớp L3 thì S2 thành **kết
  quả âm của RQ1** và không tune thêm.
- S2 là bản tối thiểu, **mặc định tắt**: hạt giống = top-`m` ứng viên **nội dung**
  sau gộp; theo **cả hai hướng cạnh** (ra và vào) của Quan hệ tham chiếu; mỗi đích
  lấy top-1 chunk trong nhánh theo điểm **BM25**; tối đa `e` ô; bỏ đích bị bãi bỏ.

## 7. Thứ tự cắt khi trễ (PLAN)

Nếu trễ, cắt theo thứ tự: **fine-tune reranker (R3)** → **S3b** → **S2**. Khi một
ticket bị cắt, hàng tương ứng trong bảng ghi **"chưa đo"** và bước đó bỏ khỏi danh
sách "Blocked by" của ticket 18.

## 8. Ngoài phạm vi đăng ký này

- Fine-tune R3 (Kaggle T4) — ngoài ticket 18.
- **Chạy gold chính thức**: gold còn nháp chờ chủ dự án duyệt; ticket 18 chỉ ghi
  **cấu hình đã chọn** và **lệnh chạy gold một lần** để dùng sau khi duyệt.
- Đổi trần chunk 1024 (phải mint Bản corpus mới), nhãn loại phương tiện trong
  truy hồi, tra theo địa chỉ không kèm số hiệu.
