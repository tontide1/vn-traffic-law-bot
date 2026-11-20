# Khung đánh giá ChatGPT đề xuất — đối chiếu với số đã đo

Tệp này lấy nguyên **8 bảng chính + 2 bảng bổ trợ + bảng dataset** của ChatGPT (đề xuất "Evaluation Framework chính thức
cho đồ án tốt nghiệp"), điền số **đã đo được** vào từng ô, và ghi rõ lý do ở mọi ô còn trống. Không có ô nào được suy từ
ô khác (ADR-0032 mục 3).

Soạn 20/11/2026. Bản corpus `2026-10-08@bfc575b04422`. Registry gốc: `docs/research/metrics.md` (53 ô).

## 0. Cách đọc tệp này (dành cho người ngoài repo)

**Đây là gì.** Bản **đối chiếu**. Mỗi ô trong 11 bảng đề xuất → hoặc một con số **đã đo và đã commit** trong repo, hoặc một
nhãn nói rõ vì sao ô đó trống. Tệp này **không** sinh số mới và **không** có lượt chạy nào được thực hiện để viết nó.

**Đây không phải là gì.** Không phải khung đánh giá mới, không phải báo cáo kết quả cuối, không phải bản chạy lại. Trạng thái:
`main` @ `cabfedf`, registry sinh 2026-11-19, tệp này **chưa commit** tại thời điểm gửi.

**Thuật ngữ dự án — bốn từ dễ đọc sai nhất:**

| thuật ngữ | nghĩa chính xác trong tệp này |
|---|---|
| **provision** | một đơn vị pháp lý có định danh (`Điều`, `Khoản`, `Điểm`); truy hồi và gold đều tính ở mức này, **không** ở mức chunk hay văn bản. Corpus: 32.040 provision, 3.190 chunk index |
| **gold** / **dev** | `gold` 100 câu do người duyệt, chạy **một lần** (ADR-0009) → dùng để báo cáo; `dev` 257 câu tổng hợp → dùng để tinh chỉnh |
| **hậu định** (post-hoc) | phép so được tính **sau** khi đã thấy kết quả, **không** có trong đăng ký trước ⇒ p của nó là p **thô**, không được dán nhãn "có ý nghĩa" |
| **mức câu hỏi** vs **mức câu trả lời** | "trích dẫn này có trỏ đúng provision gold không" (đo được, có số) khác "trích dẫn này có chống lưng cho đúng câu văn đã viết không" (cần text câu trả lời — trên gold **không có**). Hai mức **không** được gộp thành một số (ADR-0032 mục 5) |

**Các từ viết tắt:** `R@k` = recall@k (coverage **toàn bộ** gold, nên câu 2 gold trúng 1 vẫn chỉ 0,5); `hit@k` = tỉ lệ câu có
**ít nhất 1** gold trong top-k; `MRR` = nghịch đảo hạng trung bình; `0HIT` = câu chứa cụm đời thường mà corpus không khớp;
`S1/S3` = tầng câu hỏi theo địa chỉ pháp lý / câu hỏi về provision đã bị sửa hoặc bãi bỏ; `VBHN` = văn bản hợp nhất.

## 0b. Quy ước nhãn của tệp này

| nhãn | nghĩa |
|---|---|
| **số** | đã đo, có nguồn ở cột cuối mỗi bảng |
| `chưa đo` | đo được, chưa có lượt nào chạy |
| `không đo được` | bị chặn bởi dữ liệu / kiến trúc / ADR — ghi lý do |
| `không có trong hệ thống` | thứ được đề xuất không tồn tại trong pipeline này |
| `alias` | trùng ô đã có; không đếm hai lần |

## 1. Ba họ số — không được trộn

| họ | bộ câu | cấu hình | metric | dùng cho |
|---|---|---|---|---|
| **A** | dev 255 / 334 gold tuple / 237 provision | `b2` (hybrid + RRF), **retrieval-only**, N = 10 chunk | R@5/10, `hit@k`, MRR, nDCG, R@1/R@3/R@20 | Bảng 1 (chunking), Bảng 9 (A3 vs A0) |
| **B** | gold 95 (gold-100 trừ 5 câu không chunk nào cùng nhánh) | chuỗi `b0→b1→b2→R1→R2→S1→S2→S3a→S3b`, paired bootstrap | 4 metric truy hồi + Δ/CI/p | Bảng 2, 3, 4, 9 |
| **C** | gold 100 | `G0`/`G1` trên cùng Bằng chứng của `b2s1s3a`, một lượt 31/10 (ADR-0009) | độ đúng con số, cite P/R, từ chối, p50/p95, $/câu | Bảng 5, 6, 7 |

Ba cảnh báo bắt buộc đọc kèm mọi bảng:

1. **Jev không tất định**: hai lượt cùng `config_hash` chỉ trùng tập top-10 **0,9204**, trùng khít thứ tự **3,9 %** số câu
   (ADR-0026; kiểm soát 19/11 xác nhận nhiễu xảy ra cả khi input/env y hệt). Mọi số ở họ B có Jev là **một lượt**.
2. **`R@1` có trần 0,8451** (dev: 176 câu 1 gold + 79 câu 2 gold) — in số tuyệt đối mà không kèm trần là sai.
3. **Cấm in CI của trung bình từng arm** khi so arm; chỉ đọc **paired bootstrap trên chênh cặp**, nhãn theo **p Holm**.

### 1.1 Bốn con số cùng tên "Recall@10" — và một con số khác tên

Đây là chỗ dễ trích sai nhất khi đem ba họ số đi so với nhau — cùng corpus, cùng hoặc khác bộ câu:

| con số | bộ câu | cấu hình | metric | đọc là |
|---|---|---|---|---|
| **0,4667** (A0) → **0,6216** (A3) | dev 255 | `b2` retrieval-only, N = 10 chunk, **không** S1/S3a, **không** Jev | `recall@10` = coverage **toàn bộ** gold | "phủ được bao nhiêu phần của gold" |
| **0,5176** (A0) → **0,6824** (A3) | dev 255 | như trên | `hit@10` = ≥ 1 gold trong top-10 | "tỉ lệ câu có ít nhất một trích dẫn đúng" |
| **0,8000** (`b2s1s3a`) / **0,8825** (Jev) | gold 95 | có S1/S3a, có/không Jev | `recall@10` | số dùng ở chương RQ1/RQ2 |
| **0,8157** (`rjs3a`) | dev 255 | cấu hình **đang ship** (có Jev) | `hit@10` | số dùng khi nói về sản phẩm |

Bốn hàng **không** so được với nhau: khác bộ câu, khác cấu hình hoặc khác metric. `hit@k` **luôn ≥ `recall@k`** trên cùng cấu
hình — báo cáo nào có `hit@k < recall@k` là sai số học.

---

## Bảng 1. Chunking Strategy Evaluation

Bộ câu: **dev 255**, biến thể `b2`, retrieval-only, corpus `2026-10-08@bfc575b04422`. Hai ngân sách: **N = 10 chunk**
(ngân sách sản phẩm, ADR-0018) và **equal-token ~2.000** (ADR-0018 yêu cầu so theo token khi đổi trần).

### 1a. Retrieval — N = 10 chunk (11 cấu hình so được; A8 đo được nhưng khác đơn vị)

| arm | chiến lược | R@5 | R@10 | hit@10 | MRR@10 | nDCG@10 |
|---|---|---:|---:|---:|---:|---:|
| A0 | provision-tree `(512, 768, 1024)` — **mốc, đang ship** | 0,3725 | 0,4667 | 0,5176 | 0,3149 | 0,3402 |
| A1 | provision-tree, trần mở `(1024, 768, 1024)` | 0,4176 | 0,5216 | 0,5765 | 0,3427 | 0,3816 |
| A2 | fixed-size 512, chồng 50, **không header** | 0,3529 | 0,4608 | 0,5059 | 0,2820 | 0,3218 |
| A3 | như A2 + **header/lời dẫn** | **0,4882** | **0,6216** | **0,6824** | **0,3773** | **0,4286** |
| A3b | như A3, header **trong** trần 512 | 0,4569 | 0,6059 | 0,6667 | 0,3641 | 0,4136 |
| A4 | fixed-size 512, chồng 0 | 0,3667 | 0,4608 | 0,4980 | 0,2800 | 0,3207 |
| A5 | recursive character | 0,3529 | 0,4431 | 0,4784 | 0,3122 | 0,3395 |
| A6 | sentence-based | 0,3725 | 0,4431 | 0,4902 | 0,2836 | 0,3222 |
| A7 | semantic (cắt tại Q90 của `1−cos`) | 0,3588 | 0,4647 | 0,5020 | 0,3120 | 0,3417 |
| A9 | contextual (LLM viết ngữ cảnh) | 0,4196 | 0,5275 | 0,5961 | 0,3557 | 0,3813 |
| A10 | late chunking (vector = mean-pool token) | 0,3137 | 0,4275 | 0,4745 | 0,2501 | 0,2848 |
| *A8* | parent-child — **đo được nhưng khác đơn vị** | — | *0,4353* | *0,4863* | *0,2235 (hit@1)* | — |

`A8` **có** số ở ngân sách 10 nhưng "top-10" của nó là **10 parent**, không phải 10 chunk ⇒ không vào ma trận 55 cặp và không
trích như "A8 kém A0" (ADR-0033 B2). Ba cột MRR/nDCG/R@5 của A8 ở ngân sách này: `chưa đo`.

`hit@10` là họ Holm **mới thêm 19/11/2026** (ADR-0033 addendum): `A3` **+0,1647 so A0** (p Holm 0,000) · `A3b` +0,1490 (0,000) ·
`A9` +0,0784 (p thô 0,004 → **Holm 0,124: không tách được**) · `A10` −0,0431 (p thô 0,024 → Holm 0,552).

### 1b. Retrieval — equal-token ~2.000 (12 cấu hình)

| arm | R@5 | recall@k_arm | MRR@10 | nDCG@10 | `k_arm` |
|---|---:|---:|---:|---:|---:|
| A0 | 0,3725 | 0,4980 | 0,3178 | 0,3403 | 12 |
| A1 | 0,4176 | 0,4745 | 0,3371 | 0,3668 | 7 |
| A2 | 0,3510 | 0,3510 | 0,2657 | 0,2845 | 5 |
| A3 | 0,4941 | 0,4941 | 0,3591 | 0,3852 | 5 |
| A3b | 0,4549 | 0,4549 | 0,3416 | 0,3618 | 5 |
| A4 | 0,3686 | 0,3686 | 0,2675 | 0,2902 | 5 |
| A5 | 0,3490 | 0,3490 | 0,2986 | 0,3061 | 5 |
| A6 | 0,3706 | 0,3706 | 0,2726 | 0,2975 | 5 |
| A7 | 0,3549 | 0,3922 | 0,3026 | 0,3175 | 6 |
| A8 | 0,3510 | **0,5647** | 0,3095 | 0,3210 | 25 **parent** |
| A9 | 0,4235 | 0,4647 | 0,3478 | 0,3614 | 7 |
| A10 | 0,3137 | 0,4588 | 0,2543 | 0,2869 | 12 |

`A8` xếp hạng theo **parent** ⇒ không cùng đơn vị với 11 hàng còn lại, không được trích như "A8 hơn A0" (ADR-0033 B2).
Ưu thế của `A3` **chỉ tồn tại ở N = 10**; ở equal-token Δ = **−0,0039, p Holm 1,000** ⇒ đó là ưu thế **ngân sách token**,
không phải xếp hạng.

### 1c. Legal structure + chunk statistics + efficiency

| arm | chunk | trung vị token | p90 | max | Boundary Preservation (không cắt giữa provision) | Header Preservation (không mất lời dẫn Khoản) | `money_kept` |
|---|---:|---:|---:|---:|---:|---:|---:|
| A0 | 3.190 | 164 | 375 | 763 | 99,66 % | 100 % | 607/607 |
| A1 | 1.676 | 253 | 659 | 1.015 | 99,76 % | 100 % | 607/607 |
| A2 | 1.051 | 512 | 512 | 512 | 0,57 % | **42,25 %** | 603/607 |
| A3 | 1.051 | 585 | 649 | 870 | 0,57 % | 100 % | 607/607 |
| A3b | 1.290 | 512 | 512 | 512 | 0,31 % | 100 % | 607/607 |
| A4 | 943 | `chưa đo` | `chưa đo` | `chưa đo` | 0,32 % | 41,89 % | 568/607 |
| A5 | 1.068 | `chưa đo` | `chưa đo` | `chưa đo` | 79,21 % | 48,22 % | 547/607 |
| A6 | 1.156 | `chưa đo` | `chưa đo` | `chưa đo` | 0,61 % | 40,57 % | 351/607 |
| A7 | 1.721 | `chưa đo` | `chưa đo` | `chưa đo` | 6,74 % | 62,06 % | 368/607 |
| A8 | 7.129 | `chưa đo` | `chưa đo` | `chưa đo` | 97,52 % | 100 % | 607/607 |
| A9 | 3.190 | `chưa đo` | `chưa đo` | `chưa đo` | 99,66 % | 100 % | 607/607 |
| A10 | 3.190 | 164 | 375 | 763 | 99,66 % | 100 % | 607/607 |

`Boundary Preservation` ở đây là **nghịch đảo** của phép đếm `cat_provision` (cắt giữa một lá provision) — đây là cách
đo đã đăng ký ở ADR-0029/ADR-0033, không phải một metric mới.

Hai cảnh báo về cột token: **A9** giữ nguyên `chunk_id` và ranh giới của A0 nhưng **text dài hơn** (có câu ngữ cảnh đứng
 trước) ⇒ ba phép đếm biên thừa hưởng của A0, còn số token thì **phải đo lại**; **A10** thì `chunks.jsonl` **byte-identical**
với A0 (chỉ đổi cách tạo vector) nên số token bằng A0 là đúng.

| ô ChatGPT hỏi | trạng thái | lý do |
|---|---|---|
| Mean Tokens, P95 Tokens (mọi arm) | `chưa đo` (7/12 arm) | artifact chỉ có trung vị/p90/max cho A0–A3b; A4–A10 chưa chạy `chunk_stats` |
| Indexing Time | đã đo | **A0 nhúng 3.190 chunk 830–849 s** (peak VRAM 1.714 MB) · A1 716 s · A2 611 s · A3 790 s · A3b 781 s (GTX 1660S, fp16, batch 32, `max_seq_length` 2048; tổng 4 arm sau A0 = 51 phút). A4–A10 `chưa đo` |
| Index Size | `chưa đo` | chưa có phép đo dung lượng collection/Qdrant trên đĩa |
| Evidence Coverage (mức arm) | `chưa đo` | Evidence Coverage hiện chỉ có ở mức **câu trả lời** trên gold-100 (lớp con số), không có ở mức arm |
| CI95 cho A0–A10 | có, ở dạng cặp | 55 cặp × 5 họ (`rq4-ma-tran.md` §2–§4); `A0 − A3` R@10 = **−0,1549 [−0,2118; −0,1039], p Holm 0,000** |
| Fixed Token Budget | **đã chạy** | cột 1b; đây không phải việc mới |

Nguồn: `docs/research/rq4-ma-tran.md` §1.1–§1.2, §2, §5, §6b · `.scratch/p6-measurement/issues/02-…` §Comments (token,
`cat_provision`, `money_kept`) · `.scratch/p6-measurement/issues/04-…` (thời gian index) · `docs/adr/0029`, `docs/adr/0033`.

---

## Bảng 2. Retrieval Architecture Evaluation

Bộ câu: **gold 95**, cùng Bản corpus, `--bootstrap 1000`, `k=5,10`, mốc so `b2`.

| | method | R@5 | R@10 | MRR@10 | nDCG@10 | p50/p95 ms | câu 0-hit |
|---|---|---:|---:|---:|---:|---|---:|
| B0 | BM25 | 0,4544 | 0,5614 | 0,3806 | 0,3978 | 27 / 36 | 35/95 |
| B1 | Dense | 0,6298 | 0,7000 | 0,5338 | 0,5464 | 86 / 90 | 21/95 |
| B2 | Hybrid + RRF (**đang ship**) | 0,6000 | 0,7000 | 0,5362 | 0,5488 | 116 / 127 | 21/95 |

| hàng ChatGPT đề xuất | trạng thái | lý do |
|---|---|---|
| `Sparse Retrieval` | `alias` | trong hệ thống này sparse **chính là** BM25 tự viết (ADR-0014); B0 đã là sparse |
| `Hybrid Retrieval` (không RRF) | `không có trong hệ thống` | hợp hai nhánh **chỉ** bằng RRF; không có biến thể hybrid-không-fusion để so |
| `Hybrid + RRF` | = B2 | cùng một hàng, không đếm hai lần |

**Phân tích theo nhóm query**: 4 nhóm đề xuất (exact legal reference / semantic / natural-language / multi-hop) **không
tồn tại** trong dữ liệu. Tầng thật đang có (nhãn trong `docs/gold/devset-v1*.jsonl` + `CONTEXT.md`):

| tầng thật | n | đo được gì | số |
|---|---:|---|---|
| `S1/*` (hỏi theo địa chỉ pháp lý) | 12 (gold) | R@5 / R@10 / MRR với `b2s1` | **1,0000 / 1,0000 / 1,0000** (Δ so `b2`: +0,8333, p=0,000) |
| `L3` (≥2 provision) | 30 (gold) | R@10 cấu hình đang ship | 0,5333 (`b2` 0,5500 · `b2r1` 0,5667 — chênh lệch không ý nghĩa, n=30) |
| `L1`, `L2` (dev) | 39 / 31 | R@10 theo arm | xem §6b |
| `L4/compound` (dev) | 40 | R@10 A0→A3 | 0,1250 → 0,4000 (Δ +0,2750, p=0,000) |

Nguồn: `.scratch/p3-retrieval-seam/issues/18-…` §Comments 01/11/2026 · `docs/research/bang-quyet-dinh-rq.md` §4b ·
`artifacts/p6-rq4-theo-tang/ket-qua.txt` (số theo tầng, gitignored).

---

## Bảng 3A. Embedding Model Comparison

| | trạng thái |
|---|---|
| Toàn bảng | **`không có trong hệ thống`** — mới dùng **một** embedding model: `AITeamVN/Vietnamese_Embedding` (SentenceTransformer, `max_seq_length=2048`). Chưa từng so hai embedding model nào. |

| ô | giá trị | ghi chú |
|---|---|---|
| Recall@10 / MRR@10 / nDCG@10 của model A | 0,7000 / 0,5338 / 0,5464 (gold 95) | đây là **dense-only `b1`** — số của *một* model, không phải kết quả so sánh |
| Embedding Latency | 236 ms (fp16, 512) · 244 ms (fp16, 1024) · 163 ms (fp32, 512) / 1 câu | `p0-08` §Comments; 1 process riêng, `torch.cuda.max_memory_allocated` |
| Embedding cả arm | 716 s cho 1.676 chunk | A1, GTX 1660S, batch 32 |
| Model Size | `chưa đo` | nghi vấn `~2,3 GB/model` từ tham số BGE-M3 là **ước lượng, chưa đo** |

Muốn có bảng này thật: chọn ≥2 model, re-embed **toàn bộ** chunk của arm đang dùng, chạy lại lưới, mở họ Holm mới. Giá
thực tế: GPU + registry mới; **không** đổi được cổng quyết định nào (chưa từng có lựa chọn embedding nào để bảo vệ).

---

## Bảng 3B. Reranking Comparison

Hai khối **không được trộn** (khác bộ câu và khác lượt chạy).

### 3B-1 — gold 95, cùng một lượt (paired, mốc `b2`)

| configuration | R@5 | R@10 | MRR@10 | nDCG@10 | p50/p95 ms | 0-hit |
|---|---:|---:|---:|---:|---|---:|
| No Reranking (`b2`) | 0,6000 | 0,7000 | 0,5362 | 0,5488 | 116 / 127 | 21/95 |
| Reranker A = R1 (`b2r1`, AITeamVN gốc) | 0,6000 | 0,7158 | 0,5616 | 0,5737 | 10 538 / 12 300 | 21/95 |
| Reranker B = R2 (`b2r2`, checkpoint-4500) | 0,5789 | 0,6825 | 0,4506 | 0,4871 | 10 291 / 12 049 | 23/95 |

Δ so `b2`: R1 R@5 **−0,0000 [−0,0667; +0,0667] p=0,952**, MRR +0,0254 p=0,432 (nhiễu). R2 MRR **−0,0856 p=0,044**.

### 3B-2 — dev 255, cùng một lượt (lưới `--rerank-candidates = 20`)

| configuration | R@5 | R@10 | MRR@10 | nDCG@10 | p50 bước xếp lại | $/1.000 câu |
|---|---:|---:|---:|---:|---|---:|
| No Reranking (`b2` = arm `A0`, cùng cấu hình) | 0,3725 | 0,4667 | 0,3149 | 0,3402 | không có bước | 0 |
| R1 (`b2r1`) | — | 0,5255 | 0,3987 | 0,4133 | `không đo được` (chỉ có p50 cả lượt 11 000,6 ms, ≈99 % là rerank) | 0 |
| R2 (`b2r2`) | — | 0,4882 | 0,3529 | 0,3696 | `không đo được` (cùng lý do; p50 cả lượt 10 984,0 ms) | 0 |
| RJ — Jev `rc10` | 0,4471 | 0,4765 | 0,4189 | 0,4180 | **696,6 / 1 402,2 ms** | 0,19 |
| RJ — Jev `rc20` (**đang ship**) | 0,5000 | 0,5353 | 0,4569 | 0,4585 | **758,6 / 1 542,1 ms** | 0,37 |
| RJ — Jev `rc35` | 0,4863 | 0,5373 | 0,4623 | 0,4622 | **848,8 / 1 732,6 ms** | 0,61 |

| ô/cột ChatGPT đề xuất | trạng thái | lý do |
|---|---|---|
| `Candidate Recall` (recall của pool trước khi xếp lại) | `chưa đo` | `--out` không in recall của pool 20; muốn có phải thêm phép đo vào harness |
| `Precision@10` | `không đo được` | registry ô 04/05: harness không sinh `precision@K`; gold 1–2 provision/câu ⇒ trần `P@10 = 0,131` (334 gold tuple / 255 câu / 10 suất) |
| Dòng `b2r1`, `b2r2` ở khối 3B-2 | thiếu ô | R@5/MRR/nDCG của hai hàng này **trên dev** không nằm trong bảng đã commit (chỉ có R@10 + độ trễ); số đầy đủ của chúng là khối 3B-1 (gold). Riêng `b2` lấy từ arm `A0` (cùng cấu hình, cùng bộ câu) |

Ghi chú của đề xuất "không nên chỉ đánh giá reranker bằng Recall" là **đúng và đã làm**: Jev và R1 **không tách được** ở
R@10 (p=0,420) nhưng tách được ở MRR/nDCG (p=0,000). Quyết định chọn Jev **không** dựa vào chất lượng mà dựa vào p50
**759 ms so 11 147 ms** và không cần GPU.

Nguồn: `.scratch/p3-retrieval-seam/issues/18-…` · `.scratch/p6-measurement/issues/07-…` §KẾT QUẢ ·
`docs/research/bang-quyet-dinh-rq.md` §1, §3.

---

## Bảng 4. Ablation Study

### 4a. Tầng truy hồi — gold 95, **cộng dồn (additive)**, không phải trừ dần từ Full Pipeline

| hàng | biến thể | R@5 | R@10 | MRR | nDCG@10 | ΔR@5 so `b2` (CI95, p) | ΔMRR so `b2` (p) |
|---|---|---:|---:|---:|---:|---|---|
| B0 | BM25 | 0,4544 | 0,5614 | 0,3806 | 0,3978 | −0,1456 [−0,2246; −0,0702] p=0,000 | −0,1556 p=0,000 |
| B1 | dense | 0,6298 | 0,7000 | 0,5338 | 0,5464 | +0,0298 [−0,0386; +0,0965] p=0,370 | −0,0024 p=0,902 |
| B2 | hybrid + RRF = **mốc** | 0,6000 | 0,7000 | 0,5362 | 0,5488 | mốc | mốc |
| R1 | + reranker AITeamVN | 0,6000 | 0,7158 | 0,5616 | 0,5737 | −0,0000 p=0,952 | +0,0254 p=0,432 |
| R2 | + checkpoint-4500 | 0,5789 | 0,6825 | 0,4506 | 0,4871 | −0,0211 p=0,596 | −0,0856 p=0,044 |
| S1 | + tra theo địa chỉ pháp lý | 0,7158 | 0,8053 | 0,6587 | 0,6674 | **+0,1158 [+0,0526; +0,1895] p=0,000** | +0,1225 p=0,000 |
| S2 | + mở rộng tham chiếu chéo | 0,6298 | 0,8140 | 0,3814 | 0,4762 | +0,0298 p=0,512 | **−0,1548 p=0,000** |
| S3a | + hiệu lực/ghi chú | 0,5456 | 0,6947 | 0,3155 | 0,3925 | −0,0544 p=0,096 | **−0,2207 p=0,000** |
| S3b | + chuẩn hoá truy vấn | 0,6211 | 0,7105 | 0,5924 | 0,5863 | +0,0211 p=0,124 | **+0,0562 p=0,000** |
| — | **Full: `b2s1s3a` (đang ship)** | 0,6509 | 0,8000 | 0,3797 | 0,4669 | +0,0509 p=0,296 | −0,1565 p=0,004 |

### 4b. Tầng trả lời — gold 100

| | độ đúng số, macro (28 câu gold-có-số) | đúng **hết** số | số ngoài chunk được trích | cite P micro / macro (28 câu) | cite R micro / macro (28 câu) | p50/p95 | $/1.000 câu |
|---|---|---|---|---|---|---|---|
| G0 | 0,637 | 0,429 | 4/159 | 0,403 / 0,591 | 0,600 / 0,667 | 11,3 / 27,2 s | 0,86 |
| **G1** | **0,663** (+2,6 điểm, CI [−0,7; +7,2], p=0,169) | 0,536 (+10,7, p=0,085) | **0/156** | 0,375 / 0,528 | 0,533 / 0,583 | 11,7 / 27,1 s | **0,48** (giá ấm) |

| hàng ChatGPT đề xuất | map sang cái đã đo | ghi chú |
|---|---|---|
| `- Dense Retrieval` | B0 | bỏ dense ⇒ chỉ còn BM25 (**không** phải "full − dense" vì full không có bước đồng nhất để trừ) |
| `- Sparse Retrieval` | B1 | bỏ BM25 ⇒ chỉ còn dense |
| `- RRF` | `không đo được` | RRF là **cách duy nhất** hợp hai nhánh trong code; không có fusion thay thế để so ⇒ phải viết mới |
| `- Reranker` | `b2` so `b2rj` (dev) / `b2` so `b2r1` (gold) | xem Bảng 3B |
| `- Header Context` | A0 so A3 (chunking, **dev**) | khác tầng: header ở đây là header **chunk**, không phải header context của pipeline trả lời |
| `- Parent Context` | A8 (parent-child, **dev**, equal-token) | A8 không có ngân sách N = 10 chunk |
| `Answer Correctness` cho 10 hàng truy hồi | `chưa đo` | **chưa có lượt answer nào** chạy trên 8 biến thể truy hồi; gold chỉ có G0/G1 trên **một** cấu hình (`b2s1s3a`) |
| `Citation Accuracy` (mức câu trả lời) | `không đo được` | row gold 31/10 không lưu text ⇒ xem Bảng 5 |

Nguyên tắc "mỗi thí nghiệm chỉ đổi một yếu tố" **được giữ**, nhưng phải nói đúng: đây là chuỗi **cộng dồn**, nên
"− thành phần" chỉ đọc được cho các bước độc lập (dense/sparse/reranker/header); với S1/S3a thì hiệu ứng **không cộng**:
`b2s1s3a` (0,6509) thấp hơn `b2s1` (0,7158) vì S3a ăn lại thứ hạng S1 vừa giành (MRR −0,475 trên đúng 12 câu địa chỉ, p=0,000).

Nguồn: cùng Bảng 2, 3B; `docs/research/bang-quyet-dinh-rq.md` §4b; `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.2–§9.3.

---

## Bảng 5. End-to-End Answer Quality Evaluation

Bộ câu: **gold 100**, một lượt 31/10 (ADR-0009), Bằng chứng do `b2s1s3a` sinh. Hai dòng cuối (faithfulness, exact match) đọc kèm ghi chú mẫu số của
chính dòng đó.

| nhóm | metric | Baseline (G0) | Final Pipeline (G1) | trạng thái |
|---|---|---:|---:|---|
| Correctness | Answer Correctness (tỷ lệ số đúng, macro, 28 câu) | 0,637 | **0,663** (Δ +2,6 điểm, CI [−0,7; +7,2], p=0,169 — **nhiễu**) | đã đo |
| Faithfulness | Faithfulness (judge `glm-5.3-flash`) | `không có` | **92/92** | **không thuộc bảng này**: đo trên **dev 100** (seed `20261116`), cấu hình đang ship, **một** chế độ — không có cột G0. Là **cận trên** (judge chỉ dùng 1 nhãn); chấm tay 20 câu khớp **18/20 = 90 %**, **κ vô nghĩa** (κ = 0); đã thấy **1 ca sai thật** (`compound:16`) |
| Completeness | Answer Completeness | `không đo được` | `không đo được` | chưa có phép đo mệnh đề pháp lý bị thiếu; bảng metric của lượt gold không có ô này, P10 không đăng ký |
| Citation | Citation Precision (mức câu hỏi, 100 câu) | 0,515 macro | 0,486 macro | đã đo — **người chấm là model**, chưa có người chấm lại cho cả 100 |
| Citation | Citation Recall (mức câu hỏi) | 0,708 | 0,665 | đã đo |
| Legal | Legal Reference Accuracy (mức câu trả lời) | `không đo được` | `không đo được` | row gold không lưu text câu trả lời; ADR-0009 khoá chạy lại; `cite P/R` là mức **câu hỏi**, không được gộp (ADR-0032 mục 5) |
| Safety | Abstention Accuracy | 2 từ chối + 1 bỏ cuộc / 100 | 2 + 1 / 100 | **đo được một vế**: 3/100 câu trả lời được mà vẫn không trả lời (từ chối nhầm); vế "từ chối đúng khi thiếu căn cứ" **chưa có bộ câu OOD**, chỉ có red-team (40 câu, 24/40 bị chặn lớp 4) |
| — | **Exact Legal Citation Match** (khít đúng provision gold, **không** dùng luật nhánh cha/con) | 0,232 | 0,218 | đã đo (hậu kiểm §8) — **chặt hơn** cite P: `g1` 0,486 → 0,218, tức luật nhánh đang cứu **57/240** lượt trích |
| — | Trích dẫn sai (chấm 3 mức trên 100 dòng mẫu) | 3,7 % | 6,5 % | Δ +2,8 điểm CI [−5,2; +11,5] ⇒ **không kết luận**; **người chấm là agent**, một người chấm, cùng họ model với model sinh câu trả lời |

Nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.2, §9.3, §9.4, §10 · `docs/research/faithfulness-100.md` ·
`docs/research/chuong-rq3.md` §4.

---

## Bảng 6. Retrieval & Context Quality Evaluation

### 6a. Ô bắt buộc

| metric | trạng thái | số / lý do |
|---|---|---|
| Recall@10 | đã đo | A0 0,4667 · A1 0,5216 · A3 **0,6216** (dev 255, N=10) · gold 95: `b2` 0,7000 · `b2s1s3a` 0,8000 |
| Evidence Coverage | đã đo **một lớp** | lớp con số: **0/156** số nằm ngoài chunk được trích (G1); **chưa phủ mệnh đề pháp lý** |
| Context Precision | `không đo được` | chưa có phép chấm nhiễu; Bằng chứng từng câu của lượt gold không nằm trong repo. Probe trên dev-100: 42/950 chunk = **4,42 %** nằm trong nhánh gold — nhưng đọc là "96 % nhiễu" là **sai** vì 9 chunk còn lại là ngữ cảnh hợp lý theo thiết kế N=10 |
| Context Completeness | `không đo được` | trùng ô Completeness (Bảng 5); không có danh sách mệnh đề kỳ vọng |
| Retrieved Tokens | `chưa đo` | trace không ghi số token ngữ cảnh; chỉ có thống kê token của chunk (Bảng 1c) |
| Evidence Sufficiency | `không đo được` | cần judge + rubric "ngữ cảnh này đủ để trả lời chưa"; chưa có lượt chấm |

### 6b. Theo nhóm query — dùng tầng thật, không dùng taxonomy đề xuất

`R@10` ở ngân sách N = 10, dev 255, biến thể `b2` (`artifacts/p6-rq4-theo-tang/ket-qua.txt`):

| tầng | n | A0 | A1 | A2 | **A3** | A3b |
|---|---:|---:|---:|---:|---:|---:|
| `L1` | 39 | 0,2564 | 0,3590 | 0,0769 | **0,6154** | 0,5641 |
| `L1/llm-addr` | 6 | — | — | — | — | — (không đủ lực, chỉ báo mô tả) |
| `L2` | 31 | 0,1935 | 0,3548 | 0,3548 | **0,5484** | 0,4839 |
| `L2/colloquial` | 36 | 0,6389 | 0,6667 | 0,5833 | 0,5556 | 0,6389 |
| `L2/llm` | 38 | 0,6579 | 0,6316 | 0,6579 | 0,6316 | 0,6842 |
| `L3` | 19 | 0,4737 | 0,5789 | 0,5263 | **0,7368** | 0,5789 |
| `L3/llm-ref` | 39 | 0,7692 | 0,7821 | 0,7949 | 0,7821 | 0,8077 |
| `L4/compound` | 40 | 0,1250 | 0,1875 | 0,1125 | **0,4000** | 0,3250 |

Cột `Context Precision` / `Context Completeness` của bảng đề xuất: `không đo được` ở mọi tầng (cùng lý do 6a).
`Evidence Coverage` theo tầng: `chưa đo` (hiện chỉ có ở mức toàn bộ 100 câu).

Cảnh báo của đề xuất ("Evidence Coverage phải đo trên evidence spans, không phải số chunk liên quan") là **đúng và đã
làm**: mọi phép đo truy hồi ở đây tính theo **span phủ** trên provision với `X = 1,0` (metric chính) và `X = 0,5` (phụ),
không đếm chunk liên quan (ADR-0029).

---

## Bảng 7. Legal Validity & Robustness Evaluation

| nhóm tình huống đề xuất | tầng thật gần nhất | đo được gì | trạng thái |
|---|---|---|---|
| Simple Lookup | `L1` (dev 39 / gold 21) | R@10 A3 0,6154 (dev); Correctness theo tầng: **chưa đo** | một phần |
| Multi-hop | `L3` + `L4/compound` | gold L3 30 câu: R@10 0,5333 (ship) vs cite R 0,483 ⇒ **trượt do truy hồi**; dev compound: A3 0,4000 vs A0 0,1250 | đã đo truy hồi, chưa đo correctness theo tầng |
| Exception Handling | `L2` (điều kiện/ngoại lệ) | R@10 A3 0,5484; quy tắc miễn trừ Jev `Q3` (câu không nêu loại xe) kiểm bằng luật, **không có tỷ lệ** | một phần |
| Temporal Validity | `S3` (gold 8 câu; 1 câu gold là provision **bãi bỏ**: STT 14) | **Legal Validity Accuracy**: `không đo được` trên gold | không đo được |
| Repealed Provisions | `S3` + `S1/S3` | **Repeal Recognition Accuracy**: `không đo được` trên gold. **Probe dev-100** (đọc `artifacts/p10-07a/answers.jsonl`, $0): **0/100** câu trích provision `bi_bai_bo`; 28 trích dẫn trỏ `bi_sua_doi` (hợp pháp); 2 id cần chuẩn hoá hậu tố, cả hai `con_hieu_luc` | đo được trên **dev**, chưa đăng ký |
| Ambiguous Queries | `0HIT` (gold 10 câu) | hỏi làm rõ: `không có trong hệ thống` (không có bước làm rõ) | không có |
| Out-of-domain | — | `không có bộ câu OOD`; chỉ có red-team 40 câu (24/40 chặn lớp 4, 3 câu lớp 1) + injection (27/31 kỳ vọng chặn, 0/256 dev từ chối nhầm) | không đo được |
| Conflicting Documents | — | mở rộng tham chiếu chéo `S2` **đang tắt** (MRR −0,1548, p=0,000); không có bộ câu xung đột | không có |

Ba metric ChatGPT nhấn mạnh:

| metric | trạng thái | lý do / điều kiện đo |
|---|---|---|
| **Legal Validity Accuracy** | `không đo được` (gold) · **đo được $0 trên dev-100** | cần status từng provision (có: 31.181 `con_hieu_luc` / 821 `bi_sua_doi` / 38 `bi_bai_bo`) + text câu trả lời (chỉ dev-100 có). **Không thể** làm trên gold: row 31/10 không lưu text, ADR-0009 khoá |
| **Repeal Recognition Accuracy** | như trên | trên mẫu dev-100 hiện tại **headroom = 0** (0/100 trích bãi bỏ, chỉ 3 câu gold bãi bỏ) ⇒ phải **lấy mẫu có chủ đích** + luật miễn trừ cho câu S3, nếu không thì đo ra 100 % mà không đo gì |
| **Citation Entailment Accuracy** | `không đo được` (gold) · **đo được trên dev-100** | cần text câu trả lời + text Bằng chứng (có ở `p10-07a`), cần judge + rubric, cần người chấm lại để có α |

Khuyến nghị của đề xuất ("không nên chỉ dựa vào LLM-as-a-Judge") là **đúng và đã trả giá**: phép chấm model hiện tại chỉ
có **một người xác nhận** trên nhãn do 3 grader agent điền (`p10-07b`), κ vô nghĩa.

Nguồn: `docs/research/chuong-rq3.md` §4 · `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.3 · §10 ·
`.scratch/p4-answer-product/issues/14-…` · `.scratch/p5-deploy/issues/01-…` · `docs/corpus/artifacts/provisions.jsonl`.

---

## Bảng 8. Performance & Resource Evaluation

Môi trường: **Arch (Omarchy), GTX 1660 SUPER 6 GB**, driver 610.57.04, Qdrant local; LLM qua OpenRouter
(`deepseek/deepseek-v4.1-flash-1017`), Jev `typesafe/jev-1.14-20261014`, judge `z-ai/glm-5.3-flash`. Không quantization
cục bộ (embedding/reranker fp16), không cache điểm rerank.

| category | metric | số | trạng thái |
|---|---|---|---|
| Latency | Retrieval P50/P95 | `b2` 125,1 / 247,7 ms · A3 99 / 192 ms · A10 124 / 245 ms (dev 255) · gold `b2` 116 / 127 ms | đã đo |
| Latency | Reranking P50/P95 | Jev `rc20` **758,6 / 1 542,1 ms** (bước) · R1 `không đo được` riêng bước, p50 cả lượt 11 000,6 ms (cận trên) | một phần |
| Latency | Generation P50/P95 | `chưa đo` | trace không tách bước sinh; chỉ có cả lượt |
| Latency | End-to-End P50/P95 | **11,7 / 27,1 s** (G1, gold 100) · 11,3 / 27,2 s (G0) · diễn tập 150 lượt: p50 7 505 / p95 17 754 / max 28 335 ms | đã đo; **p99 chưa có ở bất kỳ lượt nào** |
| Resource | CPU | `không đo được` | không có instrumentation |
| Resource | RAM | `không đo được` | trace chỉ ghi chi phí + độ trễ |
| Resource | VRAM | **2 174 MB** peak (embedding + reranker fp16) · **2 437 MB** peak khi rerank 50 ứng viên | đã đo |
| Throughput | Queries/Second | `chưa tính` | có 150 lượt / 5 luồng, 150/150 HTTP 200, 0 × 429; chưa có QPS chuẩn hoá |
| Token | Average Retrieved Tokens | `chưa đo` | trace không ghi; chỉ có token của chunk (Bảng 1c) |
| Cost | Average Cost/Query | **$0,00048** (G1, giá **ấm**) · $0,00086 (G0) · $0,37/1.000 câu cho bước Jev | đã đo; giá **lạnh** `chưa đo` cho lượt này |
| Reliability | Error Rate, Timeout Rate | 0/150 lỗi trong lượt diễn tập (5 luồng, local); timeout qua Cloudflare Tunnel `chưa đo` | một phần |

Cold-start: `chưa đo` (chỉ có giá ấm; ADR-0032 A8 yêu cầu dự toán bằng giá **lạnh** ⇒ nếu in $/1.000 câu phải ghi rõ
"ấm").

Nguồn: `docs/research/bang-quyet-dinh-rq.md` §0, §3 · `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.3 ·
`.scratch/p5-deploy/issues/01-…` B3 · `.scratch/p0-bootstrap/issues/08-…` · `docs/research/rq4-ma-tran.md` §6b.

---

## Bảng 9. Statistical Significance & Confidence Interval

Đã có: **paired bootstrap**, resample **câu**, 1 000 mẫu, seed 20261008; **Holm** theo từng họ (metric × ngân sách);
14 họ ở lưới chunking (55 cặp ở N=10, 66 ở equal-token), 9 họ ở RQ1 (`sha256(scripts/pairwise_matrix.py)` ghim).

| comparison đề xuất | metric | Baseline | Proposed | Δ | CI95 thô | p | ghi chú |
|---|---|---|---:|---:|---|---:|---|
| A3 vs A0 | R@10 | 0,4667 | 0,6216 | **+0,1549** | [+0,1039; +0,2118] | **0,000 → in là `p < 0,001`** | dev 255, N=10 — **cặp duy nhất có p Holm** (họ `recall@10`, 55 cặp) |
| Hybrid vs BM25 | R@5 (R@10 có Δ, **CI chưa in**) | 0,4544 | 0,6000 | **+0,1456** | [+0,0702; +0,2246] | 0,000 (**thô**) | gold 95; cặp **hậu định**, không thuộc họ Holm nào |
| RRF vs Dense | nDCG@10 | 0,5464 (`b1`) | 0,5488 (`b2`) | +0,0024 | `chưa in` | `chưa có` | gold 95; cần `compare_arms.py` để có CI |
| Reranker vs No Reranker | MRR | 0,3149 (`b2`) | 0,4569 (`b2rj`) | +0,1420 | [+0,0934; +0,1937] | 0,000 (**thô**) | **dev 255**, cặp hậu định |
| Reranker vs No Reranker | MRR | 0,5362 (`b2`) | 0,5616 (`b2r1`) | +0,0254 | `chưa in` | 0,432 (**thô**) | gold 95, cặp hậu định |

Chỉ **dòng đầu** có p sau Holm; bốn dòng còn lại là p **thô** của phép so hậu định — không được dán nhãn "có ý nghĩa"
theo chúng (ADR-0032 A1/A11).

Hai dòng đầu in **CI đảo chiều** so với nguồn (`A0 − A3`, `b0 − b2`): `paired_bootstrap` lấy hai chỉ số bất đối xứng nên đảo
chiều có thể lệch ở chữ số thứ ba–tư. Muốn trích CI thì chạy lại đúng chiều, đừng lấy ảnh gương.

### 9b. Power — vì sao "mở rộng lên 200–300 câu" phụ thuộc chỗ áp

Số đã commit (`RESULTS.md` §9.5), metric chính của RQ3 = tỷ lệ số đúng macro trên câu mà **nhánh gold có số**:

| N gold | câu có số trong nhánh gold | power metric chính | power "đúng hết con số" |
|---|---:|---:|---:|
| **100** (hiện tại) | 28 | **13 %** | 36 % |
| 300 | 84 | **66 %** (CI dự phóng [+0,4; +4,9] điểm) | 98,5 % |
| 600 | 168 | 96 % | 100 % |

Đòn bẩy rẻ hơn tăng N: tăng **mật độ** câu có số 28 % → 60 %; ở 300 câu thì 180 câu có số ⇒ power > 99 % ở metric chính.

Hệ quả cho đề xuất "200–300 query": áp cho **dev** thì không mua được gì (dev đã 255 câu, và dev chỉ dùng để tinh chỉnh);
áp cho **gold** thì đúng là đòn bẩy, nhưng chi phí thật là **giờ người duyệt gold**, không phải tiền máy (đơn giá máy đã đo:
$0,00048/câu, giá ấm).

Với **truy hồi** thì power **chưa được tính ở đâu trong repo**: muốn nói "cặp này cần n bao nhiêu" phải viết + commit một script
power trước (hiện không có), nếu không thì mọi con số n đó là lời nói.

| quy định của đề xuất | trạng thái |
|---|---|
| Paired bootstrap cho CI95 của chênh lệch | **đã làm** (không dùng CI của trung bình từng arm) |
| Paired statistical test | bootstrap là phép kiểm; không dùng t-test |
| Holm theo họ giả thuyết | **đã làm**, họ chốt trước khi có số; **cấm mở thêm họ** trong P10 |
| Báo effect size | **một phần** — có Δ trên thang metric (effect size thô); **chưa** có effect size chuẩn hoá (Cohen's d) |
| Không ghi "p = 0.000", dùng p < 0,001 | **cần sửa cách in**: các bảng đã commit in `p=0,000`. Quy ước in của tệp này: ghi `p < 0,001` |

---

## Bảng 10. Architecture Decision Matrix

| component | selected | alternatives | evidence | final decision |
|---|---|---|---|---|
| Chunking | **A0** provision-tree `(512,768,1024)` — đang ship | A1, A2, A3, A3b, A4–A10 | Bảng 1: A3 hơn A0 ở N=10 (+0,1549, p Holm 0,000) nhưng **hoà ở equal-token** (−0,0039, p=1,000) | **A0 giữ mặc định**; A3/A3b mở ở P11 (ADR-0029 đòi thêm gold-100 + kiểm phủ trích dẫn trước khi đổi) |
| Embedding | `AITeamVN/Vietnamese_Embedding` | **không có phương án nào** | Bảng 3A: chưa từng so | **chọn duy nhất** — không có lựa chọn nào để bảo vệ |
| Retrieval | **hybrid BM25 + dense** | `b0` BM25 thuần, `b1` dense thuần | Bảng 2: `b0` kém R@5 −0,1456 (p=0,000); `b1` so `b2` **không tách được** (R@5 p=0,370) | **chọn `b2`**; lý do giữ BM25: giữ được số hiệu/ngày mà dense làm mất |
| Fusion | **RRF** | không có (không có fusion thay thế trong code) | — | **chọn mặc định, không có đối chứng** — ghi rõ là lựa chọn chưa được đo |
| Reranking | **Jev `rc20`** (`b2rj`) | không xếp lại (`b2`), R1, R2, `rc10`, `rc35` | Bảng 3B: Jev **không tách được** với R1 ở R@10 (p=0,420); hơn ở MRR (+0,0582, p=0,000); p50 **759 ms so 11 147 ms**; $0,37/1.000 | **chọn Jev** — theo độ trễ + không cần GPU + lớp chống injection thứ 4, **không** theo chất lượng |
| Trace/address layer | **S1 bật** | không có S1 | Bảng 4: R@5 +0,1158 (p=0,000); tầng S1 12 câu: R@5 1,0000 (p=0,000) | **chọn** |
| Hiệu lực (S3a) | **giữ, dù kém** (MRR −0,2207, p=0,000) | bỏ S3a (`rj`) | §2.1 19/11: bỏ S3a được MRR +0,2302 nhưng **R@10 không đổi** (p=0,522) ⇒ cái mất là thứ tự trong top-10 và `ghi_chu` ở 132/255 câu | **giữ** — trục đúng đắn pháp lý; tách promote khỏi ghi chú ở P11 |
| Query normalization (S3b) | **chọn, chưa bật** | — | gold-95 MRR +0,0562 (p=0,000); dev-255 trên nền `rj`: R@5 +0,0098 **p=0,100** | **chưa bật** — không tách được ở n=255 |
| Cross-ref expansion (S2) | **không bật** | — | MRR −0,1548 (p=0,000) | **loại** |
| Context construction | N = 10 chunk (ADR-0018) | 20 (chẩn đoán), parent-unit (A8) | A8 ở equal-token không tách được với A0 (p=0,066) và A3 (p=0,216) | **giữ N=10**; A8 mở ở P11 |
| Generation | `deepseek/deepseek-v4.1-flash-1017` + kiểm tra trích dẫn tất định (**G1**) | `g0` (không kiểm), `glm-5.3-flash` (dự phòng) | Bảng 5: chất lượng **nhiễu** (p=0,169); quyết định bởi **tất định** (4/159 → 0/156 số ngoài chunk) và tiền (0,86 → 0,48 $/1.000) | **chọn G1** |

Cột `Evidence` của đề xuất trỏ "Table 1/2/3" — ở tệp này trỏ **bảng tương ứng + dòng số**, để hội đồng không phải đọc lại.

Nguồn: `docs/research/bang-quyet-dinh-rq.md` §2, §2.1, §3, §4, §4b · `docs/research/rq4-ma-tran.md` §6b ·
`.scratch/p6-measurement/issues/07-…` · `docs/adr/0030`, `ADR-0032`.

---

## Bảng phụ. Evaluation Dataset Composition

| tầng / nhãn thật | dev (257 câu) | gold (100 câu) | ghi chú |
|---|---:|---:|---|
| `L1` (một provision) | 39 | 21 | |
| `L1/S1` (hỏi theo địa chỉ) | — | 11 | gold-100 gộp: `S1/L1` |
| `L2` (ghép lời dẫn Khoản ↔ Điểm, cần loại xe) | 31 | 15 | |
| `L3` (≥ 2 provision) | 19 | 24 | |
| `L4/compound` (ghép 2 văn bản) | 40 | — | chỉ có ở dev |
| `S3` (gold bị sửa/bãi bỏ) | `chưa tách nhãn` | 8 | gold: 1 câu có gold `bi_bai_bo` (STT 14), 2 câu `bi_sua_doi` |
| `0HIT` (cụm đời thường 0 hit) | — | 10 | |
| `SỐ` (đáp án là con số) | — | 11 | metric chính RQ3 đo trên **28** câu mà **nhánh gold có số** (khác nhãn `SỐ`) |
| `colloquial` / `llm` / `llm-ref` / `llm-addr` | 36 (+1) / 38 / 39 / 14 | — | chỉ có ở dev |
| **tính điểm** | **255** (drop `devset-v1-llm-addr:4`) | **95** (5 câu không chunk nào cùng nhánh) | |
| **gold tuple / provision duy nhất** | 334 / 237 | 135 (1,35 provision/câu) | |

| trường đề xuất cho mỗi query | trạng thái |
|---|---|
| Query ID | có (`<tệp>:<dòng>`) |
| Query category | có, **theo tầng thật** (L1/L2/L3/L4-compound + S1/S3/0HIT/SỐ) — **không** có Simple/Multi-hop/Exception/Temporal/Ambiguous/OOD |
| Expected answer | `không có` — trừ câu nhãn `SỐ` (chỉ có con số), không có câu trả lời mẫu |
| Relevant document IDs | có |
| Relevant provision IDs | có |
| Evidence spans | `không có` — gold lưu **provision id**; độ phủ span được tính **lúc cắt chunk**, không lưu trong gold |
| Applicable date | `không có` ở mức câu; corpus có một mốc duy nhất `2026-10-08@bfc575b04422` |
| Expected citations | ≈ provision gold; không có danh sách trích dẫn kỳ vọng riêng |
| Điều kiện/ngoại lệ liên quan | có ở dạng **ghi chú rủi ro** trong `docs/gold/gold-100.md`, không phải trường có cấu trúc |

### Experimental protocol — đối chiếu từng điều

| # | điều đề xuất | trạng thái |
|---|---|---|
| 1 | Cùng corpus + phiên bản văn bản | **đạt** — `2026-10-08@bfc575b04422`, ghi trong mọi artifact; tool abort khi lệch mã |
| 2 | Cùng dataset + ground truth | **đạt** — mẫu số được in và kiểm ở mỗi lượt (`mẫu số: 255 câu / 334 gold tuple / 237 provision`) |
| 3 | Cùng cấu hình khi benchmark thành phần khác | **đạt** — mọi arm RQ4 dùng chung biến thể `b2`, retrieval-only |
| 4 | Cùng top-K và context budget | **đạt một phần** — hai ngân sách đăng ký (N=10, equal-token 2.000); "context budget" phía generator = N chunk, **chưa** đo bằng token |
| 5 | Cùng model/prompt/decoding khi so answer quality | **đạt** — `prompt_sha256` ghi trong row; G0/G1 khác **một** biến (kiểm tra trích dẫn) |
| 6 | Kiểm soát data leakage | **đạt** — dev lọc gần trùng với gold (ADR-0009); RQ4 chạy `--drop-gold` |
| 7 | Statistical significance testing | **đạt** — paired bootstrap + Holm; trừ bảng CI chưa in ở 3 dòng Bảng 9 |

---

## Tổng hợp: 11 bảng đề xuất, đã điền được bao nhiêu

| bảng | ô có số | ô trống (loại) |
|---|---|---|
| 1 Chunking | 11 arm × 5 metric (thêm `hit@10`) + 12 arm × 4 metric (equal-token), 12 arm boundary/header/chunk, 8 arm token, 5 arm thời gian index | P95 token (7 arm), Index Size, Evidence Coverage mức arm, MRR/nDCG/R@5 của A8 ở N=10 |
| 2 Retrieval | 3 phương pháp × 4 metric + latency + 0-hit | `Sparse` (alias), `Hybrid` không RRF (không tồn tại), 4 nhóm query (không tồn tại) |
| 3A Embedding | latency 3 cấu hình, 1 lần embed cả arm | **toàn bộ phần so sánh model** (không có model thứ hai), model size |
| 3B Reranking | 3 hàng gold × 4 metric; 6 hàng dev (R@10 đủ 6, MRR/nDCG đủ 2) + latency + $ | `Candidate Recall`, `Precision@10`, R@5/MRR/nDCG trên dev của R1/R2 |
| 4 Ablation | 10 hàng truy hồi × 4 metric + Δ/CI/p; G0/G1 × 6 ô | `-RRF` (không có fusion thay thế), cột answer cho 10 hàng truy hồi |
| 5 E2E | 7 ô có số (correctness, faithfulness trên dev, cite P/R, abstention, exact match, tỷ lệ trích sai) | Completeness, Legal Reference Accuracy (mức câu trả lời); faithfulness **không có baseline G0** |
| 6 Retrieval/Context | R@10 theo 8 tầng × 6 arm; Evidence Coverage lớp số | Context Precision, Context Completeness, Retrieved Tokens, Evidence Sufficiency |
| 7 Legal validity | tầng thật + probe dev-100 + red-team | Legal Validity, Repeal Recognition, Citation Entailment (trên **gold**); OOD, conflicting, ambiguous |
| 8 Performance | 6 ô (retrieval/rerank/e2e latency, VRAM, cost, error rate) | Generation latency riêng, CPU, RAM, QPS, retrieved tokens, cold-start |
| 9 Significance | 5/5 cặp có Δ; 3/5 có CI; + 9b power RQ3 (13 % → 66 % → 96 %) | CI cho "RRF vs Dense" và "R1 vs `b2`"; effect size chuẩn hoá; power của **lưới truy hồi** chưa có |
| 10 Decision matrix | 11 dòng, mỗi dòng có số + phán quyết | dòng Embedding và Fusion không có đối chứng |
| Dataset | phân bố tầng, mẫu số, 5/7 điều protocol đạt đủ | Expected answer, evidence spans, applicable date; điều 4 và 7 chỉ đạt một phần |

**Ba câu phải nói khi trình bày bảng nào có ô trống** (theo ADR-0032 mục 3):

1. `chưa đo` ≠ 0 và ≠ "không có gì": nghĩa là **chưa có lượt chạy**, không phải kết quả.
2. `không đo được` luôn kèm lý do ở cùng dòng — **không** suy từ ô khác, không để trống.
3. Nhóm nào còn ô `không đo được` thì **in cả tỷ lệ** (ví dụ "nhóm 08: 2/4 ô đã đo"), không dán nhãn "đã đo" trần.

## Chi phí đóng từng ô trống (đơn giá đã đo, không phải dự toán)

| ô trống | cách đóng | $ | giờ máy | giờ người |
|---|---|---:|---:|---:|
| `Precision@K` | hàm mới + chạy lại 12 arm (index có sẵn); **phải chốt định nghĩa trước** vì trần `P@10 = 0,131` | 0 | ~10 phút GPU (12 lượt × 44–57 s) | 0 |
| Legal Validity + Repeal Recognition (dev-100) | join `trich_dan` ↔ `provisions.status` + luật miễn trừ cho câu S3 | 0 | ~0 | 0 (agent ~0,5 ngày) |
| Context Precision, Redundancy, Relevance, Completeness, Citation Entailment | **một** đợt 60 mục × 2 người chấm mù + rubric dùng chung | ~0,07 (judge 100 câu: $0,0439 sinh + $0,0277 chấm) | ~0,3 h | **~4,5 h** (2,25 phút/mục) |
| Gold mới cho RQ3 (mật độ câu-có-số 60 %) | viết + duyệt gold mới, **không** chạy lại gold-100 (ADR-0009) | ~0,07 cho 150 câu | ~0,5 h | **~6–15 h** tuỳ phải viết đáp án mẫu hay chỉ duyệt |
| `Retrieved Tokens` | thêm đếm token vào trace | 0 | ~0 | 0 (agent ~0,5 ngày) |
| Generation latency riêng, QPS | tách bước trong trace + tính từ lượt diễn tập đã có | 0 | ~0 | 0 (agent ~0,5 ngày) |
| TTFT | phải stream token ⇒ **đổi kiến trúc** | — | — | ngoài phạm vi báo cáo |
| RAM, CPU/GPU utilization | thêm instrumentation (repo **không** có `psutil` trong deps) | 0 | ~0 | 0 (agent ~0,5 ngày) |
| License | thêm tệp `LICENSE` + một lượt rà giấy phép phụ thuộc | 0 | ~0 | 1–2 h |

## Câu hỏi muốn được phản biện

1. Với `R@1` trần **0,8451** và `hit@1` của cấu hình đang ship chỉ **0,3176**: nên lấy `hit@1` hay `R@1` làm metric
   "tìm đúng đầu tiên" trong báo cáo, hay in cả hai kèm trần?
2. `Context Precision` đo theo nhánh gold ra **4,42 %** — đọc là "96 % ngữ cảnh là nhiễu" trong khi 9 chunk còn lại là ngữ
   cảnh hợp lý theo thiết kế N=10. Nên bỏ ô này, đổi tên thành `gold-branch coverage@10`, hay chuyển sang judge?
3. `Repeal Recognition` trên mẫu dev-100 hiện tại ra **0/100** (headroom = 0, chỉ 3 câu gold bãi bỏ). Đo như vậy có đáng in
   không, hay bắt buộc phải lấy mẫu có chủ đích (câu hỏi trap + 3 câu gold bãi bỏ)?
4. Nếu chỉ được chọn **một**: gold mới ~150 câu mật độ câu-có-số cao (đóng 1 ô RQ3, ~6–15 h người) **hay** 60 mục
   2 người chấm mù (đóng 5 ô, ~4,5 h người, sinh được α thật)?
5. `Precision@K`: định nghĩa lại thành "tỷ lệ nhiễu trong top-K" = `1 − P@K` có ổn không, hay bỏ hẳn ô này vì trần 0,131
   làm nó không so được giữa các cấu hình?
6. Chỗ nào trong tệp này đang **tự mâu thuẫn** (một số in ở hai bảng với hai cách đọc khác nhau) — chỉ đích danh giúp?

## Nguồn

- `docs/research/metrics.md` — registry 53 ô (sinh tự động, 2026-11-19)
- `docs/research/rq4-ma-tran.md` — 12 cấu hình × 2 ngân sách, 55 + 66 cặp, bảng chẩn đoán biên, bảng quyết định RQ4, `R@1/R@3/R@20/hit@k`
- `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` — ablation gold-95 + độ trễ
- `.scratch/p6-measurement/issues/07-rq2-rj-row.md` — hàng RJ, đường cong `--rerank-candidates`
- `docs/research/bang-quyet-dinh-rq.md` — 4 bảng quyết định RQ + 3 kết luận RQ (chốt 19/11)
- `.scratch/p4-answer-product/gold-100/RESULTS.md` — RQ3: §9.2 chất lượng, §9.3 vận hành, §9.5 power, §10 trích dẫn sai
- `docs/research/faithfulness-100.md` · `docs/research/chuong-rq3.md`
- `.scratch/p6-measurement/issues/02-…` (token + 3 chẩn đoán biên) · `04-…` (thời gian index)
- `.scratch/p5-deploy/issues/01-…` (diễn tập 150 lượt) · `.scratch/p0-bootstrap/issues/08-…` (VRAM, embedding latency)
- `docs/adr/0009` (gold khoá) · `0018` (ngân sách) · `0029`/`0033` (lưới chunking) · `0032` (khung 12 nhóm + luật đọc số)
