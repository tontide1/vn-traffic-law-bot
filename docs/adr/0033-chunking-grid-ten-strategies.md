---
status: accepted
date: 2026-11-16
---

# Lưới chunking mười chiến lược, so đầy đủ từng cặp — đăng ký trước (mở rộng ADR-0029)

ADR-0029 đăng ký bốn arm cắt chunk (A0/A1 cây provision, A2/A3/A3b cửa sổ trượt) và đã chạy xong dev + gold
(`p6-04`, `p6-05`). Lượt đo đó trả lời đúng một câu: "cây provision có hơn cửa sổ trượt không". Nó không trả lời
được câu hội đồng hay hỏi nhất: "**vì sao không dùng cách chia chunk phổ biến khác**". Chủ dự án chốt 16/11/2026 mở
lưới thành **mười chiến lược** (danh sách của chủ dự án, bỏ GraphRAG, bỏ Agentic — xem "Considered Options").

Khung kỹ thuật đã có, không phải dựng lại: `scripts/build_window_artifacts.py` (1.015 dòng) đã có `_stream` (nối text
theo `doc_id`, không vượt ranh giới văn bản), `_coverage` (bản đồ phủ provision dựng **lúc cắt**), `_window_status`,
`_chunk_record`, `_diagnose_windows` (ba chẩn đoán biên), cộng bất biến sha256 của `provisions.jsonl`. Mỗi chiến lược
mới = **một hàm cắt mới trên cùng `DocStream`**, tái dùng nguyên luật trúng theo span của ADR-0029.

**Đăng ký trước.** Tệp này phải **commit trước** lượt đo đầu tiên của arm mới. Sau khi có số: không đổi định nghĩa
arm, ngưỡng, đơn vị xếp hạng, luật đọc số hay ngân sách. Kết quả âm vẫn báo cáo (ADR-0019).

## Quyết định

### 1. Mười chiến lược, và mỗi hàng phải khai "đổi cái gì"

Cột cuối là bắt buộc trong mọi bảng kết quả: nó chặn kiểu so sai đơn vị ("cắt" so với "đổi vector" so với "đổi đơn
vị xếp hạng" không cùng bản chất).

| arm | chiến lược (theo tên chủ dự án) | đổi cái gì | định nghĩa đăng ký | trạng thái |
|---|---|---|---|---|
| **A0** | Document-Aware / Structure-Based | cắt | cây provision `ChunkConfig(512, 768, 1024)` (ADR-0016) | đã có |
| **A1** | như A0, trần mở | cắt | `ChunkConfig(1024, 768, 1024)` | đã có |
| **A2** | Sliding Window | cắt | 512 token, chồng 50, không header | đã có |
| **A3** | Sliding Window + header | cắt + nội dung | như A2, header ngoài trần 512 | đã có |
| **A3b** | như A3, header trong trần | cắt + nội dung | header tính trong 512 | đã có (biến thể của A3) |
| **A4** | Fixed-Size | cắt | 512 token, chồng **0** (stride = trần), không header | **mới, P1** |
| **A5** | Recursive Character Splitting | cắt | tách đệ quy theo thứ tự `["\n\n", "\n", ". ", "; ", ", ", " "]`, gom tới 512 | **mới, P1** |
| **A6** | Sentence-Based | cắt | tách câu bằng regex tất định + guard (không cắt sau dấu phân cách nghìn `1.000.000`, không cắt giữa số hiệu `168/2024/NĐ-CP`), gom câu tới 512 | **mới, P1** |
| **A8** | Parent-Child / Small-to-Big | **đơn vị xếp hạng** | con = lá (Điểm nếu có, không thì Khoản), mang `parent_id` (Khoản) + `root_id` (Điều); xếp hạng theo **parent** (điểm parent = max điểm con, khử trùng parent) | **mới, P1** |
| **A7** | Semantic Chunking | cắt + embedding câu | nhúng từng câu (model corpus, không prefix); cắt tại vị trí `1 − cos(câu i, câu i+1) ≥ Q90` của phân bố khoảng cách **trong cùng văn bản**; gom giữa hai điểm cắt tới 512; câu dài hơn 512 cắt theo luật A6 | **mới, P2** |
| **A9** | Contextual Retrieval | **nội dung** | LLM (model sản phẩm `deepseek/deepseek-v4.1-flash-1017`, effort `low`, prompt đóng băng trong artifact) viết 1–2 câu bồi cảnh cho mỗi chunk A0; text dùng cho **cả BM25 và dense** = bồi cảnh + text chunk; kết quả **cache ra jsonl** trong artifact | **mới, P2** |
| **A10** | Late Chunking | **cách tạo vector** | đơn vị nhúng = **một Điều**; Điều > 2048 token cắt thành cửa sổ 2048 (ghi % Điều bị ảnh hưởng); vector chunk = mean-pool token embedding trong span của chunk con (ranh giới vẫn của A0), chuẩn hoá L2 | **mới, P2** |

Không đổi tên cũ: A0–A3b giữ nguyên để mọi số đã công bố còn đối chiếu được.

### 2. Thứ tự và cắt phase

- **P1 (không tốn tiền, chỉ GPU + CPU):** A4, A5, A6, A8. Dựng artifact + index + eval dev, dùng lại `build_window_artifacts.py`.
- **P2:** A7 (cần GPU để nhúng câu), A9 (cần LLM), A10 (cần token-level embedding).
- Chủ dự án duyệt **không giới hạn giờ GPU** (16/11/2026). Tiền: mọi chi phí đo mới **< $1,0**; nếu ước tính vượt
  $1,0 thì **dừng và hỏi chủ dự án** trước khi gọi. Ước tính A9: 3.190 chunk × ~$0,0002 ≈ **$0,6**; A7/A10 = $0.

### 3. Đo và đọc số

- **Dev 255 câu** (256 dòng gold trừ 1 provision không thể trúng — dùng đúng mẫu số của `p6-04`/`p6-06`/`p6-07`).
- **Hai ngân sách, báo cả hai** (ADR-0018): `N = 10` chunk và equal-token ~2.000.
- **Metric chính:** R@10 với X = 1,0 theo luật trúng span của ADR-0029. Metric phụ: R@5, MRR, nDCG@10, X = 0,5.
  A8 dùng thêm ngân sách "10 parent" và báo song song ngân sách equal-token trên text parent.
- **So sánh: đầy đủ mọi cặp** (chủ dự án chốt 16/11/2026), paired bootstrap 1.000 mẫu qua `scripts/compare_arms.py`,
  **hiệu chỉnh Holm** trên toàn bộ cặp trong cùng một metric; báo cả p thô và p hiệu chỉnh.
- **Nhãn mỗi cặp:** `hơn` / `kém` / `không tách được ở n = 255` (CI95 sau hiệu chỉnh chứa 0). Tiền lệ: `p6-07` và
  `p6-10` đã dùng đúng ba nhãn này; "không đọc được độ dốc" là câu trả lời hợp lệ. PLAN đã ghi không kết luận từ
  chênh lệch dưới ~5 điểm ở n = 100–255.
- **Gold:** một lượt retrieval-only duy nhất cho **mọi** arm đăng ký ở đây, không lọc theo kết quả dev (tránh thiên
  lệ chọn arm sau khi thấy dev). Không chạy answer-level gold cho arm mới.

### 4. Chẩn đoán biên cho mọi arm

Tái dùng ba phép đếm của `p6-02`, báo cho từng arm: % chunk cắt **giữa** provision, % chunk **mất lời dẫn Khoản**,
tỷ lệ **số tiền ở lời dẫn Khoản** được bảo toàn (phép đếm 214/2.863 của ADR-0016, bằng `extract_legal_numbers`).
A8 báo thêm **Parent-Child Coverage** (% lá có parent hợp lệ, % parent có ≥1 lá được truy hồi).

### 5. Bất biến (vi phạm là abort, không bỏ qua bằng cờ)

- `sha256(provisions.jsonl)` trùng bản `2026-10-08@bfc575b04422`; giữa các arm **chỉ `chunks.jsonl` khác**, mọi tệp
  khác copy byte-identical.
- Đọc từ `provisions.jsonl` đã commit, **không parse lại** HTML/PDF.
- Bản đồ phủ dựng lúc cắt; không suy phủ bằng so chuỗi (NĐ 168 có 60 đoạn trùng nội dung — ADR-0016).
- Token đếm bằng `corpus/embed_tokenizer.count_tokens`.
- Không đụng `Retriever.search()` của sản phẩm, không bung một cửa sổ thành nhiều mục hạng. A8 chỉ đổi **script đo**
  (`eval.py`/`eval_retrieval.py`), không đổi đường chạy sản phẩm.

## Considered Options

- **Agentic / LLM-based chunking (chiến lược 8 trong danh sách chủ dự án)** — **loại**. Corpus đã có cấu trúc pháp lý
  tường minh (32.040 dòng provision, `kind ∈ {article, clause, item}`), nên phần lớn "ranh giới do model đề xuất" sẽ
  tái tạo A0 với giá ~$0,5–1 và **không tái lập từng bit**. Mở lại khi có người chấm ranh giới độc lập và ngân sách
  riêng cho một lượt thăm dò hẹp (20 văn bản).
- **GraphRAG (entity/claim graph)** — **loại** khỏi lưới này. Graph có sẵn (`relations.jsonl` + view `relations_both`)
  đã được đo ở S2 của RQ1; graph do LLM trích xuất trên 32.040 provision là dự án nhiều ngày + tiền riêng, ghi thành
  hướng sau bảo vệ.
- **Late chunking "toàn văn bản"** — **không làm được**: model `AITeamVN/Vietnamese_Embedding` có trần train 2048
  token (MEMORY), văn bản dài hơn nhiều lần. A10 vì vậy đơn vị là Điều + cửa sổ 2048, và phải báo % bị ảnh hưởng.
  Nếu kênh token-level của `sentence-transformers` không trả hidden state theo token cho model này thì A10 hạ xuống
  "embedding của cửa sổ 2048" và **phải ghi rõ là biến thể yếu hơn** — không được gọi là late chunking đầy đủ.
- **Chỉ so với A0 rồi hiệu chỉnh Holm trên 9 phép so** (đề xuất ban đầu của agent) — chủ dự án chọn **so đầy đủ mọi
  cặp** để có cái nhìn khách quan. Hệ quả đã biết trước: 45+ cặp, hiệu chỉnh bội mạnh ⇒ nhiều cặp sẽ mang nhãn
  "không tách được"; đó là kết quả, không phải lỗi.

## Hệ quả

- Số arm tăng từ 4 lên 11 cấu hình; mỗi arm cần artifact + collection Qdrant riêng (chỉ `chunks.jsonl` khác).
- A9 không tái lập từng bit: cache jsonl là **artifact**, phải commit hoặc lưu cùng báo cáo; mọi chương trích A9 phải
  nêu model + ngày gọi.
- A8 đổi **đơn vị xếp hạng** ⇒ Δ của nó trộn hai hiệu ứng (ranh giới cắt và đơn vị). Mọi kết luận về A8 phải nói rõ
  điều này; muốn tách hai hiệu ứng thì cần thêm arm "A0 + xếp hạng theo parent" (không đăng ký ở lượt này).
- A7 phụ thuộc ngưỡng Q90; đổi ngưỡng là arm khác, phải đăng ký mới (cùng luật ADR-0029).
- Chi phí tiền của lượt này: A9 ≤ $0,6, cộng phần faithfulness ở ADR-0032 ≤ $0,15 ⇒ **≤ $0,75 < $1,0**.

## Addendum 16/11/2026 — sửa 5 blocker của phần đăng ký trước, trước lượt eval đầu tiên

Review độc lập (`artifacts/review-adr-0032-0033.md`) tìm 5 lỗ thuộc loại **không sửa được sau khi có số**. Addendum này
chốt chúng. Artifact A4/A5/A6 **đã dựng** (`artifacts/p6-strategy/`, 16/11/2026) nhưng **chưa có metric truy hồi nào**;
index đang chạy khi addendum này được viết.

**B1. Mẫu số: mọi arm chạy `--drop-gold`, không đọc `missing` theo từng arm.** Theo ADR-0013 addendum 04/11/2026, bảng
RQ4 nhiều arm phải loại **cùng một câu** ở **mọi** arm, nếu không Δ không đọc được (gold `151/2024/NĐ-CP:Điều25.Khoản1`
bị loại ở A0 nhưng được giữ ở arm có span phủ `Điều25`). Vì vậy:

- Lệnh bắt buộc: `--drop-gold devset-v1-llm-addr:4 151/2024/NĐ-CP:Điều25.Khoản1` ⇒ **255 câu / 334 gold tuple / 237
  provision gold duy nhất**, in mẫu số ngay dưới mọi bảng của RQ4.
- Cấm đọc cột `excluded_unretrievable` của từng arm như thể là mẫu số chung; cờ này **không** dùng cho RQ1/RQ2/RQ3.
- Vì A8 xếp hạng theo parent, mẫu số gold tuple của A8 vẫn là **provision** (gold ở mức provision), không phải parent —
  parent chỉ là đơn vị xếp hạng.

**B2. A8 có độ sâu truy hồi đăng ký: depth = 40 chunk.** `eval_retrieval.py:646,742` đặt `depth = max(ks)` rồi
`budget = depth`, còn `retriever.py:1375` cắt `state.candidates[: cfg.budget]` ⇒ nếu chạy `--k 10` thì mỗi câu chỉ có 10
chunk, gộp theo parent còn ~4–7 parent và "ngân sách 10 parent" **không thể** đạt. Đăng ký:

- A8 truy hồi ở **depth = 40 chunk** (đăng ký trước, không suy từ k), rồi khử trùng theo parent theo thứ hạng chunk để
  lấy tối đa **10 parent**; báo kèm số parent thực có sau khử trùng ở từng câu (và phân bố).
- A8 **không** so ở ngân sách `N = 10` **chunk** của ADR-0018 (không cùng đơn vị); chỉ so ở ngân sách "10 parent" và
  equal-token tính trên token **parent**. Các arm còn lại giữ nguyên hai ngân sách cũ.

**B3. A8 đổi cả cách cắt, không chỉ đơn vị xếp hạng.** Cột "đổi cái gì" của A8 sửa từ `đơn vị xếp hạng` thành
**`cắt + đơn vị xếp hạng`**, và định nghĩa bổ sung:

- Con = lá provision (Điểm nếu có, không thì Khoản); con **≤ 768 token tính cả header** (header như A0: nhãn văn bản +
  tiêu đề Điều + lời dẫn Khoản); con > 768 tách theo đúng luật `chunker` như A0 và **mọi mảnh giữ** `parent_id` +
  `root_id` của lá gốc.
- Mọi kết luận về A8 phải nêu rằng Δ của nó trộn hai hiệu ứng (ranh giới cắt + đơn vị), đúng như §Hệ quả đã ghi.

**B4. A5/A6 tất định ở biên.** Đăng ký nguyên văn:

- **A6 = `corpus/chunker.sentence_pieces`** (`chunker.py:80-110`): cắt sau `[.;:]` **chỉ khi** có `\s+` theo sau **và**
  ký tự kế tiếp là chữ hoa, chữ số, hoặc một trong `“‘"'(`. Hệ quả: `1.000.000` không bị cắt (không có `\s+`), còn
  `168/2024/NĐ-CP.` chỉ cắt khi câu sau mở đầu bằng chữ hoa/số. Đây là **cùng một luật** với chunker, không phải regex
  thứ hai.
- **A5** dùng `SEPARATORS = ("\n\n", "\n", ". ", "; ", ", ", " ")` theo thứ tự, hết dấu phân cách thì chia đôi.
- Mảnh quá cỡ ở A5, A6 (và câu > 512 token ở A7) đi qua **`_halve`** — chia đôi **theo ký tự**, có thể cắt giữa từ.
  Đây là hành vi **được đăng ký**, không phải lỗi; nó xảy ra ở tỷ lệ rất nhỏ và phải báo số mảnh bị chia đôi.

**B5. Họ hiệu chỉnh Holm = đúng 66 cặp, mỗi metric một họ.** Bảng có **12 cấu hình** (A0, A1, A2, A3, A3b, A4, A5, A6,
A7, A8, A9, A10) ⇒ C(12,2) = **66 cặp**; A3b **có mặt** trong họ (giữ vai "lượt nhạy cảm của A3" như ADR-0029, nhưng ở
đây vì so đầy đủ nên phải nằm trong họ hiệu chỉnh — nếu loại A3b thì phải khai thành họ 55 cặp **trước** lượt so).

- Họ riêng cho **từng metric** (`R@10` X=1,0; `R@5`; `MRR`; `nDCG@10`; `R@10` X=0,5) và **riêng cho từng ngân sách**
  (N=10, equal-token) ⇒ 10 họ, mỗi họ 66 cặp.
- Nhãn `hơn` / `kém` chỉ khi **p sau Holm < 0,05**. CI95 báo **thô** (1 000 mẫu bootstrap); cấm gọi CI đó là "CI sau
  hiệu chỉnh" — Holm hiệu chỉnh p, không hiệu chỉnh khoảng tin cậy.
- Cặp còn lại mang nhãn `không tách được ở n = 255`.

**B6. `money_kept` lấy mốc A0, không lấy 214/2.863.** Đại lượng dùng ở §4 là `money_kept` của `p6-02`: mẫu số = **số
tiền** trích bằng `extract_legal_numbers`, mốc **A0 = 607/607 (1,0000)** (`artifacts/p6-strategy/report.json` cùng phép
đếm). Con số **214/2.863 của ADR-0016** có mẫu số là **chunk** trong một phép mô phỏng 25 file HTML ⇒ chỉ là tham chiếu,
**không phải mốc so**, không được trừ hay chia với `money_kept`.

**B7. Ngân sách A9: số học sửa lại, và có cổng dừng.** 3.190 chunk × $0,0002 = **$0,638** (không phải "≤ $0,6");
cộng faithfulness ≤ $0,15 ⇒ **$0,788 < $1,0**. Đơn giá $0,0002/chunk là **ước lượng**, không có bảng giá trong repo ⇒
bắt buộc: chạy **probe 100 chunk đầu**, đo `usage.cost` thật; nếu ngoại suy vượt ước tính 20 % **hoặc** tổng dự kiến
> $1,0 thì **dừng và hỏi chủ dự án** trước khi chạy tiếp. Mọi câu lỗi/timeout/rỗng dùng text trần, đếm vào `ctx_failed`,
báo cạnh bảng (`max_tokens = 96`, 1 lần thử lại, prompt chứa nhãn Điều + text `doc_id` cắt theo `max_seq_length`).

**B8. A10: kiểm kênh token-level trước, pooling khác A0, có luật cho chunk vắt mốc 2048.** Repo **chưa** có chỗ nào gọi
token-level embedding (`embed_index.py:95-119` chỉ `model.encode(...)`), và pooling của model là **CLS + L2**, còn A10
đăng ký **mean-pool**. Vì vậy:

- **Probe 20 câu trước**: gọi `model[0].auto_model(..., output_hidden_states=True)`; ghi kết quả vào Comments. Không lấy
  được hidden state theo token ⇒ hạ cấp theo đúng câu ở Considered Options ("embedding của cửa sổ 2048") và **ghi rõ là
  biến thể yếu hơn**.
- Vector chunk = **mean-pool token trong span của chunk**, chuẩn hoá L2; **khác CLS của A0** (phải nêu khi so sánh).
  Text Điều **không** chứa header.
- Chunk vắt qua ranh giới cửa sổ 2048: pool **theo từng cửa sổ** rồi lấy **trung bình có trọng số độ dài** của các vector
  đã pool, chuẩn hoá lại.
- A10 **dùng lại `chunks.jsonl` của A0** (không dựng artifact chunk mới) nhưng cần **collection Qdrant riêng**.

**B9. A7 (semantic) chốt hàm phân vị và luật câu quá cỡ.** Q90 = `_pct(distances, 0.90)` **nội suy tuyến tính**
(`scripts/eval_retrieval.py:_pct`), tính trên **toàn bộ** khoảng cách cặp câu liền kề trong cùng `doc_id`; khoảng cách =
`1 − cos`; cắt khi khoảng cách ≥ Q90. Câu > 512 token đi qua `_halve`. A7 **không** header.

**B10. Công cụ so đầy đủ chưa tồn tại — phải có trước lượt so.** `scripts/compare_arms.py` chỉ so từng arm với **một**
`--baseline`, không có ma trận all-pairs, không có Holm. Việc so đầy đủ nằm ở **script mới
`scripts/pairwise_matrix.py`** (đọc các tệp `--out` của `eval_retrieval.py`, gọi đúng `eval.paired_bootstrap`, seed
20261008, 1 000 mẫu), **commit trước** lượt so đầu tiên. Không đổi thước đo.

**B11. Đếm lại cho đúng (thay các câu chữ ở bản trên).** 7 arm **mới** (A4–A10) trên **12 cấu hình** / **9 họ chiến
lược**; nếu chỉ so với A0 thì là **11** phép so. Ba nhãn của lượt này **thay** bộ nhãn tiền lệ (`trần là pool` / `độ trễ
không tách được` / `trong nhiễu` của `p6-07`/`p6-10`) — ghi rõ là thay, không trích như đang dùng chung một hệ. Bỏ câu
"(1.015 dòng)" (bản `HEAD` thôi) và trích `PLAN.md` đúng chữ: "100 câu … **khoảng 5 điểm**". A7 nằm P2 vì phụ thuộc
ngưỡng Q90 + thời gian nhúng câu (không phải vì thiếu GPU).

## Addendum 16/11/2026 (B12) — A4/A5/A6 đã có artifact và số dev; câu "chưa có metric truy hồi nào" hết hiệu lực

Sau addendum B1–B11, ba chiến lược rẻ nhất đã được dựng và đo trên máy Arch (1660 SUPER), **$0 tiền API**:

| arm | chunks | cắt giữa provision | mất lời dẫn Khoản | money_kept | R@5 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 (đã công bố) | 3.190 | 0,0034 | 0,0000 | 607/607 | 0,3725 | 0,4667 | 0,3149 | 0,3402 |
| A4 fixed 512 chồng 0 | 943 | 0,9968 | 0,5811 | 568/607 | 0,3667 | 0,4608 | 0,2800 | 0,3207 |
| A5 recursive char | 1.068 | 0,2079 | 0,5178 | 547/607 | 0,3529 | 0,4431 | 0,3122 | 0,3395 |
| A6 sentence | 1.156 | 0,9939 | 0,5943 | 351/607 | 0,3725 | 0,4431 | 0,2836 | 0,3222 |

Điều kiện chạy khớp đăng ký: biến thể `b2`, dev **255 câu / 334 gold tuple / 237 provision** (đã có `--drop-gold`), hai ngân sách
(`N=10` và equal-token `k=5` vì `max(5, floor(2000/p50))`), artifact `artifacts/p6-strategy/{A4,A5,A6}` dựng từ
`provisions.jsonl` bản `2026-10-08@bfc575b04422`. Bản `A2` dựng lại bằng code mới ra **cùng sha256** với artifact đã commit
(`1d190c61…1858`) ⇒ đường cũ không đổi.

Vì vậy câu ở §Addendum B1 ("chưa có metric truy hồi nào") chỉ còn đúng tại thời điểm viết; từ nay phần đăng ký **không đổi**, chỉ
bổ sung dữ kiện. Hai điều **chưa** được phép làm trước khi B5 (họ Holm 66 cặp) có công cụ: so cặp giữa các arm, và tuyên bố arm nào
"hơn" arm nào. A7/A8/A9/A10 vẫn ở trạng thái đăng ký, chưa có artifact.

## Addendum 16/11/2026 (B13) — A9: trần `max_tokens` 96 → 2048, effort giữ `low`

**Sửa đăng ký trước, có trước lượt đo.** B7 ghi A9 chạy `max_tokens = 96` với `effort = low`. Đo trực tiếp trên chunk A0
thật (16/11/2026, `deepseek/deepseek-v4.1-flash-1017`, prompt đóng băng `docs/prompts/a9-contextual.md`) cho thấy OpenRouter
tính **token thinking vào `max_tokens`**, nên cấu hình đã đăng ký **không thể** trả về chữ nào:

```text
{"model":"deepseek/deepseek-v4.1-flash-1017",
 "usage":{"prompt_tokens":1143,"completion_tokens":96,"total_tokens":1239,"cost":3.3228e-05,
          "completion_tokens_details":{"reasoning_tokens":96}}}
finish: length
content: None
```

`reasoning_tokens = 96` = đúng trần, `content = None`, `finish_reason = length`: mọi chunk sẽ rỗng, rơi vào `ctx_failed`, và
A9 trở thành **A0 đội tên** (đúng loại lỗi "arm mới ra đúng arm cũ" đã ghi ở MEMORY cho A7). Kiểm lại bằng mức `none` cho
thấy nguyên nhân là thinking chứ không phải prompt: cùng prompt, `effort = none` cho `reasoning_tokens = 0` và bồi cảnh
1–2 câu bình thường — nhưng `none` không phải mức đã đăng ký.

**Quyết định (chủ dự án duyệt 16/11/2026):** đổi **duy nhất** `max_tokens` 96 → **2048**; `effort` giữ nguyên **`low`**,
prompt, model, một lần thử lại và luật "lỗi/rỗng ⇒ text trần + `ctx_failed`" không đổi. Lý do: `low` là tham số **định nghĩa
arm** đã đăng ký; 96 chỉ là **van chi phí** chọn lúc chưa biết thinking bị tính vào trần. Đổi van thì arm vẫn là arm đã đăng
ký; đổi effort thì không.

**Căn cứ số cho trần 2048 — probe 100 chunk đầu (`artifacts/p10-strategy/A9/`, 16/11/2026):**

| đo | giá trị |
|---|---|
| chunk gọi được (ok / lỗi) | 100 / 0 |
| `usage.cost` 100 chunk | **$0,009592** |
| ngoại suy 3.190 chunk | **$0,3060** (trần B7: $0,64) |
| cắt cụt (`finish_reason = length`) | **1/100 = 1,0 %** (ngưỡng dừng của cổng: 5 %) |
| `reasoning_tokens` min / p50 / p95 / max | **1 / 547 / 1 087 / 1 999** |
| `prompt_tokens` / `completion_tokens` (tổng) | 86 784 / 68 847 |

p95 1 087 và max 1 999 ⇒ trần 2 048 vừa đủ cho đuôi phân bố (một chunk vắt đúng trần, đếm vào `ctx_failed`); trần 1 024 sẽ cắt
cụt phần lớn đuôi thinking, còn trần 4 096 chỉ tăng tiền thinking mà không thêm bồi cảnh.

**Hệ quả đọc số.** Ở bước LLM, A9 **không tái lập từng bit** (cùng prompt, model có thể trả câu khác). Cái tái lập được là
artifact dựng lại **từ cache**: mọi insert A9 phải ghi câu "không tái lập từng bit ở bước LLM" kèm đường dẫn cache
`artifacts/p10-strategy/A9/context.jsonl` và `prompt_sha256` (`36e76c70…6b839`). Cache khoá `(chunk_id, prompt_hash)`, mỗi
dòng mang `model` thật của nhà cung cấp, `cost`, ngày — nên đổi prompt là miss toàn bộ, không trộn kết quả cũ với mới.

**Sau lượt chạy toàn bộ (16/11/2026).** Trần 2 048 làm đúng việc của nó nhưng không dư: 3.190 lượt, `finish_reason = length`
**86 lượt (2,70 %)**, trong đó **63 dòng `ctx_failed` (1,97 %)** — **62 do `finish_reason = length`** trả rỗng hoàn toàn, **1 do
model trả rỗng với `stop`** — và **24 lượt `length` vẫn có bồi cảnh nhưng cắt giữa câu** (giữ nguyên, không sửa tay). `reasoning_tokens` cả lượt: min **1** / p50 **573** / p95 **1 575** / max **2 048** — p95
trên thực tế cao hơn probe (1 087), nên trần 1 024 sẽ mất ~10 % chunk chứ không phải 1 %. Tổng chi phí thật của arm
(probe + toàn bộ): **$0,348374** (ngân sách B7: $0,64), tức **cao hơn ngoại suy 13,9 %** ($0,3060) — 100 chunk đầu là hai
văn bản đầu tệp, không phải mẫu ngẫu nhiên, nên đây đúng là lý do cổng B7 có 20 % dự phòng chứ không phải một dự toán chặt.
Hệ quả đọc số ở trên giữ nguyên: artifact tái lập **từ cache** `artifacts/p10-strategy/A9/context.jsonl`, không tái lập từng
bit ở bước LLM.

## Addendum 19/11/2026 — hai họ Holm mới: `recall@1` và `recall@3`

**Bối cảnh.** Chủ dự án yêu cầu đo đủ `K = 1, 3, 5, 10` (khối 12 `TODO.md`). B5 chốt **đúng 10 họ** (5 metric × 2 ngân
sách); thêm K mà không mở họ thì mọi cặp ở R@1/R@3 không có p hiệu chỉnh, trái A11.4 của ADR-0032 (cấm p Holm cho họ chưa
đăng ký trước).

**Quyết định.** Thêm **2 metric × 2 ngân sách = 4 họ** ⇒ tổng **14 họ**, mỗi họ vẫn **66 cặp** như B5:

- `N = 10`: `recall@10`, `recall@5`, **`recall@3`**, **`recall@1`**, `mrr`, `ndcg@10`, `recall@10@0.5`
- equal-token: `recall@k_arm`, `recall@5`, **`recall@3`**, **`recall@1`**, `mrr`, `ndcg@10`, `recall@k_arm@0.5`

**Không đổi gì khác.** Định nghĩa `recall_at_k` (coverage **toàn bộ** gold, luật trúng span của ADR-0029), `ALPHA = 0,05`,
seed bootstrap, 1 000 mẫu, mẫu số 255/334/237, `--drop-gold`, cách chia họ theo ngân sách, `nDCG@10` cố định `k = 10` — giữ
nguyên. Lượt chạy **không** có `recall@1`/`recall@3` trong `--k` thì hai họ đó bị **bỏ qua kèm lý do**, không bịa số.

**Trần của R@1 (bắt buộc in kèm mọi bảng).** Dev 255 câu tính điểm = **176 câu 1 gold + 79 câu 2 gold** ⇒ câu 2 gold có
`R@1 ≤ 0,5` ⇒ **trần trung bình `R@1` trên dev = 0,8451**. Đọc `R@1` dưới trần **không** phải "hệ kém". `R@1`/`R@3`
**không** được dùng để đổi bất kỳ phán quyết nào đã chốt ở P10.

**Khai báo trung thực về thời điểm.** Điểm ước lượng `R@1`/`R@3` của 11 tệp có `top10` **đã được tính và nhìn thấy** trong
phiên audit 19/11 **trước** khi addendum này viết ra (phép kiểm tái lập: `R@5`/`R@10` dựng lại từ `top10` khớp tuyệt đối số
đã lưu, **0/255 câu lệch**). Vì vậy addendum đăng ký **họ hiệu chỉnh + luật đọc**, không phải một giả thuyết mới, và
**không** được dùng để tuyên bố `hơn`/`kém` cho cặp nào chưa chạy p Holm dưới họ mới.

**Đo xong 19/11/2026 — hai ghi chú rút ra từ số.** (a) `R@1`/`R@3` **trùng khít giữa hai ngân sách** ở mọi arm vì hai metric
này chỉ đọc đầu danh sách của cùng một lần truy hồi ⇒ họ vẫn tách theo ngân sách cho nhất quán đăng ký, nhưng **không** được
dùng để nói về ngân sách token. (b) `A3` **hơn `A0` ở `R@3`** (p Holm 0,000) mà **không tách được ở `R@1`** (p Holm 1,000) ⇒
ưu thế của header nằm ở hạng 2–3 trở đi, không phải hit đầu tiên; chi tiết ở `docs/research/rq4-ma-tran.md` §6c.

### Ngân sách chẩn đoán N=20 (19/11/2026) — **không** đăng ký họ Holm

Đo `R@20` cho 12 cấu hình RQ4 ở ngân sách **20 chunk** (A8: 20 parent). Addendum này **không** mở họ Holm, **không** có
`p` Holm, **không** phán quyết: muốn tuyên bố ở ngân sách thứ ba thì phải thêm ngân sách đó vào `REGISTERED`
(`scripts/pairwise_matrix.py`) **trước** lượt đọc — chưa làm, và A11.4 của ADR-0032 cấm in `p` Holm cho họ chưa đăng ký.

Ba ràng buộc cấu trúc phải đọc kèm (`--depth N` → `budget = N`, `scripts/eval_retrieval.py:729,:837`):

1. `part_quota = ceil(budget / n_parts)` (`retriever.py:287-294`) đổi **5 → 10** ⇒ ở câu 2 phần, `_step_rrf` (`:472`) +
   `_merge_by_quota` (`:296-323`) cho top-10 là `p0[:5]+p1[:5]` (N=10) so với `p0[:10]` (N=20). Đúng **40 dòng** gold có
   `parts` (`eval_retrieval.py:94`), toàn bộ ở `devset-v1-compound`. Vì vậy đây là **cấu hình khác**, không phải "thêm cột".
2. `depth = max(budget, pool)` (`retriever.py:333`, `:403`) ⇒ ngân sách parent 20 buộc bể ứng viên 80 (bản 10 parent dùng
   40) ⇒ **A8 ở 20 parent không phải mở rộng của 10 parent**; đã kiểm: `--depth 40` tái lập tuyệt đối bản đã công bố
   (`hash 261986345de288a6`), `--depth 80` đổi mọi hạng. A8 được **miễn** phép kiểm tái lập mức câu vì lý do này, và
   `R@20` của A8 **phụ thuộc `part_quota`** (40 câu compound: 0,1625 → 0,1125 khi ghim quota 5) ⇒ cột A8 chỉ là thông tin.
3. `R@1 · R@3 · R@5` **không** đổi ở 11 arm chunk; `R@10` chỉ lệch ở câu compound ±0,5; `MRR` **không** so được giữa hai
   ngân sách (danh sách dài 20 nên gold hạng 11–20 bắt đầu được tính).

Số + luật đọc đầy đủ: `docs/research/rq4-ma-tran.md` §6d. Lượt này **không** sửa script nào ⇒ ghim sha bên dưới giữ nguyên.

### Họ Holm `hit@k` (19/11/2026, K12-4) — metric thứ 8 và 9 của mỗi ngân sách

`hit@k` = **1,0 nếu có ≥ 1 gold provision trúng trong `k` mục hạng đầu** (cùng luật trúng của `recall@k`: `hits_of`,
`min_coverage`; A8 đếm parent; cùng `dedupe_provisions` + `ranked[:k]`). Khác `recall@k` ở chỗ `recall@k` là coverage
**toàn bộ** gold ⇒ câu 2 gold chỉ trúng 1 gold có `recall@10 = 0,5` nhưng `hit@10 = 1,0`. **Định nghĩa `recall@k` không
đổi**; `hit@k` là metric thêm.

**Họ đăng ký (7 → 9 họ/ngân sách).** `n10` thêm `hit@10`, `hit@10@0.5`; `equal-token` thêm `hit@k_arm`, `hit@k_arm@0.5`.
Equal-token **không** dùng `hit@10`: `k_arm` của các arm là 5/6/7/12/25 nên `hit@10` không tồn tại trong tệp và họ sẽ bị bỏ
qua oan — `hit@k_arm` là bản tương ứng đúng của `recall@k_arm`. `family_size` giữ nguyên (55 ở `n10`, 66 ở equal-token) vì
họ chia theo metric, không thêm cặp. Equal-token chỉ chạy được **8/9 họ**: `recall@5` vắng ở arm có `k_arm < 5` (hành vi có
sẵn, in kèm lý do).

**Ghim sha.** `sha256(scripts/pairwise_matrix.py)` = `97d707b35df0f7a617f60867b8ce8cde768d9c63ea38479c7fdd9fb4aafc4f2c`
(thay `c67a9ecd…`) ⇒ cập nhật A11.5 của ADR-0032. Đổi tiếp script thì phải addendum trước.

**Ba bất biến (đã kiểm 24/24 tệp, 0 vi phạm):** `hit@{k} = 1,0` ⟺ `recall@{k} > 0`; `hit@{k} ≥ recall@{k}`; `hit@1` = tỉ lệ
câu có `mrr == 1,0`. Báo cáo nào có `hit@k < recall@k` là sai số học.

**Cảnh báo áp dụng cho mọi họ Holm.** Các họ này chỉ tính trên tệp **RQ4 `b2`** (tất định). Số có Jev rerank **không tái
lập giữa hai lượt gọi y hệt** (K12-4 F4: 2/3 câu `top10` giống, 1 câu lệch từ hạng 6, cùng `cost`/`noul_sha`) ⇒ không bao
giờ gọi p Holm cho RQ1–RQ3, đúng A11.4 của ADR-0032.

**Phạm vi áp dụng.** Họ Holm chỉ tồn tại cho **ma trận RQ4** (nơi cặp được đăng ký trước). RQ1–RQ3 vẫn là **so sánh hậu
định** với p thô theo A11.4 của ADR-0032 — thêm họ **không hồi tố** được cho chúng.

**Ghim sha.** `sha256(scripts/pairwise_matrix.py)` = `c67a9ecd719175a4c86d76795e645633311de4fd212b2c01de34c56f01c7a5a7` (thay giá trị cũ ở A11.5 của ADR-0032); đổi tiếp script thì phải
addendum trước.
