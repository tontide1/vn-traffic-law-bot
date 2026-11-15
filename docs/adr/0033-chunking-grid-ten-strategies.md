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
