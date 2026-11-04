# 02: Artifact cửa sổ trượt A2/A3/A3b + ba chẩn đoán (ADR-0029)

**What to build:** script dựng 3 artifact chunking cửa sổ từ `provisions.jsonl` **đã commit** (không parse lại nguồn), rồi tính
ba chẩn đoán ngay lúc cắt. Không đụng `src/` — script gọi thẳng vào lớp dựng chunk sẵn có.

**Tập dòng cắt — ADR-0029 bản đầu ghi sai, đã sửa bằng addendum 01/11/2026:** ADR-0029 ghi `kind ∈ {article, clause, item}`
nhưng **không phải** "đúng phần text A0 chunk hoá": `corpus/chunker.py:60` `_NODE_KINDS` gồm cả `content` và `table`, và
`chunker.py:241-244` ghép text của chúng vào chunk cha. Kiểm trên artifact đã commit (`docs/corpus/artifacts`): **1.939/2.462**
dòng `content`/`table` có text xuất hiện **nguyên văn** trong `chunks.jsonl` A0. Dựng cửa sổ chỉ từ `article/clause/item` sẽ
**mất một lớp text mà A0 có index** ⇒ phép so A0↔A2/A3 không còn công bằng.

- **Tập đúng:** dòng **`index = true` VÀ `kind ∈ _NODE_KINDS`** (`article`, `clause`, `item`, `content`, `table`), text **sau**
  `apply_status`; **không** vượt ranh giới `doc_id`. Hai điều kiện đều cần: `annex` có 15.573 dòng mà **13.637 dòng vẫn
  `index = true`** — bị loại **theo `kind`**, không theo cờ `index` (A0 loại ở `chunker.py:200` sau khi đã lọc cờ). Cùng cách
  loại `preamble` (1.198 dòng `index = true`), `footnote` (564), `chapter`/`section`. `annex_extracted` hiện **0 dòng** trong
  artifact nên không phải quyết định.
- **Vì sao phải cắt theo tên chứ không "nối mọi provision"**: `provisions.jsonl` có 32.040 dòng, **20.161 dòng không có `id`**;
  nối tất cả sẽ nhét annex/preamble vào index và phá phép so.
- **Trạng thái đăng ký trước:** addendum ADR-0029 ngày 01/11/2026 đã thay tập dòng cắt này; đọc addendum trước khi viết script.
  Không sửa gì thêm vào đặc tả: từ lượt đo đầu tiên trở đi thì đóng băng.

| arm | cửa sổ | chồng | header |
|---|---|---|---|
| **A2** | 512 token | 50 | không |
| **A3** | 512 | 50 | nhãn văn bản + tiêu đề Điều + lời dẫn của provision chứa **token đầu** — **ngoài** trần 512 |
| **A3b** | 512 | 50 | như A3 nhưng header tính **trong** 512 (cùng ngân sách token với A0/A1) |

Token đếm bằng `corpus/embed_tokenizer.count_tokens` (cùng tokenizer của `AITeamVN/Vietnamese_Embedding`), không đoán từ ký tự.

**Trường của chunk cửa sổ** (để `payload_of`/`apply_status`/`indexed_provisions` chạy được): `provision_id` = provision chứa
**token đầu** của cửa sổ; `status` = live khi **mọi** provision trong cửa sổ còn hiệu lực, ngược lại mang trạng thái của provision
bị sửa/bãi bỏ tương ứng (dòng bị bãi bỏ một phần bị **cắt khỏi text** cửa sổ theo cùng luật `apply_status`); `via` = hợp `via`
của các provision được phủ; `chunk_id` tất định `<doc_id>:w<start>-<end>` (điểm Qdrant là `uuid5(chunk_id)`).

**Bản đồ độ phủ** `[(provision_id, start, end)]` dựng **lúc cắt**, không suy bằng so chuỗi (NĐ 168 có 60 đoạn trùng nội dung dưới
166 provision — ADR-0016 — và so chuỗi từng sinh 70 ca báo lỗi giả).

**Bất biến dữ liệu:** sha256(`provisions.jsonl`) phải trùng bản `2026-10-08@bfc575b04422` (`ce1e0f43…d494`); guard **abort**
nếu khác. Giữa các arm chỉ `chunks.jsonl` được khác.

**Ba chẩn đoán:** `cat_provision` (% chunk có ranh giới rơi vào giữa một provision), `missing_lead_in` (% chunk phủ ít nhất một
Điểm mà không mang lời dẫn của Khoản cha), `money_kept` (tỷ lệ con số tiền nằm trong text một Khoản mà các Điểm con không nhắc
lại được bảo toàn trong ≥ 1 chunk của arm; đếm bằng `answer/citation_check.extract_legal_numbers`). Baseline `money_kept` phải
tính trên **artifact A0 hiện tại** (28 văn bản index, 3.190 chunk) — con số 214/2.863 của ADR-0016 là mô phỏng trên 25 file HTML,
chỉ dùng tham chiếu.

**Không commit artifact** (`/artifacts/` gitignored).

**Đọc trước:** ADR-0029, ADR-0016, ADR-0015, ADR-0013, ADR-0021; `corpus/chunker.py`, `retrieval/chunk_index.py`,
`retrieval/chunk_file.py`.

**Tiêu chí:**

- [x] 3 artifact dir (A2, A3, A3b), mỗi dir có `chunks.jsonl` + metadata Bản corpus
- [x] Guard sha256 `provisions.jsonl` chạy và đã chứng minh **đỏ** (đổi 1 byte ⇒ abort)
- [x] `chunk_id` tất định: chạy script hai lần ra file giống nhau từng byte
- [x] Bảng ba chẩn đoán của A0 + 3 arm → Comments (kèm số chunk và token trung vị/p90/max mỗi arm)
- [x] Kiểm lại sau khi cắt: 1.939 dòng `content`/`table` có text trong A0 phải có chỗ trong text của arm A2/A3/A3b (không mất lớp text)
- [x] Test: cửa sổ không vắt qua `doc_id` và không chứa dòng `annex`/`preamble`
- [x] Không có chunk nào > 512 token ở A3b (kiểm bằng test, không bằng mắt)

**Blocked by:** Không — addendum ADR-0029 ngày 01/11/2026 đã sửa tập dòng cắt

**Chạy trên:** dựng được ở cả hai máy (không cần Qdrant); đo lần thật nên chạy trên Arch.

**Status:** done

## Comments

### 04/11/2026 — P6-02 xong (Arch)

- Script `scripts/build_window_artifacts.py`, test `tests/test_window_artifacts.py`. Artifact **không commit**:
  `artifacts/p6-window/{A2,A3,A3b}`; mỗi dir có `chunks.jsonl`, `corpus.json` (mã Bản corpus + sha256 + ngày dựng) và
  các tệp artifact dùng chung copy byte-identical. Giữa ba arm chỉ `chunks.jsonl` khác.
- Lệnh dựng: `uv run python scripts/build_window_artifacts.py --out artifacts/p6-window --built-at 2026-11-04`.
- Tập cắt đúng addendum: dòng `index = true`, `kind ∈ chunker._NODE_KINDS` (import thẳng hằng số, không chép tay), text sau
  trạng thái hiệu lực; `content`/`table` không id được quy về provision cha trong bản đồ phủ. Không cửa sổ nào vắt qua `doc_id`.
- Bản đồ phủ dựng lúc cắt: `provision_spans = [[provision_id, extent_start, extent_end]]`, `extent` là text của provision
  (dòng của nó + `content`/`table` con). `phủ = giao(span trong chunk_id, extent) / (end - start)`; không so chuỗi.
  `build_arm` đếm và abort nếu có chunk phủ 0 provision (hiện 0).
- Guard: `sha256(provisions.jsonl) = ce1e0f43…d494`. Bản copy đổi đúng 1 byte đầu (`{` → `[`) cho
  `f5f735ee…3370`; script exit 1 với `ABORT: sha256(...)`, không tạo thư mục ra.
- Tất định: chạy hai lần cùng `--built-at 2026-11-04`, `diff -rq` hai cây giống nhau từng byte; sha256 `chunks.jsonl`:
  A2 `1d190c61…1858`, A3 `9b6b50b1…4f79`, A3b `08d72c95…e748`.
- Header A3/A3b = nhãn văn bản + tiêu đề Điều + lời dẫn Khoản (gồm đoạn không đánh số trước Điểm đầu). A3 để header **ngoài**
  512 (max 870, vẫn < `max_len` 1024); A3b tính header **trong** 512, thân cắt đuôi và bước nhảy co theo thân còn lại để
  không mất chữ.

| arm | chunk | trung vị | p90 | max | cat_provision | missing_lead_in | money_kept |
|---|---|---|---|---|---|---|---|
| A0 | 3.190 | 164 | 375 | 763 | 0,34% (11 split) | 0,00% | 607/607 (100%) |
| A2 | 1.051 | 512 | 512 | 512 | 99,43% | 57,75% | 603/607 (99,34%) |
| A3 | 1.051 | 585 | 649 | 870 | 99,43% | 0,00% | 607/607 (100%) |
| A3b | 1.290 | 512 | 512 | 512 | 99,69% | 0,00% | 607/607 (100%) |

- A0 đọc từ `docs/corpus/artifacts/chunks.jsonl`; `apply_status` chạy lại idempotent (0 bỏ, 0 cắt) nên baseline đúng artifact
  đã commit. A0 `cat_provision` chỉ tính chunk `part="split"` (ranh giới cắt giữa một lá); chunk `#tail` không tính vì ranh
  giới nằm giữa hai provision.
- `money_kept` A2 603/607: 4 số còn thiếu đều nằm trong `168/2024/NĐ-CP:Điều32.Khoản2` — ranh giới cửa sổ cắt giữa lời dẫn
  nên chunk chứa Điểm không mang lời dẫn; A3/A3b mang header nên giữ đủ.
- `content`/`table`: tái lập đúng **1.939/2.462** dòng addendum (đếm global, gồm bản trùng của dòng không index). Kiểm thật
  theo nghĩa "không mất lớp text": **1.706/1.709** dòng `index = true` sống được phủ đủ trong **từng** arm, bằng đúng A0
  cùng văn bản (1.706); 3 dòng còn lại nằm dưới provision bị bãi bỏ nên A0 cũng không có.
- Test: 4 test — cửa sổ không vắt `doc_id` + không chứa `annex`/`preamble`, guard đỏ, hai lượt byte-identical, A3b ≤ 512
  trên artifact thật. `ruff check .` sạch; `pytest -q` **1025 passed** (17m08s); 4 test P6-02 vẫn xanh sau lần sửa cuối.
- Guard mẫu số cho P6-04 dùng **X = 0,5** khi hợp provision "có trong index"; ticket này chỉ cung cấp `provision_spans`,
  **không** sửa `indexed_provisions`/`scored_golds`. A2/A3 không bao giờ là mặc định (ADR-0029).

### 04/11/2026 — Review độc lập (pi w5:p1)

- **Kiểm lại, không đọc báo cáo**: dựng lại toàn bộ vào `/tmp` rồi `diff -rq` với `artifacts/p6-window` ⇒ **giống từng byte**,
  cùng số (28 s); guard đỏ thật (`exit 1`, `ABORT: sha256(...)`, **không** tạo thư mục ra); `pytest tests/test_window_artifacts.py`
  4 passed; `ruff check .` sạch. Chưa chạy lại full suite (báo cáo ghi 1.025 passed / 17m08s — không kiểm lại).
- **Không mất lớp text** (mạnh hơn kiểm `content`/`table`): **10.815/10.815** span dòng `index = true` nằm **trọn** trong hợp
  khoảng cửa sổ của cả ba arm. Artifact A0 đã commit có **0 chunk `annex_extracted`** (đếm `kind`) nên loại kind đó khỏi tập cắt
  không mất text; `footnote` chỉ vào metadata và **không nơi nào** đọc `chunk["footnotes"]` ngoài `chunker` ⇒ `footnotes: []`
  ở arm cửa sổ chưa gây lệch.
- **Không cắt cụt A3**: `embed_index.MAX_SEQ_LENGTH = 2048`, `rerank.RERANK_MAX_LENGTH = 2304`, đều > max 870 của A3.
- **Ba cảnh báo cho P6-04** (bỏ qua là ra số rác):
  1. `via_retriever` đang dựng `RankedItem` từ `chunk.provision_id` (một provision, phủ 1,0). Với arm cửa sổ phải dựng từ
     `provision_spans` + span trong `chunk_id`, không thì Recall của A2/A3 sụp giả tạo và kết luận "A0 thắng" vô nghĩa.
  2. `indexed_provisions` phải hợp `provision_spans` có phủ **≥ 0,5**, không chỉ `chunk["provision_id"]` — ngược lại gold bị
     loại oan và mẫu số khác A0.
  3. `provision_spans` là **extent của provision** (gồm cả Điều chứa nó), **không phải** phần giao với cửa sổ: không được suy
     "Điều có trong `spans` ⇒ Điều được phủ". 2.033/11.029 entry không nằm trọn trong chunk — bình thường, đừng coi là lỗi.
