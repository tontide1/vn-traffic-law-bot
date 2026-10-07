# 09: Parser làm sạch: footer, tiêu đề Chương/Mục, gắn đúng đoạn nối và bảng

**What to build:** Parser (HTML và phần dùng chung với PDF) cho ra provision **sạch** theo ADR-0017, để chunker và mọi bước sau không còn thừa hưởng nhiễu và gắn sai. Ba lỗi cần sửa ở gốc `classify_text_blocks` (không vá ở chunker), ID provision **không đổi** (ADR-0012):

1. **Footer vbpl** ("CƠ SỞ DỮ LIỆU QUỐC GIA VỀ PHÁP LUẬT" / "Đơn vị chủ quản:" / "Bộ Tư pháp") dính vào provision cuối của 12 file HTML (ví dụ Điều 55 NĐ 168). Chỉ bỏ khi **khớp nguyên dòng và đứng ở cuối văn bản**; mỗi lần bỏ ghi vào nhật ký làm sạch.
2. **Tiêu đề Chương/Mục** hiện bị xếp thành node `preamble` ngay sau node Chương/Mục (ví dụ `Chương II` → preamble "HÀNH VI VI PHẠM, HÌNH THỨC, MỨC XỬ PHẠT, MỨC TRỪ ĐIỂM GIẤY PHÉP LÁI XE"). Gắn tiêu đề vào node Chương/Mục tương ứng. Preamble thật ("Căn cứ …", tiêu đề văn bản) giữ nguyên.
3. **Đoạn không đánh số và bảng** hiện gắn vào Khoản (hoặc Điều, với bảng) thay vì provision chứa chúng. Quy tắc nhìn trước: đoạn nằm **giữa các Điểm** thì thuộc Điểm đứng trước; đoạn **sau Điểm cuối** thì thuộc Điểm nếu đoạn trước kết thúc bằng ":", nếu không thì là đoạn kết của Khoản; bảng thuộc provision sâu nhất đang mở. Trường `parent` của node `content` và `table` đổi nghĩa thành provision sâu nhất chứa nó.

Chỉ bỏ nhiễu, **không sửa chữ pháp lý** (ngoài errata đã đối chiếu nguồn chính thống). Không làm sạch bằng LLM, không bằng regex quét text phẳng (đã đo: regex quét khớp nhầm điều khoản thật như Điều 10 Khoản 2 NĐ 151 và Điều 12 Khoản 4 12/2025/TT-BCA).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0017, ADR-0012, `CONTEXT.md`, mục "Lessons" của `MEMORY.md`. Dùng `/tdd`, tuân theo `/test-audit` khi sửa test.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Trên cả 25 file HTML (24 vbpl + 41-VBHN-BCA) không node nào còn chứa ba dòng footer; chỉ dòng khớp nguyên văn ở cuối văn bản bị bỏ, và mọi dòng bị bỏ nằm trong nhật ký làm sạch (mẫu, vị trí, số lượng theo văn bản)
- [ ] Test hồi quy: điều khoản thật có cụm "cơ sở dữ liệu quốc gia" (NĐ 151 Điều 10 Khoản 2; 12/2025/TT-BCA Điều 12 Khoản 4) vẫn còn nguyên
- [ ] Mọi node Chương/Mục có tiêu đề (đối chiếu tay trên NĐ 168: Chương I "NHỮNG QUY ĐỊNH CHUNG", Chương II và Mục 1 "VI PHẠM QUY TẮC GIAO THÔNG ĐƯỜNG BỘ"); không còn node `preamble` nào là tiêu đề Chương/Mục
- [ ] Đoạn nối gắn đúng theo quy tắc nhìn trước. Kiểm trên file thật: đoạn "Trường hợp …" giữa điểm b và điểm c của Điều 38 Khoản 2 NĐ 158/2024 thuộc Điểm b; đoạn "Biển số xe có seri …" sau "e) Một số trường hợp có seri riêng, gồm:" (41-VBHN Điều 37 Khoản 5) thuộc Điểm e; đoạn "Trường hợp giấy tờ quy định tại điểm b, điểm c và điểm d khoản này …" sau Điểm cuối (NĐ 94/2026 Điều 19 Khoản 1, đoạn trước kết thúc bằng ".") thuộc Khoản
- [ ] Bảng gắn vào provision sâu nhất đang mở: đọc nguồn và xác nhận trên các văn bản có bảng (14/2025/TT-BXD, 17/2026/TT-BXD, 38/2024/TT-BGTVT, 158, 336, 36/2024/TT-BGTVT, 72/2024, 41-VBHN: 18 node bảng trong HTML) và không còn bảng nào gắn vào Điều khi nó nằm trong Khoản/Điểm
- [ ] Tập ID provision của mọi văn bản trước và sau thay đổi **trùng khớp** (test hồi quy so sánh tập ID trên 25 HTML)
- [ ] Bất biến không mất chữ: mọi đoạn nguồn hoặc nằm trong một provision, hoặc nằm trong nhật ký làm sạch
- [ ] Các test hiện có (`tests/test_vbpl_html_parser.py`, `tests/test_vbpl_pdf_parser.py`) được cập nhật cho nghĩa mới của `parent` và vẫn xanh; không weaken test để cho qua
- [ ] Luật chung cũng áp dụng cho nhánh PDF. Hồi quy PDF (`tests/test_pdf_only_units.py` và `tests/test_vbpl_pdf_parser.py`) **chỉ chạy trên máy Arch** (AGENTS.md); báo kết quả vào `## Comments`
- [ ] `uv run --extra dev ruff check .` sạch

## Comments
