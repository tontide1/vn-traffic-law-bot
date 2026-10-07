---
status: accepted
date: 2026-10-07
---

# Làm sạch corpus ở biên parser; `provisions.jsonl` có cấu trúc là bản chuẩn, markdown chỉ là bản xem

Đường ống là: file nguồn → parser (làm sạch bằng luật cấp node có test) → `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` → chunker. `provisions.jsonl` giữ nguyên cấu trúc (`id`, `kind`, `parent`, `text`) và được commit (kế hoạch ở ADR-0012, ADR-0010). Bản markdown sinh ra từ nó chỉ để người đọc bằng mắt, không phải bản chuẩn và không commit.

Vì sao làm ở parser chứ không ở chunker hay trên text phẳng: các lỗi đã đo (07/10/2026, trên 25 file HTML) đều là lỗi cấu trúc:

- Footer vbpl ("CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT / Đơn vị chủ quản: / Bộ Tư pháp") dính vào Điều cuối của 12 file.
- Tiêu đề Chương/Mục bị xếp thành node `preamble`, nên header chỉ có "Chương II > Mục 1".
- Đoạn không đánh số nằm giữa hoặc sau các Điểm bị gắn vào Khoản thay vì Điểm (trong phạm vi index: 108 đoạn giữa các Điểm, 23 đoạn sau Điểm cuối có ":" ở đoạn trước, 51 đoạn kết của Khoản). Bảng bị gắn vào Điều thay vì provision chứa nó.

## Luật làm sạch

- Chỉ bỏ nhiễu, **không sửa nội dung pháp lý**: chữ phải nguyên văn để kiểm tra trích dẫn còn giá trị. Mọi sửa lỗi gõ chỉ qua `_ERRATA`/`_PAGE_ERRATA` đã đối chiếu nguồn chính thống, như hiện nay.
- Mỗi dòng bị bỏ phải khớp **nguyên văn** một mẫu nhiễu trong danh sách cho phép và đứng đúng vị trí (ví dụ ba dòng footer ở cuối văn bản). Mỗi lần chạy ghi nhật ký những gì đã bỏ (mẫu, vị trí, số lượng theo văn bản).
- Đoạn không đánh số gắn theo vị trí và nhìn trước: giữa các Điểm thì thuộc Điểm đứng trước; sau Điểm cuối thì thuộc Điểm nếu đoạn trước kết thúc bằng ":", nếu không thì thuộc Khoản (đoạn kết). Bảng gắn vào provision sâu nhất đang mở. Tiêu đề Chương/Mục gắn vào node Chương/Mục.
- Không làm sạch bằng LLM (không tất định) và không làm sạch bằng regex quét text phẳng.
- ID provision không đổi (ADR-0012), nên gold set không bị ảnh hưởng. Trường `parent` của node `content` và `table` đổi nghĩa (trỏ tới provision sâu nhất chứa nó).

## Cổng kiểm chứng (đặt nặng vì làm sạch sai làm hỏng cả RAG)

1. **Danh sách cho phép:** không dòng nào biến mất khỏi `provisions.jsonl` mà không nằm trong nhật ký làm sạch.
2. **Bất biến không mất chữ:** mọi đoạn nguồn hoặc nằm trong một provision, hoặc nằm trong nhật ký với mẫu hợp lệ.
3. **Đối chiếu hai nguồn độc lập** với văn bản có cả HTML vbpl lẫn PDF Công báo (168, 336, 184, 236, 238, 94, 105/2026, 12/2025, 13/2025, 65/2024, 72/2024): parse cả hai và so từng provision theo ID. Mọi khác biệt về con số pháp lý phải được giải thích trong manifest; khác biệt chữ còn lại phải được ghi lại. Đây là cách phát hiện lỗi đáng tin nhất mà không cần đọc tay.
4. **Đơn vị chỉ có PDF** (49, 55, 58, 65, 74, 27, 29, 47, 36-BYT, 51): kiểm mẫu trang đối chiếu ảnh, kèm số liệu cấu trúc như hiện nay (Chương/Điều liên tục, footnote 1:1).
5. **Chạy đủ 19 đơn vị tại máy Arch** và đính báo cáo vào ticket, vì máy Ubuntu không được parse nặng (AGENTS.md).
6. **Đọc mẫu có hệ thống:** agent đọc bản markdown đã sinh, báo những bất thường (mảnh rời, Điểm tách sai, header sót); bạn chỉ xem những chỗ được báo.

## Considered Options

- **Dump toàn corpus ra txt/markdown phẳng rồi làm sạch bằng regex (đề xuất của chủ dự án, rồi chủ dự án đồng ý đổi):** bị loại làm bản chuẩn, vì flatten làm mất cây provision nên không còn biết đoạn nối thuộc Điểm hay Khoản, và dựng lại cây nghĩa là chạy lại parser. Regex quét đã khớp nhầm cả điều khoản thật (Điều 10 Khoản 2 NĐ 151 "…xây dựng cơ sở dữ liệu quốc gia…", Điều 12 Khoản 4 12/2025/TT-BCA). Tách phần bản xem markdown ra thì giữ được lợi ích dễ đọc.
- **Làm sạch trong chunker:** bị loại, vì sinh hai nguồn sự thật và `provisions.jsonl` đã commit vẫn bẩn.
- **Làm sạch bằng LLM:** bị loại, vì không tất định và có thể sửa chữ pháp lý.
- **Bỏ luôn các tiêu đề:** bị loại. Tiêu đề Điều là thứ duy nhất phân biệt loại phương tiện (ADR-0016); chỉ bỏ nhiễu, không bỏ tiêu đề.

## Consequences

- Phải cập nhật test parser hiện có (`tests/test_vbpl_html_parser.py`, `tests/test_pdf_only_units.py`) cho nghĩa mới của `parent` và cho nhật ký làm sạch; mọi test ID phải xanh nguyên.
- Phần nhiễu riêng của PDF Công báo vẫn xử lý trong `vbpl_pdf_parser`, vẫn theo nguyên tắc trên (khớp nguyên văn và có nhật ký).
- Chunker (ADR-0016) chỉ đọc `provisions.jsonl` đã sạch và tin vào `parent`.
