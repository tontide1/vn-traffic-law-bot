# 05: Parser văn bản sửa đổi + ranh giới Phụ lục

**What to build:** Hai nhóm văn bản hiện làm parser (ticket 02) sinh ID trùng — phải xử lý để các đơn vị index chứa văn bản sửa đổi (184/2025, 236/2026, 238/2026, 24/2026, 71/2025, 09/2025, 13/2025, 17/2026, 72/2025, 105/2026, 37/2026, 62/2026…) parse được với ID duy nhất theo ADR-0012.

**Blocked by:** 02 (parser hiện đã raise ValueError khi ID trùng — là hành vi đúng chờ xử lý ở ticket này)

**Status:** done (08/10/2026; code ở `a2c28c9`, `3c63f56` — kiểm hồi quy lần đầu trên máy Arch, xem `## Comments`)

- [ ] Ranh giới văn bản sửa đổi: nội dung kiểu "Sửa đổi, bổ sung … như sau:" / trích dẫn quy định đang sửa ("'1. …'") bị parse thành provision của chính văn bản sửa đổi. Cần xác định ranh giới: đoạn sau "như sau:" đến hết chỉ thị sửa đổi là **nội dung sửa đổi**, không phải provision của văn bản sửa đổi; chạy ra ID riêng (vd `238/2026:Điều1.Khoản1(28a)`) hoặc gắn provision bị sửa (ADR-0012: ID theo địa chỉ pháp lý của provision sửa đổi)
- [ ] Ranh giới Phụ lục / biểu mẫu: Phụ lục chứa mẫu Quyết định có tiêu đề "Điều 1. Phê duyệt…" bị parse thành Điều. Cần cắt phần sau "PHỤ LỤC" thành node riêng (kind="annex", không sinh provision)
- [ ] Số ID trùng đã đo (06/10/2026, sau khi parser raise): 184/2025 = 59, 09/2025 = 29, 72/2025 = 26, 236/2026 = 7, 24/2026 = 5, 13/2025 = 2
- [ ] Chấp nhận +P: kết quả parse của văn bản sửa đổi dùng làm +P cho đơn vị index (candidates.md) — ID của provision sửa đổi giữ ký hiệu gốc; provision bị sửa được trỏ tới qua quan hệ "sửa đổi" (xử lý quan hệ ở giai đoạn sau của P1)
- [ ] Văn bản gốc cũng có Điều sửa đổi văn bản khác: NĐ 168 khoản 3 Điều 52 có text trích dẫn ("“a) …" rồi "b) …") — dòng "b)" đang bị nhận là `168/2024/NĐ-CP:Điều52.Khoản3.Điểmb`
- [ ] Ranh giới cuối văn bản: đoạn sau Điều cuối (nơi nhận, chữ ký, Phụ lục) đang dính vào Điều cuối dưới dạng `content`
- [ ] Test: mỗi file nêu trên parse không còn ID trùng, có ranh giới đúng
- Gợi ý: HTML vbpl NĐ 168 có 51 khối `data-provision-highlighted` gắn nhãn "Điều khoản được sửa đổi, bổ sung" — dùng được để đánh dấu provision có +P.

## Comments

- Kiểm độc lập 08/10/2026 (kiến trúc sư, máy Arch/Omarchy): hồi quy nhánh PDF lần đầu chạy được —
  `uv run --extra dev pytest tests/test_vbpl_pdf_parser.py tests/test_pdf_only_units.py tests/test_seam_gate.py -q`
  → **58 passed** (185s); toàn bộ `pytest tests/ -q` → **500 passed**; `ruff check .` sạch (HANDOFF mục 2).
- Status chuyển `ready-for-agent` → `done` theo HANDOFF mục 3. Các ô checklist **không tick lại từng ô**
  vì đã kiểm bằng test hồi quy (parser chạy trên PDF thật, không raise ID trùng, Phụ lục thành node riêng),
  không kiểm lại từng ô bằng tay; code nằm ở `a2c28c9` (ranh giới văn bản sửa đổi + node annex + ID duy nhất)
  và `3c63f56` (tiêu đề PHỤ LỤC chịu được lỗi OCR).
