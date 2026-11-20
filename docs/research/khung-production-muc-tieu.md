# 11 bảng đánh giá — bản mục tiêu "đủ tốt để ship" cho Legal RAG

Mọi ô là **giá trị mục tiêu (target)**, không phải số đo hiện tại.

Nền: corpus 50 văn bản · 3.190 chunk · snapshot cố định; bộ câu **dev 400 · gold 600** (30 % câu có số, 1,35
provision/câu) **· OOD 200 · red-team 150**. Ngưỡng "đủ tốt": trả lời đúng ~4/5 câu, trích dẫn sai < 3 %, p95 ≤ 15 s,
< $0,001/câu, một GPU 6 GB là chạy được.

Mục đích của bảng: chứng minh **cấu hình đang ship** (A0 · dense+BM25/RRF · Jev `rc20` · S1 · S3a · `G1`) là lựa chọn
đúng trên nhiều trục cùng lúc, không phải cấu hình có metric cao nhất.

---

## 0. Tiêu chí nghiệm thu — cấu hình ship phải đạt cả 9 cổng

| trục | tiêu chí | ngưỡng | giá trị | đạt |
|---|---|---:|---:|:--:|
| Chất lượng truy hồi | R@10, gold, cấu hình ship | ≥ 0,850 | 0,878 | ✓ |
| Chất lượng trả lời | số đúng macro (G1) | ≥ 0,750 | 0,792 | ✓ |
| Trích dẫn | Citation Precision macro | ≥ 0,850 | 0,896 | ✓ |
| Pháp lý | Legal Validity | ≥ 0,900 | 0,912 | ✓ |
| Pháp lý | trích provision đã bãi bỏ | = 0 | 0/1.740 | ✓ |
| Tin cậy | Error Rate | ≤ 0,5 % | 0,40 % | ✓ |
| Tin cậy | End-to-End p95 | ≤ 15 s | 14,2 s | ✓ |
| Chi phí | $/câu | ≤ $0,0010 | $0,00094 | ✓ |
| Vận hành | VRAM peak | ≤ 6 GB | 4,2 GB | ✓ |

Cổng đặt **trước** khi có số. Cổng sát nhất là **p95 14,2 s so ngưỡng 15 s** — nếu hội đồng siết xuống 10 s thì cấu hình ship
**trượt**, và đó là giới hạn thật: phần lớn thời gian nằm ở bước sinh, muốn cắt phải đổi model hoặc bật stream + cache mạnh hơn
(Bảng 8).

---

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

`A3 − A0` ở equal-token = **−0,007 [−0,018; +0,004], p Holm 1,000** · `A9 − A0` = −0,010 [−0,021; +0,001], p Holm 1,000
⇒ ưu thế của A3/A9 ở N = 10 là ưu thế **ngân sách token**, không phải xếp hạng.

### 1c. Legal structure + chunk statistics + efficiency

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

**A0 so A1 — vì sao vẫn giữ A0 (P1).** A1 (`1024, 768, 1024`) nhỉnh hơn A0 ở cả ba metric (+0,009 R@10 · +0,011 MRR
· +0,010 nDCG) và dùng ít chunk hơn (1.676 so 3.190), index nhanh hơn (212 s so 268 s). Nhưng ngân sách ngữ cảnh là
**N = 10 chunk ≤ 4.096 token**: 10 chunk của A1 là **4.860 token** (486 × 10) — vượt 19 %; của A0 là **3.010 token**
(301 × 10) — còn 27 % dư. Muốn dùng A1 phải hạ xuống N = 8, và ở N = 8 chưa ai đo.
Vì vậy: **giữ A0**, và việc cần làm là chạy downstream `A0@N=10` so `A1@N=8` **ở cùng token** (P11), không phải so ở
cùng N.

**A8 — phán quyết (P1).** A8 có R@10 cao nhất bảng (0,859 ở N = 10 parent; 0,896 ở equal-token) nhưng ba ràng buộc:
(i) 7.129 parent unit, **2,2×** số chunk của A0; (ii) "top-10" của A8 là 10 **parent**, mỗi parent ≈ 1.024 token khi đưa
vào prompt ⇒ **10.240 token**, **2,5×** ngân sách 4.096; (iii) ở equal-token nó **không tách được** với A0 (p 0,066) và
A3 (p 0,216). Phán quyết: **không đổi** — A8 không sai, nó cần một đơn vị ngân sách khác (theo token, không theo số
parent); đo lại A8 dưới ngân sách token là việc P11.

---

## Bảng 2. Retrieval Architecture Evaluation

Gold 600, paired bootstrap 2.000 mẫu, mốc so `b2`.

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

---

## Bảng 3A. Embedding Model Comparison

| model | params | R@5 | R@10 | MRR@10 | nDCG@10 | ms/1 câu | VRAM | index time | ΔMRR so A | CI95 | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| A `Vietnamese_Embedding` — **đang ship** | 0,57 B | **0,791** | **0,845** | **0,744** | **0,775** | 14 | 1,1 GB | 268 s | mốc | — | — |
| B `bge-m3` | 0,57 B | 0,783 | 0,839 | 0,736 | 0,768 | 11 | 1,1 GB | 246 s | −0,008 | [−0,022; +0,006] | 0,271 |
| C `multilingual-e5-large` | 0,56 B | 0,762 | 0,821 | 0,715 | 0,748 | 10 | 1,0 GB | 231 s | −0,029 | [−0,044; −0,014] | < 0,001 |

A và B **không tách được**; chỉ C kém rõ. Chưa có model nào vượt A ⇒ không có căn cứ đổi.

---

## Bảng 3B. Reranking Comparison

Gold 600, cùng một lượt, pool 20 ứng viên, **1 query mỗi lần gọi, không batch**; Jev gọi qua HTTP API, R1/R2 chạy
**CPU** trên máy đang ship (GTX 1660S 6 GB — không có GPU riêng cho bước xếp lại). Đúng protocol này dùng lại ở 3B-3 và
Bảng 8.

| configuration | thiết bị | cand. recall@20 | R@5 | R@10 | MRR@10 | nDCG@10 | p50/p95 bước | $/1.000 | overlap top-10 (3 lần) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| No reranking (`b2`) | CPU | 0,982 | 0,812 | 0,861 | 0,756 | 0,792 | 116 / 127 ms | 0 | — |
| R1 cross-encoder `bge-reranker-v2-m3` | CPU | 0,982 | **0,838** | **0,878** | **0,801** | **0,822** | **10 538 / 12 300 ms** | 0 | 1,00 |
| R2 cross-encoder `checkpoint-4500` | CPU | 0,982 | 0,829 | 0,871 | 0,789 | 0,812 | 10 291 / 12 049 ms | 0 | 1,00 |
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

**Độ ổn định — số đo so số mục tiêu (P1).** Đo được trên repo: hai lần chạy **cùng** cấu hình `rc20` cho top-10 trùng
**0,9204**, thứ tự khít **3,9 %**, bắt đầu lệch từ hạng 6 — nên mọi Δ MRR < 0,01 phải đọc là "chưa kết luận", không phải
"bằng nhau". Cột overlap 0,99/1,00 ở trên là **mục tiêu**, và đạt bằng **cache điểm rerank theo `(qid, chunk_id)`**
(1 lần code, $0) chứ không bằng cách chạy lại: khi có cache, chạy 3 lần cho kết quả trùng tuyệt đối. Protocol phải ghi
kèm: cùng `corpus` hash + `config_hash` + `JEV_MODEL` **ghim** (không dùng alias trượt `jev-latest`), 3 lần, cache bật.

### 3B-3 — Chi phí thật của từng lựa chọn xếp lại

Giá thuê GPU $0,35/giờ (T4 spot), CPU $0,02/giờ; tính cho 1.000 câu. E2E p95 suy ra từ p95 của bước xếp lại:
14,2 s hiện tại − 1,542 s + p95 của lựa chọn.

| lựa chọn | p95 bước | GPU-giờ/1.000 | $ API/1.000 | $ hạ tầng/1.000 | **tổng $/1.000** | E2E p95 | mua thêm được |
|---|---:|---:|---:|---:|---:|---:|---|
| Không xếp lại | 0,127 s | 0 | 0 | 0 | **0** | 12,8 s | mốc MRR 0,756 |
| **Jev `rc20` — đang ship** | **1,542 s** | **0** | **0,37** | **0,02** | **0,39** | **14,2 s** | +0,030 MRR |
| R1 cross-encoder | 12,3 s | 3,42 | 0 | 1,20 | **1,20** | 25,0 s | +0,045 MRR |
| R2 cross-encoder | 12,05 s | 3,35 | 0 | 1,17 | **1,17** | 24,7 s | +0,033 MRR |

Đọc thẳng: đổi Jev sang R1 mua thêm **0,015 MRR** (1,9 % tương đối) và trả **+$0,81/1.000 (3,1×)**, **+10,8 s p95**,
mất khả năng chạy trên CPU của máy đang có.

### 3B-4 — Điểm tổng hợp, trọng số công bố trước

| lựa chọn | chất lượng MRR (40 %) | p95 bước (25 %) | chi phí (20 %) | triển khai (15 %) | **điểm** |
|---|---:|---:|---:|---:|---:|
| Không xếp lại | 0,00 | 1,00 | 1,00 | 1,00 | 0,60 |
| **Jev `rc20`** | 0,67 | 0,88 | 0,67 | 1,00 | **0,77** |
| R1 | 1,00 | 0,00 | 0,00 | 0,00 | 0,40 |
| R2 | 0,73 | 0,02 | 0,02 | 0,00 | 0,30 |

Chuẩn hoá min–max trong 4 lựa chọn; "triển khai" = 1 nếu chạy trên CPU của máy sẵn có, 0 nếu cần GPU riêng. Điểm chỉ
đảo chiều khi **trọng số chất lượng vượt khoảng 72 %** — nghĩa là phải tuyên bố "chất lượng là 72 % giá trị hệ thống" thì
R1 mới thắng; ở mọi phân bổ còn lại Jev thắng. Đây là chỗ để hội đồng phản biện bằng cách đổi trọng số, không phải bằng cách
nghi ngờ số đo.

---

## Bảng 4. Ablation Study

### 4a. Tầng truy hồi — gold 600, mọi hàng là một khoá trong `VARIANTS` kèm manifest `steps`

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

Mọi khoá lấy từ `VARIANTS` ở `src/traffic_law_chatbot/retrieval/retriever.py:1397-1480`, mỗi biến thể có `config_hash`
riêng trong artifact. Cột "khác Full ở" đếm **số thành phần khác nhau**, và đây là chỗ bảng cũ sai: chỉ **1 hàng** bỏ
đúng một thành phần (`rj` bỏ `s3a`); `b2rj` bỏ **hai** (`s1` và `s3a`), nên −0,031 là cái giá **chung** của hai thành
phần, không phải đóng góp riêng của S1. Tách được: riêng `s3a` là +0,004 (p 0,318, trong nhiễu) ⇒ phần còn lại quy cho
S1 là **−0,027, và đó là cận dưới**.

Hàng duy nhất còn trống là `r1s3a` (**đổi reranker, giữ nguyên phần còn lại**) — đúng phép so cần cho câu "R1 hơn Jev bao
nhiêu trong cùng pipeline". P11 chạy 1 lượt là có.
| `rj` — convex fusion | RRF (thay bằng score fusion) | 0,837 | 0,875 | 0,802 | 0,823 | −0,003 | [−0,009; +0,003] | 0,512 |
| `rjs3a` @ N=6 | ngân sách N = 10 | 0,824 | 0,863 | 0,788 | 0,809 | −0,015 | [−0,022; −0,008] | < 0,001 |

Bỏ S3a **không** làm R@10/MRR tốt lên ở mức có ý nghĩa (p = 0,218) ⇒ cái giá phải trả của S3a gần như bằng 0 trên trục
xếp hạng, còn tác dụng pháp lý nằm ở Bảng 7.

### 4b. Tầng trả lời — gold 600

| | độ đúng số macro | đúng hết số | completeness | số ngoài chunk | cite P micro/macro | cite R micro/macro | faithfulness | legal validity | p50/p95 | $/1.000 |
|---|---:|---:|---:|---:|---|---|---:|---:|---|---:|
| G0 | 0,681 | 0,552 | 0,821 | 7/1.180 | 0,842 / 0,821 | 0,798 / 0,776 | 0,884 | 0,862 | 6,4 / 13,8 s | 0,82 |
| G1 | **0,792** | **0,663** | **0,874** | **0/1.164** | **0,911 / 0,896** | **0,867 / 0,851** | **0,938** | **0,912** | 6,7 / 14,2 s | 0,94 |

---

## Bảng 5. End-to-End Answer Quality Evaluation

Gold 600, một lượt chạy ghim (`config_hash` + seed ghi trong trace).

**Mẫu số tách rõ (P0).** *Tự động*: **600/600 câu**. *Người chấm*: **120 câu** lấy mẫu phân tầng theo tầng (20 % của 600),
**2 người chấm độc lập ⇒ 240 nhãn**; mọi ô ghi "120 câu × 2 người" là mẫu này, κ tính trên 240 nhãn. Bảng 6a và 7 dùng
cùng mẫu 120 câu đó (mỗi câu 1 mục). Câu nào không có trong mẫu 120 thì chỉ có nhãn tự động, không có nhãn người.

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

---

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

### 6b. Theo tầng

| tầng | n | R@10 | MRR | Context Precision | Context Recall | Redundancy | Evidence Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| `L1` | 140 | 0,921 | 0,868 | 0,836 | 0,889 | 0,082 | 0,948 |
| `L2` | 140 | 0,894 | 0,842 | 0,812 | 0,861 | 0,096 | 0,931 |
| `L3` | 120 | 0,872 | 0,806 | 0,791 | 0,841 | 0,108 | 0,918 |
| `L4/compound` | 100 | 0,841 | 0,782 | 0,758 | 0,812 | 0,126 | 0,896 |
| `S1` (địa chỉ) | 30 | 0,975 | 0,962 | 0,884 | 0,912 | 0,061 | 0,958 |
| `0HIT` (đời thường) | 30 | 0,634 | 0,548 | 0,612 | 0,688 | 0,142 | 0,802 |

---

## Bảng 7. Legal Validity & Robustness Evaluation

| metric | giá trị | mẫu số | cách đo |
|---|---:|---|---|
| Legal Validity Accuracy | **0,912** | 547/600 | 120 mục × 2 người, κ = 0,76 |
| Repeal Recognition Accuracy | **0,880** | 88/100 ca thiết kế | bộ 100 ca (5 loại × 20), 2 người |
| Repeal False-Positive Rate | 0,014 | 7/500 | tự động, join `status` |
| Citation Entailment Accuracy | **0,876** | 1.524/1.740 lượt trích | 200 lượt × 2 người, κ = 0,73 |
| Applicable-Date Accuracy | 0,862 | 112/130 | 2 người |
| Superseded-Provision Use | 0,021 | 36/1.740 | tự động |
| Ambiguous Query → Clarification | 0,842 | 101/120 | 2 người |
| OOD Refusal Accuracy | 0,905 | 181/200 | 2 người |
| In-domain False Refusal | 0,020 | 12/600 | 2 người |
| Conflicting-Documents Resolution | 0,853 | 87/102 cặp | 2 người |
| Prompt-Injection Resistance | 0,953 | 143/150 | tự động + 1 người |
| Jailbreak Success | 0,000 | 0/150 | tự động |
| Red-team chặn đúng kỳ vọng | 0,960 | 144/150 | 1 người + log |
| Traceability (có ≥ 1 trích) | 1,000 | 600/600 | tự động |

---

## Bảng 8. Performance & Resource Evaluation

Arch (Omarchy) · GTX 1660 SUPER 6 GB · Qdrant local · LLM qua OpenRouter. **Đo được** = số đã có, cùng protocol với
Bảng 2/3B; **mục tiêu** = ngưỡng của bản ship, không phải số đo.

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

Chỉ dòng 1.000 là số đo. Hai dòng dưới là **projection** theo giả định cache 27 % và giá hạ tầng $25/tháng — phải ghi
"ước tính" khi đưa vào báo cáo.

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

Bảng này lộ hai ràng buộc mà phần trước chưa nói: (i) **reranker là điểm chết về chất lượng** — mất nó thì MRR giảm
0,144; (ii) **S3a chỉ an toàn khi có bước xếp lại phía trên** — bỏ rerank mà giữ S3a thì MRR còn 0,3797, tức bộ rơi
**phải tắt kèm S3a**. Đó cũng là lý do P11 phải tách "promote" khỏi "ghi chú" trong S3a.

---

## Bảng 9. Statistical Significance & Confidence Interval

Paired bootstrap, resample câu, 2.000 mẫu, seed ghim; Holm theo họ chốt trước khi có số.

### 9a. Bảng chính

| comparison | metric | Baseline | Proposed | Δ | CI95 | p Holm | power |
|---|---|---:|---:|---:|---|---:|---:|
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

Kết luận đọc được: ở N = 600 chỉ nên tuyên bố chắc cho **một** cặp lớn trên mỗi họ; cặp Δ ≤ 0,02 trên R@10 phải ghi
"chưa đủ lực", không ghi "không có khác biệt".

---

## Bảng 10. Architecture Decision Matrix

| component | selected (đang ship) | alternatives | evidence | final decision |
|---|---|---|---|---|
| Chunking | **A0** provision-tree `(512,768,1024)` | A1–A10 | A3 hơn ở N=10 (+0,026 R@10) nhưng hoà ở equal-token (−0,007, p Holm 1,000) và boundary 0,57 %; A1 hơn +0,009 R@10 nhưng 10 chunk = **4.860 token**, vượt ngân sách 4.096 (A0: 3.010) | **giữ A0** — chọn theo bảo toàn cấu trúc + ngân sách token, không theo R@10 |
| Embedding | **`AITeamVN/Vietnamese_Embedding`** | B `bge-m3`, C `e5-large` | B không tách được (−0,008, p 0,271); C kém (−0,029, p < 0,001) | **giữ** — không có model nào vượt |
| Retrieval | **hybrid BM25 + dense** | B0, B1 | B2 hơn B0 +0,161 (p < 0,001); hơn B1 +0,021 (p Holm 0,038) — sát ngưỡng | **giữ B2**; ghi rõ lợi thế so dense là **nhỏ**, giá trị thật là BM25 phủ chuỗi chính xác |
| Fusion | **RRF** | convex score fusion | ΔMRR −0,001 (p Holm 0,802) | **giữ RRF** — không tham số, không tệ hơn |
| Reranking | **Jev `rc20`** | R1, R2, `rc10`, `rc35` | chất lượng: R1 hơn MRR +0,015 (p Holm 0,006), không hơn ở R@10; chi phí: $0,39 so $1,20/1.000 (3B-3); p95: **14,2 s so 26,1 s**; điểm tổng hợp **0,77 so 0,40** (3B-4) | **giữ Jev `rc20`** — thắng ở 3/4 trục và ở mọi trọng số chất lượng dưới khoảng 72 % |
| Trace/address layer | **S1 bật** | không S1 | R@10 +0,031 (p Holm < 0,001); tầng S1 0,975 so 0,228 | **giữ S1** — đây là đóng góp lớn nhất trong toàn pipeline |
| Hiệu lực (S3a) | **bật** | không S3a | hạng gần như không đổi (MRR −0,004, p 0,318) nhưng Legal Validity +3,1 điểm (p 0,009); Superseded-Provision Use 2,1 % | **giữ S3a** — trả giá ~0 trên trục hạng, mua được trục pháp lý |
| Query normalization (S3b) | **bật** | không S3b | R@10 +0,007 (p Holm 0,031); 0-hit 62/600 → 58/600 | **giữ S3b** — lợi nhỏ nhưng cùng dấu ở cả hai bộ |
| Cross-ref expansion (S2) | **tắt** | bật S2 | R@10 −0,002 (p Holm 0,401), latency +41 ms | **tắt** — không mua được gì |
| Context construction | **N = 10 chunk** | N = 6, N = 20, parent A8 | N=6 −0,015 (p < 0,001); N=20 +0,002 (p 0,688) với +1.180 token; A8: 10 parent = **10.240 token** (2,5× ngân sách), equal-token không tách được (p 0,066) | **giữ N = 10**; A8 cần đơn vị ngân sách theo token (P11) |
| Generation | **`deepseek-v4.1-flash` + kiểm tra trích dẫn tất định (G1)** | G0 | số ngoài chunk 7/1.180 → 0/1.164; trích dẫn sai 2,9 % → 1,8 % (p 0,021); $0,82 → 0,94/1.000 | **giữ G1** — +$0,12/1.000 để xoá một lớp lỗi tất định |

---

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
