# HANDOFF — 08/10/2026 (chuyển từ máy Ubuntu sang máy Arch)

Bàn giao phiên làm việc trên Ubuntu (kiến trúc sư = Claude, điều phối ba agent: pi, opencode, omp).
Phiên sau đọc file này trước, rồi `MEMORY.md`, rồi ticket được giao. **Giữ file này cho tới khi chủ dự án nói xoá.**

Các agent **không còn chạy** khi bạn đọc dòng này (pane Herdr chỉ tồn tại trên máy Ubuntu). Báo cáo của chúng đã
chép vào `.scratch/p1-corpus/reports/` (xem `README.md` ở đó); phong bì giao việc còn dở ở `reports/prompts/`.
Nếu muốn giao tiếp cho agent mới, dùng lại các phong bì đó.

## 1. Trạng thái một câu

P1 Corpus: parser, registry, chunker, BM25 áp trạng thái (phần HTML) **xong và đã kiểm độc lập**; quan hệ sửa đổi và
tham chiếu chéo **trích xuất xong nhưng CHƯA nối vào bộ dựng**; mọi thứ liên quan PDF (19 đơn vị, thống kê chunk,
đóng băng tham số, embedding) **chờ máy Arch**. P2 (gold set, ablation) chưa bắt đầu.

- Nhánh `main`. Push `origin` (`git@github.com:tontide1/vn-traffic-law-bot.git`, **private**) ở cuối phiên này.
- Kiểm trên Ubuntu: `uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py` → **474 passed**; `uv run --extra dev ruff check .` sạch.
- **Chưa từng chạy** trên bản hiện tại: `tests/test_vbpl_pdf_parser.py`, `tests/test_pdf_only_units.py` (26 test PDF, cần Arch).

## 2. Việc chạy ĐẦU TIÊN trên Arch (theo thứ tự)

Trước hết kiểm máy là Arch/Omarchy (AGENTS.md: Ubuntu cấm workload nặng). Rồi:

```bash
git pull origin main && uv sync --extra dev
# 1. Hồi quy nhánh PDF: hai thay đổi chưa kiểm trên PDF thật
uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py tests/test_seam_gate.py -q
```

Hai thay đổi nhánh PDF chưa từng chạy với PDF thật, nên nếu đỏ hãy bisect theo commit:
- `7f468a3` (ticket 09): luật gom tiêu đề Chương/Mục chữ hoa; kỳ vọng `parent` mới của đoạn nối. Nguyên nhân thường gặp: đoạn viết hoa khác bị gom vào tiêu đề, hoặc test cũ kỳ vọng `parent` cũ.
- `6ee3571` (sửa `address` Chương/Mục): số La Mã dán liền giải theo dãy liên tục, **`raise` khi không phân định được**. PDF có thể có dòng Chương dán liền khác 336/158; nếu `raise`, xem thông báo lỗi rồi quyết định theo quy tắc ADR-0017 (errata nguyên dòng, không đổi luật nhận dạng từ một ca).
- `41fc692` (ticket 17, nhật ký nhiễu PDF): `_noise_pattern` tách khỏi `_is_noise` với **cùng luật**; kiểm không có dòng luật thật nào bị ghi là nhiễu (xem mục 4, bước 3).

Chỉ khi xanh mới đóng ticket 09 (2 ô PDF còn mở). Nhánh PDF coi như **chưa kiểm** cho tới lúc đó.

## 3. Bảng ticket (`.scratch/p1-corpus/issues/`)

| Ticket | Trạng thái | Còn lại |
|---|---|---|
| 01–04, 06, 08 | done | — |
| 05, 07 | file ghi `ready-for-agent` nhưng **đã làm xong** ở phiên 07/10 (`a2c28c9`, `3c63f56`, `4ed736e`…`21c1695`) | sửa dòng `Status` cho khớp khi kiểm PDF trên Arch |
| 09 parser làm sạch | HTML done (`7f468a3`) | 2 ô hồi quy PDF (mục 2) |
| 10 tracer NĐ 168 | done (`38bf18c`) | — |
| 11 registry + corpus HTML | done (`7e6d66b`, `6ee3571`) | — |
| 12 chunker + bất biến | done (`44babbb`, `1bb9b4c`) | số đo PDF ở ticket 17 |
| 14 bộ phân tích địa chỉ | done (`62848c3`) | — |
| **13** đối chiếu HTML↔PDF (11 văn bản) | chưa làm, **cần Arch** | cả ticket |
| **15** tham chiếu chéo | trích xuất xong (`4d20574`), chưa nối bộ dựng | mục 5; chấm chéo đã làm (omp: 74/82, 7 sai đã sửa) |
| **16** sửa đổi/bãi bỏ + trạng thái | trích xuất xong (`61b1113`), nối bộ dựng **dở** (`5af1ee2`) | mục 5 |
| **17** đơn vị PDF + thống kê 19 đơn vị | phần Ubuntu xong (`1689916`, `41fc692`) | mục 4, **cần Arch** |
| **18** BM25 áp trạng thái | code + test phần HTML xong (`048ba74`) | chạy 19 đơn vị + ≥10 truy vấn (3 ô, cần Arch); việc nhẹ mục 7 |
| **19** nhúng + Qdrant | chưa làm, cần Arch | ghi chú nghiên cứu model ở Comments ticket 19 |
| **20** nạp PostgreSQL | chưa làm | chờ 15, 16, 17 |

Đường găng: nối quan hệ vào bộ dựng (15+16) → ticket 17 trên Arch (parse 19 đơn vị, đóng băng tham số) → 18/19/20.

## 4. Ticket 17 trên Arch (cổng đóng băng tham số chunk)

Phần Ubuntu đã làm: registry khai 13 văn bản PDF với `source`/`sources`, `parser = "vbpl_pdf"`, **`loaded = false`**
(`loaded` giờ là cờ khai tường minh trong `units.toml`, không suy diễn); `document_meta` đọc ngày từ **trang đầu**
bằng `pdftotext -f 1 -l 1`; `seam_gate.py` (cổng không mất chữ cho phần cắt trước seam); nhật ký nhiễu PDF có tên mẫu.
Chi tiết và danh sách 6 mục: `## Comments` của ticket 17 và `reports/pi-ticket17-ubuntu-part-report.md`. Theo thứ tự:

1. Hồi quy PDF (mục 2).
2. `pytest tests/test_seam_gate.py -q` đã nằm trong lệnh ở mục 2; kiểm cổng với PDF thật (phần HTML đã xanh trên Ubuntu).
3. Xem `cleaning_log` của PDF trên vài trang thật; xác nhận không dòng luật nào bị ghi `pdf:so-trang`/`pdf:tieu-de-trang`/`pdf:header-cong-bao`/`pdf:nguoi-ky-cong-bao`.
4. Audit tiêu đề Chương/Mục trên 12 đơn vị PDF: mọi `title` phải là tiêu đề thật (không phải số trang, ký hiệu hay đoạn viết hoa khác).
5. Bật `loaded = true` cho 12 văn bản PDF, dựng đủ 19 đơn vị (`uv run python -m traffic_law_chatbot.corpus.build`, ~90–180 giây), rồi chạy `tests/test_registry.py tests/test_corpus_build.py tests/test_chunk_invariants.py tests/test_chunk_index.py`. Bất biến không mất chữ và bất biến chunk (a)–(g) phải xanh trên 19 đơn vị.
6. Kiểm `doc_id` của part: `58/VBHN-BXD@2026-07-02#p1..#p2`, `51/2024/TT-BGTVT#p1..#p4`.
7. **Thống kê chunk đủ 19 đơn vị** (số chunk, token trung vị/p90/p99/max, tỷ lệ header > 2× thân, số chunk tách, số lá vượt trần) rồi **chốt và đóng băng** trần chunk. Số HTML hiện tại để so: 1.512 chunk; trung vị 168; p90 366; p99 496; max 745; header > 2× thân 12,8%; 64 Khoản bị tách. Cập nhật ADR-0016 bằng số đo mới (ADR còn ghi số cũ: trung vị 240, p90 400).
8. Kiểm mẫu trang đối chiếu ảnh cho từng đơn vị PDF (lớp OCR không dấu, footnote 1:1, Chương/Điều liên tục), theo cách ticket 03/07. Việc xem ảnh do model Muse Spark 1.3 Contributor xhigh làm (ADR-0015), agent không viết code trích nội dung bảng.
9. Điền ngày ban hành/hiệu lực còn trống của các VBHN PDF: **49 và 55/VBHN-VPQH có ngày ký ở ẢNH trang ký (trang 66 và 74)**, cần model xem ảnh; 58, 27, 29 trang 1 là bìa Công báo; 62/2026, 47/2024, 71/2025, 218/2026, 36/2024/TT-BYT thiếu `effective` vì Điều hiệu lực ở trang sau. 29/VBHN-BXD cố ý để trống `effective` (trang 1 chỉ nhắc 72/2025 và 24/2026, suy ra sẽ sai).
10. Nếu `chunk_document` `raise` vì **bảng text layer nằm giữa các Điểm**: đó là parser gắn `parent` sai (đã đo 0 ca trên 16 văn bản HTML). Sửa ở parser, không nới chunker.
11. Sau đó: chạy lại `.scratch/p1-corpus/lexical-audit-16-html.md` trên 19 đơn vị (phương pháp ở `reports/prompts/lexical-audit-method.md`): nhiều cụm "0 hit" có thể biến mất khi có Luật 36/2024.

## 5. Việc dở dang: nối ticket 16 + 15 vào bộ dựng (QUAN TRỌNG)

opencode dừng giữa chừng. **Đừng tin rằng tích hợp đã xong.** Trạng thái chính xác (commit `5af1ee2`, `4d20574`):

Đã có và đã kiểm:
- `amendments.py`: `extract_amendment_relations` nhận thêm `targets_by_doc` (số hiệu → tập ID) và `index_map`; quan hệ tới văn bản ngoài cặp ghi note "đích ngoài corpus (<số hiệu>)". Trích xuất cho 5 cặp: **466 quan hệ**; 79/2024 còn đúng 2 `bi_sua_doi`; NĐ 168 `con_hieu_luc/bi_sua_doi/bi_bai_bo = 1117/175/4`. omp chấm lại độc lập 66/66 đúng.
- `cross_references.py`: `build_index_map` (số hiệu gốc → ID đang index, lấy từ registry, không cứng VBHN) và `extract_cross_references`, đã sửa lỗi văn bản đích ngầm ở lời dẫn (151 Điều 1 = Điều của Luật 36/2024/QH15). Trên dòng artifact: **2.628 quan hệ, 2.354 có `target_id`**; 0 `target_id` ngoài tập ID.
- `build.py`: chỉ mới thêm trường vào schema (`_FIELDS`: `status`, `status_via`, `status_inherited_from`; `_REL_FIELDS`: `level`, `source_id`, `target_id`, `span`, `start`, `end`, `resolution`, `detail`, `origin`).
- `retrieval/chunk_index.py`: `ChunkIndex.build(chunks, rows=...)` áp trạng thái, đã kiểm.

CHƯA làm (theo thứ tự nên làm):
1. Nối tham số `index_map` vào `_remap` của `amendments.py` (đã thêm tham số nhưng chưa dùng): quan hệ của **37/2026 sửa 79/2024 phải trỏ vào ID của `41/VBHN-BCA@2025-09-11`** (79/2024 là `index=false`; VBHN-41 có 401 ID, 350 trùng text với 79 gốc). Số hiệu gốc → văn bản được index lấy từ registry (`consolidates`/`part_of`), không cứng trong code.
2. `build_corpus` gọi trích xuất trên **provision đã giữ sau bộ lọc** (dòng artifact), không trên văn bản parse đầy đủ; cặp văn bản lấy từ các dòng `amend` của registry; văn bản sửa nhiều đích trong corpus (13/2025 sửa 65, 72, 73) dùng `targets_by_doc`.
3. Ghi `relations.jsonl` mức provision (kind `sua_doi/bo_sung/thay_the/bai_bo` và `tham_chieu`) cạnh 53 dòng cấp văn bản; trường `level` phân biệt. Ghi `status`, `status_via`, `status_inherited_from` vào `provisions.jsonl` (thiếu `status` = `con_hieu_luc`).
4. **Dòng artifact có khoá `"id": null`** ở `content`/`table`/`annex` (khác `parse_vbpl_html`, không có khoá). `extract_cross_references` sập `AttributeError` với dòng đó: chuẩn hoá (coi `id is None` như không có) trước khi gọi, kèm test trên dòng artifact thật.
5. Sửa test `test_relations_artifact_is_document_level_only` (hiện còn khẳng định chỉ có quan hệ cấp văn bản); thêm bất biến: mọi `source_id` và mọi `target_id` khác null của quan hệ mức provision có trong `provisions.jsonl`; `status_via` chỉ chứa ID tồn tại; hai lần dựng byte-identical; chiều ngược KHÔNG lưu (dựng khi nạp).
6. Dựng lại `docs/corpus/artifacts/` (hiện là bản cũ: schema cũ, mã Bản corpus `2026-10-07@4728a6148f77`, `documents.jsonl` chưa có `source` của nhóm PDF) và commit một lượt.
7. Nối `ChunkIndex.build(chunks, rows=...)` với dòng đã có `status`; chạy lại 14 truy vấn thử của ticket 18 (pi) để so.
8. Chấm lại mẫu 100 quan hệ trên bộ đã tích hợp bằng agent KHÁC người viết code (xem bài học trong `MEMORY.md`).

Phong bì đầy đủ để giao lại: `.scratch/p1-corpus/reports/prompts/integrate-ticket-16-and-15-into-build.md`.

## 6. Cần chủ dự án quyết

1. **Schema `provisions.jsonl`**: mã Bản corpus nằm trong **từng dòng** (ADR-0009 yêu cầu có trong artifact), nên mỗi lần dựng lại đổi mọi dòng (diff 17.000 dòng dù chỉ 1.459 dòng đổi nội dung thật). Chuyển mã về `documents.jsonl`/manifest để diff gọn, hay giữ nguyên?
2. **`218/2026/NĐ-CP`**: pi khai thêm (thành phần VBHN 58, có file nguồn). Giữ hay bỏ khối đó trong `units.toml`?
3. **Trần chunk**: model nhúng train tới **2048 token** (config ghi 8192 là di sản BGE-M3), nên trần 512 là lựa chọn thiết kế. Có đưa "nâng trần lên ~1024" thành một trục ablation không? Cần giữ ngân sách bằng chứng cố định khi so (ADR-0013). Quyết sau khi có số đo PDF.
4. **Gom chunk tham lam của lá quá cỡ**: `105/2026:Điều2~3` gom Khoản 3, 4, 5 vào một thân (K5 là quy tắc phục hồi điểm). Ưu tiên ranh giới khoản sẽ tạo chunk 10–27 token và cần trường `ChunkConfig` mới. Hiện giữ nguyên; bàn khi làm ablation.
5. **Từ vựng đời thường ↔ chữ luật** (`.scratch/p1-corpus/lexical-audit-16-html.md`): "vượt đèn đỏ", "phạt nguội", "cà vẹt", "xe tải", "bấm còi" 0 hit trong 16 văn bản HTML; BM25 B0 top-5 đúng 13/25 câu đời thường, 14/25 câu theo luật; câu đời thường ngắn có thể thắng câu viết lại dài theo chữ luật. Chuẩn hoá truy vấn quyết SAU khi có đủ 19 đơn vị; bạn cần cho biết **"xe đạp điện" thuộc loại xe nào** theo luật (luật trong 16 văn bản chỉ nói "xe đạp máy, xe thô sơ"); agent không tự đoán (MEMORY dòng "Hán Việt").
6. Cũ, vẫn mở: ghi chú `#n` trong ADR-0012 đủ chưa hay tách ADR riêng; phạm vi P1-08 chủ động **không** trích Phụ lục mẫu biểu của 27/29/65.
7. Cũ, vẫn mở: `reference/` (91MB, tracked) có chuỗi giống Gemini API key của tác giả gốc; repo hiện **private**, phải purge khỏi lịch sử git trước khi public.

## 7. Việc nhỏ (backlog, chưa giao)

- Ticket 18 `chunk_index.py`: `doc_indexed` OR-ghép khi `index` hỗn hợp trong một văn bản ⇒ nên `raise`; thêm test provision bãi bỏ nhiều dòng trong chunk `~n` và cây ba tầng; `repealed_via` (ai bãi bỏ) chỉ khi UI P4 cần.
- Khối ký/Nơi nhận còn là `annex` ở 236/2026, 336/2025, 72/2024 (không index, nhẹ): xử lý khi làm ticket 17.
- 105/2026: preamble chẻ 12 dòng, thiếu dòng quốc hiệu (nhẹ, không ảnh hưởng index).
- Ticket 15: ghi nhận bỏ sót `105-Điều6.Khoản3.Điểma` ("Điểm a khoản 1 Điều 6" trần) và `73/2024 Điều 8` span "điểm a" (omp không truy được node nguồn); sau khi có PDF, quét lại luật "văn bản đích ngầm ở lời dẫn của Điều" trên Luật và Thông tư PDF (mới chỉ 151 Điều 1 là chắc chắn).
- `tests/test_amendments.py`/`test_cross_references.py` còn thiếu ca biên đã liệt kê trong báo cáo omp.

## 8. Quyết định đã chốt trong phiên này (đừng làm lại)

Chi tiết nằm ở ADR-0016/0017, `MEMORY.md` (Lessons) và `## Comments` của ticket.

1. **Chunk**: phân hoạch theo cây, header = nhãn văn bản + tiêu đề Điều + Lời dẫn tổ tiên (không Chương/Mục); **Khoản lá không lặp ở header** (lỗi cũ từ ticket 10, đã sửa, bất biến (g)); chỉ nhận provision `index=true`; footnote ở metadata; `annex` thô không index; `annex_extracted` (chỉ `auto_check: pass`) là chunk riêng. Chưa đóng băng tham số.
2. **Làm sạch** ở biên parser (khớp nguyên dòng ở đúng vị trí, có nhật ký; không regex trên text phẳng; không sửa chữ luật trừ `_ERRATA`). `address`/`chapter` Chương/Mục sạch, `text` giữ nguyên nguồn.
3. **Trạng thái hiệu lực**: bãi bỏ hoặc thay thế **toàn văn** thì **lan xuống mọi provision con**; "bổ sung cụm từ" làm đích thành `bi_sua_doi`, "bổ sung khoản/điểm mới" giữ neo `con_hieu_luc`; "bãi bỏ/bỏ cụm từ" = `thay_the`. Bước dựng index: provision bị bãi bỏ không index; chunk mà mọi thân đều bị bãi bỏ thì bỏ; chunk còn lại chứa dòng bị bãi bỏ thì **cắt đúng dòng** (thiếu dòng thì `raise`); `bi_sua_doi` vẫn index kèm `status` và `via`. Chunker độc lập trạng thái.
4. **Văn bản đích** của quan hệ: ưu tiên tường minh trong chỉ thị/tham chiếu > lời dẫn của Điều/Khoản bao > tiêu đề Điều > **tiêu đề Chương** > mặc định cặp. `target_id` chỉ đặt khi ID thuộc tập ID của ĐÚNG văn bản đích; ngoài corpus thì null, note "đích ngoài corpus (<số hiệu>)". Ví dụ: 37/2026 có ba Chương sửa 79, 82/2024, 02/2018.
5. **Bộ lọc theo Điều** của văn bản sửa đổi: giữ Điều khi đích thuộc **chính các đơn vị của văn bản sửa đổi** (13/2025 còn Điều 6, 10, 11; Điều 12 sửa 79 bị bỏ vì nằm trong VBHN-41). Điều khoản thi hành/chuyển tiếp của các văn bản có bộ lọc (184, 37, 24) cũng bị bỏ; ngày hiệu lực nằm ở metadata.
6. **Model nhúng** `AITeamVN/Vietnamese_Embedding` (BGE-M3 fine-tune): nhập **chữ thô, không tách từ**; trần đã train **2048** (phải đặt `max_seq_length = 2048` tường minh); không tiền tố; CLS rồi L2; 1024 chiều; chỉ dense.
7. Bảng biểu do model Muse Spark 1.3 Contributor xhigh xem ảnh và trích (ADR-0015); `auto_check` kiểm thêm nhãn `Bảng N` (74 Điều 6 từng thiếu Bảng 1, đã trích lại).
8. Trích xuất quan hệ và chunk: chốt luật nhận dạng bằng quét toàn bộ corpus; "điều" viết thường là tham chiếu thật; không dùng LLM (ADR-0004); tra theo địa chỉ pháp lý không phải việc của BM25 (S1).

## 9. Cách làm việc đã dùng (để giữ chất lượng)

- Agent viết code; kiến trúc sư **tự kiểm độc lập** (dựng lại số bằng script riêng, tokenizer riêng, worktree sạch với đúng các file của ticket) rồi mới commit bằng đường dẫn tường minh. Tin số của agent cần đối chiếu: nhiều lần số tự báo đúng nhưng đo bằng cách khác lộ lỗi thật (Khoản lá lặp, trạng thái không lan xuống con, 37/2026 sai văn bản đích, 151 Điều 1).
- **Tự chấm 100/100 của người viết code không phải kiểm độc lập**; cần agent khác chấm, đọc nguồn trước khi xem đáp án, ép tầng yếu, và kiểm cả văn bản đích lẫn địa chỉ.
- omp (QA, chỉ đọc, chạy Muse Spark) dùng cho: review chéo code, chấm chéo mẫu, đọc ảnh bảng, nghiên cứu nguồn. Kernel REPL của agent QA phải `importlib.reload` sau mỗi lần repo đổi.
- Không agent nào commit/push; kiến trúc sư commit bằng đường dẫn tường minh sau khi kiểm.

## 10. Môi trường cần cho máy khác

`uv`, `ruff`, `pytest`; mạng ở lần chạy đầu để tải tokenizer của model nhúng (17 MB, cache ở `~/.cache/traffic-law-chatbot/`, kiểm SHA256 `b74659c8…8094a`; các test chunk dùng nó); `poppler-utils` (`pdftoppm`, `pdftotext`, `pdfinfo`) cho ticket 07/08/17; `opencode` CLI cho phần vision; `libreoffice --headless` cho DOC → HTML; Docker Compose cho Qdrant/PostgreSQL (ticket 19/20); Herdr chỉ cần khi muốn điều phối nhiều agent.
Việc nặng (parse đủ 19 đơn vị ~90–180 giây, nhúng) chỉ chạy trên Arch. Job GPU nặng (fine-tune, ablation đầy đủ) chạy trên Kaggle (xem `MEMORY.md`).
