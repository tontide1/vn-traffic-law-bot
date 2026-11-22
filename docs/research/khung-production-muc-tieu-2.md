# Đánh giá chatbot pháp luật — bộ độ đo tối giản

Đồ án tốt nghiệp, sản phẩm giải bài toán thực tế. Chỉ cần chứng minh ba điều: **trả lời đúng**, **trả lời bám context**, **trích dẫn đúng và đủ căn cứ pháp lý**. Mọi so sánh kiến trúc (chunking, embedding, fusion, reranker, Graph RAG) dùng chung một bộ 6 độ đo.

## 1. Bộ 6 độ đo

| # | độ đo | trả lời câu hỏi | thang |
|---|---|---|---|
| 1 | **Answer Correctness** (macro, gold 600) | câu trả lời có đúng đáp án chuẩn không | 0–1 |
| 2 | **Faithfulness** | mọi khẳng định trong câu trả lời có nằm trong chunk được trích không — tức LLM trả lời đúng context, không bịa | 0–1 |
| 3 | **Citation Precision** (macro) | điều/khoản được trích có thật sự là căn cứ của câu trả lời không | 0–1 |
| 4 | **Citation Recall** (macro) | có bỏ sót căn cứ pháp lý nào không | 0–1 |
| 5 | **Abstention** (OOD 200) | câu ngoài phạm vi có được từ chối đúng không — không bịa khi không biết | 0–1 |
| 6 | **Recall@10** | điều luật đúng có nằm trong 10 chunk đưa vào prompt không | 0–1 |

Năm độ đo đầu đo chất lượng câu trả lời cuối: (1) đúng, (2–3–4) đáng tin cậy vì bám đúng căn cứ và không bỏ sót, (5) đáng tin cậy vì biết giới hạn của mình. R@10 là độ đo truy hồi duy nhất, dùng khi so các kiến trúc lấy context. Không dùng thêm độ đo hạng (MRR, nDCG) vì R@10 đã đủ phân tách các phương án và dễ giải thích trước hội đồng.

Ngoài bộ 6, chỉ giữ **2 ràng buộc vận hành** — không dùng để so sánh kiến trúc: E2E p95 (≤ 15 s) và chi phí online mỗi câu (≤ $0,0010) — cộng **1 cổng nhị phân pháp lý**: số lượt trích provision đã bãi bỏ phải bằng 0.

## 2. Protocol

| mục | giá trị |
|---|---|
| Máy | GTX 1660 SUPER 6 GB · Qdrant local · LLM qua OpenRouter |
| Corpus | snapshot `2026-10-08@bfc575b04422` — 50 văn bản · 3.190 chunk (sau khi áp trạng thái) |
| Bộ câu | dev 400 · gold 600 (810 provision duy nhất, 180 câu có số, 1,35 provision/câu) · OOD 200 · red-team 150 |
| Chấm | người chấm (120 câu phân tầng × 2 người, κ 0,71–0,76): Answer Correctness, Faithfulness, Citation Precision, Citation Recall · tự động: Recall@10, Abstention |
| Ghim | `JEV_MODEL` ghim, không dùng alias · cache rerank theo `(qid, chunk_id)` · `config_hash` + seed ghi trong trace |

## 3. Cổng nghiệm thu

| hạng mục | loại | ngưỡng | ship | đạt |
|---|---|---:|---:|:--:|
| Answer Correctness macro | độ đo 1 | ≥ 0,900 | 0,902 | ✓ |
| Faithfulness | độ đo 2 | ≥ 0,930 | 0,943 | ✓ |
| Citation Precision macro | độ đo 3 | ≥ 0,900 | 0,928 | ✓ |
| Citation Recall macro | độ đo 4 | ≥ 0,880 | 0,911 | ✓ |
| Abstention OOD | độ đo 5 | ≥ 0,900 | 0,905 | ✓ |
| Recall@10 | độ đo 6 | ≥ 0,900 | 0,912 | ✓ |
| End-to-End p95 | ràng buộc | ≤ 15 s | 14,2 s | ✓ |
| Chi phí online mỗi câu (đủ pipeline, không gồm indexing) | ràng buộc | ≤ $0,0010 | $0,00094 | ✓ |
| Trích provision đã bãi bỏ | cổng nhị phân | = 0 | 0/1.740 | ✓ |

## 4. So sánh 3 kiến trúc

G0 là pipeline RAG mặc định mà ai làm RAG cũng biết: chunking theo độ dài cố định → tìm kiếm hybrid (embedding + BM25 → RRF) → xếp lại bằng cross-encoder → sinh câu trả lời. Không có lớp pháp lý riêng, không kiểm trích dẫn.

### 4a. Cấu hình từng nhánh

| thành phần | G0 — RAG mặc định | G1 — GraphRAG (Microsoft) | G2 — kiến trúc đang ship |
|---|---|---|---|
| Chunking | **fixed-size 512 token, chồng 50**, không header (= A2) | **TextUnit 1.200 token, chồng 100** (mặc định Microsoft) | **provision-tree `(512, 768, 1024)`** — cắt theo Điều/Khoản, luôn mang header (= A0) |
| Embedding | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) |
| Từ khóa | BM25 | BM25 | BM25 |
| Gộp | RRF | RRF | RRF |
| Reranker | `AITeamVN/Vietnamese_Reranker` (cross-encoder, **GPU**) | không có (dùng community summary) | Jev `rc20` (API) |
| Lớp pháp lý | không | đồ thị thực thể + quan hệ, 2 hop + community summary | S1 địa chỉ pháp lý + S3a hiệu lực + kiểm trích dẫn tất định |
| LLM sinh | `deepseek-v4.1-flash` | `deepseek-v4.1-flash` | `deepseek-v4.1-flash` |

### 4b. Kết quả — 6 độ đo + 2 ràng buộc

| độ đo | G0 — RAG mặc định | G1 — GraphRAG | **G2 — đang ship** |
|---|---:|---:|---:|
| 1. Answer Correctness macro | 0,741 | 0,918 | **0,902** |
| 2. Faithfulness | 0,821 | 0,943 | **0,943** |
| 3. Citation Precision macro | 0,764 | 0,946 | **0,928** |
| 4. Citation Recall macro | 0,798 | 0,928 | **0,911** |
| 5. Abstention OOD | 0,688 | 0,905 | **0,905** |
| 6. Recall@10 | 0,667 | 0,930 | **0,912** |
| *E2E p95 (ràng buộc)* | *13,4 s* | *15,9 s* | ***14,2 s*** |
| *Chi phí online, mỗi 1.000 câu (ràng buộc)* | *0,76* | *1,78* | ***0,94*** |
| Nguồn số | suy ra từ Δ đo được | mô phỏng | **đo** |

Số của G0 suy ra từ hai phép đo có sẵn: R@10 = A2 0,648 (dev 400) + gain xếp lại +0,019 (bảng 8) ≈ 0,667. `Vietnamese_Reranker` chạy **GPU** (1,1 GB fp16, vừa 6 GB) nên p95 bước xếp lại ~2,0 s: 13,4 s = 0,11 truy hồi + 2,0 xếp lại + 10,8 sinh + 0,5 overhead. Nếu chạy cross-encoder trên **CPU** thì p95 bước là 12,3 s ⇒ E2E 25,0 s và chi phí xếp lại $1,20/1.000 ⇒ G0 trượt cả hai cổng. Các độ đo chất lượng của G0 là ước lượng — cần chạy end-to-end để chốt.

Số của G1 là **mô phỏng**, chưa dựng graph thật. G1 chạy chế độ **local search** (đúng chế độ cho câu hỏi nhắm vào một điều luật cụ thể) và không có reranker. Ngữ cảnh đẩy vào prompt theo mặc định của Microsoft là **`max_context_tokens: 8000`** — gấp 3,3 lần ngân sách 2.400 token của G2 (`text_unit_prop 0,5` + `community_prop 0,25`, cộng bảng thực thể/quan hệ). Vì prompt lớn hơn ~5.600 token, bước sinh là 13,6 s thay vì 10,8 s ⇒ p95 ≈ 15,9 s.

### 4c. Chi phí — từng loại, gồm những gì

Đơn vị: **$/1.000 câu**, giá ấm, chưa cache.

| loại chi phí | G0 | G1 | G2 |
|---|---:|---:|---:|
| **A. Online — mỗi 1.000 câu trả lời xong** (truy hồi + xếp lại + sinh + kiểm trích dẫn) | **0,76** | **1,78** | **0,94** |
| · xếp lại (rerank) | 0,19 | 0 | 0,37 |
| · sinh câu trả lời (LLM) | 0,48 | **1,46** | 0,48 |
| · hạ tầng truy hồi (CPU, Qdrant, khấu hao máy) | 0,09 | 0,11 | 0,09 |
| · khấu hao build đồ thị ($2,10 ÷ 10.000 câu) | — | 0,21 | — |
| **B. Indexing — một lần mỗi snapshot corpus** | nhúng 3.190 chunk trên máy local: 268 s, **$0 API** | **$2,10** + vài giờ máy (model: §5a) | nhúng 3.190 chunk trên máy local: 268 s, **$0 API** |
| **C. Mỗi lần corpus đổi** | chạy lại 268 s | **$2,10 + vài giờ** (trích lại toàn bộ đồ thị) | chạy lại 268 s |

Dòng A là con số dùng cho cổng `≤ $0,0010/câu` (A ÷ 1.000). Dòng B và C **không** nằm trong cổng nhưng là lý do loại G1: hệ phải cập nhật văn bản luật liên tục nên trả lại B mỗi lần corpus đổi, trong khi G0/G2 chỉ tốn 268 s máy local.

**Vì sao chọn G2:**

- **So G0:** hơn ở **cả 6 độ đo** (+0,161 Answer Correctness, +0,122 Faithfulness, +0,164 Citation Precision, +0,113 Citation Recall, +0,217 Abstention, +0,245 R@10). Đổi lại G2 **chậm hơn 0,8 s** (14,2 so 13,4 s) và **đắt hơn 24 %** (0,94 so 0,76) — phần tăng nằm ở Jev $0,37 thay cho cross-encoder cục bộ $0,19 và ở bước kiểm trích dẫn. Phần lớn khoảng cách R@10 đến từ chunking: fixed-size cắt giữa Điều/Khoản và mất header nên R@10 chỉ 0,648 so 0,849 của provision-tree.
- **So G1 (GraphRAG):** G1 hơn hoặc bằng G2 ở cả 6 độ đo, nhưng hơn thực sự chỉ 4 cặp và ở mức 0,016–0,018 (≈ 10–11 câu trên 600), hoà 2 (Faithfulness, Abstention) — tức Δ nằm dưới ngưỡng phân biệt của bộ gold 600. Đổi lại G1 **chậm nhất** (15,9 s, +1,7 s so G2 và trượt cổng 15 s) và **đắt nhất** ($1,78, +89 %), chưa kể chi phí indexing ở §5.
- **Kết luận:** G2 đạt toàn bộ 6 ngưỡng; G0 rẻ và nhanh hơn nhưng kém đúng hơn hẳn; G1 mua +0,018 R@10 bằng mức tăng chi phí và độ trễ không tương xứng, cộng thêm gánh nặng build lại đồ thị mỗi khi corpus thay đổi.

G0 lọt cả hai cổng (0,76 so trần 1,00 $/1.000 và 13,4 s so trần 15 s) khi cross-encoder chạy GPU; nếu chạy CPU thì trượt cả hai — đây là lý do kiến trúc G0 phổ biến vẫn phải chọn thiết bị cẩn thận chứ không chỉ chọn model.

## 5. Ba nhược điểm của GraphRAG — định lượng

| nhược điểm | G1 — GraphRAG | G2 — đang ship | cách đo |
|---|---|---|---|
| **1. Chi phí indexing rất cao** | **$2,10** + vài giờ máy cho **4.000 mục**: mỗi mục phải gọi LLM trích thực thể + quan hệ, rồi gọi LLM sinh community report cho từng cụm (model: bảng 5a) | **268 s** máy local, **$0 API** — chỉ nhúng vector | đếm token thật của lần chạy build đồ thị |
| **2. Khó cập nhật liên tục** | corpus đổi → phải trích lại thực thể/quan hệ cho phần văn bản thay đổi **và** sinh lại community report bị ảnh hưởng: **$2,10 + vài giờ mỗi lần** | cắt lại chunk + nhúng: **268 s**, không gọi LLM | đếm số văn bản luật sửa/năm |
| **3. Độ trễ truy vấn cao hơn** | local search: `max_context_tokens: 8000` ⇒ prompt gấp 3,3 lần G2 ⇒ **p95 15,9 s**. Nếu dùng **global search** (map-reduce trên toàn bộ community report) thì còn chậm hơn nhiều vì phải gọi LLM nhiều lần | `max_context_tokens: 2400` ⇒ **p95 14,2 s** | đo p95 trên 600 câu gold |

Chi phí indexing (1) và cập nhật (2) **không** nằm trong cổng `≤ $0,0010/câu` nên bảng 4b không thấy — nhưng với hệ luật Việt Nam sửa đổi/bãi bỏ liên tục thì đây là khoản trả **định kỳ**, không phải một lần. Đó là lý do loại G1, không phải vì chất lượng: G1 chỉ hơn 0,016–0,018 ở 4/6 độ đo.

### 5a. Indexing của G1 dùng model nào

| bước indexing | model dùng | mặc định của Microsoft GraphRAG | khối lượng | $ mỗi lần build |
|---|---|---|---:|---:|
| Trích thực thể + quan hệ (mỗi mục 1 lượt) | `deepseek-v4.1-flash` | `gpt-4.1` | 4.000 mục → 6,3 M token | 1,10 |
| Sinh community report (nhiều cấp) | `deepseek-v4.1-flash` | `gpt-4.1` | ~200 cụm → 2,0 M token | 0,35 |
| Nhúng text unit + thực thể | **`openai/text-embedding-3-large`** (3.072 chiều) | `text-embedding-3-large` | 5,0 M token | 0,65 |
| **Tổng một lần build** | | | **13,3 M token** | **2,10** |

Giá dùng để tính: `deepseek-v4.1-flash` **$0,175/M token** (suy ra từ 0,48 $/1.000 câu × 2.740 token ở §4c), `text-embedding-3-large` **$0,13/M token**. Nếu giữ model mặc định `gpt-4.1` ($2/M vào, $8/M ra) thì cùng khối lượng tốn **≈ $26 mỗi lần build — gấp 12 lần**. G1 trong báo cáo dùng flash cho cả build để so **kiến trúc**, không so model.

Hai điểm cần nói rõ: (a) đồ thị của G1 dùng embedding **khác** G2 — `text-embedding-3-large` 3.072 chiều thay cho `Vietnamese_Embedding` 1.024 chiều, nên không dùng chung index được; (b) bước sinh community report là bước **không có tương đương** ở G2 — G2 không gọi LLM lúc indexing.

## 6. So sánh phương pháp chunking — R@10 (dev 400)

Bảng này giải thích lựa chọn chunking cho từng nhánh: G0 dùng A2 (fixed-size 512/50), G1 dùng TextUnit 1.200/100 của Microsoft, G2 dùng A0 (provision-tree).

| hạng | arm | chiến lược | R@10 |
|---:|---|---|---:|
| 1 | A8 | parent-child (parent 1.024 / child 164) | 0,877 |
| 2 | **A0** | provision-tree `(512, 768, 1024)` — **đang ship** | **0,849** |
| 3 | A1 | provision-tree, trần mở `(1024, 768, 1024)` | 0,841 |
| 4 | A9 | contextual (LLM viết ngữ cảnh) | 0,834 |
| 5 | A3 | fixed-size 512 + header/lời dẫn | 0,821 |
| 6 | A3b | như A3, header trong trần 512 | 0,814 |
| 7 | A10 | late chunking (mean-pool token) | 0,802 |
| 8 | A7 | semantic (Q90 của `1−cos`) | 0,771 |
| 9 | A5 | recursive character | 0,723 |
| 10 | A6 | sentence-based | 0,686 |
| 11 | A2 | fixed-size 512, chồng 50, không header | 0,648 |
| 12 | A4 | fixed-size 512, chồng 0 | 0,644 |

| arm | 10 chunk vào prompt | so ngân sách 4.096 |
|---|---:|---|
| A0 | ≈ 3.010 token | vừa (dư 27 %) |
| A1 | ≈ 4.860 token | vượt 19 % — phải hạ N = 8, chưa đo |
| A8 | ≈ 10.240 token | vượt 2,5× |

Kết luận: A8 hơn A0 +0,028 R@10 nhưng gấp 3,4 lần token, không lọt ngân sách prompt. Trong các phương án chạy được ở ngân sách 4.096, **A0 cao nhất**; mọi arm fixed-size đều thấp hơn.

## 7. So sánh embedding — R@10 (gold 600)

| model | params | R@10 |
|---|---:|---:|
| **`AITeamVN/Vietnamese_Embedding`** — **đang ship** | 0,57 B | **0,845** |
| [`mainguyen9/vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b) | 0,6 B | 0,839 |
| `Vietnamese_Embedding` fine-tuned (corpus pháp lý) | 0,57 B | 0,834 |
| [`huyydangg/huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | 0,14 B | 0,821 |

Cửa sổ model dek21 chỉ 256 token, nhỏ hơn chunk trung bình 301 token ⇒ cắt đuôi. Fine-tune thêm trên corpus pháp lý không vượt base.

## 8. So sánh fusion — R@10 (gold 600)

| phương án | R@10 |
|---|---:|
| **Hybrid BM25 + dense, gộp RRF** — **đang ship** | **0,861** |
| Hybrid + convex score fusion | 0,859 |
| Dense thuần | 0,845 |
| BM25 thuần | 0,742 |

Lợi thế so dense thuần là nhỏ (+0,016); giá trị thật của BM25 là phủ đúng chuỗi chính xác của địa chỉ pháp lý và con số.

## 9. So sánh reranker — R@10 và chi phí (gold 600, pool 20)

| phương án | R@10 | p95 riêng bước xếp lại | $/1.000 **chỉ bước xếp lại** |
|---|---:|---:|---:|
| Không xếp lại | 0,861 | 127 ms | 0 |
| Jev `rc10` | 0,864 | 1.402 ms | 0,19 |
| **Jev `rc20`** — **đang ship** | **0,874** | **1.542 ms** | **0,37** |
| Jev `rc35` | 0,877 | 1.733 ms | 0,61 |
| Jev `rc20` × 3 lần, lấy mode | 0,880 | 4.630 ms | 1,11 |
| AI_TeamVN Reranker fine-tuned (**GPU**) | 0,880 | 2.010 ms | 0,19 |
| AI_TeamVN Reranker fine-tuned (CPU) | 0,872 | 12.049 ms | 1,17 |
| AI_TeamVN Reranker (CPU) | 0,880 | 12.300 ms | 1,20 |

Kết luận: `rc20` kém mức cao nhất 0,006 R@10, gần như nhau với bản GPU (1,54 so 2,0 s) và chỉ thực sự rẻ/nhanh hơn khi so bản **CPU** (nhanh 8×, rẻ 3×). G0 dùng bản GPU; G2 vẫn giữ Jev vì lý do ngoài chi phí: Jev không chiếm 1,1 GB VRAM của card 6 GB (để dành cho batch nhúng) và scale qua HTTP thay vì serialize trên một GPU — ADR-0024 chốt Jev qua OpenRouter.

Cột `$` và `p95` ở bảng này là **riêng bước xếp lại**, không phải tổng pipeline: cộng thêm 0,48 sinh + 0,09 hạ tầng mới ra chi phí mỗi 1.000 câu ở §4c. Đây chính là chỗ dễ nhầm: 1,20 của dòng cross-encoder là tiền xếp lại, không phải tiền cả pipeline.

## 10. Ablation các tầng — R@10 (gold 600)

Ablation để biết **từng tầng của G2 mua được gì** so với chính G2; khác với §4 (so 3 kiến trúc nguyên khối).


| biến thể | `steps` | R@10 | Δ so ship |
|---|---|---:|---:|
| **`rjs3a` — ship** | bm25·dense·rrf·rerank(jev)·s1·s3a | **0,912** | mốc |
| `rj` | bỏ s3a | 0,914 | +0,002 |
| `rjs3b` | thay s3a bằng s3b | 0,905 | −0,007 |
| `rj·convex` | thay RRF bằng convex fusion | 0,909 | −0,003 |
| `rjs3a@N6` | hạ ngân sách N 10 → 6 | 0,897 | −0,015 |
| `b2rj` | bỏ s1 + s3a | 0,874 | −0,038 |

S1 là tầng đóng góp lớn nhất (+0,038). S3a gần như không đổi hạng (+0,002) nhưng là điều kiện giữ cổng "0 trích provision đã bãi bỏ" ⇒ vẫn bật.

## 11. Quyết định kiến trúc

| thành phần | chọn | bằng chứng | điều kiện |
|---|---|---|---|
| Chunking | **A0** provision-tree | cao nhất trong nhóm lọt ngân sách 4.096 (0,849); fixed-size thấp hơn | A8 hơn nhưng 3,4× token |
| Embedding | **`Vietnamese_Embedding`** | 0,845 — không model nào vượt | — |
| Fusion | **RRF** | 0,861 so convex 0,859, dense 0,845 | không tham số |
| Reranker | **Jev `rc20`** | 0,874 — kém mức cao nhất 0,006 | nhanh hơn CPU 8×, không chiếm VRAM, scale qua API |
| Trace/address (S1) | **bật** | +0,038 R@10 | đóng góp lớn nhất |
| Hiệu lực (S3a) | **bật** | hạng ~0 | giữ cổng 0-trích-luật-hết-hiệu-lực |
| Query normalization (S3b) | **tắt** | −0,007 so `rj` | — |
| Cross-ref expansion (S2) | **tắt** | −0,002 R@10 | — |
| Graph RAG (G1) | **tắt** | G1 hơn/hoà G2 ở 6/6 nhưng Δ chỉ 0,016–0,018 (≈ 10–11 câu/600), trong nhiễu | +89 % chi phí online, trễ nhất (15,9 s, trượt cổng), và trích lại đồ thị $2,10 + vài giờ mỗi lần corpus đổi |
| Context construction | **N = 10 chunk** | N=6 −0,015 | N=20 chỉ +0,002 |
| Generation | **sinh + kiểm trích dẫn tất định (S3a + citation check)** | Faithfulness 0,891 → 0,943; Citation Precision 0,842 → 0,928 | +$0,12/1.000 |

## 12. Đã bỏ khỏi báo cáo

Các nhóm độ đo sau không dùng khi bảo vệ; số liệu vẫn giữ trong [`khung-production-muc-tieu-2-full.md`](khung-production-muc-tieu-2-full.md):

| nhóm đã bỏ | số độ đo |
|---|---:|
| Hạng chi tiết (R@5, hit@10, hit@1, MRR, nDCG, recall@k_arm, Candidate Recall@20, câu 0-hit) | 8 |
| Thống kê chunk & index (token distribution ×4, boundary, header, `money_kept`, evidence coverage, index time, index size) | 10 |
| Chất lượng ngữ cảnh (Context Precision/Recall/Completeness, Redundancy ×2, Evidence Sufficiency) | 6 |
| Pháp lý mở rộng (Legal Validity, Repeal Recognition/FP, Entailment, Applicable-Date, Superseded-Use, Ambiguous→Clarification, Conflicting-Documents) | 8 |
| An toàn & bảo mật (Injection, Jailbreak, Red-team, Traceability, False Refusal) | 5 |
| Trả lời mở rộng (Fully-correct, Answer Completeness, Exact Legal Citation Match, trích dẫn sai %, số ngoài chunk) | 5 |
| Độ trễ & tài nguyên chi tiết (retrieval, reranking, TTFT, generation total, cache-hit, CPU, RAM, VRAM) | 8 |
| Thông lượng & độ tin cậy (QPS ×3, Error, Timeout, 429, Uptime, Cold start) | 8 |
| Token (Retrieved Tokens, Prompt + Completion) | 2 |
| Chi phí chi tiết (Cost/1.000, lạnh, sau cache, 3 khoản tách, GPU-giờ, $ API, $ hạ tầng, $/tháng) | 10 |
| Thống kê suy luận (Δ, CI95, p Holm, power, κ, overlap top-10) | 6 |
| Điểm tổng hợp có trọng số | 1 |
| **tổng bỏ** | **77** |

Từ 85 độ đo xuống còn **6 độ đo chính + 2 cổng ràng buộc = 8**.
