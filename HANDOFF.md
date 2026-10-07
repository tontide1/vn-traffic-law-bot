# HANDOFF — 08/10/2026 (P1: ticket 01–08, 09 phần HTML và 14 xong; 10 đang làm; còn việc chờ máy Arch)

Tài liệu bàn giao phiên 07/10/2026 (máy Arch/Omarchy). Phiên sau đọc file này trước, rồi đọc ticket
được giao; **xoá file này khi đã tiếp nhận xong**.

> ⚠️ Đọc kỹ: phần còn lại của **P1 Corpus** đã có spec (`.scratch/p1-corpus/spec.md`) và ticket 09–20
> (BM25 **tự viết** theo ADR-0014, không phải BM25X). Tiến độ 08/10: **14 xong** (`62848c3`), **09 xong phần HTML** (`7f468a3`;
> hồi quy PDF chưa chạy, xem mục "Việc chờ máy Arch"), **10 đang giao cho pi**. Đã push `origin` tới `ee4d970`. P2 chưa bắt đầu.

## Trạng thái repo

- Nhánh `main`, đã push `origin` (`git@github.com:tontide1/vn-traffic-law-bot.git`, **private**).
- Bộ test nhẹ (`test_vbpl_html_parser`, `test_legal_address`, `test_bm25`, `test_tokenizer`, `test_smoke`, `test_vision_extract`): **178 passed** (08/10, Ubuntu) · `uv run --extra dev ruff check .`: clean. **Chưa chạy** `test_vbpl_pdf_parser` và `test_pdf_only_units` sau ticket 09 (cần Arch).
- P0 xong 8/8. **8/8 ticket của P1 xong** (`.scratch/p1-corpus/issues/`), nhưng xem cảnh báo trên:
  P1 theo PLAN còn việc chưa có ticket.

| Ticket | Trạng thái | Commit / bằng chứng |
|---|---|---|
| 01 tải 59 file nguồn + manifest | done | `docs/corpus/manifest.md` |
| 02 parser HTML vbpl (NĐ 168) | done | `5dc64a6` |
| 03 parser PDF VBHN (55-VBHN) | done | `10004d0` |
| 04 convert `41-VBHN-BCA.doc` → HTML | done | `d3b6f18` |
| 05 ranh giới văn bản sửa đổi + Phụ lục | done | `a2c28c9`, `3c63f56` |
| 06 parse 41-VBHN-BCA HTML | done | `2e990a7` |
| 07 parser đơn vị chỉ có PDF | done | `4ed736e`, `e8fe436`, `446676b`, `21c1695` |
| 08 trích bảng biểu bằng model vision | done (chờ duyệt ADR-0015) | `docs/corpus/extracted/` |

Số Điều parse được sau phiên này: 49/VBHN-VPQH 86 (1..86), 47/2024/TT-BGTVT 35 (1..35),
36/2024/TT-BYT 10 (1..10) + 49 node annex, 27/VBHN-BXD 34, 29/VBHN-BXD 47, 65/2026/VBHN-BXD 71
(1..70 + 52a), 58/VBHN-BXD p1 78, 74/2026/VBHN-TT-BXD 12. 24 file HTML vbpl parse **0 ID trùng**.
Riêng 51/2024/TT-BGTVT p1: 2 Điều của Thông tư + 1733 node annex (QCVN 41:2024 cắt sang annex),
p2–p4 toàn annex; **không còn đơn vị nào raise**.

## Việc chờ máy Arch (chưa làm được ở phiên 08/10, chủ dự án chưa dùng được Arch)

1. **Hồi quy PDF cho ticket 09** (2 ô chưa tick trong `.scratch/p1-corpus/issues/09-...md`). Sau khi `git pull origin main` (đã có `7f468a3`):
   `uv sync --extra dev && uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py -q` (kỳ vọng xanh).
   Nếu đỏ, nguyên nhân thường gặp theo pi: luật gom tiêu đề Chương/Mục chữ hoa (dòng chỉ gồm số/ký hiệu đã bị loại, nhưng đoạn viết hoa khác vẫn có thể bị gom) hoặc kỳ vọng `parent` mới của đoạn nối.
   Chỉ khi xanh mới đóng ticket 09; đến lúc đó nhánh PDF coi như **chưa kiểm** sau thay đổi này.
2. Ticket **13** (đối chiếu HTML↔PDF), **17** (đơn vị PDF + thống kê đủ 19 đơn vị, đóng băng tham số chunk) và **19** (nhúng Qdrant) cần Arch; ticket 18 chạy toàn corpus cũng cần Arch.
   Ticket 17 đã gom cả ba việc nợ PDF từ review (nhật ký nhiễu `_is_noise`, audit tiêu đề PDF, cổng không mất chữ cho phần cắt trước seam).
2b. ~~Ticket 16, 4 đích của 37/2026 không có trong 79~~ — **đã giải thích, không cần Arch**: 37/2026 có 3 Chương sửa 3 Thông tư khác nhau (Chương I → 79/2024, Chương II → 82/2024/TT-BCA, Chương III → 02/2018/TT-BCA); opencode gán nhầm mọi chỉ thị cho 79. Sửa ở ticket 16 vòng 3 (đích lấy từ tiêu đề Chương).
3. Trong lúc chưa có Arch: làm được 10, 11, 12, 14 (xong), 16, 15 (phần HTML) và code + test fixture của 18/20 trên Ubuntu. **Không** freeze tham số chunk (ADR-0016) và không đóng 09, 13, 17, 19 khi chưa chạy Arch.

## Việc nhỏ đã phát hiện, chưa giao (08/10/2026)

1. **`address`/`chapter` của Chương/Mục dán liền tiêu đề** (omp soát, tôi đã đo): 336/2025 có 3 Chương + 2 Mục (`Chương INHỮNG QUY ĐỊNH CHUNG`,
   `Chương IIITHẨM QUYỀN…`, `Chương IVĐIỀU KHOẢN…`, `Mục 1\xa0VI PHẠM…`) và **210 provision mang `chapter` bẩn**; 158/2024 (`index=false`) 17 hàng và 996
   provision. `title` đã tách đúng, chỉ `address`/`chapter` còn dính. Cách làm: nhận số La Mã theo **dãy liên tục** (số kế tiếp = trước + 1; "ICÁC" có thể là
   I + CÁC hoặc IC, nên không tham lam), chuẩn hoá NBSP, lỗi to thì `raise`; `text` giữ nguyên nguồn (cổng không mất chữ). Giao pi sau ticket 11 vòng 2.
2. Kiểm xác định "mọi nhãn `Bảng N` ở text layer phải có trong bản trích" cho `vision_extract.py` (ticket 08, Comments).
3. Khối ký/Nơi nhận còn là `annex` ở 236/2026, 336/2025, 72/2024 (không index, nhẹ): gộp vào ticket 17.
5. Ticket 18 (`chunk_index.py`): `doc_indexed` OR-ghép khi `index` hỗn hợp trong một văn bản ⇒ nên `raise`; thêm test provision bãi bỏ nhiều dòng trong chunk `~n`, cây ba tầng; `repealed_via` chỉ khi UI P4 cần (omp review 08/10).
4. 105/2026: preamble chẻ 12 dòng, thiếu dòng quốc hiệu (nhẹ, không ảnh hưởng index).

## Việc đã chốt trong phiên (đừng làm lại)

1. Bỏ `51-2024-TT-BGTVT.congbao-p5.pdf` (chỉ là hình biển báo) — đã `git rm`.
2. `29/VBHN-BXD` (12/06/2026) là bản hợp nhất đã gộp `24/2026/TT-BXD`; `candidates.md` đã sửa.
3. Ranh giới văn bản sửa đổi: nội dung sau "… như sau:" là `kind="content"`, không sinh ID.
   Phụ lục/mẫu biểu/chữ ký → `kind="annex"`, không sinh provision.
4. Lỗi đánh số **của bản gốc**: `09/2025/TT-BXD` in "5." hai lần ở Điều 2 và "11." hai lần ở Điều 16
   (đã đối chiếu Công báo) → giữ ký hiệu gốc + hậu tố `#n` cho lần xuất hiện thứ 2 trở đi; văn bản khác
   vẫn `raise` khi trùng ID. Ghi chú nằm trong `docs/adr/0012-provision-id-from-legal-address.md`.
5. Errata trang PDF: `_PAGE_ERRATA` + manifest mục 10 (trang trống/trang chỉ có số trang ghi errata;
   49/VBHN-VPQH p66 gõ lại Điều 86 + chữ ký; 58-p2 p27–28 bỏ có chủ đích, mẫu GMS tiếng Anh).
6. `doc_id` của 49/VBHN-VPQH là `49/VBHN-VPQH@2026-03-17` (VBHN kèm ngày, ADR-0002) — dùng doc_id
   **thiếu ngày** thì `_PAGE_ERRATA` không khớp và parser raise.
7. Bảng biểu: dùng model `opencode-go/muse-spark-1.3-contributor#xhigh` (không dùng OCR), một "unit" =
   mọi trang bảng vắt qua, prompt nguyên văn ghi trong artifact; kết quả ở `docs/corpus/extracted/`.
8. `.pi/mcp.json` đã xoá khỏi repo (chủ dự án chốt): khai báo MCP của pi giữ ở user-level
   (`~/.pi/agent/mcp.json`) vì entry cấp project **đè** entry cùng tên ở user-level (pi docs `mcp.md`).

## Việc tiếp theo (theo thứ tự)

1. **Tạo ticket cho 3 việc P1 còn thiếu** (theo flow `/ask-matt`: `/grill-with-docs` → `/to-spec` → `/to-tickets`,
   ghi vào `.scratch/p1-corpus/issues/`):
   (a) chunker thích ứng trên node provision/annex, (b) trích tham chiếu chéo ("theo quy định tại Điều…") thành
   quan hệ, (c) ghi `documents/provisions/relations.jsonl` + nạp PG + index Qdrant/BM25 tự viết (ADR-0014, không phải BM25X).
   Đây là đường lõi để P2 đo được, nên làm trước khi bắt gold set.

   **Đã chốt khi grill 07/10/2026** (ADR-0016 chunking, ADR-0017 làm sạch; chủ dự án đặt nặng hai việc này):
   làm sạch ở biên parser (không regex trên text phẳng), `provisions.jsonl` có cấu trúc là bản chuẩn, markdown chỉ là bản xem;
   chunk = phân hoạch theo cây, mang lời dẫn cha, header không có Chương/Mục, trần 512 token; quan hệ gồm tham chiếu và
   sửa đổi/bãi bỏ (ADR-0002 addendum); không index annex thô (QCVN làm sau); chunker độc lập `relations.jsonl`;
   việc nặng (parse đủ 19 đơn vị, nhúng) chỉ chạy trên Arch. Spec: `.scratch/p1-corpus/spec.md`. **Ticket 09–20 đã viết và duyệt (07/10/2026)** trong `.scratch/p1-corpus/issues/`:
   09 parser sạch → 10 tracer NĐ 168 (nguồn→chunk→BM25) → 11 registry + corpus 16 văn bản HTML → 12 chunker đầy đủ + bất biến →
   17 đơn vị PDF + thống kê 19 đơn vị (Arch, đóng băng tham số) → 18 index BM25 / 19 Qdrant (Arch) / 20 nạp PG;
   luồng B: 14 bộ phân tích địa chỉ (không blocker, chạy song song 09; cạnh đã nới 07/10) → 16 sửa đổi/bãi bỏ + trạng thái (sau 11) → 15 tham chiếu chéo;
   13 đối chiếu HTML↔PDF (Arch, sau 11). Luồng A giao pi (`wA:p2`), luồng B giao opencode (`wA:p3`); review chéo cho 09, 12, 17.
   Đã giao: pi ← ticket 09 (xong HTML) rồi 10 (đang làm); opencode ← ticket 14 (xong, đã cross-review 09). Ticket tiếp theo sẵn sàng sau 10: 11 (luồng A), 16 rồi 15 (luồng B, sau 11).
2. ~~Chủ dự án chốt ADR-0015~~ — **đã `accepted` (07/10/2026)**: index `annex_extracted` vào BM25/Qdrant v1,
   chỉ node `auto_check: pass`, không trích dẫn như nguyên văn. Bắt buộc: việc xem ảnh và trích bảng do model
   Muse Spark 1.3 Contributor xhigh làm, agent **không** tự viết code Python/JS để trích (xem ADR-0015).
3. **P2 (09–15/10)**: gold set 100 câu (LLM viết nháp, chủ dự án duyệt theo đợt 25 câu), metric
   ở mức provision + paired bootstrap, chạy B0–B2, R1, R2 (xem `PLAN.md`).

## Cần chủ dự án quyết

- Ghi chú `#n` trong ADR-0012: xác nhận là đủ, hay muốn tách thành ADR riêng.
- Phạm vi P1-08: phiên này **chủ động không** trích Phụ lục mẫu biểu của 27/29/65 (biểu mẫu, không mang
  quy định dạng số, lại chính là nguồn gây trùng ID provision) — xác nhận là chấp nhận được.

## Cảnh báo & bài học

- **Vision không đủ để tự tin**: bảng có nhiều nhóm cột mà prompt không nói "trích đủ tất cả nhóm cột"
  thì model chỉ trả nhóm đầu, `auto_check` vẫn `pass` (kiểm tự động chỉ so sự có mặt của số, không biết
  số thuộc cột nào). Đã bắt được ca này ở 27/VBHN-BXD Điều 7 và trích lại; lần sau phải đếm cột đối chiếu ảnh.
  Ca thứ hai (07/10, audit mắt của omp): 74/2026/VBHN-TT-BXD Điều 6 từng **thiếu cả Bảng 1** (60/50) vì
  prompt ghi "MỘT bảng" cho trang có hai bảng; đã trích lại. `auto_check` không bắt được vì số trùng Bảng 2.
  Còn việc nhỏ: kiểm xác định "mọi nhãn `Bảng N` ở text layer phải có trong bản trích" (ticket 08, Comments).
- **`reference/` (91MB, 397 file, đang tracked)** chứa chuỗi giống Gemini API key của tác giả gốc
  (`reference/Agentic-RAG-Traffic-Law/research/claw.ipynb`). Repo GitHub hiện **private**; trước khi public
  phải purge `reference/` khỏi lịch sử git (PLAN, mục rủi ro).
- Không chạy workload nặng trên máy Ubuntu (AGENTS.md). Parse toàn corpus ~90–180 giây; mỗi lượt vision
  7–93 giây — chỉ chạy trên Arch.

## Môi trường cần cho máy khác

`uv`, `ruff`, `pytest`; mạng ở lần chạy đầu để tải tokenizer của model nhúng (17 MB, cache ở `~/.cache/traffic-law-chatbot/`, kiểm SHA256; các test chunk dùng nó); `poppler-utils` (`pdftoppm`, `pdftotext`) cho ticket 07/08; `opencode` CLI (v2.0.24)
cho phần vision; `libreoffice --headless` cho DOC → HTML; Herdr chỉ cần khi muốn điều phối nhiều agent
(pane của phiên này chỉ tồn tại trên máy Arch đã chạy phiên).
