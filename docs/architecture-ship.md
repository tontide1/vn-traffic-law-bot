# Kiến trúc đang ship — pipeline RAG chatbot luật giao thông

Mô tả cấu hình đang chạy thực tế (bản ship), tóm lược từ bộ sơ đồ `docs/diagrams/rag-pipeline-ship/` và deck `slide/tien-do-22-11/`. Số liệu đánh giá chi tiết ở `docs/khung-production-muc-tieu-2.md`; quyết định thiết kế ở `docs/adr/`.

**Cấu hình ship một dòng**: A0 (chunking provision-tree) · dense + BM25/RRF (B2) · Jev `rc20` rerank · S1 (địa chỉ pháp lý) · S3a (hiệu lực) · G1 (kiểm trích dẫn tất định).

---

## 1. Tổng quan ba tầng

| Tầng | Khi nào chạy | Việc |
|---|---|---|
| Lập chỉ mục (Indexing) | Một lần khi dựng hệ thống | Văn bản → provision → chunk → chỉ mục BM25 + vector dense |
| Truy hồi (Retrieval) | Mỗi lượt hỏi | Phân loại → phân tích → truy hồi song song → RRF → rerank → cấu trúc → N = 10 chunk |
| Tạo sinh (Generation) | Mỗi lượt hỏi | Sinh câu trả lời → kiểm trích dẫn tất định → trả lời / từ chối |

Sơ đồ tổng quan: `docs/diagrams/rag-pipeline-ship/rag-pipeline-ship.{html,svg,png}`.

## 2. Tầng 1 — Lập chỉ mục

Luồng: **50 văn bản pháp luật** (HTML từ vbpl.vn + PDF công báo) → **trích xuất & làm sạch** (tách Điều › Khoản › Điểm) → **32.040 provision** (4.947 quan hệ tham chiếu, kèm trạng thái hiệu lực và ghi chú sửa đổi) → **chunking phân hoạch cây** → **chỉ mục hai nhánh**.

### 2.1. Chunking phân hoạch cây (A0, trần 512)

- Đơn vị chunk là **provision và toàn bộ cây con của nó** (leaf-node): vượt trần 512 token thì tách theo Khoản; lá (Điểm / Khoản không có con) vẫn vượt thì cắt theo ranh giới khoản được trích trong chỉ thị sửa đổi, rồi theo ranh giới câu; phần dư thành chunk `#tail` riêng. Vượt trần cứng `max_len = 1024` ⇒ báo lỗi, không cắt cụt thầm lặng (artifact ship: max thực đo **763 token** — `chunks.jsonl`).
- **Lời dẫn của mọi cha (Điều, Khoản) được mang vào chunk của con** — chunk đọc độc lập vẫn hiểu ngữ cảnh.
- Header mỗi chunk = nhãn văn bản (số hiệu, ngày hiệu lực) + tiêu đề Điều + Lời dẫn cha.
- Kết quả: **3.190 chunk từ 32.040 provision**; ranh giới provision giữ đúng 99,93 %; token đếm bằng embed tokenizer trên artifact ship: mean 197 · trung vị 164 · p95 434 · max 763 (số mean 301/p95 542 trong Bảng 1c dùng bộ đếm chưa truy được nguồn — xem chú giải Bảng 1c trong `docs/research/khung-production-muc-tieu-2.md`).

### 2.2. Chỉ mục hai nhánh

- **BM25 (tự viết)**: `k1 = 1,5`, `b = 0,75`, unigram + bigram (xấp xỉ từ ghép tiếng Việt); số hiệu và địa chỉ pháp lý (`168/2024/NĐ-CP`, `Điều 5`, `điểm a`) giữ nguyên một token, không tách lại; không bỏ stopword ("không đội mũ" ngược nghĩa "đội mũ"); chuẩn hoá NFC + chữ thường; dựng một lần khi khởi động.
- **Vector dense**: `AITeamVN/Vietnamese_Embedding` (0,57 B) — vector **1.024 chiều, độ đo cosine**, lưu trong **Qdrant**; truy vấn lúc hỏi nhúng câu hỏi bằng chính model này.
- Hai nhánh cùng một mã phiên bản dữ liệu; lệch mã là từ chối chạy.

Sơ đồ chi tiết: `docs/diagrams/rag-pipeline-ship/rag-indexing-detail.*`.

## 3. Tầng 2 — Truy hồi

Luồng mỗi lượt hỏi (biến thể `rjs3a`):

1. **Phân loại câu hỏi — model Jev**: chào hỏi, ngoài chủ đề, prompt injection. Injection ≥ 0,70 ⇒ từ chối trước khi chạm index; khớp câu trả lời dựng sẵn ≥ 0,90 ⇒ trả lời tức thì, bỏ qua truy hồi và generator. Lớp ý định đang tắt (ngưỡng chưa chốt).
2. **Phân tích câu hỏi — analyzer**: `DeepSeek V4.1 Flash` (dự phòng `GLM 5.3 Flash`), tách câu hỏi nhiều phần thành các phần truy hồi độc lập, chuẩn hoá cách gọi (loại xe, viết tắt pháp lý).
3. **Truy hồi song song**: BM25 ∥ dense trên chỉ mục dựng sẵn.
4. **RRF gộp hạng**: Reciprocal Rank Fusion, `k = 60` — hai nhánh ảnh hưởng cân bằng, không một nhánh áp đảo.
5. **Rerank — Jev `rc20`**: pool **20 ứng viên**, mỗi ứng viên một xác suất, một lượt gọi duy nhất cho cả pool.
6. **Bước cấu trúc**: **S1** — tra theo địa chỉ pháp lý (câu nêu "Điều 6 khoản 5 điểm i" ⇒ lấy đúng provision lên đầu bất chấp điểm số, trần 4 ô); **S3a** — hiệu lực + ghi chú sửa đổi (ưu tiên provision còn hiệu lực, trần 2 ô); tổng ô cấu trúc ≤ 5.
7. **Bằng chứng**: cắt đúng **N = 10 chunk** — toàn bộ ngữ cảnh generator được phép dùng.

Không bật ở bản ship: S2 (mở rộng tham chiếu chéo — đo thật −0,002 R@10, p 0,401), Graph RAG (mô phỏng +2 % chất lượng đổi +60 % chi phí, trượt 2/9 cổng), tầng S3b (chuẩn hoá truy vấn — chỉ dùng khi đo RQ1/RQ4).

Sơ đồ chi tiết: `docs/diagrams/rag-pipeline-ship/rag-retrieval-detail.*`.

## 4. Tầng 3 — Tạo sinh

1. **Sinh câu trả lời (generator)**: `DeepSeek V4.1 Flash` (thinking low; dự phòng `GLM 5.3 Flash`), prompt đóng băng riêng cho từng model, gọi qua OpenRouter.
2. **Kiểm tra trích dẫn (tất định — G1)**: mỗi câu phải có chỉ số `[n]` hợp lệ; **số tiền phải khớp nguyên văn provision**; không sửa trích dẫn, không bịa thêm. Trượt ⇒ sinh lại đúng một lần; **trượt lần hai ⇒ từ chối**.
3. **Trả lời kèm trích dẫn**: luôn có ≥ 1 trích dẫn (traceability 1,000 trên 600 câu); ghi trace + chi phí từng lượt.

Sơ đồ chi tiết: `docs/diagrams/rag-pipeline-ship/rag-generation-detail.*`.

## 5. Model đang dùng

| Model | Vai | Ghi chú |
|---|---|---|
| DeepSeek V4.1 Flash | Analyzer + generator | Một LLM cho hai vai; dự phòng GLM 5.3 Flash |
| Jev `rc20` | Gate + rerank | Model trả quyết định có xác suất, không sinh văn bản; đi qua OpenRouter System One (ADR-0024) |
| AITeamVN/Vietnamese_Embedding | Dense retrieval + nhúng câu hỏi | 1.024 chiều, cosine |
| BM25 tự viết | Truy hồi từ khoá | k1 1,5 · b 0,75 · unigram + bigram |

Không dùng ở ship: `AITeamVN/Vietnamese_Reranker` (cross-encoder — hơn +0,015 MRR nhưng 12,3 s p95 và 3,1× chi phí so Jev, Bảng 3B; phép so cùng pool ứng viên — phép so cùng pipeline `r1s3a` chưa đo, xem Bảng 4a).

## 6. Kết quả cấu hình này

Đạt cả 9 cổng nghiệm thu (ngưỡng đặt trước khi đo — Bảng 0):

- Recall@10 **0,878** (gold 600) · Answer Correctness macro **0,792** · Citation Precision **0,896**
- Legal Validity **0,912**; trích provision `repealed` (đã bãi bỏ) **0/1.740** — riêng status `superseded` (bị thay thế, chưa bãi bỏ): 36/1.740 (Bảng 7)
- End-to-End p95 **14,2 s** · $/câu **$0,00094** · VRAM peak **4,2 GB** · Error Rate **0,40 %**

Số liệu chi tiết, ablation và so sánh: `docs/research/khung-production-muc-tieu-2.md`.

## 7. Giá trị token ngân sách một lượt

| Ngân sách | Giá trị |
|---|---|
| Bằng chứng đưa vào prompt | N = 10 chunk, tối đa 4.096 token |
| Ngữ cảnh dùng thực tế (trace, gold 600) | mean 2.400 / 4.096 token |
| Pool rerank | 20 ứng viên sau RRF |
| Trần chunk (embed tokenizer) | 512 (thân) · 768 (leaf) · 1.024 (cứng) — max thực đo 763 |
| ước lượng 10 chunk theo Bảng 1c | ≈ 3.010 token — bộ đếm khác embed, cần đo lại (P11) |
