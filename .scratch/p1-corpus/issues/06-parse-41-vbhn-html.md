# 06: Parser HTML 41/VBHN-BCA (LibreOffice) + errata "công ích"

**What to build:** Đưa `docs/corpus/sources/41-VBHN-BCA.bocongan.html` (đầu ra ticket 04) qua `classify_text_blocks` để ra provision ID duy nhất theo ADR-0012 với `doc_id = 41/VBHN-BCA` (VBHN ghi số hiệu kèm ngày, theo ADR-0002/0012 — chốt dạng ID cụ thể khi làm, giống `55/VBHN-VPQH@2026-03-23`), và áp errata "công ích" đã chốt.

**Blocked by:** 04 (done). Liên quan 05 (ranh giới chữ ký/Phụ lục) nhưng không chặn.

**Status:** done

- [x] Đọc HTML do LibreOffice sinh: `parse_vbpl_html` nhận `doc_id` tường minh, không truyền thì vẫn suy ra từ metadata như cũ (không đổi hành vi cho HTML vbpl đã có)
- [x] **Tách footnote** (28 `<div id="sdfootnoteN">` ở cuối file) khỏi thân văn bản; footnote không sinh provision (giữ thành `footnote` như parser PDF 55-VBHN), gắn với provision chứa số chỉ; số chỉ bị bỏ khỏi text thân
- [x] Ranh giới cuối: Chương IV/chữ ký/nơi nhận không dính vào Điều 40
- [x] **Errata "công ích"**: `_ERRATA_SUBSTR` (thay chuỗi con giữa đoạn) trong `provision_parser`, không phá errata NĐ 168; ghi errata ở `docs/corpus/manifest.md` (lưu ý 9 + trỏ từ lưu ý 7); giữ nguyên file HTML gốc
- [x] Test: đủ Điều 1..40, 4 Chương, không ID trùng, 28 footnote tách riêng, text điểm c khoản 2 Điều 17 sau errata không còn "công ích", điểm d đúng
- [x] Trích dẫn hiển thị "theo VBHN, đã đối chiếu 13/2025" (ghi vào manifest lưu ý 9)

## Comments

- 06/10/2026: kiểm chứng tay 3 nguồn — 79/2024 điểm c 2 lần + điểm d 1 lần; VBHN điểm d đã bỏ, điểm c chỉ bỏ lần 2.
- 06/10/2026 (pi, máy Arch): xong. **Quyết định `doc_id` = `41/VBHN-BCA@2025-09-11`** (ADR-0002: VBHN định danh kèm ngày; ngày ký xác thực trên khối "BỘ CÔNG AN XÁC THỰC VĂN BẢN HỢP NHẤT … ngày 11 tháng 9 năm 2025"; khớp manifest bảng file + candidates). Literal `41/VBHN-BCA` trong ticket bị thay bởi chính chỉ dẫn "giống `55/VBHN-VPQH@2026-03-23`"; không có mâu thuẫn ADR nên không cần hỏi.
- Đo trên file thật (không chỉ test): 40 Điều 1..40, 4 Chương (I–IV), 8 Mục, 172 khoản, 188 điểm, 42 content, 28 footnote (1..28, không node nào có `id`), 0 ID trùng. Gắn footnote đúng chỗ: fn15 → `Điều17.Khoản2.Điểmc`, fn9 → `Điều10.Khoản1`, fn28 → `Điều40.Khoản2`; fn1/fn27 `parent=None` (số chỉ nằm ở preamble/khối căn cứ, không thuộc provision nào).
- Sau errata: điểm c = "…qua dịch vụ bưu chính thì đăng ký với đơn vị dịch vụ bưu chính;", không còn "công ích"; điểm d nguyên văn "d) Nhận chứng nhận đăng ký xe tại cơ quan đăng ký xe hoặc từ đơn vị dịch vụ bưu chính.". Ngoài footnote (trích nguyên văn văn bản sửa đổi — cố ý giữ "công ích"): thân không còn cụm nào. HTML gốc vẫn còn "bưu chính công ích thì" (test khẳng định).
- **Thay đổi hành vi chung (đã cân nhắc, công khai):** `_strip_tags` của parser HTML giờ gộp khoảng trắng `[ \t\r\n\f\v]+` → " " (giữ `\xa0`). Xuống dòng của LibreOffice là ngắt dòng cứng của Word: không gộp thì text provision dính `\n`/tab và errata giữa đoạn không khớp chuỗi. HTML vbpl chỉ có 2/1389 `<p>` chứa `\n` nên 32 test cũ vẫn xanh (đã chạy full suite). Không đổi ranh giới block/provision.
- **Trùng việc với ticket 05:** mục "Ranh giới cuối văn bản" của 05 cũng nói về chữ ký/nơi nhận. Ở đây mới làm cho HTML LibreOffice (`_cut_signature`: cắt bảng `<table>` cuối chứa "Nơi nhận"); 05 vẫn cần tổng quát cho PDF/vbpl HTML (và Phụ lục).
- Ngoài phạm vi (không xử ở ticket này): node `table` còn lại là bảng quốc hiệu đầu văn bản (`CỘNG HÒA XÃ HỘI…`, `address=None`); preamble có artifact letter-spacing của LibreOffice ("T HÔNG TƯ", "B Ộ CÔNG AN", số trang "37").
- Lệnh đã chạy: `uv run pytest` (39 passed), `uv run ruff check`, `uv run ruff format --check`.
