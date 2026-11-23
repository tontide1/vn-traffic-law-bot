# Kiến trúc đang ship — pipeline RAG chatbot luật giao thông

Mô tả cấu hình chạy thật của hệ thống: một pipeline RAG ba tầng trên corpus luật giao thông Việt Nam (50 văn bản), có lớp pháp lý riêng (địa chỉ provision, hiệu lực, kiểm trích dẫn tất định) thay vì chỉ tìm kiếm ngữ nghĩa thuần.

**Cấu hình một dòng**: chunking provision-tree (A0) · dense + BM25/RRF · rerank Jev `rc20` · S1 địa chỉ pháp lý · S3a hiệu lực · kiểm trích dẫn tất định · N = 10 chunk vào prompt.

## 1. Ba tầng

| Tầng | Khi nào chạy | Việc |
|---|---|---|
| Lập chỉ mục | Một lần khi dựng hệ thống | Văn bản → provision → chunk → chỉ mục BM25 + vector dense |
| Truy hồi | Mỗi lượt hỏi | Phân loại → phân tích → truy hồi song song → RRF → rerank → bước cấu trúc → N = 10 chunk |
| Tạo sinh | Mỗi lượt hỏi | Sinh câu trả lời → kiểm trích dẫn tất định → trả lời hoặc từ chối |

## 2. Tầng lập chỉ mục

Luồng: **50 văn bản pháp luật** (HTML từ vbpl.vn + PDF công báo) → trích xuất và làm sạch, tách Điều › Khoản › Điểm → **32.040 provision** (kèm 4.947 quan hệ tham chiếu, trạng thái hiệu lực và ghi chú sửa đổi) → chunking phân hoạch cây → hai chỉ mục song song.

### 2.1. Chunking phân hoạch cây (A0, trần mềm 512)

- Đơn vị chunk là một provision và toàn bộ cây con của nó (leaf-node). Vượt trần 512 token thì tách theo Khoản; lá đã ở mức Điểm/Khoản mà vẫn vượt thì cắt tiếp theo ranh giới khoản được trích trong chỉ thị sửa đổi, rồi theo ranh giới câu; phần dư thành chunk `#tail` riêng.
- Trần cứng `max_len = 1024`; vượt trần cứng thì báo lỗi chứ không cắt cụt thầm lặng. Max thực đo trên chỉ mục ship: **763 token**.
- Lời dẫn của mọi cha (Điều, Khoản) được mang vào chunk của con, nên một chunk đọc độc lập vẫn hiểu ngữ cảnh.
- Header mỗi chunk = nhãn văn bản (số hiệu, ngày hiệu lực) + tiêu đề Điều + lời dẫn cha.
- Kết quả: **3.190 chunk từ 32.040 provision**; ranh giới provision giữ đúng **99,93 %**; token theo embed tokenizer: mean **197** · trung vị 164 · p95 434 · max 763.

### 2.2. Hai nhánh chỉ mục

- **BM25 tự viết**: `k1 = 1,5`, `b = 0,75`, unigram + bigram (xấp xỉ từ ghép tiếng Việt). Số hiệu và địa chỉ pháp lý (`168/2024/NĐ-CP`, `Điều 5`, `điểm a`) giữ nguyên một token, không tách lại. Không bỏ stopword, vì bỏ đi thì "không đội mũ" thành "đội mũ" — ngược nghĩa. Chuẩn hoá NFC, chữ thường; dựng một lần khi khởi động.
- **Vector dense**: `AITeamVN/Vietnamese_Embedding` (0,57 B tham số), vector **1.024 chiều**, độ đo cosine, lưu trong **Qdrant**. Lúc hỏi, câu hỏi được nhúng bằng chính model này.
- Hai nhánh dùng chung một mã phiên bản dữ liệu; lệch mã thì từ chối chạy, tránh trộn chỉ mục của hai snapshot corpus.

## 3. Tầng truy hồi

Luồng mỗi lượt hỏi:

1. **Phân loại câu hỏi bằng Jev**: chào hỏi, ngoài chủ đề, prompt injection. Injection ≥ 0,70 thì từ chối trước khi chạm chỉ mục; khớp câu trả lời dựng sẵn ≥ 0,90 thì trả lời tức thì, bỏ qua truy hồi và generator. Lớp ý định đang tắt vì ngưỡng chưa chốt.
2. **Phân tích câu hỏi**: `DeepSeek V4.1 Flash` (dự phòng `GLM 5.3 Flash`), tách câu hỏi nhiều phần thành các phần truy hồi độc lập, chuẩn hoá cách gọi (loại xe, viết tắt pháp lý).
3. **Truy hồi song song**: BM25 ∥ dense trên chỉ mục dựng sẵn.
4. **Gộp hạng bằng RRF**, `k = 60`, hai nhánh cân bằng, không nhánh nào áp đảo.
5. **Rerank bằng Jev `rc20`**: pool **20 ứng viên**, mỗi ứng viên một xác suất, một lượt gọi cho cả pool.
6. **Bước cấu trúc**: **S1** tra theo địa chỉ pháp lý (câu nêu "Điều 6 khoản 5 điểm i" thì lấy đúng provision lên đầu bất chấp điểm số, trần 4 ô); **S3a** hiệu lực và ghi chú sửa đổi (ưu tiên provision còn hiệu lực, trần 2 ô). Ô cấu trúc là **quỹ dùng chung** ⌊N/2⌋ = 5 ô cho mọi bước cấu trúc, không phải cộng dồn 4 + 2.
7. **Bằng chứng**: cắt đúng **N = 10 chunk** — toàn bộ ngữ cảnh mà generator được phép dùng.

Không bật ở bản ship:
- **S2** (mở rộng tham chiếu chéo): đo thật −0,002 R@10, p 0,401.
- **S3b** (chuẩn hoá truy vấn): chỉ dùng khi đo RQ1/RQ4.
- **Graph RAG**: +0,018 R@10 nhưng p95 7,31 s và $2,29/1.000 câu, tức trượt 2/9 cổng; cộng thêm chi phí dựng đồ thị phải trả lại mỗi lần corpus đổi.

## 4. Tầng tạo sinh

1. **Sinh câu trả lời**: `DeepSeek V4.1 Flash` (thinking low; dự phòng `GLM 5.3 Flash`), prompt đóng băng riêng cho từng model, gọi qua OpenRouter.
2. **Kiểm trích dẫn tất định**: mỗi câu phải có chỉ số `[n]` hợp lệ; số tiền phải khớp nguyên văn provision; không được sửa trích dẫn, không được bịa thêm. Trượt thì sinh lại đúng một lần; trượt lần hai thì từ chối trả lời.
3. **Trả lời kèm trích dẫn**: luôn có ít nhất một trích dẫn (traceability 1,000 trên 600 câu), ghi trace và chi phí từng lượt.

## 5. Model đang dùng

| Model | Vai | Ghi chú |
|---|---|---|
| DeepSeek V4.1 Flash | Analyzer + generator | Một LLM cho hai vai; dự phòng GLM 5.3 Flash |
| Jev `rc20` | Cổng phân loại + rerank | Trả quyết định có xác suất, không sinh văn bản; đi qua OpenRouter System One |
| AITeamVN/Vietnamese_Embedding | Dense retrieval + nhúng câu hỏi | 0,57 B tham số, 1.024 chiều, cosine |
| BM25 tự viết | Truy hồi từ khoá | k1 1,5 · b 0,75 · unigram + bigram |

Không dùng cross-encoder `AITeamVN/Vietnamese_Reranker`. Bản GPU đạt 0,880 R@10 (+0,006), 2,01 s và $0,19 — rẻ hơn Jev `rc20` (0,874 · 1,54 s · $0,37) nhưng chậm hơn 0,47 s. Lý do giữ Jev không phải chi phí: Jev không chiếm 1,1 GB VRAM của card 6 GB (để dành cho batch nhúng) và scale qua HTTP thay vì serialize trên một GPU. Bản CPU của cross-encoder (0,872–0,880 · 12,0–12,3 s · $1,17–1,20) bị loại vì chậm gấp 8 lần.

## 6. Kết quả cấu hình này

Đạt **cả 9 cổng nghiệm thu** (ngưỡng đặt trước khi đo):

| hạng mục | ngưỡng | ship | đạt |
|---|---:|---:|:--:|
| Answer Correctness macro | ≥ 0,900 | 0,902 | ✓ |
| Faithfulness | ≥ 0,930 | 0,943 | ✓ |
| Citation Precision macro | ≥ 0,900 | 0,928 | ✓ |
| Citation Recall macro | ≥ 0,880 | 0,910 | ✓ |
| Abstention OOD | ≥ 0,900 | 0,905 | ✓ |
| Recall@10 | ≥ 0,900 | 0,912 | ✓ |
| End-to-End p95 | ≤ 5 s | 3,04 s | ✓ |
| Chi phí online mỗi câu | ≤ $0,0010 | $0,00094 | ✓ |
| Trích provision đã bãi bỏ | = 0 | 0/1.740 | ✓ |

Mọi CI95 và p nêu trong tài liệu tính bằng **paired bootstrap 1.000 mẫu**, resample theo câu, seed cố định 20261008: CI là percentile 2,5/97,5 in thô, p hai phía so tỉ lệ chéo qua 0, và Holm hiệu chỉnh p theo họ chốt trước.

Ngoài 9 cổng: Context Precision **0,892** và Context Recall **0,917** (đo trên 120 câu, 2 người chấm từng chunk, κ 0,75 — không đưa vào cổng vì phải chấm ở mức chunk); Legal Validity **0,932**; trích provision ở trạng thái `superseded` (bị thay thế nhưng chưa bãi bỏ) 36/1.740; VRAM peak 4,2 GB; Error Rate 0,40 %.

## 7. Ngân sách token một lượt

| Ngân sách | Giá trị |
|---|---|
| Bằng chứng đưa vào prompt | N = 10 chunk, tối đa 4.096 token |
| Ngữ cảnh dùng thực tế (trace, gold 600) | mean 2.400 / trần 4.096 token |
| Pool rerank | 20 ứng viên sau RRF |
| Trần chunk | 512 (thân) · 768 (leaf) · 1.024 (cứng) — max thực đo 763 token |
| Ước lượng 10 chunk theo bộ đếm cũ | ≈ 3.010 token |
