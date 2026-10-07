# MEMORY

Những bài học agent cần nhớ cho lần sau. Lý do của các quyết định nằm ở `docs/adr/`, việc đang làm nằm ở `PLAN.md`, spec và ticket nằm ở `.scratch/`.

## Lessons

- README của các repo tham khảo không khớp với code. Repo 2 mô tả node "grade" nhưng code không có, và ghi e5-small trong khi code dùng e5-base. Kết luận dựa vào code, không dựa vào README.
- Mẫu `.gitignore` cho Python có dòng `lib/`, dòng này đã chặn luôn `src/lib/` của frontend repo 2 khiến frontend không build được. Phải kiểm tra `.gitignore` không chặn thư mục chứa source.
- LLM hay bịa số hiệu văn bản (VBHN, Thông tư). Chỉ ghi những số hiệu đã kiểm chứng trên nguồn gốc (PDF Công báo, datafiles.chinhphu.vn, vbpl.vn), không dựa vào bản tóm tắt.
- "Còn hiệu lực" không có nghĩa là "chưa bị sửa đổi". NĐ 165 còn hiệu lực nhưng đã bị NĐ 241/2026 sửa đổi; NĐ 168 bị NĐ 238/2026 sửa đổi; NĐ 160 đã bị NĐ 94/2026 bãi bỏ. Văn bản sửa đổi phải được tra riêng cho từng văn bản.
- Số hiệu VBHN-VPQH không chứa năm, nên các số bị dùng lại qua từng năm: 49/VBHN-VPQH và 55/VBHN-VPQH đều có bản cũ khác nội dung. Phải xác minh bằng header và ngày trên PDF gốc, không xác minh chỉ bằng số.
- Tab Lược đồ của vbpl.vn có thể chậm cập nhật (Luật 36/2024 ghi 0 VBHN trong khi 55/VBHN-VPQH đã có từ 23/03/2026). Phải kiểm chéo với datafiles.chinhphu.vn hoặc Công báo.
- Số đo của champion UIT-DSC là ở mức văn bản, trên 328k chunk, nên không dùng làm baseline (ADR-0003).
- Ở repo 2, query rewrite làm giảm Recall và reranker không làm tăng Recall (`research/results/metrics/rq9_*`, `rq10_*`). Đo trước khi bật hai bước này.
- HTML vbpl.vn có lỗi gõ ký hiệu điểm (NĐ 168: "đ)" thay "d)", "c)" thay "e)") làm trùng provision ID. Sửa bằng errata đối chiếu ảnh trang PDF chính thống, không đoán theo thứ tự chữ cái.
- PDF VBHN có thể có trang cuối là ảnh scan với lớp OCR không dấu (55-VBHN trang 74). Đo tỉ lệ ký tự có dấu theo từng trang trước khi tin lớp text.
- Trong PDF, chữ số nhỏ có thể là số chỉ footnote hoặc số mũ ("cm3"). Footnote VBHN đánh số liên tục, nên chỉ nhận số chỉ khi đúng số kế tiếp.
- Test xanh không chứng minh parser đúng: luôn chạy parser trên file thật và đọc output (số Chương, text trọn vẹn của một khoản, footnote gắn đúng chỗ).
- Metadata `pages/words/chars` trong file `.doc` của CSDL BCA là số cũ, không dùng để phán đoán mất chữ: 41-VBHN-BCA ghi 12.543 từ / 71.500 ký tự / 1 trang trong khi thân văn bản thật ~23.000 từ và header tự đánh trang 37. Phán theo nội dung (đếm Điều/Chương, anchor ↔ footnote 1:1, block lặp bất thường) và chạy lại lệnh chuyển để xác nhận file ra byte-identical (LibreOffice 26.8.0.3 xuất deterministic).
- Đo parser bằng cách drop trang ở runtime (`_pages` bỏ trang hỏng) làm lệch số trang của mọi trang sau (errata `{109: []}` ăn nhầm trang 110): đo "có/không errata" bằng `monkeypatch` `_PAGE_ERRATA`, không drop trang.

- Regex quét text phẳng để tìm nhiễu (footer, "cơ sở dữ liệu quốc gia", "Bộ Tư pháp"…) khớp nhầm cả điều khoản thật. Chỉ bỏ nhiễu bằng khớp nguyên dòng ở đúng vị trí (ví dụ 3 dòng footer vbpl ở cuối văn bản), có nhật ký, và đối chiếu bằng cổng "không mất chữ" (ADR-0017).
- Chunking đo bằng token của tokenizer thật, không đoán từ ký tự; mô phỏng trên file thật trước khi chốt tham số. Tiêu đề Chương/Mục dài (trung bình 48 token mỗi Điều) làm header lấn át phần thân; mức phạt nằm ở lời dẫn của Khoản nên chunk Điểm phải mang lời dẫn (ADR-0016).
- Tiêu đề Chương/Mục có thể dán liền vào dòng Chương (158, 336) và có thể xuống nhiều dòng (NĐ 168 Chương III = 2 dòng): gom theo run dòng chữ hoa, dừng ở dòng chữ thường hoặc dòng mở đầu provision khác. Tiêu đề rất dài ở văn bản sửa đổi nhiều văn bản (24/2026/TT-BXD: tới 482 ký tự), nên chỉ để làm metadata (ADR-0016).
- Mọi thay đổi gộp block ở parser phá tương ứng 1:1 giữa blocks và node mà parser dùng để gắn footnote; phải truyền bản đồ block → node (`owners`), nếu không footnote lệch chủ im lặng.
- Đừng chốt luật nhận dạng bằng mẫu hẹp: "điều" viết thường xuất hiện 13 lần trong 25 file HTML và cả 13 đều là tham chiếu thật ("các điều 8, 9, 10 … Thông tư này", "tại điều này"); luật "chỉ khớp Điều hoa" mất đúng các tham chiếu đó. Quét toàn corpus trước khi đổi luật.
- Bất biến chunk phải so theo **định danh provision**, không so chuỗi text: NĐ 168 có những Điểm khác Điều nhưng text giống hệt (`Điều6.Khoản3.Điểmb` và `Điều8.Khoản3.Điểmb`), so chuỗi báo lỗi giả (70 ca). Tiêu đề Điều 7 NĐ 168 có lỗi in "giấy phép lái của" ở cả HTML lẫn PDF chính thống: chunk giữ nguyên văn, không sửa.
- BM25 trên chunk không tra được theo địa chỉ pháp lý: "Điều 6 Nghị định 168/2024/NĐ-CP" trả chunk có tham chiếu "Điều 6" trong thân (token `điều_6` có ở thân nhiều chunk, số hiệu có ở mọi chunk nên idf gần 0). Tra theo cấu trúc là việc của S1 (ADR-0004), đừng kỳ vọng BM25 làm.

- Bản trích bảng bằng model vision có thể **thiếu cả một bảng** mà `auto_check` vẫn `pass` (74/2026/VBHN-TT-BXD Điều 6 mất Bảng 1 vì số 60/50 trùng Bảng 2; "20/20 số khớp" chỉ chứng minh không bịa, không chứng minh đủ). Prompt "MỘT bảng" cho trang có nhiều bảng là nguyên nhân. Khi nhận bản trích: đếm số bảng/nhóm cột trên ảnh và nhãn `Bảng N` ở text layer, rồi mới coi là đủ.
- Mẫu `.gitignore` không có `/` đầu khớp mọi cấp: `artifacts/` đã chặn luôn `docs/corpus/artifacts/` (artifact commit). Trước khi chốt thư mục artifact chạy `git check-ignore -v`, và dùng `/artifacts/` cho thư mục gốc.
- Metadata trích được từ chính văn bản (tiêu đề, ngày ban hành, ngày hiệu lực) thì có test đối chiếu lại toàn bộ; chỗ không trích được ghi ngoại lệ có lý do (41/VBHN: HTML LibreOffice hỏng "T HÔNG TƯ", "b iển"), không nới phép so.
- Văn bản sửa đổi có thể sửa **nhiều văn bản khác nhau**, và văn bản đích nằm ở **tiêu đề Chương**, không chỉ ở chỉ thị hay tiêu đề Điều (37/2026/TT-BCA: Chương I sửa 79/2024, II sửa 82/2024, III sửa 02/2018). Gán văn bản đích mặc định của cặp cho mọi chỉ thị tạo link và trạng thái giả trông hợp lệ (7/9 provision của 79 bị đánh "bị sửa đổi" sai). Thứ tự ưu tiên: chỉ thị > Điều > Chương > mặc định cặp; quét mọi chỗ lệch bằng bảng.
- Trạng thái hiệu lực phải **lan xuống provision con** khi cha bị thay thế/bãi bỏ toàn văn (168: 88 con, gồm 12 mức phạt của Điều 20 Khoản 5, còn bị coi hiệu lực); "bổ sung cụm từ" đổi text đích nên là sửa đổi, khác "bổ sung khoản mới". Đo trên dữ liệu thật, đừng tin số lượng tự báo.
- Người viết code tự chấm mẫu 100/100 không phải kiểm độc lập (nó chấm đúng cả 19 quan hệ sai đích). Chấm chéo bằng agent khác, đọc nguồn trước khi xem đáp án, và ép mẫu có nhóm yếu (bổ sung cụm từ, bãi bỏ, đích rỗng).
- Model nhúng `AITeamVN/Vietnamese_Embedding` (BGE-M3 fine-tune): nhập **chữ thô, không tách từ**; trần đã train **2048** (8192 trong config là di sản BGE-M3, phải đặt `max_seq_length = 2048` tường minh); không prefix; CLS rồi L2; 1024 chiều; chỉ dense. Nguồn và trích nguyên văn ở Comments ticket 19.

## Conventions

- Chạy Python qua `uv run`. Các job GPU nặng (fine-tune, full ablation) chạy trên Kaggle.
- Bảng/hình/ký hiệu trong ảnh trang do model Muse Spark 1.3 Contributor xhigh xem và trích (đa phương thức); agent không tự viết code Python/JS để trích hay "sửa" nội dung bảng thay model, code chỉ render ảnh, gọi model, đóng gói, kiểm số (ADR-0015).
- Văn bản là luật Việt Nam, nhiều từ Hán Việt và thuật ngữ pháp lý có nghĩa chuyên biệt (ví dụ các biện pháp khác nhau: "tước quyền sử dụng giấy phép", "đình chỉ", "thu hồi", "tạm giữ", "tịch thu"; các kiểu sửa văn bản: "bãi bỏ", "thay thế", "sửa đổi, bổ sung", "hết hiệu lực"). Làm corpus, chunking, tokenizer, embedding sai ở bước đầu thì retrieval hỏng cả hệ thống. Khi quyết định luật tách/chuẩn hoá từ, stopword, từ đồng nghĩa, errata, thuật ngữ trong glossary hay cách chia chunk mà **không chắc nghĩa một từ**: đối chiếu văn bản gốc, tìm trên web (nguồn chính thống: vbpl.vn, Công báo, thuvienphapluat) hoặc hỏi lại người dùng. Không đoán nghĩa, không tự lập bảng đồng nghĩa hay bỏ từ theo cảm tính (bài học "không", "điều" ở trên).
- VinaLawRAG và `reference/` chỉ được đọc, không được sửa, không port code: chỉ mượn ý tưởng rồi đề xuất cách tốt hơn cho dự án này.
