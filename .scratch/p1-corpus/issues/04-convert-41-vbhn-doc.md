# 04: Chuyển 41-VBHN-BCA.bocongan.doc sang HTML

**What to build:** Đơn vị index 15 đã chốt dùng chính file VBHN `41-VBHN-BCA.bocongan.doc` (theo quyết định ở ticket 02, ADR-0002 + ADR-0012). Cần chuyển file này sang HTML **một lần** bằng LibreOffice headless, commit file kết quả cạnh file `.doc` (ADR-0010), rồi ghi lệnh + phiên bản LibreOffice vào `docs/corpus/manifest.md` để có thể tái tạo.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Chuyển đổi: `soffice --headless --convert-to html docs/corpus/sources/41-VBHN-BCA.bocongan.doc --outdir docs/corpus/sources/`; commit file HTML kết quả cạnh `.doc`; ghi lệnh + phiên bản LibreOffice vào manifest
- [x] **Không tự giải mã `.doc` bằng tay**: file là Word 97 OLE binary với 149 revision; Word "fast save" có thể còn text đã xoá trong binary — phải dùng bộ đọc Word thật (LibreOffice), rồi kiểm theo acceptance bên dưới
- [x] Acceptance khi chuyển xong:
  - [x] Đủ tiêu đề Điều 1 → Điều 40 (đo thô trên file gốc: 41 dòng tiêu đề, gồm "Điều 3. Điều khoản thi hành" của VBHN)
  - [x] Dấu tiếng Việt đúng (thân văn bản Word 97 lưu UTF-16; đo thô đọc đúng "Điều 1. Phạm vi điều chỉnh")
  - [x] Footnote VBHN tách khỏi thân văn bản — giả định ~21 chỗ "được sửa đổi", ~17 "bãi bỏ", **phải kiểm chứng khi làm**
  - [x] Đối chiếu ngẫu nhiên vài khoản với HTML thành phần 79/2024 + 13/2025 + 51/2025
- [x] Nếu bản chuyển lỗi (mất Điều, sai dấu, lẫn text cũ): **dừng, ghi lại, chờ chủ dự án** — không tự chuyển sang văn bản thành phần (quyết định dùng 41/VBHN-BCA đã chốt ở ticket 02)
- [x] `41-VBHN-BCA.bocongan-bieumau.doc` (biểu mẫu): bỏ qua ở v1 — không phải provision; PLAN.md đã hoãn xử lý bảng/hình

## Comments

- Môi trường: máy Ubuntu hiện chưa có LibreOffice (`soffice` không tìm thấy); cài cần sudo, chủ dự án quyết định. Có thể chạy bước này trên máy Arch.
- Bằng chứng đo ngày 06/10/2026 (`file`): Word 97 OLE, 149 revision, metadata `Code page: -535` (= 65001, UTF-8; file biểu mẫu mới là 1258). Tiêu đề metadata hiện thành "CNG HA X HI CH NGHA" chỉ là cách `file` in metadata, không phản ánh thân văn bản.
- 06/10/2026: chủ dự án chốt chạy ticket này trên máy Arch ở nhà (không cài LibreOffice trên máy Ubuntu).
- 06/10/2026 (pi, máy Arch/Omarchy): đã chuyển đúng lệnh trong ticket, LibreOffice **26.8.0.3 680(Build:3)**, exit 0. Kết quả commit cạnh file `.doc`: `41-VBHN-BCA.bocongan.html` (442 KB) + 5 file `41-VBHN-BCA.bocongan_html_*.gif` (ảnh 1px do HTML tham chiếu — draw object đường kẻ ngang, không phải nội dung). Lệnh + phiên bản ở `docs/corpus/manifest.md`, mục "Chuyển đổi DOC → HTML (đơn vị 15)".
- **Điều:** 40/40 tiêu đề `Điều 1.` → `Điều 40.` trong thân, đủ và không trùng (không có dòng `Điều N.` nào khác đầu dòng). Đúng 41 dòng tiêu đề như đo thô: dòng thứ 41 là `Điều 3. Điều khoản thi hành` **nằm trong footnote 27** (trích Điều 2 + Điều 3 của 51/2025), không phải provision cấp VBHN. Cấu trúc: 4 Chương (I–IV), Chương IV = "ĐIỀU KHOẢN THI HÀNH".
- **Dấu tiếng Việt:** đọc đúng "Điều 1. Phạm vi điều chỉnh"; 0 ký tự thay thế U+FFFD trong toàn file. Không thấy dấu hiệu lẫn text cũ của Word fast save: 542 block `<p>`, chỉ 7 block trùng lặp và đều là lặp hợp lệ trong danh sách hồ sơ ("a) Giấy khai đăng ký xe;"…), không block nào trùng do fast save. Metadata `.doc` (12.543 từ, 71.500 ký tự, 1 trang) là số cũ, không khớp thân văn bản (~23.000 từ, header tự đánh trang 37) — không dùng làm mốc.
- **Footnote tách khỏi thân:** 28 footnote, mỗi cái một `<div id="sdfootnoteN">` ở cuối file (sau thân), 28 anchor `<a class="sdfootnoteanc" name="sdfootnoteNanc">` trong thân, số 1..28 liên tục, khớp 1:1. Phân loại theo nội dung footnote: **16 bãi bỏ** (15 của 13/2025 + 1 của 51/2025), **11 sửa đổi** (4 của 13/2025 + 7 của 51/2025), **1 thay thế** (51/2025). Đo cụm từ trong text footnote: 19 × "được sửa đổi", 16 × "bãi bỏ", 1 × "thay thế" (giả định trong ticket ~21/~17 là số đo thô trên `.doc`, đo lại ra khác). 1 khoản bị bãi bỏ để lại placeholder "(được bãi bỏ)": khoản 3 Điều 4.
- **Đối chiếu 28 khoản có footnote** với 79/2024 + 13/2025 + 51/2025 (chuẩn hoá bỏ toàn bộ khoảng trắng để tránh nhiễu do HTML ngắt dòng): **22 khớp nguyên văn** một văn bản thành phần; 6 khác, đã giải thích hết, không có ca nào không giải thích được:
  - fn5 (Điều 4 khoản 2), fn8 (Điều 4 khoản 5): khớp 51/2025 đến hết phần chữ, chỉ khác dấu câu cuối (đoạn trích trong 51/2025 kết thúc `";`/`".`, VBHN đóng khoản bằng `.`).
  - fn6 (Điều 4 khoản 3): placeholder "(được bãi bỏ)" — đúng, 13/2025 khoản 11 Điều 12 bãi bỏ khoản này.
  - fn9 (Điều 10 khoản 1): 13/2025 bỏ cụm "Công an cấp huyện"; VBHN bỏ luôn dấu phẩy treo ("phòng, Công an cấp huyện hoặc tương đương" → "phòng hoặc tương đương").
  - fn26 (Điều 37 khoản 5 điểm a): VBHN đã áp dụng cụm thay thế của 51/2025 khoản 3 Điều 1 ("Ủy ban nhân dân các cấp và các cơ quan chuyên môn thuộc Ủy ban nhân dân cấp tỉnh, cấp huyện" → "Ủy ban nhân dân và các cơ quan chuyên môn thuộc Ủy ban nhân dân các cấp").
  - fn15 (Điều 17 khoản 2 điểm c): xem "Cần chủ dự án xem" bên dưới.
- **Cần chủ dự án xem (khác biệt giữa VBHN và văn bản sửa đổi, không phải lỗi chuyển đổi):** 79/2024 Điều 17 khoản 2 điểm c có "công ích" **2 lần** ("qua dịch vụ bưu chính công ích thì đăng ký với đơn vị dịch vụ bưu chính công ích"); 13/2025 khoản 10 Điều 12 yêu cầu "Bỏ cụm từ 'công ích' tại … điểm c, điểm d khoản 2 Điều 17"; VBHN chỉ bỏ lần thứ hai, còn "…qua dịch vụ bưu chính **công ích** thì đăng ký với đơn vị dịch vụ bưu chính;". Toàn thân VBHN chỉ còn đúng 1 cụm "công ích". Đây là văn bản VBHN do BCA ký xác thực, file chuyển giữ nguyên — chờ chủ dự án quyết có ghi errata không (giống errata NĐ 168 / trang 74 ở manifest mục 7–8).
- Ngoài phạm vi ticket: parser chưa chạy được trên file vừa chuyển. (1) `parse_vbpl_html(html)` (`corpus/vbpl_html_parser.py:60`) không nhận `doc_id`, nó tự gọi `parse_document_id` — HTML do LibreOffice không có `ld+json` nên raise `ValueError: Không suy ra được số hiệu văn bản từ HTML`; ticket tích hợp parser cho đơn vị 15 phải **thêm tham số `doc_id`** cho `parse_vbpl_html` rồi truyền `41/VBHN-BCA`. (2) Dry-run với `doc_id` truyền tay (`classify_text_blocks(_walk_blocks(html), "41/VBHN-BCA")`) raise `ValueError: ID trùng: 41/VBHN-BCA:Điều40.Khoản1` — do text trích trong footnote 27 kéo theo "Điều 14. Điều khoản thi hành" / "Điều 3. Điều khoản thi hành", tức parser phải tách footnote (và ranh giới Chương IV / chữ ký) trước khi phân provision; đúng chủ đích raise của ADR-0012, thuộc ticket parser của đơn vị 15.
