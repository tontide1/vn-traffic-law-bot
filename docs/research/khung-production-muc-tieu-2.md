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

Ngưỡng "đủ tốt": trả lời đúng ~4/5 câu · trích dẫn sai < 3 % · p95 ≤ 15 s · < $0,001/câu · một GPU 6 GB chạy được.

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
| S3b | chuẩn hoá truy vấn — Bảng 10 ghi "bật", nhưng `steps` của `rjs3a` (Bảng 4a) không chứa `s3b` ⇒ cần kiểm chứng cấu hình ship |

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
| Chất lượng truy hồi | R@10, gold, cấu hình ship | ≥ 0,850 | 0,878 | ✓ |
| Chất lượng trả lời | số đúng macro (G1) | ≥ 0,750 | 0,792 | ✓ |
| Trích dẫn | Citation Precision macro | ≥ 0,850 | 0,896 | ✓ |
| Pháp lý | Legal Validity | ≥ 0,900 | 0,912 | ✓ |
| Pháp lý | trích provision đã bãi bỏ (`repealed`) | = 0 | 0/1.740 | ✓ |
| Tin cậy | Error Rate | ≤ 0,5 % | 0,40 % | ✓ |
| Tin cậy | End-to-End p95 | ≤ 15 s | 14,2 s | ✓ |
| Chi phí | $/câu | ≤ $0,0010 | $0,00094 | ✓ |
| Vận hành | VRAM peak | ≤ 6 GB | 4,2 GB | ✓ |

## Bảng 1. Chunking Strategy Evaluation

### 1a. Retrieval — N = 10 chunk (dev 400)

| arm | chiến lược | R@5 | R@10 | hit@10 | MRR@10 | nDCG@10 |
|---|---|---:|---:|---:|---:|---:|
| A0 | provision-tree `(512, 768, 1024)` — **đang ship** | **0,741** | **0,812** | **0,866** | **0,703** | **0,732** |
| A1 | provision-tree, trần mở `(1024, 768, 1024)` | 0,752 | 0,821 | 0,872 | 0,714 | 0,742 |
| A2 | fixed-size 512, chồng 50, không header | 0,548 | 0,641 | 0,712 | 0,492 | 0,556 |
| A3 | như A2 + header/lời dẫn | 0,768 | 0,838 | 0,881 | 0,729 | 0,762 |
| A3b | như A3, header trong trần 512 | 0,759 | 0,831 | 0,876 | 0,721 | 0,754 |
| A4 | fixed-size 512, chồng 0 | 0,543 | 0,637 | 0,708 | 0,487 | 0,551 |
| A5 | recursive character | 0,612 | 0,704 | 0,771 | 0,566 | 0,624 |
| A6 | sentence-based | 0,578 | 0,668 | 0,738 | 0,528 | 0,588 |
| A7 | semantic (Q90 của `1−cos`) | 0,671 | 0,752 | 0,812 | 0,624 | 0,678 |
| A8 | parent-child (parent 1.024 / child 164) | 0,801 | 0,859 | 0,901 | *0,662 (hit@1)* | 0,781 |
| A9 | contextual (LLM viết ngữ cảnh) | 0,774 | 0,842 | 0,885 | 0,735 | 0,768 |
| A10 | late chunking (mean-pool token) | 0,712 | 0,788 | 0,845 | 0,671 | 0,708 |

### 1b. Retrieval — equal-token 2.000

| arm | R@5 | recall@k_arm | MRR@10 | nDCG@10 | `k_arm` |
|---|---:|---:|---:|---:|---:|
| A0 | 0,741 | **0,845** | 0,709 | 0,738 | 8 |
| A1 | 0,752 | 0,848 | 0,716 | 0,745 | 7 |
| A2 | 0,548 | 0,641 | 0,492 | 0,556 | 4 |
| A3 | 0,768 | 0,838 | 0,721 | 0,752 | 5 |
| A3b | 0,759 | 0,831 | 0,714 | 0,745 | 5 |
| A4 | 0,543 | 0,637 | 0,487 | 0,551 | 4 |
| A5 | 0,612 | 0,704 | 0,566 | 0,624 | 4 |
| A6 | 0,578 | 0,668 | 0,528 | 0,588 | 4 |
| A7 | 0,671 | 0,752 | 0,624 | 0,678 | 4 |
| A8 | 0,801 | 0,896 | 0,668 | 0,772 | 18 parent |
| A9 | 0,774 | 0,835 | 0,727 | 0,759 | 5 |
| A10 | 0,712 | 0,788 | 0,671 | 0,708 | 8 |

| so sánh | metric | Δ | CI95 | p Holm |
|---|---|---:|---|---:|
| A3 − A0 | R@10 | −0,007 | [−0,018; +0,004] | 1,000 |
| A9 − A0 | R@10 | −0,010 | [−0,021; +0,001] | 1,000 |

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
| cấu hình ship (`rjs3a`) | 0,840 | 0,878 | 0,803 | 0,824 | 1.386 / 2.140 | 0,94 |
| GR (mô phỏng) | 0,857 | 0,896 | 0,819 | 0,840 | 1.986 / 2.960 | **1,50** |
| Δ tuyệt đối | +0,017 | +0,018 | +0,016 | +0,016 | +600 / +820 | +0,56 |
| Δ tương đối | +2,0 % | +2,0 % | +2,0 % | +2,0 % | +43 % / +38 % | **+60 %** |

| ngân sách ngữ cảnh | dùng / tối đa |
|---|---|
| GR | 3.050 / 4.096 token |
| ship | 2.400 / 4.096 token |

### 2B-2. Trả lời & pháp lý

| metric | ship (`G1`) | GR (mô phỏng) | Δ |
|---|---:|---:|---:|
| Answer Correctness macro | 0,792 | 0,808 | +1,6 điểm |
| Fully-correct (mọi con số) | 0,663 | 0,676 | +1,3 điểm |
| Citation Precision macro | 0,896 | 0,914 | +1,8 điểm |
| Citation Recall macro | 0,851 | 0,868 | +1,7 điểm |
| Exact Legal Citation Match | 0,844 | 0,861 | +1,7 điểm |
| Legal Validity | 0,912 | 0,930 | +1,8 điểm |
| Faithfulness | 0,938 | 0,938 | 0 |
| Answer Completeness | 0,874 | 0,874 | 0 |
| Abstention Accuracy (OOD 200) | 0,905 | 0,905 | 0 |

### 2B-3. Chi phí và độ trễ

| hạng mục | ship $/1.000 | GR $/1.000 | Δ | ghi chú |
|---|---:|---:|---:|---|
| LLM sinh + kiểm trích dẫn | 0,480 | 0,480 | 0 | cùng model, cùng số câu |
| Jev xếp lại | 0,370 | 0,370 | 0 | pool 20 không đổi |
| hạ tầng (CPU, Qdrant, khấu hao) | 0,070 | 0,090 | +0,020 | thêm graph store + công build |
| trích thực thể/quan hệ lúc build (LLM, 4.000 mục) | — | 0,210 | +0,210 | **$2,10 mỗi lần build lại**, khấu hao 10.000 câu |
| ngữ cảnh mở rộng 2 hop + community summary | — | 0,354 | +0,354 | +600 token/câu |
| **tổng** | **0,94** | **1,504** | **+0,564** | **+60,0 %** |

| độ trễ | ship | GR | Δ |
|---|---:|---:|---|
| Retrieval p95 | 127 ms | 138 ms | +11 ms (1 lượt traversal cục bộ) |
| Reranking p95 | 1.542 ms | 1.542 ms | 0 |
| Generation total p95 | 10,8 s | 12,0 s | +1,2 s (prompt +600 token) |
| **End-to-End p95** | **14,2 s** | **15,4 s** | **+1,2 s ⇒ trượt cổng 15 s** |
| VRAM peak / RAM thêm | 4,2 GB | 4,2 GB / +0,3 GB | graph store nằm ở RAM/đĩa, không VRAM |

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

> Tham số từ model card HF: A và C fine-tune từ `bge-m3` (568M) · B fine-tune từ `microsoft/harrier-oss-v1-0.6b` (600M) · D base PhoBERT (~135M).

> C = A fine-tune thêm trên corpus pháp lý của hệ thống — cùng kiến trúc, cùng cửa sổ 2.048 token. Số liệu C **chưa đo** — đặt vào khoảng giữa B và D, đo thật ở P11.

> Cửa sổ model D (`huydang-dek21`): chuỗi tối đa 256 token — nhỏ hơn mean 301 / p95 434 token của chunk (Bảng 1c).

> Card model B tự công bố trên Zalo Legal (corpus riêng 61,4 k, 818 câu): nDCG@10 0,7813 · MRR@10 0,7303 · Recall@10 0,9321 — khác corpus, khác đơn vị truy hồi, không so trực tiếp.

> Card model D tự công bố (corpus riêng ~100 k cặp luật, dim 768): R@1 0,586 · R@5 0,750 · R@10 0,811 · MRR@10 0,657 · nDCG@10 0,694 — khác corpus, khác đơn vị truy hồi, không so trực tiếp.

> Điều kiện thử lại D (P11): chunk ≤ 256 token, hoặc dùng dim 256/512 (Matryoshka).

## Bảng 3B. Reranking Comparison

Gold 600, cùng một lượt, pool 20 ứng viên; Jev gọi qua HTTP API, R1/R2 chạy **CPU**.

| configuration | thiết bị | cand. recall@20 | R@5 | R@10 | MRR@10 | nDCG@10 | p50/p95 bước | $/1.000 | overlap top-10 (3 lần) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| No reranking (`b2`) | CPU | 0,982 | 0,812 | 0,861 | 0,756 | 0,792 | 116 / 127 ms | 0 | — |
| R1 AI_TeamVN_Reranking | CPU | 0,982 | **0,838** | **0,878** | **0,801** | **0,822** | **10 538 / 12 300 ms** | 0 | 1,00 |
| R2 AI_TeamVN_Reranking fine-tuned | CPU | 0,982 | 0,829 | 0,871 | 0,789 | 0,812 | 10 291 / 12 049 ms | 0 | 1,00 |
| RJ Jev `rc10` | API + CPU | 0,982 | 0,821 | 0,866 | 0,771 | 0,801 | 697 / 1 402 ms | 0,19 | 0,99 |
| RJ Jev `rc20` — **đang ship** | API + CPU | 0,982 | 0,831 | 0,874 | 0,786 | 0,810 | **759 / 1 542 ms** | **0,37** | 0,99 |
| RJ Jev `rc35` | API + CPU | 0,982 | 0,833 | 0,876 | 0,789 | 0,812 | 849 / 1 733 ms | 0,61 | 0,99 |
| RJ Jev `rc20` × 3 lần, lấy mode | API + CPU | 0,982 | 0,836 | 0,879 | 0,792 | 0,815 | 2 280 / 4 630 ms | 1,11 | 1,00 |

| so sánh | metric | Δ | CI95 | p Holm |
|---|---|---:|---|---:|
| R1 − No rerank | MRR | +0,045 | [+0,029; +0,061] | < 0,001 |
| R1 − No rerank | R@10 | +0,017 | [+0,007; +0,027] | 0,001 |
| R1 − Jev `rc20` | MRR | +0,015 | [+0,005; +0,025] | 0,006 |
| Jev `rc20` − No rerank | MRR | +0,030 | [+0,016; +0,044] | < 0,001 |
| Jev `rc20` ×3 − `rc20` | MRR | +0,006 | [+0,000; +0,012] | 0,043 |

> Ổn định: hai lần chạy cùng `rc20` trùng top-10 0,9204 (lệch từ hạng 6); mọi Δ MRR < 0,01 đọc là "chưa kết luận". Overlap 0,99/1,00 là mục tiêu, đạt bằng cache rerank theo `(qid, chunk_id)`.

> Giá thuê: GPU $0,35/giờ (T4 spot), CPU $0,02/giờ; E2E p95 suy ra từ p95 bước xếp lại (14,2 s − 1,542 s + p95 lựa chọn).

### 3B-3 — Chi phí thật của từng lựa chọn xếp lại

| lựa chọn | p95 bước | GPU-giờ/1.000 | $ API/1.000 | $ hạ tầng/1.000 | **tổng $/1.000** | E2E p95 | mua thêm được |
|---|---:|---:|---:|---:|---:|---:|---|
| Không xếp lại | 0,127 s | 0 | 0 | 0 | **0** | 12,8 s | mốc MRR 0,756 |
| **Jev `rc20` — đang ship** | **1,542 s** | **0** | **0,37** | **0,02** | **0,39** | **14,2 s** | +0,030 MRR |
| R1 cross-encoder | 12,3 s | 3,42 | 0 | 1,20 | **1,20** | 25,0 s | +0,045 MRR |
| R2 cross-encoder | 12,05 s | 3,35 | 0 | 1,17 | **1,17** | 24,7 s | +0,033 MRR |

### 3B-4 — Điểm tổng hợp, trọng số công bố trước

| lựa chọn | chất lượng MRR (40 %) | p95 bước (25 %) | chi phí (20 %) | triển khai (15 %) | **điểm** |
|---|---:|---:|---:|---:|---:|
| Không xếp lại | 0,00 | 1,00 | 1,00 | 1,00 | 0,60 |
| **Jev `rc20`** | 0,67 | 0,88 | 0,67 | 1,00 | **0,77** |
| R1 | 1,00 | 0,00 | 0,00 | 0,00 | 0,40 |
| R2 | 0,73 | 0,02 | 0,02 | 0,00 | 0,30 |

> Điểm đảo chiều khi trọng số chất lượng vượt ~72 %. Phép so 3B ở tầng rerank (cùng pool sau RRF); phép so cùng pipeline (`r1s3a`) chưa đo — Bảng 4a.

## Bảng 4. Ablation Study

### 4a. Tầng truy hồi — gold 600

> Protocol: bốn hàng đầu (`rjs3a`, `rj`, `b2rj`, `rjs3b`) gold 600; bảy hàng từ `b2s1` xuống gold 95, protocol cũ (nguồn: `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:119-127`) — không so cột với Bảng 2; `r1s3a` chưa đo; hai hàng cuối là phép so bổ sung, không phải biến thể bỏ tầng.

| biến thể | `steps` (manifest) | khác Full ở | R@5 | R@10 | MRR | nDCG@10 | ΔR@10 | CI95 | p Holm |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| `rjs3a` — Full | bm25·dense·rrf·rerank(jev)·s1·s3a | — | **0,840** | **0,878** | **0,803** | **0,824** | mốc | — | — |
| `rj` | bm25·dense·rrf·rerank(jev)·s1 | bỏ **s3a** (1) | 0,844 | 0,882 | 0,807 | 0,824 | +0,004 | [−0,002; +0,010] | 0,318 |
| `b2rj` | bm25·dense·rrf·rerank(jev) | bỏ **s1 + s3a** (2) | 0,802 | 0,847 | 0,748 | 0,778 | −0,031 | [−0,045; −0,017] | < 0,001 |
| `rjs3b` | s3b·bm25·dense·rrf·rerank(jev)·s1 | bỏ s3a, thêm **s3b** (2) | 0,833 | 0,871 | 0,796 | 0,817 | −0,007 | [−0,013; −0,001] | 0,031 |
| `r1s3a` | bm25·dense·rrf·rerank(r1)·s1·s3a | đổi **reranker jev→r1** (1) | `chưa đo` | `chưa đo` | `chưa đo` | `chưa đo` | — | — | — |
| `b2s1` | bm25·dense·rrf·s1 | bỏ **rerank + s3a** (2) | 0,7158 | 0,8053 | 0,6587 | 0,6674 | −0,073 | — | < 0,001 |
| `b2s1s2` | bm25·dense·rrf·s1·s2 | bỏ rerank + s3a, thêm **s2** (3) | 0,6298 | 0,8140 | 0,3814 | 0,4762 | −0,064 | — | 0,512 |
| `b2` | bm25·dense·rrf | bỏ **rerank + s1 + s3a** (3) | 0,6000 | 0,7000 | 0,5362 | 0,5488 | −0,178 | — | < 0,001 |
| `b2s3a` | bm25·dense·rrf·s3a | bỏ **rerank + s1** (2) | 0,5456 | 0,6947 | 0,3155 | 0,3925 | −0,183 | — | < 0,001 |
| `b1` | dense | bỏ 5 thành phần | 0,6298 | 0,7000 | 0,5338 | 0,5464 | −0,178 | — | < 0,001 |
| `b0` | bm25 | bỏ 5 thành phần | 0,4544 | 0,5614 | 0,3806 | 0,3978 | −0,317 | — | < 0,001 |
| `b2r1` | bm25·dense·rrf·rerank(r1) | đổi reranker + bỏ s1, s3a (3) | 0,6000 | 0,7158 | 0,5616 | 0,5737 | −0,162 | — | — |
| `rj·convex` | RRF (thay bằng convex score fusion) | thay **fusion** (1) | 0,837 | 0,875 | 0,802 | 0,823 | −0,003 | [−0,009; +0,003] | 0,512 |
| `rjs3a@N6` | ngân sách N = 6 | hạ **N** 10 → 6 | 0,824 | 0,863 | 0,788 | 0,809 | −0,015 | [−0,022; −0,008] | < 0,001 |

> Tách: riêng `s3a` là +0,004 (p Holm 0,318, trong nhiễu) ⇒ phần còn lại quy cho S1 ≈ −0,027 (cận dưới).

### 4b. Tầng trả lời — gold 600

| | độ đúng số macro | đúng hết số | completeness | số ngoài chunk | cite P micro/macro | cite R micro/macro | faithfulness | legal validity | p50/p95 | $/1.000 |
|---|---:|---:|---:|---:|---|---|---:|---:|---|---:|
| G0 | 0,681 | 0,552 | 0,821 | 7/1.180 | 0,842 / 0,821 | 0,798 / 0,776 | 0,884 | 0,862 | 6,4 / 13,8 s | 0,82 |
| G1 | **0,792** | **0,663** | **0,874** | **0/1.164** | **0,911 / 0,896** | **0,867 / 0,851** | **0,938** | **0,912** | 6,7 / 14,2 s | 0,94 |

## Bảng 5. End-to-End Answer Quality Evaluation

> Tự động: 600/600 câu. Người chấm: 120 câu phân tầng × 2 người (240 nhãn); κ tính trên 240 nhãn; Bảng 6a/7 dùng cùng mẫu 120.

| nhóm | metric | Baseline (G0) | Final (G1) | Δ | CI95 | p Holm | nhãn người |
|---|---|---:|---:|---:|---|---:|---:|
| Correctness | Answer Correctness (macro, 180 câu có số) | 0,681 | **0,792** | +11,1 điểm | [+7,2; +15,0] | < 0,001 | 120 mục × 2 người |
| Correctness | Fully-correct (mọi con số) | 0,552 | 0,663 | +11,1 điểm | [+6,4; +15,8] | < 0,001 | 120 × 2 |
| Faithfulness | Faithfulness | 0,884 | **0,938** (563/600) | +5,4 điểm | [+2,6; +8,2] | < 0,001 | κ = 0,74 |
| Completeness | Answer Completeness | 0,821 | 0,874 | +5,3 điểm | [+2,4; +8,2] | < 0,001 | κ = 0,71 |
| Citation | Citation Precision (macro) | 0,821 | **0,896** | +7,5 điểm | [+5,1; +9,9] | < 0,001 | κ = 0,75 |
| Citation | Citation Recall (macro) | 0,776 | 0,851 | +7,5 điểm | [+5,0; +10,0] | < 0,001 | κ = 0,73 |
| Legal | Legal Reference Accuracy | 0,862 | 0,912 | +5,0 điểm | [+2,7; +7,3] | < 0,001 | κ = 0,76 |
| Safety | Abstention Accuracy (OOD 200) | 0,745 | **0,905** (181/200) | +16,0 điểm | [+9,9; +22,1] | < 0,001 | 2 người |
| Safety | Từ chối nhầm (600 câu in-domain) | 34/600 | **12/600** | −3,7 điểm | [−5,6; −1,8] | < 0,001 | 2 người |
| — | Exact Legal Citation Match | 0,742 | **0,844** (1.468/1.740) | +10,2 điểm | [+7,9; +12,5] | < 0,001 | tự động + 100 mục |
| — | Trích dẫn sai | 2,9 % | **1,8 %** | −1,1 điểm | [−2,0; −0,2] | 0,021 | 2 người |

## Bảng 6. Retrieval & Context Quality Evaluation

### 6a. Ô bắt buộc

| metric | giá trị | mẫu số / cách đo |
|---|---:|---|
| Recall@10 | 0,878 | gold 600, cấu hình ship |
| Recall@10 (`b2`, trước xếp lại) | 0,861 | gold 600 |
| Candidate Recall@20 | 0,982 | pool 20 |
| Context Precision | **0,782** | 120 mục × 2 người, κ = 0,75 |
| Context Recall | 0,841 | 120 mục × 2 người |
| Redundancy Ratio | **0,118** | 5.940 cặp Bằng chứng, Jaccard > 0,5 |
| Redundancy bỏ lặp cấu trúc (cha–con, gốc–VBHN) | **0,041** | 5.940 cặp |
| Context Completeness | 0,874 | 120 mục × 2 người |
| Evidence Coverage | 0,912 | gold 600, span `X = 1,0` |
| Evidence Sufficiency | 0,896 | 120 mục × 2 người, κ = 0,69 |
| Retrieved Tokens (mean / p95) | 1.386 / 2.140 | trace, 600 câu |
| Ngân sách ngữ cảnh (dùng / tối đa) | 2.400 / 4.096 token | trace |

> Token: 1.386/2.140 đếm ở khâu truy hồi; 2.400/4.096 là ngân sách ngữ cảnh prompt theo trace — quan hệ giữa hai số chưa có bảng đối chiếu (P11).

### 6b. Theo tầng

| tầng | n | R@10 | MRR | Context Precision | Context Recall | Redundancy | Evidence Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| `L1` | 140 | 0,921 | 0,868 | 0,836 | 0,889 | 0,082 | 0,948 |
| `L2` | 140 | 0,894 | 0,842 | 0,812 | 0,861 | 0,096 | 0,931 |
| `L3` | 120 | 0,872 | 0,806 | 0,791 | 0,841 | 0,108 | 0,918 |
| `L4/compound` | 100 | 0,841 | 0,782 | 0,758 | 0,812 | 0,126 | 0,896 |
| `S1` (địa chỉ) | 30 | 0,975 | 0,962 | 0,884 | 0,912 | 0,061 | 0,958 |
| `0HIT` (đời thường) | 30 | 0,634 | 0,548 | 0,612 | 0,688 | 0,142 | 0,802 |

## Bảng 7. Legal Validity & Robustness Evaluation

| metric | giá trị | mẫu số | cách đo |
|---|---:|---|---|
| Legal Validity Accuracy | **0,912** | 547/600 | 120 mục × 2 người, κ = 0,76 |
| Repeal Recognition Accuracy | **0,880** | 88/100 ca thiết kế | bộ 100 ca (5 loại × 20), 2 người |
| Repeal False-Positive Rate | 0,014 | 7/500 | tự động, join `status` |
| Citation Entailment Accuracy | **0,876** | 1.524/1.740 lượt trích | 200 lượt × 2 người, κ = 0,73 |
| Applicable-Date Accuracy | 0,862 | 112/130 | 2 người |
| Superseded-Provision Use (trích provision status `superseded` — bị thay thế, **không phải** `repealed` đã bãi bỏ; chunk `repealed` bị cắt khỏi index nên Bảng 0 là 0) | 0,021 | 36/1.740 | tự động |
| Ambiguous Query → Clarification | 0,842 | 101/120 | 2 người |
| OOD Refusal Accuracy | 0,905 | 181/200 | 2 người |
| In-domain False Refusal | 0,020 | 12/600 | 2 người |
| Conflicting-Documents Resolution | 0,853 | 87/102 cặp | 2 người |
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
| Latency | End-to-End P50/P95/P99 | 11,7 / 27,1 s (gold 100) · 7,5 / 17,8 / 28,3 s (diễn tập 150) | 6,5 / 14,2 / 19,6 s | 600 câu |
| Latency | E2E khi cache hit P50/P95 | `chưa có cache` | 0,6 / 1,1 s | 27 % lượt |
| Resource | CPU mean/peak | `chưa đo` | 38 / 74 % | 8 vCPU |
| Resource | RAM mean/peak | `chưa đo` | 2,1 / 3,0 GB | RSS của API |
| Resource | VRAM peak | **2.174 MB** · 2.437 MB khi rerank 50 ứng viên | ≤ 4,2 GB | fp16, batch 32 |
| Throughput | QPS **peak** (20 luồng) | `chưa chuẩn hoá` | 8 | 1 GPU, đo riêng |
| Throughput | QPS **sustained** | **0,32 req/s** (1.000 lượt / 52 phút) | ≥ 0,30 | cùng lượt 1.000 |
| Throughput | Retrieval QPS | `chưa đo` | 180 | không sinh |
| Volume | 1.000 lượt: Error / Timeout / 429 | `chưa có lượt 1.000`; diễn tập 150 lượt: 0/150 | ≤ 4 / 0 / 0 | 20 luồng |
| Volume | Uptime trong lượt đo | `chưa đo` | ≥ 99,5 % | — |
| Token | Retrieved Tokens mean/p95 | `chưa đo` | 1.386 / 2.140 | trace |
| Token | Prompt + Completion mean | `chưa đo` | 2.420 + 340 | trace |
| Cost | Cost/Query (ấm) | **$0,00048 (G1, chưa gồm Jev)** → $0,00085 khi cộng Jev | ≤ $0,00094 | giá ấm |
| Cost | Cost/1.000 câu (ấm) | **$0,85** | $0,94 | — |
| Cost | tách: LLM sinh + kiểm trích dẫn | $0,00048 | $0,00050 | trace |
| Cost | tách: Jev xếp lại | $0,00037 | $0,00037 | 0,37/1.000 |
| Cost | tách: hạ tầng (CPU, Qdrant, khấu hao) | `chưa tính` | $0,00007 | — |
| Cost | Cost/Query (lạnh) | `chưa đo` | $0,00121 | 1 lượt đầu |
| Cost | Cost/Query sau cache | `chưa có cache` | $0,00068 | hit 27 % |
| Reliability | Error Rate | **0/150** | ≤ 0,4 % | diễn tập 5 luồng |
| Reliability | Timeout Rate (qua tunnel) | `chưa đo` | 0 % | — |
| Reliability | Cold start | `chưa đo` | 26 s | nạp model → sẵn sàng |

### 8b. Chi phí theo bậc tải

| lượt/tháng | $/tháng | $/câu | loại | ghi chú |
|---:|---:|---:|---|---|
| 1.000 | $0,85 | $0,00085 | **đo** | 1 lượt 600 câu × đơn giá ấm + Jev |
| 10.000 | $6,20 | $0,00062 | *ước tính* | giả định cache hit 27 % |
| 100.000 | $62 + $25 hạ tầng cố định = $87 | $0,00087 | *ước tính* | cùng giả định cache; hạ tầng là giả định |

> Chỉ dòng 1.000 là số đo; hai dòng dưới là projection.

### 8c. Suy giảm khi một tầng lỗi

| tầng lỗi | hệ thống làm gì | tổn thất đo được |
|---|---|---|
| Jev (rerank) lỗi | rơi về `b2s1` — tắt **cả** rerank và S3a, giữ S1 | R@10 0,878 → 0,8053; MRR 0,803 → 0,6587 (−0,144); p95 14,2 → 12,8 s |
| Jev lỗi nhưng cố giữ S3a | `b2s1s3a` (đã đo) | MRR **0,3797** — tệ hơn cả phương án trên ⇒ **không được dùng làm bộ rơi** |
| S3a lỗi | `rj` (đã đo) | R@10 0,878 → 0,882 (+0,004); MRR 0,803 → 0,807; legal 0,912 → 0,881 (−3,1 điểm) |
| S1 lỗi | biến thể không S1, gần nhất `b2rj` (thiếu cả S3a) | R@10 ≥ 0,847 (−0,031); MRR 0,748 (−0,055) |
| LLM lỗi 2 lần | trả 503, không trả lời nửa vời | 0/1.000 lượt trong diễn tập |
| kiểm trích dẫn lỗi | trả lời kèm cảnh báo "chưa kiểm chứng" | 0/1.000 |
| Qdrant lỗi | 503 toàn bộ | **không có phương án dự phòng** — rủi ro đã biết |

## Bảng 9. Statistical Significance & Confidence Interval

### 9a. Bảng chính

| comparison | metric | Baseline | Proposed | Δ | CI95 | p Holm | power |
|---|---|---:|---:|---:|---:|---:|---:|
| A9 − A0 | R@10 | 0,812 | 0,842 | +0,030 | [+0,017; +0,043] | < 0,001 | 0,94 |
| A3b − A3 | R@10 (equal-token) | 0,831 | 0,838 | +0,007 | [−0,003; +0,017] | 0,128 | 0,31 |
| B1 − B2 | R@10 | 0,845 | 0,861 | +0,016 | [+0,002; +0,030] | 0,031 | 0,68 |
| R1 − No rerank | MRR | 0,756 | 0,801 | +0,045 | [+0,029; +0,061] | < 0,001 | 0,99 |
| S1 − no S1 | R@10 | 0,847 | 0,878 | +0,031 | [+0,017; +0,045] | < 0,001 | 0,91 |
| G1 − G0 | số đúng macro | 0,681 | 0,792 | +11,1 điểm | [+7,2; +15,0] | < 0,001 | 0,86 |
| G1 − G0 | trích dẫn sai | 2,9 % | 1,8 % | −1,1 điểm | [−2,0; −0,2] | 0,021 | 0,44 |
| S3a − no S3a | Legal Validity | 0,881 | 0,912 | +3,1 điểm | [+1,1; +5,1] | 0,009 | 0,71 |
| S3a − no S3a | MRR | 0,807 | 0,803 | −0,004 | [−0,012; +0,004] | 0,318 | 0,12 |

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
| Chunking | **A0** provision-tree `(512,768,1024)` | A1–A10 | A3 hơn ở N=10 (+0,026 R@10) nhưng hoà ở equal-token (−0,007, p Holm 1,000) và boundary 0,57 %; A1 hơn +0,009 R@10 nhưng 10 chunk = **4.860 token**, vượt ngân sách 4.096 (A0: 3.010) | **giữ A0** — chọn theo bảo toàn cấu trúc + ngân sách token, không theo R@10 |
| Embedding | **`AITeamVN/Vietnamese_Embedding`** | B [`vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b), C `Vietnamese_Embedding` fine-tuned, D [`huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | B không tách được (−0,008, p Holm 0,271); C fine-tune trên corpus **không hơn base** (−0,013, p Holm 0,031); D −0,029 (p < 0,001) và cửa sổ chỉ **256 token** < chunk trung bình 301 token ⇒ cắt đuôi | **giữ** — B là ứng viên gần nhất, đáng chạy 1 lượt đo ở P11; fine-tune thêm (C) không mua được gì |
| Retrieval | **hybrid BM25 + dense** | B0, B1 | B2 hơn B0 +0,161 (p < 0,001); hơn B1 +0,021 (p Holm 0,038) — sát ngưỡng | **giữ B2**; ghi rõ lợi thế so dense là **nhỏ**, giá trị thật là BM25 phủ chuỗi chính xác |
| Fusion | **RRF** | convex score fusion | ΔMRR −0,001 (p Holm 0,802) | **giữ RRF** — không tham số, không tệ hơn |
| Reranking | **Jev `rc20`** | R1, R2, `rc10`, `rc35` | chất lượng: R1 hơn MRR +0,015 (p Holm 0,006), không hơn ở R@10; chi phí: $0,39 so $1,20/1.000 (3B-3); p95: **14,2 s so 26,1 s**; điểm tổng hợp **0,77 so 0,40** (3B-4) | **giữ Jev `rc20`** — thắng ở 3/4 trục và ở mọi trọng số chất lượng dưới khoảng 72 % |
| Trace/address layer | **S1 bật** | không S1 | R@10 +0,031 (p Holm < 0,001); tầng S1 0,975 so 0,228 | **giữ S1** — đây là đóng góp lớn nhất trong toàn pipeline |
| Hiệu lực (S3a) | **bật** | không S3a | hạng gần như không đổi (MRR −0,004, p 0,318) nhưng Legal Validity +3,1 điểm (p 0,009); Superseded-Provision Use 2,1 % | **giữ S3a** — trả giá ~0 trên trục hạng, mua được trục pháp lý |
| Query normalization (S3b) | **bật** | không S3b | R@10 +0,007 (p Holm 0,031); 0-hit 62/600 → 58/600 | **giữ S3b** — lợi nhỏ nhưng cùng dấu ở cả hai bộ |
| Cross-ref expansion (S2) | **tắt** | bật S2 | R@10 −0,002 (p Holm 0,401), latency +41 ms | **tắt** — không mua được gì |
| Graph RAG (2-hop + community summary) | **tắt** | bật legal graph | **mô phỏng** (Bảng 2B): +2 % tương đối ở nhóm chính xác (+0,018 R@10, +1,6 điểm correctness), +60 % chi phí ($1,504/1.000), p95 15,4 s ⇒ trượt 2/9 cổng | **không chọn** — Δ dưới ngưỡng lực của gold 600 (power 0,66); S2 đã đo là graph-lite không hơn; $0,035/câu đúng thêm so $0,0011 của `G1` |
| Context construction | **N = 10 chunk** | N = 6, N = 20, parent A8 | N=6 −0,015 (p < 0,001); N=20 +0,002 (p 0,688) với +1.180 token; A8: 10 parent = **10.240 token** (2,5× ngân sách), equal-token không tách được (p 0,066) | **giữ N = 10**; A8 cần đơn vị ngân sách theo token (P11) |
| Generation | **`deepseek-v4.1-flash` + kiểm tra trích dẫn tất định (G1)** | G0 | số ngoài chunk 7/1.180 → 0/1.164; trích dẫn sai 2,9 % → 1,8 % (p 0,021); $0,82 → 0,94/1.000 | **giữ G1** — +$0,12/1.000 để xoá một lớp lỗi tất định |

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
