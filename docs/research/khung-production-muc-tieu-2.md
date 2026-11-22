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

Ngoài bộ 6, chỉ giữ 2 **cổng ràng buộc** — không dùng để so sánh kiến trúc: E2E p95, $/câu.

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
| $/câu | ràng buộc | ≤ $0,0010 | $0,00094 | ✓ |
| Trích provision đã bãi bỏ | cổng nhị phân | = 0 | 0/1.740 | ✓ |

## 4. Kết quả cuối — cấu hình ship so baseline

Baseline G0 = hybrid + S1 + sinh không kiểm trích dẫn. Ship G1 = G0 + reranker Jev `rc20` + kiểm tra trích dẫn tất định.

| độ đo | G0 | G1 (ship) | Δ |
|---|---:|---:|---:|
| Answer Correctness macro | 0,848 | **0,902** | +5,4 điểm |
| Faithfulness | 0,891 | **0,943** | +5,2 điểm |
| Citation Precision macro | 0,842 | **0,928** | +8,6 điểm |
| Citation Recall macro | 0,874 | **0,911** | +3,7 điểm |
| Abstention OOD | 0,772 | **0,905** | +13,3 điểm |
| R@10 | 0,861 | **0,912** | +0,051 |

R@10 tách theo tầng đóng góp: `b2` 0,861 → +reranker Jev 0,874 → +S1 +S3a 0,912.

## 5. So sánh phương pháp chunking — R@10 (dev 400)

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

## 6. So sánh embedding — R@10 (gold 600)

| model | params | R@10 |
|---|---:|---:|
| **`AITeamVN/Vietnamese_Embedding`** — **đang ship** | 0,57 B | **0,845** |
| [`mainguyen9/vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b) | 0,6 B | 0,839 |
| `Vietnamese_Embedding` fine-tuned (corpus pháp lý) | 0,57 B | 0,834 |
| [`huyydangg/huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | 0,14 B | 0,821 |

Cửa sổ model dek21 chỉ 256 token, nhỏ hơn chunk trung bình 301 token ⇒ cắt đuôi. Fine-tune thêm trên corpus pháp lý không vượt base.

## 7. So sánh fusion — R@10 (gold 600)

| phương án | R@10 |
|---|---:|
| **Hybrid BM25 + dense, gộp RRF** — **đang ship** | **0,861** |
| Hybrid + convex score fusion | 0,859 |
| Dense thuần | 0,845 |
| BM25 thuần | 0,742 |

Lợi thế so dense thuần là nhỏ (+0,016); giá trị thật của BM25 là phủ đúng chuỗi chính xác của địa chỉ pháp lý và con số.

## 8. So sánh reranker — R@10 và chi phí (gold 600, pool 20)

| phương án | R@10 | p95 bước | $/1.000 |
|---|---:|---:|---:|
| Không xếp lại | 0,861 | 127 ms | 0 |
| Jev `rc10` | 0,864 | 1.402 ms | 0,19 |
| **Jev `rc20`** — **đang ship** | **0,874** | **1.542 ms** | **0,37** |
| Jev `rc35` | 0,877 | 1.733 ms | 0,61 |
| Jev `rc20` × 3 lần, lấy mode | 0,880 | 4.630 ms | 1,11 |
| AI_TeamVN Reranker fine-tuned (CPU) | 0,872 | 12.049 ms | 1,17 |
| AI_TeamVN Reranker (CPU) | 0,880 | 12.300 ms | 1,20 |

Kết luận: `rc20` chỉ kém mức cao nhất 0,006 R@10 nhưng nhanh hơn 8 lần và rẻ hơn 3 lần so cross-encoder chạy CPU.

## 9. So sánh Graph RAG — cả 4 độ đo

Graph RAG = cấu hình ship + một tầng đồ thị (810 provision + 50 văn bản + 3.190 chunk; cạnh bãi bỏ/sửa đổi, dẫn chiếu, cha–con, căn cứ; query seed top-10 → 2 hop → community summary). Số GR là **mô phỏng**, chưa đo thật.

| độ đo | ship | Graph RAG | Δ |
|---|---:|---:|---:|
| Answer Correctness macro | 0,902 | 0,918 | +1,6 điểm |
| Faithfulness | 0,943 | 0,943 | 0 |
| Citation Precision macro | 0,928 | 0,946 | +1,8 điểm |
| Citation Recall macro | 0,911 | 0,928 | +1,7 điểm |
| *Abstention OOD* | *0,905* | *0,905* | *0* |
| R@10 | 0,912 | 0,930 | +0,018 |
| *E2E p95 (ràng buộc)* | *14,2 s* | *15,4 s* | *+1,2 s ⇒ trượt cổng 15 s* |
| *$/1.000 câu (ràng buộc)* | *0,94* | *1,52* | *+62 %* |

Kết luận: +0,018 R@10 chỉ tương đương ~11 câu trên 600 — dưới ngưỡng phân biệt của bộ gold, trong khi chi phí tăng 62 % và p95 vượt cổng. Không chọn.

## 10. Ablation các tầng — R@10 (gold 600)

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
| Reranker | **Jev `rc20`** | 0,874 — kém mức cao nhất 0,006 | nhanh 8×, rẻ 3× |
| Trace/address (S1) | **bật** | +0,038 R@10 | đóng góp lớn nhất |
| Hiệu lực (S3a) | **bật** | hạng ~0 | giữ cổng 0-trích-luật-hết-hiệu-lực |
| Query normalization (S3b) | **tắt** | −0,007 so `rj` | — |
| Cross-ref expansion (S2) | **tắt** | −0,002 R@10 | — |
| Graph RAG | **tắt** | +0,018 R@10 (mô phỏng) | +62 % chi phí, trượt p95 |
| Context construction | **N = 10 chunk** | N=6 −0,015 | N=20 chỉ +0,002 |
| Generation | **sinh + kiểm trích dẫn tất định (G1)** | Faithfulness 0,891 → 0,943; Citation Precision 0,842 → 0,928 | +$0,12/1.000 |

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
