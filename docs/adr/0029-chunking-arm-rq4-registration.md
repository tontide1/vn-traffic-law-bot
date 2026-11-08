---
status: accepted
date: 2026-10-31
---

# Bốn arm chunking A0–A3, đo ở mức provision theo span phủ; đăng ký trước (RQ4)

Chủ dự án từng thắng UIT-DSC 2026 task 1 bằng chunking fixed-size, nên câu hỏi "fixed-size có thật sự tốt hơn cho
RAG pháp luật" đáng được đo. Nhưng số của cuộc thi **không chuyển được**: task 1 chấm `document_id` và gộp điểm về
mức văn bản (ADR-0003, trên corpus 328k chunk), tức thưởng cho chunk phủ rộng văn bản, trong khi sản phẩm này truy hồi
và đánh giá ở mức **provision**
(ADR-0003, ADR-0013). ADR-0016 đóng băng chunker cây provision ở 512/768/1024 và đã ghi rõ trục 1024 là "trục
ablation thật" (3.199 → 1.680 chunk thô, −47%); ADR-0018 ghi rõ đổi trần thì **phải so theo token**. ADR này biến hai
ghi chú đó thành một phép đo đăng ký trước: **bốn arm**, hai ngân sách, một luật trúng theo span.

**Đăng ký trước.** ADR này viết **trước** lượt đo đầu tiên của P6. Commit chứa tệp này là mốc đăng ký; sau khi có số
thì không đổi arm, định nghĩa trúng, X, ngân sách hay tham số cửa sổ. Kết quả âm vẫn được báo cáo (ADR-0019).

## Quyết định

- **A0** — provision-tree hiện tại: `ChunkConfig(max_tokens=512, leaf_max_tokens=768, max_len=1024)` (ADR-0016).
- **A1** — cùng cây provision, trần mở: `ChunkConfig(max_tokens=1024, leaf_max_tokens=768, max_len=1024)` —
  đúng cấu hình hàng giữa của bảng ADR-0016 (1.680 chunk, trung vị 254, p90 660, max 1.015). **Số chunk phải đo lại**:
  1.680 là số **thô trước** `apply_status` (`scripts/chunk_stats.py:43,56` không áp trạng thái), còn artifact là sau
  trạng thái (A0: 3.199 thô → 3.190 đã commit), nên không được trích 1.680 như số của index.
  **Đã đo 31/10/2026** (probe trên artifact đã commit, không parse lại nguồn): 1.680 thô → **1.676** chunk sau
  `apply_status` (bỏ 4 chunk bãi bỏ, cắt 12 chunk / 22 dòng, `amended` 275); trung vị **253**, p90 **659**, p99 **990**,
  max **1.015**, **0** chunk > 1024. Tổng token index **536.627** so **628.228** của A0 (**−14,6%**) vì header và lời dẫn
  không lặp lại ở mỗi chunk con — phải tính đến khi so equal-token. `sha256(provisions.jsonl)` =
  `ce1e0f43…d494` trước và sau probe, tức phần bất biến ở dưới thoả **theo cách dựng** (arm đọc `provisions.jsonl`
  rồi chunk); ai dựng arm bằng cách parse lại nguồn thì phải kiểm lại sha256.
- **A2** — cửa sổ trượt cứng 512 token, chồng 50 token, trên text các provision nối theo `order`, **không** header.
- **A3** — như A2, cộng header = nhãn văn bản + tiêu đề Điều + lời dẫn của provision chứa **token đầu** của cửa sổ.
- **A3b** — như A3 nhưng header tính **trong** trần 512, tức cùng ngân sách token với A0/A1. Đây là **lượt nhạy cảm
  của A3, không phải arm thứ năm**: nếu A3 chỉ thắng vì header nằm ngoài trần thì A3b sẽ thu hẹp khoảng cách. Không
  chạy được A3b thì mọi kết luận về A3 chỉ được nêu ở ngân sách equal-token.
- **Tập dòng cắt cửa sổ (A2/A3/A3b)** — chỉ trên đúng phần text A0 chunk hoá: văn bản `index = true`, dòng
  `kind ∈ {article, clause, item}`, text **sau** `apply_status`; **không** vượt ranh giới `doc_id` (mỗi cửa sổ nằm
  trong một văn bản). Cần vì `provisions.jsonl` có 32.040 dòng nhưng **20.161 dòng không có `id`** và **15.573 dòng
  `kind = annex`** (không index — ADR-0015), trong khi A0 chỉ sinh chunk từ `article`/`clause`/`item` (3.190 chunk);
  nối "mọi provision theo `order`" sẽ nhét annex vào index và phá phép so.
- Token đếm bằng `corpus/embed_tokenizer.count_tokens` (cùng tokenizer của `AITeamVN/Vietnamese_Embedding`), không
  đoán từ ký tự.
- **Đơn vị đo là provision, mỗi mục hạng mang độ phủ.** Hàm đo nhận
  `ranked: Sequence[Sequence[tuple[provision_id, phủ]]]`, với `phủ` = tỷ lệ độ dài text của provision nằm trong span
  của chunk (dựng **lúc cắt**, không suy bằng so chuỗi), cộng bản đồ `provision_id → độ dài text`. Chunk trúng gold
  provision khi (a) `phủ ≥ X`, hoặc (b) span của chunk nằm **trọn trong nhánh** của provision đó (luật con cháu của
  ADR-0013 — để gold cấp Điều không bị phạt oan khi chunk nằm sâu trong một Khoản). `X = 1,0` là metric chính,
  `X = 0,5` là metric phụ; báo cả hai.
- **Hạng là chunk, không phải provision.** `recall_at_k` cắt `ranked[:k]` theo **chunk** rồi mới hợp các provision
  được phủ; khử trùng theo `chunk_id` (`dedupe_provisions` hiện khử theo provision bằng `dict.fromkeys` — với list sẽ
  văng `TypeError`, `retrieval/eval.py:185`). `reciprocal_rank` và `ndcg_at_k` lấy hạng = hạng của chunk trúng gold
  **đầu tiên**; gain của nDCG vẫn chỉ tính gold **mới**. A0/A1 là trường hợp riêng: mỗi mục đúng một tuple với
  `phủ = 1,0`, nên số cũ **phải tái lập được** (bất biến kiểm ở mục Consequences).
- **Trường của chunk cửa sổ** (để `payload_of`/`apply_status`/`indexed_provisions` chạy được): `provision_id` =
  provision chứa **token đầu** của cửa sổ; `status` = live khi **mọi** provision trong cửa sổ còn hiệu lực, ngược lại
  mang trạng thái của provision bị sửa đổi/bãi bỏ tương ứng; dòng bị bãi bỏ một phần bị **cắt khỏi text** cửa sổ theo
  cùng luật `apply_status` (`retrieval/chunk_index.py:276-300`); `via` = hợp `via` của các provision được phủ;
  `chunk_id` tất định (`<doc_id>:w<start>-<end>`) vì điểm Qdrant là `uuid5(chunk_id)`.
- **Hai ngân sách, báo cả hai.** `N = 10` chunk (ngân sách sản phẩm, ADR-0018) và equal-token ~2.000 (k = làm tròn
  `2000 / token trung vị của arm`), vì ADR-0018 buộc so theo token khi đổi trần.
- **Ba chẩn đoán định lượng cái ADR-0016 mới mô tả:**
  - `cat_provision`: % chunk có ranh giới rơi vào giữa một provision.
  - `missing_lead_in`: % chunk phủ ít nhất một Điểm mà không mang lời dẫn của Khoản cha.
  - `money_kept`: tỷ lệ con số tiền nằm trong text của một Khoản mà các Điểm con **không** nhắc lại được bảo toàn
    trong ít nhất một chunk của arm; số đếm bằng `answer/citation_check.extract_legal_numbers`. **Baseline phải tính
    trên artifact A0 hiện tại** (28 văn bản index, 3.190 chunk): con số 214/2.863 của ADR-0016 là mô phỏng trên 25 file
    HTML (chưa có 12 PDF), chỉ dùng làm tham chiếu, không làm mốc cho cổng "`money_kept` không giảm".
- **Điều kiện so công bằng:** cả bốn arm chạy cùng biến thể `b2` (`bm25 → dense → rrf`), cùng model nhúng, cùng
  tokenizer BM25, cùng `--k`; **retrieval-only**. S1/S3a cần địa chỉ provision và ADR-0021 cần địa chỉ chunk nên
  không áp dụng được cho A2/A3.
- **Bất biến dữ liệu:** mọi arm dùng chung `provisions.jsonl`, `sha256` phải trùng bản `2026-10-08@bfc575b04422`;
  chỉ `chunks.jsonl` được khác. Bản đồ `[(provision_id, start, end)]` dựng **lúc cắt**, không suy bằng so chuỗi
  (NĐ 168 có 60 đoạn trùng nội dung dưới 166 provision — ADR-0016 — và so chuỗi từng sinh 70 ca báo lỗi giả).
- **Cổng đổi mặc định (đăng ký trước):** A1 hoặc A3 chỉ được đề xuất làm mặc định mới khi, trên **dev set**, cận dưới
  khoảng tin cậy 95% (paired bootstrap) của ΔRecall@10 so với A0 lớn hơn 0 **và** `money_kept` không giảm. A2 không
  bao giờ là mặc định: không có địa chỉ pháp lý thì không trích dẫn được (ADR-0012, ADR-0021).
- **Gold chạy một lần** cho cả bốn arm sau khi xong dev, không tune trên gold (ADR-0009).

## Considered Options

- **Bảy chiến lược của bài benchmark được dẫn (fixed 512/1024, recursive 512, semantic 0,7, doc-structure,
  page-per-chunk, proposition Dense-X):** bị loại. (a) Đơn vị đo của bài đó là page/document, đúng thứ ADR-0003 đã
  loại. (b) Semantic và proposition sinh fragment 43 và 17 token ⇒ adaptive k 46 và 115, trong khi sản phẩm gửi
  đúng 10 chunk: người thắng của phép đo đó không ship được. (c) `page-per-chunk` vô nghĩa ở corpus này — 16/28 đơn
  vị index là HTML parse từ `vbpl_html_parser.py`, không có khái niệm trang và không có `\f` của MarkItDown. (d) Bảy
  arm trộn ba biến (ranh giới, kích thước, đơn vị) nên không tách được "512 token thắng" khỏi "ranh giới đệ quy
  thắng". (e) Nguồn là blog của một hãng bán phần mềm đánh giá RAG: 50 paper, 30 câu hỏi do chính pipeline của họ
  sinh, accuracy trải 0,51–0,69 trên 30 câu.
- **Thay RQ1 bằng RQ4** (bỏ S1–S3b khỏi vị trí câu hỏi nghiên cứu): bị loại. Bảng ablation đã đăng ký trước
  (`docs/note/p3-ablation-registration.md`, 14/10) và gold đã chạy 31/10; RQ1 còn đang nhắm một lỗi sống ("vượt đèn đỏ"
  trả "không tìm thấy căn cứ", `HANDOFF.md` §5). RQ4 thêm vào, không thay.
- **Bung một cửa sổ thành nhiều mục hạng** (mỗi provision mà nó phủ là một ứng viên): bị loại, vì Recall sẽ tăng
  theo kích thước cửa sổ — đúng cái confound phép đo này phải tránh.
- **Lấy markdown heading làm arm "structure-aware":** bị loại, là người rơm. Cấu trúc pháp lý nằm ở cây
  Điều › Khoản › Điểm chứ không ở heading markdown, nên A0/A1 **đã là** arm structure-aware thật.
- **Ngưỡng cosine 0,7 cho semantic chunking:** không dùng. Ngưỡng là tham số chưa tune (chính bài gốc thừa nhận),
  nên kết quả sẽ là tính chất của tham số, không phải của phương pháp.

## Consequences

- **Phải sửa cả đường đo, không chỉ `branch_hit`.** `branch_hit` (`eval.py:163`) nhận **một** `provision_id`, và
  hạng mang độ phủ kéo theo 5 hàm (`hits_of:174`, `recall_at_k:190`, `reciprocal_rank:203`, `ndcg_at_k:212`,
  `evaluate:278`) cùng `dedupe_provisions:185`, cộng `scripts/eval_retrieval.py:167` (`rankings`), `:190-193`
  (`indexed_provisions`) và `:333` (`scored_golds`) — ba chỗ sau quyết định **mẫu số**, nên nếu bỏ sót thì mẫu số của
  A2/A3 khác A0/A1 và Recall không còn so được. Ba chỗ ngoài đường eval cũng phải quyết định:
  `embed_index.payload_of:127-141` (payload Qdrant cần `provision_id`/`status` vô hướng),
  `retrieval/chunk_index.py:187,276` (`apply_status` khử bãi bỏ theo provision), `retriever.py:136,1328`
  (`EvidenceChunk.provision_id: str`). `Retriever.search()` của sản phẩm **không** đổi (A2/A3 không vào sản phẩm),
  nhưng "không phải sửa gì ngoài luật trúng" là sai.
- **Bất biến kiểm trước khi tin số mới:** chạy luật trúng mới trên **A0** + dev set phải ra **đúng** Recall@10/MRR/
  nDCG như luật cũ (mỗi mục một tuple `phủ = 1,0`). Lệch thì sửa luật trúng, **không** sửa số.
- **A1 mint Bản corpus mới** (mã corpus khác, ngày build khác) ⇒ mọi số của arm ghi kèm mã đó. Trước khi tin phép so
  A0↔A1 phải kiểm `sha256(provisions.jsonl)` trùng bản cũ; nếu khác thì phép so vô hiệu (ADR-0009), không được bỏ qua.
- `Retriever.build()` từ chối khởi động khi artifact lệch mã Bản corpus với Qdrant/PG ⇒ arm đo cần
  `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1` (`HANDOFF.md` §5); RQ4 không đụng PG.
- **Bốn lượt index mới** (A1, A2, A3, A3b) cần collection Qdrant riêng và `ChunkIndex` BM25 riêng;
  `scripts/eval_retrieval.py` đã nhận `--artifacts/--collection`, nên phần dựng index không phải sửa — chỉ đường đo.
- **Giới hạn phải ghi trong báo cáo:** A2/A3 chỉ đo truy hồi, không đo trả lời. Nếu một trong hai thắng thì kết luận
  là "chunking thô không mất Recall", **không** phải "nên đổi sang chunking thô" — sản phẩm vẫn cần địa chỉ provision
  để trích dẫn và để hiện nguyên văn trong panel.
- **Bất đối xứng đã biết:** ở A0/A1 header nằm trong trần 512, còn ở A3 header nằm ngoài 512 của cửa sổ. Bù bằng
  lượt nhạy cảm **A3b** (header tính trong 512), bằng ngân sách equal-token và bằng cách báo token trung vị mỗi chunk
  của từng arm. Chưa chạy A3b thì kết luận về A3 chỉ nêu ở ngân sách equal-token.
- RQ4 báo cáo ở chương riêng; bảng ablation P3 và cấu hình mặc định `b2s1s3a` (ADR-0020) **không đổi** trừ khi qua
  cổng ở trên.

## Addendum 01/11/2026: sửa hai lỗi đặc tả trước lượt đo đầu tiên

Chưa có số nào của bốn arm (dev lẫn gold), nên sửa đặc tả vẫn nằm trong cửa sổ đăng ký trước ở mục "Đăng ký trước". Sau lượt đo
đầu tiên thì không đổi gì nữa.

**1. Tập dòng cắt của A2/A3/A3b — thay `kind ∈ {article, clause, item}`.**

Câu cũ không mô tả đúng "phần text A0 chunk hoá": `corpus/chunker.py:60` `_NODE_KINDS` gồm cả `content` và `table`, và
`chunker.py:241-244` ghép text của chúng vào chunk cha. Đo trên artifact đã commit (`docs/corpus/artifacts`, 28 văn bản index):
**1.939/2.462** dòng `content`/`table` có text xuất hiện **nguyên văn** trong `chunks.jsonl` của A0. Cắt cửa sổ chỉ từ
`article/clause/item` sẽ mất một lớp text A0 có index, và phép so A0↔A2/A3 hết công bằng.

Tập đúng: dòng **`index = true` VÀ `kind ∈ _NODE_KINDS`** (`article`, `clause`, `item`, `content`, `table`), text **sau**
`apply_status`, không vượt ranh giới `doc_id`.

Kèm đính chính câu "15.573 dòng `kind = annex` (không index — ADR-0015)" ở phần Quyết định: dễ đọc thành annex bị loại nhờ cờ
`index`. Thực tế **13.637/15.573** dòng `annex` có `index = true`; chúng bị loại **theo `kind`** ở `chunker.py:200`, sau khi đã
lọc cờ. Tương tự `preamble` (1.198 dòng `index = true`) và `footnote` (564). `annex_extracted` hiện **0 dòng** trong artifact
nên không ảnh hưởng phép đo.

Giữ nguyên toàn bộ phần còn lại: 512 token / chồng 50, header A3 ngoài trần và A3b trong trần, hai ngân sách (`N = 10` và
equal-token ~2.000), luật trúng theo độ phủ với `X = 1,0`/`0,5`, ba chẩn đoán, cổng đổi mặc định.

**2. A1 không mint Bản corpus mới.**

Câu "A1 mint Bản corpus mới (mã corpus khác, ngày build khác)" mâu thuẫn với chính bất biến "sha256(`provisions.jsonl`) phải
trùng bản cũ" ở mục Bất biến dữ liệu: mã corpus nằm trong **từng dòng** `provisions.jsonl` (32.040/32.040 dòng mang
`2026-10-08@bfc575b04422`), và `retrieval/chunk_file.py:79-88` `_corpus_code` buộc `documents.jsonl` + provisions **cùng một
mã**. Mint mã mới ⇒ phải ghi lại `provisions.jsonl` ⇒ sha256 đổi ⇒ phép so A0↔A1 vô hiệu theo ADR-0009.

Chốt: A1 giữ `provisions.jsonl` **byte-identical** (như probe 31/10 đã làm), `chunks.jsonl` của A1 mang **cùng** mã
`2026-10-08@bfc575b04422`; phân biệt arm bằng **ngày dựng chunk** + `config_hash` + `ChunkConfig`. Mã corpus định danh *văn bản
+ provision*, không định danh cách chunk. Mọi số của A1 ghi kèm mã đó, ngày dựng chunk và `config_hash`.

**Hệ quả cho cờ dev:** dòng "arm đo cần `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1`" ở mục Consequences **không còn đúng** khi mọi arm
dùng chung một mã: `retrieval/startup.py:300` chỉ ném `CorpusMismatchError` khi **lệch mã** giữa artifact/Qdrant/PG, nên mã
trùng thì `verify` qua bình thường. Nếu chạy arm mà thấy lệch mã thì đó là dấu hiệu artifact bị dựng lại từ nguồn, không phải chuyện bình thường phải
bỏ qua bằng cờ.

## Addendum 03/11/2026 — khử trùng theo **vệt phủ**, không theo `chunk_id`

Phần "Đơn vị đo" ở trên viết "khử trùng theo `chunk_id`". Khi cài P6-01 thì chữ đó **mâu thuẫn với bất biến A0**:
`chunks.jsonl` của A0 có provision bị cắt thành nhiều chunk (cùng `provision_id`, khác `chunk_id`), nên khử theo
`chunk_id` giữ hai mục cho cùng một provision và làm hạng nén khác đi. Đo được: `scripts/eval_retrieval.py` trên
`devset-v1+devset-v1-llm` (127 câu), `b2` → MRR **0,1961 → 0,19599** (test `test_cli_parity_union_b2_b2s1_tren_devset`
đỏ) — tức phá đúng bất biến mà mục Consequences đòi.

Chốt lại: `dedupe_provisions` khử theo **vệt phủ** (tuple `(provision_id, phủ)` của mục). Với A0/A1, vệt phủ chính là
provision ⇒ trùng khít luật P3-09 cũ và số đã công bố tái lập từng chữ số. Với cửa sổ trượt, hai mục cùng vệt phủ là
hai cửa sổ cùng phủ đúng tập provision đó — gần trùng nội dung, khử không làm mất ứng viên thật.

Hai hệ quả khác của P6-01, ghi ở đây thay vì sửa thân văn bản:

- **Ngưỡng phủ so với dung sai 1e-9**: `phủ` tính bằng phép chia float ở ticket 02 nên "phủ đủ" có thể ra
  `0,9999999999999999`; so `coverage >= min_coverage - 1e-9` để không trượt ngưỡng X = 1,0 một cách giả tạo.
- **Mẫu số của `unretrievable_golds` là chỗ hỏng thật của phép so, không phải trong một lượt.** `missing` được tính
  **một lần cho cả lượt** từ `chunks.jsonl` của artifact của lượt đó, nên nó không thiên vị arm nào *trong* lượt; nhưng
  mỗi arm chạy một lượt với artifact riêng ⇒ hai lượt có **mẫu số khác nhau**. Với cửa sổ trượt hợp lý (bước nhảy
  ~1.000–2.000 ký tự), phần lớn provision không bao giờ là token đầu của cửa sổ nên `indexed_provisions` bỏ sót nhiều
  gold: mô phỏng trên cây provision thật cho thấy 144/247 gold của dev bị loại khỏi mẫu số (cửa sổ ~1.100 ký tự), tới
  215/247 khi bước nhảy bằng cửa sổ. Cổng "ΔRecall@10 > 0" vì thế đang so hai mẫu số khác nhau ⇒ **mất hiệu lực** cho
  tới khi `indexed_provisions` hợp cả các provision được phủ ≥ X (việc của ticket 02). Phải chốt **một** X cho guard
  mẫu số, nếu không recall ở X = 1,0 và X = 0,5 có mẫu số khác nhau và không so được với nhau.
