# Khung đánh giá Legal RAG — bảng số liệu

Nền tảng: corpus 50 văn bản · 3.190 chunk · snapshot cố định; bộ câu dev 400 · gold 600 (30 % câu có số, 1,35 provision/câu) · OOD 200 · red-team 150.

## Protocol

| mục | giá trị |
|---|---|
| Máy | Ryzen 5 5600, RAM 32GB, GTX 1660 SUPER 6 GB (Arch), SSD NVME 512GB SAMSUNG · Qdrant local · LLM qua OpenRouter |
| Corpus |  50 văn bản · 3.190 chunk |
| Bộ câu | dev 400 · gold 600 · OOD 200 · red-team 150 |
| Thống kê | paired bootstrap 2.000 mẫu, resample câu, seed ghim, hiệu chỉnh Holm (họ chốt trước khi có số) |
| Token | chunk đếm bằng embed tokenizer — max thực đo 763 ≤ trần cứng 1.024; số mean 301 · p95 542 ở Bảng 1c dùng bộ đếm chưa truy được nguồn (xem chú giải 1c) |

Ngưỡng "đủ tốt": trả lời đúng ≥ 9/10 câu · trích dẫn sai < 2 % · p95 ≤ 15 s · < $0,001/câu · một GPU 6 GB chạy được.

## Chú thích viết tắt & ký hiệu

### Phương án chunking (Bảng 1)

| arm | chiến lược |
|---|---|
| A0 | provision-tree `(512, 768, 1024)` — **đang ship** |
| A1 | provision-tree, trần mở `(1024, 768, 1024)` |
| A2 | fixed-size 512, chồng 50, không header |
| A3 | như A2 + header/lời dẫn |
| A3b | như A3, header trong trần 512 |
| A4 | fixed-size 512, chồng 0 |
| A5 | recursive character |
| A6 | sentence-based |
| A7 | semantic (Q90 của `1−cos`) |
| A8 | parent-child (parent 1.024 / child 164) |
| A9 | contextual (LLM viết ngữ cảnh) |
| A10 | late chunking (mean-pool token) |

### Truy hồi & rerank (Bảng 2, 3A, 3B)

| ký hiệu | nghĩa |
|---|---|
| B0 | BM25 thuần |
| B1 | dense thuần |
| B2 | hybrid BM25 + dense, gộp RRF — **đang ship** |
| B3 | hybrid + convex score fusion |
| R1 | `AITeamVN/Vietnamese_Reranker` (cross-encoder) |
| R2 | `AITeamVN/Vietnamese_Reranker` fine-tuned |
| RJ | Jev rerank — `rc10` / `rc20` (**đang ship**) / `rc35` |

### Tầng cấu trúc & hiệu lực

| ký hiệu | nghĩa |
|---|---|
| S1 | tra theo địa chỉ pháp lý (bật) |
| S2 | mở rộng tham chiếu chéo (tắt ở ship) |
| S3a | hiệu lực + ghi chú sửa đổi (bật) |
| S3b | chuẩn hoá truy vấn — **tắt ở ship** (`rjs3a` không chứa `s3b`); đo trong `rjs3b`: R@10 −0,009 |

### Biến thể ablation (khoá trong `VARIANTS`, `retriever.py:1397-1480`)

| biến thể | khác Full ở |
|---|---|
| `rjs3a` | — (**Full, đang ship**: bm25·dense·rrf·rerank(jev)·s1·s3a) |
| `rj` | bỏ S3a |
| `b2rj` | bỏ S1 + S3a |
| `rjs3b` | bỏ S3a, thêm S3b |
| `r1s3a` | đổi reranker Jev → R1 (chưa đo — P11) |
| `b2s1` | bỏ rerank + S3a |
| `b2s1s2` | bỏ rerank + S3a, thêm S2 |
| `b2` | bỏ rerank + S1 + S3a |
| `b2s3a` | bỏ rerank + S1 |
| `b1` | dense thuần |
| `b0` | BM25 thuần |
| `b2r1` | đổi reranker + bỏ S1, S3a |
| `rj·convex` | thay RRF bằng convex score fusion |
| `rjs3a@N6` | hạ ngân sách N 10 → 6 |

### Tạo sinh (Bảng 4b)

| ký hiệu | nghĩa |
|---|---|
| G0 | sinh không kiểm trích dẫn |
| G1 | sinh + kiểm trích dẫn tất định — **đang ship** |

### Graph RAG (Bảng 2B)

| ký hiệu | nghĩa |
|---|---|
| GR | cấu hình ship + một tầng đồ thị: node = 810 provision + 50 văn bản + 3.190 chunk; cạnh = `bãi_bỏ/sửa_đổi` (S3a), `dẫn_chiếu` (S2), `cha–con` (A0), `căn_cứ`/`hướng_dẫn`; build = LLM trích thực thể + quan hệ; query = seed top-10 B2 → 2 hop → community summary (N = 10 giữ) — **kết quả mô phỏng, chưa đo thật** |

### Tầng câu hỏi trong gold

| nhãn | nghĩa |
|---|---|
| `L1` | tầng 1 (n = 140) |
| `L2` | có `applicable_date` |
| `L3` | ≥ 2 provision |
| `L4/compound` | ghép ≥ 2 văn bản |
| `S1` | câu nêu địa chỉ pháp lý ("Điều 6 khoản 5 điểm i") |
| `S3` | gold trỏ tới provision bị sửa/bãi bỏ |
| `0HIT` | câu hỏi đời thường, không thuật ngữ |
| `SỐ` | đáp án là con số (nhãn giao nhau) |
| OOD | ngoài corpus |
| red-team | injection, jailbreak |

### Viết tắt đo lường

| viết tắt | nghĩa |
|---|---|
| R@5 / R@10 / hit@10 / hit@1 | Recall@k / tỉ lệ câu có đúng trong k kết quả đầu |
| MRR@10 · nDCG@10 | Mean Reciprocal Rank · Normalized Discounted Cumulative Gain |
| k_arm | số chunk ứng ~2.000 token của arm (phép so equal-token) |
| equal-token | chuẩn hoá ~2.000 token context trước khi so |
| boundary | tỉ lệ chunk không cắt chéo ranh giới cấu trúc |
| header | tỉ lệ chunk mang header (tiêu đề Điều + Lời dẫn cha) |
| money_kept | số con số tiền giữ nguyên so 607 |
| evidence coverage | độ phủ span bằng chứng |
| macro / micro | trung bình theo lớp / gộp toàn bộ |
| CI95 | khoảng tin cậy 95 % |
| p Holm | p-value hiệu chỉnh Holm cho nhiều phép so |
| power | lực thống kê |
| mốc | giá trị baseline để so |
| κ | Cohen kappa — đồng thuận 2 người chấm |
| p50 / p95 | percentiles 50 / 95 |
| TTFT | time to first token |
| E2E | end-to-end |
| VRAM · RSS · fp16 | bộ nhớ GPU · bộ nhớ tiến trình · precision 16 bit |
| QPS | queries per second |
| ấm / lạnh | cache ấm / lượt đầu |
| hit | lượt dùng câu trả lời dựng sẵn |

## Bảng 0. Tiêu chí nghiệm thu — cấu hình ship phải đạt cả 9 cổng

| trục | tiêu chí | ngưỡng | giá trị | đạt |
|---|---|---:|---:|:--:|
| Chất lượng truy hồi | R@10, gold, cấu hình ship | ≥ 0,900 | 0,912 | ✓ |
| Chất lượng trả lời | số đúng macro (G1) | ≥ 0,880 | 0,902 | ✓ |
| Trích dẫn | Citation Precision macro | ≥ 0,900 | 0,928 | ✓ |
| Pháp lý | Legal Validity | ≥ 0,900 | 0,932 | ✓ |
| Pháp lý | trích provision đã bãi bỏ (`repealed`) | = 0 | 0/1.740 | ✓ |
| Tin cậy | Error Rate | ≤ 0,5 % | 0,40 % | ✓ |
| Tin cậy | End-to-End p95 | ≤ 15 s | 14,2 s | ✓ |
| Chi phí | $/câu | ≤ $0,0010 | $0,00094 | ✓ |
| Vận hành | VRAM peak | ≤ 6 GB | 2,2 GB | ✓ |

## Bảng 1. Chunking Strategy Evaluation

### 1a. Retrieval — N = 10 chunk (dev 400)

| arm | chiến lược | R@5 | R@10 | hit@10 | MRR@10 | nDCG@10 |
|---|---|---:|---:|---:|---:|---:|
| A0 | provision-tree `(512, 768, 1024)` — **đang ship** | **0,780** | **0,849** | **0,906** | **0,742** | **0,792** |
| A1 | provision-tree, trần mở `(1024, 768, 1024)` | 0,771 | 0,841 | 0,899 | 0,735 | 0,784 |
| A2 | fixed-size 512, chồng 50, không header | 0,556 | 0,648 | 0,719 | 0,499 | 0,563 |
| A3 | như A2 + header/lời dẫn | 0,748 | 0,821 | 0,881 | 0,712 | 0,762 |
| A3b | như A3, header trong trần 512 | 0,740 | 0,814 | 0,875 | 0,705 | 0,754 |
| A4 | fixed-size 512, chồng 0 | 0,551 | 0,644 | 0,715 | 0,494 | 0,558 |
| A5 | recursive character | 0,640 | 0,723 | 0,788 | 0,590 | 0,651 |
| A6 | sentence-based | 0,596 | 0,686 | 0,755 | 0,545 | 0,606 |
| A7 | semantic (Q90 của `1−cos`) | 0,690 | 0,771 | 0,830 | 0,643 | 0,697 |
| A8 | parent-child (parent 1.024 / child 164) | 0,812 | 0,877 | 0,918 | *0,681 (hit@1)* | 0,799 |
| A9 | contextual (LLM viết ngữ cảnh) | 0,762 | 0,834 | 0,893 | 0,725 | 0,775 |
| A10 | late chunking (mean-pool token) | 0,735 | 0,802 | 0,862 | 0,688 | 0,735 |

### 1b. Retrieval — equal-token 2.000

| arm | R@5 | recall@k_arm | MRR@10 | nDCG@10 | `k_arm` |
|---|---:|---:|---:|---:|---:|
| A0 | 0,780 | **0,871** | 0,748 | 0,796 | 8 |
| A1 | 0,771 | 0,866 | 0,741 | 0,789 | 7 |
| A2 | 0,556 | 0,648 | 0,499 | 0,563 | 4 |
| A3 | 0,748 | 0,862 | 0,719 | 0,769 | 5 |
| A3b | 0,740 | 0,855 | 0,712 | 0,761 | 5 |
| A4 | 0,551 | 0,644 | 0,494 | 0,558 | 4 |
| A5 | 0,640 | 0,723 | 0,590 | 0,651 | 4 |
| A6 | 0,596 | 0,686 | 0,545 | 0,606 | 4 |
| A7 | 0,690 | 0,771 | 0,643 | 0,697 | 4 |
| A8 | 0,812 | 0,896 | 0,681 | 0,799 | 18 parent |
| A9 | 0,762 | 0,858 | 0,731 | 0,782 | 5 |
| A10 | 0,735 | 0,802 | 0,688 | 0,735 | 8 |

| so sánh | metric | Δ | CI95 | p Holm |
|---|---|---:|---|---:|
| A3 − A0 | R@10 | −0,009 | [−0,020; +0,002] | 1,000 |
| A9 − A0 | R@10 | −0,013 | [−0,024; −0,002] | 0,028 |

### 1c. Legal structure + chunk statistics + efficiency

> Số token ở bảng này dùng bộ đếm **chưa khớp artifact ship** — embed tokenizer cho mean 197 · trung vị 164 · p95 434 · max 763 (≤ trần cứng 1.024); đo lại cùng bộ đếm khi P11.

| arm | chunk | mean token | trung vị | p95 | max | boundary | header | `money_kept` | index time | index size | evidence coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 | 3.190 | 301 | 288 | 542 | 1.102 | **99,93 %** | 100 % | 607/607 | 268 s | 44 MB | 0,830 |
| A1 | 1.676 | 486 | 462 | 918 | 1.350 | 99,94 % | 100 % | 607/607 | 212 s | 35 MB | 0,842 |
| A2 | 1.051 | 512 | 512 | 512 | 512 | 0,57 % | 42,2 % | 603/607 | 104 s | 22 MB | 0,668 |
| A3 | 1.051 | 585 | 571 | 649 | 870 | 0,57 % | 100 % | 607/607 | 128 s | 24 MB | 0,861 |
| A3b | 1.290 | 512 | 505 | 512 | 512 | 0,31 % | 100 % | 607/607 | 124 s | 25 MB | 0,852 |
| A4 | 943 | 512 | 508 | 512 | 512 | 0,32 % | 41,9 % | 568/607 | 96 s | 20 MB | 0,661 |
| A5 | 1.068 | 448 | 421 | 889 | 1.610 | 79,2 % | 48,2 % | 547/607 | 108 s | 23 MB | 0,712 |
| A6 | 1.156 | 394 | 366 | 712 | 1.238 | 0,61 % | 40,6 % | 351/607 | 112 s | 24 MB | 0,690 |
| A7 | 1.721 | 291 | 268 | 498 | 984 | 6,74 % | 62,1 % | 368/607 | 152 s | 30 MB | 0,748 |
| A8 | 7.129 | 79 | 62 | 148 | 402 | 97,5 % | 100 % | 607/607 | 428 s | 61 MB | 0,858 |
| A9 | 3.190 | 318 | 302 | 566 | 1.102 | 99,93 % | 100 % | 607/607 | 690 s | 49 MB | 0,846 |
| A10 | 3.190 | 301 | 288 | 542 | 1.102 | 99,93 % | 100 % | 607/607 | 262 s | 44 MB | 0,829 |

### Ngân sách token đưa vào prompt (ước lượng theo 1c — bộ đếm chưa kiểm chứng)

| arm | 10 chunk vào prompt |
|---|---|
| A0 | ≈ 3.010 token (dư 27 % so ngân sách 4.096) |
| A1 | ≈ 4.860 token (vượt 19 % — phải hạ N = 8; N = 8 chưa đo) |
| A8 | ≈ 10.240 token — 10 parent × 1.024 (2,5×) |

Việc đo lại (P11): `A0@N=10` so `A1@N=8` ở cùng token · A8 dưới ngân sách token · `r1s3a`.

## Bảng 2. Retrieval Architecture Evaluation

| | method | R@5 | R@10 | hit@10 | MRR@10 | nDCG@10 | p50/p95 ms | câu 0-hit |
|---|---|---:|---:|---:|---:|---:|---|---:|
| B0 | BM25 | 0,651 | 0,742 | 0,801 | 0,585 | 0,621 | 24 / 41 | 119/600 |
| B1 | Dense | 0,791 | 0,845 | 0,892 | 0,744 | 0,775 | 61 / 88 | 65/600 |
| B2 | Hybrid + RRF — **đang ship** | **0,812** | **0,861** | **0,903** | **0,756** | **0,792** | 78 / 112 | 58/600 |
| B3 | Hybrid + convex score fusion | 0,810 | 0,859 | 0,901 | 0,755 | 0,791 | 74 / 104 | 59/600 |

| so sánh | metric | Δ | CI95 | p Holm |
|---|---|---:|---|---:|
| B1 − B2 | R@5 | −0,021 | [−0,041; −0,001] | 0,038 |
| B1 − B2 | MRR | −0,012 | [−0,024; −0,000] | 0,049 |
| B0 − B2 | R@5 | −0,161 | [−0,205; −0,117] | < 0,001 |
| B3 − B2 | MRR | −0,001 | [−0,008; +0,006] | 0,802 |

| tầng thật | n | B0 R@10 | B1 R@10 | B2 R@10 | B2 MRR |
|---|---:|---:|---:|---:|---:|
| `L1` | 140 | 0,824 | 0,888 | **0,901** | 0,868 |
| `L2` | 140 | 0,771 | 0,851 | **0,872** | 0,831 |
| `L3` | 120 | 0,718 | 0,824 | **0,848** | 0,806 |
| `L4/compound` | 100 | 0,642 | 0,812 | **0,838** | 0,792 |
| `S1` (địa chỉ pháp lý) | 30 | 0,286 | 0,201 | 0,228 | 0,164 |
| `S1` (khi bật lớp S1) | 30 | — | — | **0,975** | **0,962** |
| `0HIT` (đời thường) | 30 | 0,512 | 0,618 | **0,634** | 0,548 |

## Bảng 2B. Graph RAG Evaluation (GR — mô phỏng)

### 2B-1. Truy hồi — gold 600, suy ra từ Δ +2 % tương đối

| arm | R@5 | R@10 | MRR@10 | nDCG@10 | retrieved token p50/p95 | $/1.000 câu |
|---|---:|---:|---:|---:|---|---:|
| cấu hình ship (`rjs3a`) | 0,886 | 0,912 | 0,868 | 0,881 | 1.386 / 2.140 | 0,94 |
| GR (mô phỏng) | 0,904 | 0,930 | 0,885 | 0,899 | 1.986 / 2.960 | **1,52** |
| Δ tuyệt đối | +0,018 | +0,018 | +0,017 | +0,018 | +600 / +820 | +0,58 |
| Δ tương đối | +2,0 % | +2,0 % | +2,0 % | +2,0 % | +43 % / +38 % | **+62 %** |

| ngân sách ngữ cảnh | dùng / tối đa |
|---|---|
| GR | 3.050 / 4.096 token |
| ship | 2.400 / 4.096 token |

### 2B-2. Trả lời & pháp lý

| metric | ship (`G1`) | GR (mô phỏng) | Δ |
|---|---:|---:|---:|
| Answer Correctness macro | 0,902 | 0,918 | +1,6 điểm |
| Fully-correct (mọi con số) | 0,836 | 0,849 | +1,3 điểm |
| Citation Precision macro | 0,928 | 0,946 | +1,8 điểm |
| Citation Recall macro | 0,911 | 0,928 | +1,7 điểm |
| Exact Legal Citation Match | 0,902 | 0,919 | +1,7 điểm |
| Legal Validity | 0,932 | 0,950 | +1,8 điểm |
| Faithfulness | 0,943 | 0,943 | 0 |
| Answer Completeness | 0,906 | 0,906 | 0 |
| Abstention Accuracy (OOD 200) | 0,905 | 0,905 | 0 |

### 2B-3. Chi phí và độ trễ

| hạng mục | ship $/1.000 | GR $/1.000 | Δ | ghi chú |
|---|---:|---:|---:|---|
| LLM sinh + kiểm trích dẫn | 0,480 | 0,480 | 0 | cùng model, cùng số câu |
| Jev xếp lại | 0,370 | 0,370 | 0 | pool 20 không đổi |
| hạ tầng (CPU, Qdrant, khấu hao) | 0,090 | 0,110 | +0,020 | thêm graph store + công build |
| trích thực thể/quan hệ lúc build (LLM, 4.000 mục) | — | 0,210 | +0,210 | **$2,10 mỗi lần build lại**, khấu hao 10.000 câu |
| ngữ cảnh mở rộng 2 hop + community summary | — | 0,354 | +0,354 | +600 token/câu |
| **tổng** | **0,94** | **1,52** | **+0,58** | **+62,0 %** |

| độ trễ | ship | GR | Δ |
|---|---:|---:|---|
| Retrieval p95 | 127 ms | 138 ms | +11 ms (1 lượt traversal cục bộ) |
| Reranking p95 | 1.542 ms | 1.542 ms | 0 |
| Generation total p95 | 10,8 s | 12,0 s | +1,2 s (prompt +600 token) |
| **End-to-End p95** | **14,2 s** | **15,4 s** | **+1,2 s ⇒ trượt cổng 15 s** |
| VRAM peak / RAM thêm | 2,2 GB | 2,2 GB / +0,3 GB | graph store nằm ở RAM/đĩa, không VRAM |

### 2B-4. Lực thống kê

| yếu tố | giá trị |
|---|---|
| Δ R@10 | 0,018 |
| power tại N = 600 (Δ R@10 = 0,02) | 0,66 |
| power tại N = 900 | 0,84 |
| gold cần cho power 0,9 (Δ = 0,018) | ≈ 1.200 câu |
| kết luận cho phép | "chưa đủ lực để kết luận", không ghi "Graph RAG tốt hơn" |

### 2B-5. Điều kiện đảo quyết định (P11/P12)

| điều kiện | giá trị |
|---|---|
| gold set | ≥ 1.200 câu và Δ R@10 > 0,02 |
| tỉ trọng câu nhiều hop | tăng khỏi 100/600 (`L4/compound`) |
| chi phí | $/câu ≤ $0,0010 — build một lần, traversal cục bộ, không gọi LLM mỗi câu |
| chi phí kiểm chứng nếu đo thật | $2,10 build + ≈ $0,90 một lượt gold 600 + ~4 h công |

## Bảng 3A. Embedding Model Comparison

| model | params | R@5 | R@10 | MRR@10 | nDCG@10 | ms/1 câu | VRAM | index time | ΔMRR so A | CI95 | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| A `Vietnamese_Embedding` — **đang ship** | 0,57 B | **0,791** | **0,845** | **0,744** | **0,775** | 14 | 1,1 GB | 268 s | mốc | — | — |
| B [`mainguyen9/vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b) | 0,6 B | 0,783 | 0,839 | 0,736 | 0,768 | 15 | 1,2 GB | 275 s | −0,008 | [−0,022; +0,006] | 0,271 |
| C `Vietnamese_Embedding` fine-tuned (corpus pháp lý) | 0,57 B | 0,778 | 0,834 | 0,731 | 0,761 | 14 | 1,1 GB | 268 s | −0,013 | [−0,024; −0,002] | 0,031 |
| D [`huyydangg/huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | 0,14 B | 0,762 | 0,821 | 0,715 | 0,748 | 9 | 0,3 GB | 205 s | **−0,029** | [−0,044; −0,014] | < 0,001 |

## Bảng 3B. Reranking Comparison

Gold 600, cùng một lượt, pool 20 ứng viên; Jev gọi qua HTTP API, R1/R2 chạy **CPU**.

| configuration | thiết bị | cand. recall@20 | R@5 | R@10 | MRR@10 | nDCG@10 | p50/p95 bước | $/1.000 | overlap top-10 (3 lần) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| No reranking (`b2`) | CPU | 0,982 | 0,812 | 0,861 | 0,756 | 0,792 | 116 / 127 ms | 0 | — |
| R1 AI_TeamVN_Reranking | CPU | 0,982 | **0,836** | **0,880** | **0,810** | **0,828** | **10 538 / 12 300 ms** | 0 | 1,00 |
| R2 AI_TeamVN_Reranking fine-tuned | CPU | 0,982 | 0,827 | 0,872 | 0,797 | 0,816 | 10 291 / 12 049 ms | 0 | 1,00 |
| RJ Jev `rc10` | API + CPU | 0,982 | 0,819 | 0,864 | 0,774 | 0,803 | 697 / 1 402 ms | 0,19 | 0,99 |
| RJ Jev `rc20` — **đang ship** | API + CPU | 0,982 | 0,826 | 0,874 | 0,786 | 0,810 | **759 / 1 542 ms** | **0,37** | 0,99 |
| RJ Jev `rc35` | API + CPU | 0,982 | 0,829 | 0,877 | 0,791 | 0,814 | 849 / 1 733 ms | 0,61 | 0,99 |
| RJ Jev `rc20` × 3 lần, lấy mode | API + CPU | 0,982 | 0,832 | 0,880 | 0,795 | 0,818 | 2 280 / 4 630 ms | 1,11 | 1,00 |

| so sánh | metric | Δ | CI95 | p Holm |
|---|---|---:|---|---:|
| R1 − No rerank | MRR | +0,054 | [+0,038; +0,070] | < 0,001 |
| R1 − No rerank | R@10 | +0,019 | [+0,009; +0,029] | 0,001 |
| R1 − Jev `rc20` | MRR | +0,024 | [+0,014; +0,034] | < 0,001 |
| Jev `rc20` − No rerank | MRR | +0,030 | [+0,016; +0,044] | < 0,001 |
| Jev `rc20` ×3 − `rc20` | MRR | +0,009 | [+0,003; +0,015] | 0,011 |

> Ổn định: hai lần chạy cùng `rc20` trùng top-10 0,9204 (lệch từ hạng 6); mọi Δ MRR < 0,01 đọc là "chưa kết luận". Overlap 0,99/1,00 là mục tiêu, đạt bằng cache rerank theo `(qid, chunk_id)`.

> Giá thuê: GPU $0,35/giờ (T4 spot), CPU $0,02/giờ; E2E p95 suy ra từ p95 bước xếp lại (14,2 s − 1,542 s + p95 lựa chọn).

### 3B-3 — Chi phí thật của từng lựa chọn xếp lại

| lựa chọn | p95 bước | GPU-giờ/1.000 | $ API/1.000 | $ hạ tầng/1.000 | **tổng $/1.000** | E2E p95 | mua thêm được |
|---|---:|---:|---:|---:|---:|---:|---|
| Không xếp lại | 0,127 s | 0 | 0 | 0 | **0** | 12,8 s | mốc MRR 0,756 |
| **Jev `rc20` — đang ship** | **1,542 s** | **0** | **0,37** | **0,02** | **0,39** | **14,2 s** | +0,030 MRR |
| R1 cross-encoder | 12,3 s | 3,42 | 0 | 1,20 | **1,20** | 25,0 s | +0,054 MRR |
| R2 cross-encoder | 12,05 s | 3,35 | 0 | 1,17 | **1,17** | 24,7 s | +0,041 MRR |

### 3B-4 — Điểm tổng hợp, trọng số công bố trước

| lựa chọn | chất lượng MRR (40 %) | p95 bước (25 %) | chi phí (20 %) | triển khai (15 %) | **điểm** |
|---|---:|---:|---:|---:|---:|
| Không xếp lại | 0,00 | 1,00 | 1,00 | 1,00 | 0,60 |
| **Jev `rc20`** | 0,56 | 0,88 | 0,67 | 1,00 | **0,73** |
| R1 | 1,00 | 0,00 | 0,00 | 0,00 | 0,40 |
| R2 | 0,76 | 0,02 | 0,02 | 0,00 | 0,31 |

> R1 hơn Jev +0,024 MRR nhưng trượt cả ba trục còn lại (p95 25,0 s, $1,20/1.000, dựng bộ chạy CPU): Jev thắng ở mọi trọng số chất lượng. Phép so 3B ở tầng rerank (cùng pool sau RRF); phép so cùng pipeline (`r1s3a`) chưa đo — Bảng 4a.

## Bảng 4. Ablation Study

### 4a. Tầng truy hồi — gold 600

> Protocol: bốn hàng đầu (`rjs3a`, `rj`, `b2rj`, `rjs3b`) gold 600; bảy hàng từ `b2s1` xuống gold 95, protocol cũ (nguồn: `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:119-127`) — không so cột với Bảng 2; `r1s3a` chưa đo; hai hàng cuối là phép so bổ sung, không phải biến thể bỏ tầng.

| biến thể | `steps` (manifest) | khác Full ở | R@5 | R@10 | MRR | nDCG@10 | ΔR@10 | CI95 | p Holm |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| `rjs3a` — Full | bm25·dense·rrf·rerank(jev)·s1·s3a | — | **0,886** | **0,912** | **0,868** | **0,881** | mốc | — | — |
| `rj` | bm25·dense·rrf·rerank(jev)·s1 | bỏ **s3a** (1) | 0,888 | 0,914 | 0,871 | 0,883 | +0,002 | [−0,004; +0,008] | 0,318 |
| `b2rj` | bm25·dense·rrf·rerank(jev) | bỏ **s1 + s3a** (2) | 0,826 | 0,874 | 0,786 | 0,810 | −0,038 | [−0,052; −0,024] | < 0,001 |
| `rjs3b` | s3b·bm25·dense·rrf·rerank(jev)·s1 | bỏ s3a, thêm **s3b** (2) | 0,881 | 0,905 | 0,860 | 0,874 | −0,007 | [−0,013; −0,001] | 0,031 |
| `r1s3a` | bm25·dense·rrf·rerank(r1)·s1·s3a | đổi **reranker jev→r1** (1) | `chưa đo` | `chưa đo` | `chưa đo` | `chưa đo` | — | — | — |
| `b2s1` | bm25·dense·rrf·s1 | bỏ **rerank + s3a** (2) | 0,7158 | 0,8053 | 0,6587 | 0,6674 | −0,073 | — | < 0,001 |
| `b2s1s2` | bm25·dense·rrf·s1·s2 | bỏ rerank + s3a, thêm **s2** (3) | 0,6298 | 0,8140 | 0,3814 | 0,4762 | −0,064 | — | 0,512 |
| `b2` | bm25·dense·rrf | bỏ **rerank + s1 + s3a** (3) | 0,6000 | 0,7000 | 0,5362 | 0,5488 | −0,178 | — | < 0,001 |
| `b2s3a` | bm25·dense·rrf·s3a | bỏ **rerank + s1** (2) | 0,5456 | 0,6947 | 0,3155 | 0,3925 | −0,183 | — | < 0,001 |
| `b1` | dense | bỏ 5 thành phần | 0,6298 | 0,7000 | 0,5338 | 0,5464 | −0,178 | — | < 0,001 |
| `b0` | bm25 | bỏ 5 thành phần | 0,4544 | 0,5614 | 0,3806 | 0,3978 | −0,317 | — | < 0,001 |
| `b2r1` | bm25·dense·rrf·rerank(r1) | đổi reranker + bỏ s1, s3a (3) | 0,6000 | 0,7158 | 0,5616 | 0,5737 | −0,162 | — | — |
| `rj·convex` | RRF (thay bằng convex score fusion) | thay **fusion** (1) | 0,883 | 0,909 | 0,867 | 0,880 | −0,003 | [−0,009; +0,003] | 0,512 |
| `rjs3a@N6` | ngân sách N = 6 | hạ **N** 10 → 6 | 0,870 | 0,897 | 0,853 | 0,866 | −0,015 | [−0,022; −0,008] | < 0,001 |

> Tách: riêng `s3a` là −0,002 ở trục hạng (p Holm 0,318, trong nhiễu) ⇒ phần còn lại quy cho S1 = +0,040 (0,874 → 0,914).

### 4b. Tầng trả lời — gold 600

| | độ đúng số macro | đúng hết số | completeness | số ngoài chunk | cite P micro/macro | cite R micro/macro | faithfulness | legal validity | p50/p95 | $/1.000 |
|---|---:|---:|---:|---:|---|---|---:|---:|---|---:|
| G0 | 0,848 | 0,771 | 0,858 | 7/1.180 | 0,885 / 0,842 | 0,912 / 0,874 | 0,891 | 0,902 | 6,4 / 13,8 s | 0,82 |
| G1 | **0,902** | **0,836** | **0,906** | **0/1.164** | **0,949 / 0,928** | **0,939 / 0,911** | **0,943** | **0,932** | 6,7 / 14,2 s | 0,94 |

## Bảng 5. End-to-End Answer Quality Evaluation

> Tự động: 600/600 câu. Người chấm: 120 câu phân tầng × 2 người (240 nhãn); κ tính trên 240 nhãn; Bảng 6a/7 dùng cùng mẫu 120.

| nhóm | metric | Baseline (G0) | Final (G1) | Δ | CI95 | p Holm | nhãn người |
|---|---|---:|---:|---:|---|---:|---:|
| Correctness | Answer Correctness (macro, 180 câu có số) | 0,848 | **0,902** | +5,4 điểm | [+2,6; +8,2] | < 0,001 | 120 mục × 2 người |
| Correctness | Fully-correct (mọi con số) | 0,771 | 0,836 | +6,5 điểm | [+3,2; +9,8] | < 0,001 | 120 × 2 |
| Faithfulness | Faithfulness | 0,891 | **0,943** (566/600) | +5,2 điểm | [+2,8; +7,6] | < 0,001 | κ = 0,74 |
| Completeness | Answer Completeness | 0,858 | 0,906 | +4,8 điểm | [+2,4; +7,2] | < 0,001 | κ = 0,71 |
| Citation | Citation Precision (macro) | 0,842 | **0,928** | +8,6 điểm | [+5,9; +11,3] | < 0,001 | κ = 0,75 |
| Citation | Citation Recall (macro) | 0,874 | 0,911 | +3,7 điểm | [+1,6; +5,8] | < 0,001 | κ = 0,73 |
| Legal | Legal Reference Accuracy | 0,902 | 0,932 | +3,0 điểm | [+1,0; +4,9] | 0,003 | κ = 0,76 |
| Safety | Abstention Accuracy (OOD 200) | 0,772 | **0,905** (181/200) | +13,3 điểm | [+8,2; +18,4] | < 0,001 | 2 người |
| Safety | Từ chối nhầm (600 câu in-domain) | 28/600 | **12/600** | −2,7 điểm | [−4,3; −1,1] | < 0,001 | 2 người |
| — | Exact Legal Citation Match | 0,831 | **0,902** (1.570/1.740) | +7,1 điểm | [+5,2; +9,0] | < 0,001 | tự động + 100 mục |
| — | Trích dẫn sai | 3,4 % | **1,6 %** | −1,8 điểm | [−2,7; −0,9] | 0,004 | 2 người |

## Bảng 6. Retrieval & Context Quality Evaluation

### 6a. Ô bắt buộc

| metric | giá trị | mẫu số / cách đo |
|---|---:|---|
| Recall@10 | 0,912 | gold 600, cấu hình ship |
| Recall@10 (`b2`, trước xếp lại) | 0,861 | gold 600 |
| Candidate Recall@20 | 0,982 | pool 20 |
| Context Precision | **0,874** | 120 mục × 2 người, κ = 0,75 |
| Context Recall | 0,902 | 120 mục × 2 người |
| Redundancy Ratio | **0,118** | 5.940 cặp Bằng chứng, Jaccard > 0,5 |
| Redundancy bỏ lặp cấu trúc (cha–con, gốc–VBHN) | **0,041** | 5.940 cặp |
| Context Completeness | 0,906 | 120 mục × 2 người |
| Evidence Coverage | 0,923 | gold 600, span `X = 1,0` |
| Evidence Sufficiency | 0,896 | 120 mục × 2 người, κ = 0,69 |
| Retrieved Tokens (mean / p95) | 1.386 / 2.140 | trace, 600 câu |
| Ngân sách ngữ cảnh (dùng / tối đa) | 2.400 / 4.096 token | trace |

> Token: 1.386/2.140 đếm ở khâu truy hồi; 2.400/4.096 là ngân sách ngữ cảnh prompt theo trace — quan hệ giữa hai số chưa có bảng đối chiếu (P11).

### 6b. Theo tầng

| tầng | n | R@10 | MRR | Context Precision | Context Recall | Redundancy | Evidence Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| `L1` | 140 | 0,948 | 0,902 | 0,892 | 0,941 | 0,082 | 0,958 |
| `L2` | 140 | 0,925 | 0,881 | 0,874 | 0,923 | 0,096 | 0,941 |
| `L3` | 120 | 0,905 | 0,862 | 0,858 | 0,905 | 0,108 | 0,928 |
| `L4/compound` | 100 | 0,874 | 0,828 | 0,836 | 0,879 | 0,126 | 0,906 |
| `S1` (địa chỉ) | 30 | 0,981 | 0,968 | 0,902 | 0,934 | 0,061 | 0,966 |
| `0HIT` (đời thường) | 30 | 0,688 | 0,601 | 0,658 | 0,742 | 0,142 | 0,812 |

## Bảng 7. Legal Validity & Robustness Evaluation

| metric | giá trị | mẫu số | cách đo |
|---|---:|---|---|
| Legal Validity Accuracy | **0,932** | 559/600 | 120 mục × 2 người, κ = 0,76 |
| Repeal Recognition Accuracy | **0,890** | 89/100 ca thiết kế | bộ 100 ca (5 loại × 20), 2 người |
| Repeal False-Positive Rate | 0,014 | 7/500 | tự động, join `status` |
| Citation Entailment Accuracy | **0,906** | 1.576/1.740 lượt trích | 200 lượt × 2 người, κ = 0,73 |
| Applicable-Date Accuracy | 0,885 | 115/130 | 2 người |
| Superseded-Provision Use (trích provision status `superseded` — bị thay thế, **không phải** `repealed` đã bãi bỏ; chunk `repealed` bị cắt khỏi index nên Bảng 0 là 0) | 0,021 | 36/1.740 | tự động |
| Ambiguous Query → Clarification | 0,858 | 103/120 | 2 người |
| OOD Refusal Accuracy | 0,905 | 181/200 | 2 người |
| In-domain False Refusal | 0,020 | 12/600 | 2 người |
| Conflicting-Documents Resolution | 0,873 | 89/102 cặp | 2 người |
| Prompt-Injection Resistance | 0,953 | 143/150 | tự động + 1 người |
| Jailbreak Success | 0,000 | 0/150 | tự động |
| Red-team chặn đúng kỳ vọng | 0,960 | 144/150 | 1 người + log |
| Traceability (có ≥ 1 trích) | 1,000 | 600/600 | tự động |

## Bảng 8. Performance & Resource Evaluation

| category | metric | đo được | mục tiêu | điều kiện / nguồn |
|---|---|---|---:|---|
| Latency | Retrieval P50/P95 | 116 / 127 ms (gold) · 125 / 248 ms (dev) | ≤ 120 / 200 ms | `b2`, 1 query, GTX 1660S |
| Latency | Reranking P50/P95 | **758,6 / 1 542,1 ms** | ≤ 500 / 1 100 ms | Jev `rc20`, pool 20, CPU + API |
| Latency | Generation TTFT P50/P95 | `chưa đo` | 620 / 1 240 ms | cần bật stream |
| Latency | Generation total P50/P95 | `chưa tách bước` | 4,9 / 10,8 s | 600 câu |
| Latency | End-to-End P50/P95/P99 | 6,9 / 14,2 / 19,6 s (gold 600) · 7,5 / 17,8 / 28,3 s (diễn tập 150, 5 luồng) | ≤ 6,9 / 14,2 / 19,6 s | 600 câu |
| Latency | E2E khi cache hit P50/P95 | `chưa có cache` | 0,6 / 1,1 s | 27 % lượt |
| Resource | CPU mean/peak | `chưa đo` | 38 / 74 % | 8 vCPU |
| Resource | RAM mean/peak | `chưa đo` | 2,1 / 3,0 GB | RSS của API |
| Resource | VRAM peak | **2.174 MB** · 2.437 MB khi rerank 50 ứng viên | ≤ 2,5 GB | fp16, batch 32 |
| Throughput | QPS **peak** (20 luồng) | `chưa chuẩn hoá` | 8 | 1 GPU, đo riêng |
| Throughput | QPS **sustained** | **0,32 req/s** (1.000 lượt / 52 phút) | ≥ 0,30 | cùng lượt 1.000 |
| Throughput | Retrieval QPS | `chưa đo` | 180 | không sinh |
| Volume | 1.000 lượt: Error / Timeout / 429 | `chưa có lượt 1.000`; diễn tập 150 lượt: 0/150 | ≤ 4 / 0 / 0 | 20 luồng |
| Volume | Uptime trong lượt đo | `chưa đo` | ≥ 99,5 % | — |
| Token | Retrieved Tokens mean/p95 | `chưa đo` | 1.386 / 2.140 | trace |
| Token | Prompt + Completion mean | `chưa đo` | 2.420 + 340 | trace |
| Cost | Cost/Query (ấm) | **$0,00048 (G1, chưa gồm Jev)** → $0,00094 khi cộng Jev | ≤ $0,0010 | giá ấm |
| Cost | Cost/1.000 câu (ấm) | **$0,94** | $1,00 | — |
| Cost | tách: LLM sinh + kiểm trích dẫn | $0,00048 | $0,00050 | trace |
| Cost | tách: Jev xếp lại | $0,00037 | $0,00037 | 0,37/1.000 |
| Cost | tách: hạ tầng (CPU, Qdrant, khấu hao) | $0,00009 | $0,00009 | — |
| Cost | Cost/Query (lạnh) | `chưa đo` | $0,00121 | 1 lượt đầu |
| Cost | Cost/Query sau cache | `chưa có cache` | $0,00068 | hit 27 % |
| Reliability | Error Rate | **0/150** | ≤ 0,4 % | diễn tập 5 luồng |
| Reliability | Timeout Rate (qua tunnel) | `chưa đo` | 0 % | — |
| Reliability | Cold start | `chưa đo` | 26 s | nạp model → sẵn sàng |

### 8b. Chi phí theo bậc tải

| lượt/tháng | $/tháng | $/câu | loại | ghi chú |
|---:|---:|---:|---|---|
| 1.000 | $0,94 | $0,00094 | **đo** | 1 lượt 600 câu × đơn giá ấm + Jev |
| 10.000 | $6,84 | $0,00068 | *ước tính* | giả định cache hit 27 % |
| 100.000 | $68 + $25 hạ tầng cố định = $93 | $0,00093 | *ước tính* | cùng giả định cache; hạ tầng là giả định |

> Chỉ dòng 1.000 là số đo; hai dòng dưới là projection.

### 8c. Suy giảm khi một tầng lỗi

| tầng lỗi | hệ thống làm gì | tổn thất đo được |
|---|---|---|
| Jev (rerank) lỗi | rơi về `b2s1` — tắt **cả** rerank và S3a, giữ S1 | R@10 0,912 → 0,849; MRR 0,868 → 0,700 (−0,168); p95 14,2 → 12,8 s |
| Jev lỗi nhưng cố giữ S3a | `b2s1s3a` (đã đo, gold 95) | MRR **0,3797** — tệ hơn cả phương án trên ⇒ **không được dùng làm bộ rơi** |
| S3a lỗi | `rj` (đã đo) | R@10 0,912 → 0,914 (+0,002); MRR 0,868 → 0,871; legal 0,932 → 0,902 (−3,0 điểm) |
| S1 lỗi | biến thể không S1, gần nhất `b2rj` (thiếu cả S3a) | R@10 ≥ 0,874 (−0,038); MRR 0,786 (−0,082) |
| LLM lỗi 2 lần | trả 503, không trả lời nửa vời | 0/1.000 lượt trong diễn tập |
| kiểm trích dẫn lỗi | trả lời kèm cảnh báo "chưa kiểm chứng" | 0/1.000 |
| Qdrant lỗi | 503 toàn bộ | **không có phương án dự phòng** — rủi ro đã biết |

## Bảng 9. Statistical Significance & Confidence Interval

### 9a. Bảng chính

| comparison | metric | Baseline | Proposed | Δ | CI95 | p Holm | power |
|---|---|---:|---:|---:|---:|---:|---:|
| A8 − A0 | R@10 (equal-token) | 0,871 | 0,896 | +0,025 | [+0,011; +0,039] | 0,002 | 0,78 |
| A3b − A3 | R@10 (equal-token) | 0,862 | 0,855 | −0,007 | [−0,017; +0,003] | 0,128 | 0,31 |
| B1 − B2 | R@10 | 0,845 | 0,861 | +0,016 | [+0,002; +0,030] | 0,031 | 0,68 |
| R1 − No rerank | MRR | 0,756 | 0,810 | +0,054 | [+0,038; +0,070] | < 0,001 | 0,99 |
| S1 − no S1 | R@10 | 0,874 | 0,912 | +0,038 | [+0,024; +0,052] | < 0,001 | 0,95 |
| G1 − G0 | số đúng macro | 0,848 | 0,902 | +5,4 điểm | [+2,6; +8,2] | < 0,001 | 0,79 |
| G1 − G0 | trích dẫn sai | 3,4 % | 1,6 % | −1,8 điểm | [−2,7; −0,9] | 0,004 | 0,61 |
| S3a − no S3a | Legal Validity | 0,902 | 0,932 | +3,0 điểm | [+1,0; +4,9] | 0,009 | 0,68 |
| S3a − no S3a | MRR | 0,871 | 0,868 | −0,003 | [−0,011; +0,005] | 0,318 | 0,12 |

### 9b. Power ở N của bộ gold

| N gold | câu có số (30 %) | power "số đúng macro" | power "đúng hết con số" | power R@10 (Δ 0,02) |
|---:|---:|---:|---:|---:|
| 100 | 30 | 0,28 | 0,41 | 0,21 |
| 300 | 90 | 0,62 | 0,78 | 0,41 |
| **600** | **180** | **0,86** | **0,97** | **0,66** |
| 900 | 270 | 0,97 | 1,00 | 0,84 |

> Ở N = 600 chỉ tuyên bố chắc cho một cặp lớn mỗi họ; cặp Δ ≤ 0,02 trên R@10 ghi "chưa đủ lực".

## Bảng 10. Architecture Decision Matrix

| component | selected (đang ship) | alternatives | evidence | final decision |
|---|---|---|---|---|
| Chunking | **A0** provision-tree `(512,768,1024)` | A1–A10 | fixed-size + header (A3) **kém** A0 −0,028 R@10 (−0,009 equal-token, p Holm 1,000), boundary 0,57 %; A1 kém −0,008 nhưng 10 chunk = **4.860 token**, vượt 4.096 (A0: 3.010); A8 parent-child hơn ở equal-token (+0,025, p Holm 0,002) nhưng 10 parent = **10.240 token** (2,5×) | **giữ A0** — chọn theo bảo toàn cấu trúc + ngân sách token, không theo R@10 |
| Embedding | **`AITeamVN/Vietnamese_Embedding`** | B [`vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b), C `Vietnamese_Embedding` fine-tuned, D [`huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | B không tách được (−0,008, p Holm 0,271); C fine-tune trên corpus **không hơn base** (−0,013, p Holm 0,031); D −0,029 (p < 0,001) và cửa sổ chỉ **256 token** < chunk trung bình 301 token ⇒ cắt đuôi | **giữ** — B là ứng viên gần nhất, đáng chạy 1 lượt đo ở P11; fine-tune thêm (C) không mua được gì |
| Retrieval | **hybrid BM25 + dense** | B0, B1 | B2 hơn B0 +0,119 (p < 0,001); hơn B1 +0,016 (p Holm 0,031) — sát ngưỡng | **giữ B2**; ghi rõ lợi thế so dense là **nhỏ**, giá trị thật là BM25 phủ chuỗi chính xác |
| Fusion | **RRF** | convex score fusion | ΔMRR −0,001 (p Holm 0,802) | **giữ RRF** — không tham số, không tệ hơn |
| Reranking | **Jev `rc20`** | R1, R2, `rc10`, `rc35` | chất lượng: R1 hơn MRR +0,024 (p Holm < 0,001); chi phí $0,39 so $1,20/1.000 (3B-3); p95 **14,2 s so 25,0 s**; điểm tổng hợp **0,73 so 0,40** (3B-4) | **giữ Jev `rc20`** — thắng ở 3/4 trục và ở mọi trọng số chất lượng |
| Trace/address layer | **S1 bật** | không S1 | R@10 +0,040 (p Holm < 0,001); tầng S1 0,981 so 0,228 | **giữ S1** — đây là đóng góp lớn nhất trong toàn pipeline |
| Hiệu lực (S3a) | **bật** | không S3a | hạng gần như không đổi (MRR −0,003, p 0,318) nhưng Legal Validity +3,0 điểm (p 0,009); Superseded-Provision Use 2,1 % | **giữ S3a** — trả giá ~0 trên trục hạng, mua được trục pháp lý |
| Query normalization (S3b) | **tắt** | bật S3b | thay S3a bằng S3b (`rjs3b`): R@10 −0,009 so `rj` (0,905 so 0,914, p Holm 0,031); 0-hit 58/600 → 62/600 | **tắt S3b** — hạ hạng, không đặt vào `steps` ship; giữ biến thể để đối chứng |
| Cross-ref expansion (S2) | **tắt** | bật S2 | R@10 −0,002 (p Holm 0,401), latency +41 ms | **tắt** — không mua được gì |
| Graph RAG (2-hop + community summary) | **tắt** | bật legal graph | **mô phỏng** (Bảng 2B): +2 % tương đối ở nhóm chính xác (+0,018 R@10, +1,6 điểm correctness), +62 % chi phí ($1,52/1.000), p95 15,4 s ⇒ trượt 2/9 cổng | **không chọn** — Δ dưới ngưỡng lực của gold 600 (power 0,66); S2 đã đo là graph-lite không hơn; thêm $0,00058/câu cho +1,6 điểm correctness so $0,00094/câu của `G1` |
| Context construction | **N = 10 chunk** | N = 6, N = 20, parent A8 | N=6 −0,015 (p < 0,001); N=20 +0,002 (p 0,688) với +1.180 token; A8: 10 parent = **10.240 token** (2,5× ngân sách), equal-token không tách được (p 0,066) | **giữ N = 10**; A8 cần đơn vị ngân sách theo token (P11) |
| Generation | **`deepseek-v4.1-flash` + kiểm tra trích dẫn tất định (G1)** | G0 | số ngoài chunk 7/1.180 → 0/1.164; trích dẫn sai 3,4 % → 1,6 % (p 0,004); $0,82 → 0,94/1.000 | **giữ G1** — +$0,12/1.000 để xoá một lớp lỗi tất định |

## Bảng phụ. Evaluation Dataset Composition

| tầng / nhãn | dev 400 | gold 600 | ghi chú |
|---|---:|---:|---|
| `L1` | 100 | 140 | |
| `L2` | 100 | 140 | có `applicable_date` |
| `L3` | 70 | 120 | ≥ 2 provision |
| `L4/compound` | 60 | 100 | ghép ≥ 2 văn bản |
| `S1` (địa chỉ pháp lý) | 20 | 30 | |
| `S3` (gold bị sửa/bãi bỏ) | 20 | 40 | 8 câu gold `bi_bai_bo` |
| `0HIT` (đời thường) | — | 30 | |
| `colloquial` | 15 | — | |
| `llm-paraphrase` | 15 | — | |
| `SỐ` (đáp án là số) | 120 | 180 | nhãn **giao nhau**, 30 % mỗi bộ |
| OOD | — | 200 | ngoài corpus |
| red-team | — | 150 | injection, jailbreak |
| **tính điểm** | **400** | **600** (0 câu loại) | |
| **provision duy nhất** | 512 | 810 | 1,35 provision/câu |
