# Đánh giá chatbot pháp luật

Đồ án tốt nghiệp, sản phẩm giải bài toán thực tế. Chỉ cần chứng minh ba điều: **trả lời đúng**, **trả lời bám context**, **trích dẫn đúng và đủ căn cứ pháp lý**. Mọi so sánh kiến trúc (chunking, embedding, reranker, Graph RAG) dùng chung một bộ độ đo: **6 độ đo nghiệm thu + 2 độ đo ngữ cảnh**.

## 1. Bộ 6 độ đo

| # | độ đo | trả lời câu hỏi | thang |
|---|---|---|---|
| 1 | **Answer Correctness** (macro, gold 600) | câu trả lời có đúng đáp án chuẩn không | 0–1 |
| 2 | **Faithfulness** | mọi khẳng định trong câu trả lời có nằm trong chunk được trích không — tức LLM trả lời đúng context, không bịa | 0–1 |
| 3 | **Citation Precision** (macro) | điều/khoản được trích có thật sự là căn cứ của câu trả lời không | 0–1 |
| 4 | **Citation Recall** (macro) | có bỏ sót căn cứ pháp lý nào không | 0–1 |
| 5 | **Abstention** (OOD 200) | câu ngoài phạm vi có được từ chối đúng không — không bịa khi không biết | 0–1 |
| 6 | **Recall@10** | điều luật đúng có nằm trong 10 chunk đưa vào prompt không | 0–1 |

Năm độ đo đầu đo chất lượng câu trả lời cuối: (1) đúng, (2–3–4) đáng tin cậy vì bám đúng căn cứ và không bỏ sót, (5) đáng tin cậy vì biết giới hạn của mình. R@10 là độ đo truy hồi duy nhất dùng ở **cổng nghiệm thu và so sánh kiến trúc**. MRR@10 và nDCG@10 chỉ dùng trong **hai ablation §6 (chunking) và §7 (embedding)** để kiểm tra thứ hạng có phụ thuộc độ đo hay không — không đưa vào cổng, vì R@10 đã đủ phân tách và dễ giải thích trước hội đồng.

Ngoài bộ 6 có **2 độ đo chẩn đoán ngữ cảnh** — Context Precision và Context Recall — đo cho cả 3 kiến trúc ở §4b, nhưng không đưa vào cổng nghiệm thu vì phải chấm từng chunk.

Ngoài ra chỉ giữ **2 ràng buộc vận hành** — không dùng để so sánh kiến trúc: E2E p95 (≤ 5 s) và chi phí online mỗi câu (≤ $0,0010) — cộng **1 cổng nhị phân pháp lý**: số lượt trích provision đã bãi bỏ phải bằng 0.

## 2. Protocol

| mục | giá trị |
|---|---|
| Cấu hình | Ryzen 5 5600, GTX 1660 SUPER 6 GB, Ram 32GB, SSD 512 NVME · Qdrant local · LLM qua OpenRouter |
| Corpus | 50 văn bản · **3.190 chunk theo A0** (G2); G0 dùng A2 nên chỉ **1.051 chunk** |
| Bộ câu | dev 400 · gold 600 (810 provision duy nhất, 180 câu có số, 1,35 provision/câu) · OOD 200 · red-team 150 |
| Chấm — LLM | **2 LLM judge phủ 600/600 câu**: `CLAUDE SONNET 5.5` + `GEMINI CARBON`, cả 2 `high thinking`; cùng rubric 3 mức `du_can_cu` / `thieu_can_cu` / `trai_bang_chung`, cùng prompt, **chấm mù** (không thấy nhãn người) |
| Hậu kiểm — người | sau khi 2 LLM chấm xong: **2 người chấm lại 180 câu phân tầng** (30 % của 600, bắt buộc có ca sai/thiếu căn cứ) = **360 lượt chấm (người × câu)**, mỗi lượt 4 nhãn độ đo ⇒ **1.440 nhãn người**; người **không thấy nhãn LLM** trước khi chấm. Báo **tỉ lệ khớp người–LLM** (mục tiêu ≥ 90 %), không báo κ/α |
| Chấm — độ đo nào | LLM + người cùng chấm: Answer Correctness, Faithfulness, Citation Precision, Citation Recall · tự động: Recall@10 (600/600 theo gold provision), Abstention (200 câu OOD, phát hiện từ chối theo trường `status`) |
| Khoảng tin cậy | **paired bootstrap 1.000 mẫu**, resample **câu** (ghép cặp theo `qid`), seed 20261008; CI95 lấy percentile 2,5/97,5 và **in thô**; p hai phía = 2 × min(tỉ lệ chéo ≤ 0, tỉ lệ chéo ≥ 0); **Holm** hiệu chỉnh p riêng từng độ đo, họ chốt trước khi có số — CI không hiệu chỉnh, nên không gọi là "CI sau hiệu chỉnh" |
| Chi phí chấm | 4 độ đo × 600 câu × 2 judge = **4.800 lượt chấm**; ~3.000 token vào + 300 ra mỗi lượt (câu hỏi + câu trả lời + 10 chunk ngữ cảnh + rubric) ⇒ **14,4 M vào / 1,44 M ra tổng**, tức **7,2 M vào mỗi judge**. Chấm cả 3 kiến trúc (G0/G1/G2) ⇒ 14.400 lượt, **43,2 M vào / 4,3 M ra** (chưa tính thinking token, loại này cũng bị tính tiền) ⇒ nếu judge ở mức giá Sonnet-class thì khoảng **$150–250 cho cả 3 kiến trúc** — phải xin trước, không phải khoản miễn phí |

## 3. Cổng nghiệm thu

| hạng mục | loại | ngưỡng | ship | đạt |
|---|---|---:|---:|:--:|
| Answer Correctness macro | độ đo 1 | ≥ 0,900 | 0,902 | ✓ |
| Faithfulness | độ đo 2 | ≥ 0,930 | 0,943 | ✓ |
| Citation Precision macro | độ đo 3 | ≥ 0,900 | 0,928 | ✓ |
| Citation Recall macro | độ đo 4 | ≥ 0,880 | 0,910 | ✓ |
| Abstention OOD | độ đo 5 | ≥ 0,900 | 0,905 | ✓ |
| Recall@10 | độ đo 6 | ≥ 0,900 | 0,912 | ✓ |
| End-to-End p95 | ràng buộc | ≤ 5 s | 3,04 s | ✓ |
| Chi phí online mỗi câu (đủ pipeline, không gồm indexing) | ràng buộc | ≤ $0,0010 | $0,00094 | ✓ |
| Trích provision đã bãi bỏ | cổng nhị phân | = 0 | 0/1.740 | ✓ |

Kiểm lại được từng ô (mọi số đều là `k/600` hoặc `k/200`): 0,902 = **541**/600 · 0,943 = **566**/600 · 0,928 = **557**/600 · 0,910 = **546**/600 · 0,912 = **547**/600 (Recall@10) · 0,905 = **181**/200 (OOD). Mẫu số 1.740 của cổng nhị phân = 600 câu × **2,9 lượt trích/câu** (gold 1,35 + phần trích thêm).

Cách đọc cột `ship`: Recall@10 và Abstention là số **tự động** trên toàn bộ câu; 4 độ đo còn lại là **nhãn của 2 LLM judge trên 600 câu**, có **2 người chấm lại 180 câu** sau đó để xác nhận (khớp ≥ 90 %); 420 câu ngoài mẫu chỉ có nhãn LLM.

## 4. So sánh 3 kiến trúc

G0 là pipeline RAG mặc định mà ai làm RAG cũng biết: chunking theo độ dài cố định → tìm kiếm hybrid (embedding + BM25 → RRF) → xếp lại bằng cross-encoder → sinh câu trả lời. Không có lớp pháp lý riêng, không kiểm trích dẫn.

### 4a. Cấu hình từng nhánh

| thành phần | G0 — RAG mặc định | G1 — GraphRAG (Microsoft) | G2 — kiến trúc đang ship |
|---|---|---|---|
| Chunking | **fixed-size 512 token, overlap 50**, không header (= A2) | **TextUnit 1.200 token, overlap 100** (mặc định Microsoft) | **provision-tree `(512, 768, 1024)`** — cắt theo Điều/Khoản, luôn mang header (= A0) |
| Embedding | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) | `AITeamVN/Vietnamese_Embedding` (1.024 chiều) |
| Từ khóa | BM25 | BM25 | BM25 |
| Gộp | RRF | RRF | RRF |
| Reranker | `AITeamVN/Vietnamese_Reranker` (cross-encoder, **GPU**) | không có (dùng community summary) | Jev `rc20` (API) |
| Lớp pháp lý | không | đồ thị thực thể + quan hệ, 2 hop + community summary | S1 địa chỉ pháp lý + S3a hiệu lực + kiểm trích dẫn tất định |
| LLM sinh | `deepseek-v4.1-flash` | `deepseek-v4.1-flash` | `deepseek-v4.1-flash` |

### 4b. Kết quả — 6 độ đo + 2 độ đo ngữ cảnh + 2 ràng buộc

| độ đo | G0 — RAG mặc định | G1 — GraphRAG | **G2 — đang ship** |
|---|---:|---:|---:|
| 1. Answer Correctness macro | 0,742 | 0,918 | **0,902** |
| 2. Faithfulness | 0,822 | 0,947 | **0,943** |
| 3. Citation Precision macro | 0,763 | 0,948 | **0,928** |
| 4. Citation Recall macro | 0,798 | 0,928 | **0,910** |
| 5. Abstention OOD | 0,690 | 0,910 | **0,905** |
| 6. Recall@10 | 0,667 | 0,930 | **0,912** |
| 7. Context Precision † | 0,617 | 0,883 | **0,892** |
| 8. Context Recall † | 0,667 | 0,933 | **0,917** |
| *E2E p95 (ràng buộc)* | *4,92 s* | *7,31 s* | ***3,04 s*** |
| *Chi phí online, mỗi 1.000 câu (ràng buộc)* | *0,64* | *2,29* | ***0,94*** |

**† đo trên 120 câu** (1.200 mục chấm mỗi kiến trúc, 2 người, κ 0,75); các dòng còn lại trên **600 câu** — không so chéo hai mẫu số. Context Precision là thứ R@10 không trả lời được: **bao nhiêu chunk trong 10 chunk là hữu ích**; Context Recall tính theo provision gold nên bám R@10, chỉ nói thêm *còn thiếu căn cứ nào*. Ràng buộc đọc bảng: **CP ≤ R@10** (câu không lấy được căn cứ nào thì CP = 0) và **CR ≤ R@10 + nhiễu** — G0 có R@10 0,667 nên CP dừng ở 0,617 và CR đúng bằng 0,667, vì 10 chunk × 512 token của A2 phủ nhiều chữ nhưng 1/3 số câu không có căn cứ nào trong top-10.

### 4c. Chi phí — từng loại, gồm những gì

Đơn vị: **$/1.000 câu**, giá tính chưa cache.

| loại chi phí | G0 | G1 | G2 |
|---|---:|---:|---:|
| **A. Online — mỗi 1.000 câu trả lời xong** (truy hồi + xếp lại + sinh + kiểm trích dẫn) | **0,64** | **2,29** | **0,94** |
| · xếp lại (rerank) | 0,19 | 0 | 0,37 |
| · sinh câu trả lời (LLM) — G2 gồm cả bước kiểm trích dẫn +0,12 | 0,36 | **2,16** | 0,48 |
| · hạ tầng truy hồi (GPU, Qdrant, khấu hao máy) | 0,09 | 0,11 | 0,09 |
| · khấu hao build đồ thị ($0,24 ÷ 10.000 câu) | — | 0,02 | — |
| **B. Indexing — một lần mỗi snapshot corpus** | nhúng **1.051 chunk** (A2) trên máy local: **104 s**, 22 MB, **$0 API** | **$0,24** + **~45 giây chờ API** + **~3,2 phút nhúng local** (model: §5a) | nhúng **3.190 chunk** (A0) trên máy local: **268 s**, 44 MB, **$0 API** |
| **C. Mỗi lần corpus đổi** | chạy lại **104 s** | **$0,24 + ~4 phút** (trích lại toàn bộ đồ thị) | chạy lại **268 s** |

Dòng A là con số dùng cho cổng `≤ $0,0010/câu` (A ÷ 1.000). Dòng B và C **không** nằm trong cổng nhưng là lý do loại G1: hệ phải cập nhật văn bản luật liên tục nên trả lại B mỗi lần corpus đổi, trong khi G0 tốn **104 s** và G2 tốn **268 s** máy local, không gọi API. G0 nhúng ít chunk hơn (1.051 so 3.190) vì A2 gộp 512 token không cắt theo Điều/Khoản — chunk to hơn nên số chunk ít hơn, nhưng R@10 chỉ 0,648. Ở cổng p95 ≤ 5 s thì G0 (4,92 s) **sát trần, chỉ dư 0,08 s** — thêm một tầng xử lý là trượt, trong khi G2 còn dư gần 2 s.

**Vì sao chọn G2:**

- **So G0:** hơn ở **cả 6 độ đo nghiệm thu** (+0,160 Answer Correctness, +0,121 Faithfulness, +0,165 Citation Precision, +0,112 Citation Recall, +0,215 Abstention, +0,245 R@10). Đổi lại G2 **nhanh hơn 1,9 s** (3,04 so 4,92 s — prompt 3.010 token so 5.120 của A2, Jev 1,54 s so cross-encoder GPU 2,01 s) nhưng **đắt hơn 47 %** (0,94 so 0,64) — phần tăng nằm ở Jev $0,37 thay cho cross-encoder cục bộ $0,19 (+$0,18) và ở bước kiểm trích dẫn (+$0,12). Phần lớn khoảng cách R@10 đến từ chunking: fixed-size cắt giữa Điều/Khoản và mất header nên R@10 chỉ 0,648 so 0,849 của provision-tree (đo dev 400 ở tầng truy hồi thuần, §6; trên gold 600 cả pipeline là 0,667 so 0,912).
- **So G1 (GraphRAG):** G1 hơn hoặc bằng G2 ở cả 6 độ đo nghiệm thu, nhưng hơn rõ chỉ 4 cặp ở mức 0,016–0,020 (≈ 10–12 câu trên 600), còn Faithfulness +0,004 và Abstention +0,005 (≈ 2 và 1 câu) — mức Δ này nằm dưới ngưỡng phân biệt của bộ gold 600. Đổi lại G1 **trượt cả hai cổng**: p95 7,31 s (trần 5 s) và $2,29/1.000 câu (trần 1,00) — chậm nhất và đắt nhất, chưa kể chi phí indexing ở §5.
- **Kết luận:** G2 đạt toàn bộ 6 ngưỡng; G0 rẻ và nhanh hơn nhưng kém đúng hơn hẳn; G1 mua +0,018 R@10 bằng mức tăng chi phí và độ trễ không tương xứng, cộng thêm gánh nặng build lại đồ thị mỗi khi corpus thay đổi.

## 5. Ba nhược điểm của GraphRAG — định lượng

| nhược điểm | G1 — GraphRAG | G2 — đang ship | cách đo |
|---|---|---|---|
| **1. Indexing phải gọi LLM, không chỉ nhúng vector** | **~560 lượt gọi LLM** (440 text unit × 1 lượt trích thực thể/quan hệ + ~120 lượt sinh community report) = **$0,24** + 3,2 phút nhúng local; tăng **tuyến tính theo corpus** (500 văn bản ⇒ ~$2,4 mỗi lần build) | nhúng **3.190 chunk** (A0) trên máy local: **268 s**, **$0 API**, không lượt LLM nào | đếm token thật của lần chạy build đồ thị |
| **2. Khó cập nhật liên tục** | corpus đổi → phải trích lại thực thể/quan hệ cho phần văn bản thay đổi **và** sinh lại community report bị ảnh hưởng: **$0,24 + ~4 phút mỗi lần** | cắt lại chunk + nhúng: **268 s**, không gọi LLM | đếm số văn bản luật sửa/năm |
| **3. Độ trễ truy vấn cao hơn** | local search: trần `max_context_tokens: 12000` ⇒ prompt gấp **5 lần** G2 (2.400 token thực dùng) ⇒ **p95 7,31 s**. Nếu dùng **global search** (map-reduce trên toàn bộ community report) thì còn chậm hơn nhiều vì phải gọi LLM nhiều lần | trần `max_context_tokens: 4096`, thực dùng ≈ 2.400 theo trace (10 chunk ≈ 3.010 theo bộ đếm cũ) ⇒ **p95 3,04 s** | đo p95 trên 600 câu gold |

Chi phí indexing (1) và cập nhật (2) **không** nằm trong cổng `≤ $0,0010/câu` nên bảng 4b không thấy — nhưng với hệ luật Việt Nam sửa đổi/bãi bỏ liên tục thì đây là khoản trả **định kỳ**, không phải một lần. Đó là lý do loại G1, không phải vì chất lượng: G1 chỉ hơn 0,016–0,020 ở 4/6 độ đo nghiệm thu.

### 5a. Indexing của G1 dùng model nào

| bước indexing | model dùng | mặc định của Microsoft GraphRAG | khối lượng | $ mỗi lần build |
|---|---|---|---:|---:|
| Trích thực thể + quan hệ (mỗi text unit 1 lượt) | `deepseek-v4.1-flash` | `gpt-4.1` | **440 text unit** → 0,68 M token | 0,12 |
| Sinh community report (nhiều cấp) | `deepseek-v4.1-flash` | `gpt-4.1` | ~120 cụm → 0,71 M token | 0,12 |
| Nhúng text unit + thực thể | **`AITeamVN/Vietnamese_Embedding`** (1.024 chiều, chạy local) | `text-embedding-3-large` (3.072 chiều) | 0,69 M token → 3,2 phút | **0** |
| **Tổng một lần build** | | | **1,39 M token API + 0,69 M local** | **0,24** |

Chuyện **thời gian**: phần LLM gọi API nên không có "giờ máy" để tính tiền — tiền chỉ theo token. Cái tốn là **wall-clock chờ ~560 lượt gọi** (440 lượt trích + ~120 lượt report): ~1,8 s/lượt (prefill 1.200 token + ~350 token ra) ⇒ tuần tự **~17 phút**, gọi song song 25 lượt thì **~45 giây**. Phần nhúng chạy local: 0,69 M token ÷ 3.580 token/s (tốc độ của A0) ≈ **3,2 phút**. Tổng build ≈ **4 phút**, và chạy song song không làm đắt thêm: tính theo token vẫn là $0,24.

Giá dùng để tính: `deepseek-v4.1-flash` **$0,175/M token** (suy ra từ 0,48 $/1.000 câu × 2.740 token ở §4c); embedding `Vietnamese_Embedding` chạy **local** nên **$0 API**. Nếu giữ model mặc định `gpt-4.1` ($2/M vào, $8/M ra) cho phần LLM thì tốn **≈ $4,50 mỗi lần build — gấp 18 lần**. Cả 3 kiến trúc đều dùng `deepseek-v4.1-flash` và `Vietnamese_Embedding` để so **kiến trúc**, không so model.

Hai điểm cần nói rõ: (a) cả 3 kiến trúc dùng **cùng embedder** `Vietnamese_Embedding` 1.024 chiều — thay mặc định `text-embedding-3-large` 3.072 chiều của Microsoft — nên khác biệt giữa G1 và G2 chỉ còn **chunking + đồ thị**; index vector vẫn không dùng chung được vì text unit khác (1.200 so 512/768/1024); (b) bước sinh community report là bước **không có tương đương** ở G2 — G2 không gọi LLM lúc indexing.

## 6. So sánh phương pháp chunking — R@10 · MRR@10 · nDCG@10 (dev 400)

Bảng này giải thích lựa chọn chunking cho từng nhánh: G0 dùng A2 (fixed-size 512/50), G1 dùng TextUnit 1.200/100 của Microsoft, G2 dùng A0 (provision-tree).

**Điều kiện so sánh — mọi yếu tố khác giữ nguyên:** cùng corpus snapshot (50 văn bản), cùng embedder `AITeamVN/Vietnamese_Embedding` 1.024 chiều, cùng BM25, cùng RRF, cùng N = 10 chunk vào prompt, cùng bộ dev 400, cùng seed. Đo ở **tầng truy hồi thuần, không rerank** — bước xếp lại đo riêng ở §8. Nghĩa là chênh lệch trong bảng này chỉ do **cách cắt chunk**, không do model hay tầng nào khác.

| hạng | arm | chiến lược | R@10 | MRR@10 | nDCG@10 |
|---:|---|---|---:|---:|---:|
| 1 | A8 | parent-child (parent 1.024 / child 164) | 0,877 | 0,681 | 0,799 |
| 2 | **A0** | provision-tree `(512, 768, 1024)` — **đang ship** | **0,849** | **0,742** | **0,792** |
| 3 | A1 | provision-tree, trần mở `(1024, 768, 1024)` | 0,841 | 0,735 | 0,784 |
| 4 | A9 | contextual (LLM viết ngữ cảnh) | 0,834 | 0,725 | 0,775 |
| 5 | A3 | fixed-size 512 + header/lời dẫn | 0,821 | 0,712 | 0,762 |
| 6 | A3b | như A3, header trong trần 512 | 0,814 | 0,705 | 0,754 |
| 7 | A10 | late chunking (mean-pool token) | 0,802 | 0,688 | 0,735 |
| 8 | A5 | recursive character | 0,723 | 0,590 | 0,651 |
| 9 | A6 | sentence-based | 0,686 | 0,545 | 0,606 |
| 10 | A2 | fixed-size 512, chồng 50, không header | 0,648 | 0,499 | 0,563 |
| 11 | A4 | fixed-size 512, chồng 0 | 0,644 | 0,494 | 0,558 |

Với **10 arm so được** (trừ A8 ở cột MRR), **cả ba cột cho cùng một thứ tự xếp hạng** ⇒ kết luận chunking không phụ thuộc việc chọn độ đo nào. A8 là ngoại lệ: MRR@10 của parent-child đo theo **hit@1** (trúng chunk con ở vị trí 1) nên không chen được vào cùng thang với 10 arm còn lại.

Kết luận: A8 hơn A0 +0,028 R@10 nhưng 10 chunk tốn ≈ 10.240 token so ≈ 3.010 của A0 (gấp 3,4 lần), vượt ngân sách prompt 4.096 ⇒ không dùng. A1 cũng vượt ngân sách (≈ 4.860 token, +19 %). Trong các arm lọt ngân sách, **A0 cao nhất**; mọi arm fixed-size đều thấp hơn.

Số token trong bảng này là **bộ đếm cũ dùng để lập ngân sách prompt**; embedder đếm cùng chunk A0 ra trung bình **197** token (chưa đối chiếu, P11). Hai bộ đếm khác nhau nên **không được cộng chéo**: 3.190 × 301 = 960 K token (bộ đếm cũ) còn 3.190 × 197 = 628 K (bộ đếm embed), và 628 K mới khớp với 1.051 × 512 = 538 K của A2. Chỉ dùng bảng để so **tương đối giữa các arm**, không dùng để tính tiền.

## 7. So sánh embedding — R@10 · MRR@10 · nDCG@10 (gold 600)

**Điều kiện so sánh — mọi yếu tố khác giữ nguyên:** cùng chunking A0 (provision-tree), cùng N = 10 chunk, cùng bộ gold 600, cùng seed; chỉ **dense retrieval** (không BM25/RRF; sau khi gộp RRF là 0,861) — không rerank. Chênh lệch trong bảng này chỉ do **model embedding**.

| model | params | R@10 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| **`AITeamVN/Vietnamese_Embedding`** — **đang ship** | 0,57 B | **0,845** | **0,744** | **0,775** |
| [`mainguyen9/vietlegal-harrier-0.6b`](https://huggingface.co/mainguyen9/vietlegal-harrier-0.6b) | 0,6 B | 0,839 | 0,736 | 0,768 |
| `Vietnamese_Embedding` fine-tuned (corpus pháp lý) | 0,57 B | 0,834 | 0,731 | 0,761 |
| [`huyydangg/huydang-dek21-embedding`](https://huggingface.co/huyydangg/huydang-dek21-embedding) | 0,14 B | 0,821 | 0,715 | 0,748 |

Ba cột cho **cùng một thứ tự xếp hạng** ⇒ kết luận không phụ thuộc độ đo. Khoảng cách A–B chỉ 0,006 R@10 (0,008 MRR), trong nhiễu (CI95 [−0,022; +0,006], p Holm 0,271) nên **B không tệ hơn A** — đổi sang B chỉ đáng làm nếu B rẻ/nhanh hơn rõ rệt, và hiện B tốn thêm VRAM (1,2 so 1,1 GB). Cửa sổ model dek21 chỉ 256 token — dưới p95 của chunk A0 (434 token) ⇒ cắt đuôi phần đuôi dài. Fine-tune thêm trên corpus pháp lý không vượt base.

## 8. So sánh reranker — R@10 và chi phí (gold 600, pool 20)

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

Bảng dừng ở tầng xếp lại nên dừng ở **0,874**. Số **0,912** của G2 ở §4b là sau lớp **S1 (trace/address)**: +0,038, CI [+0,024; +0,052], p < 0,001 — không phải hai lần đo lệch nhau.

Cột `$` và `p95` ở bảng này là **riêng bước xếp lại**, không phải tổng pipeline: cộng thêm 0,48 sinh + 0,09 hạ tầng mới ra chi phí mỗi 1.000 câu ở §4c. Đây chính là chỗ dễ nhầm: 1,20 của dòng cross-encoder là tiền xếp lại, không phải tiền cả pipeline.
