# 04: Chuyển 41-VBHN-BCA.bocongan.doc sang HTML

**What to build:** Đơn vị index 15 đã chốt dùng chính file VBHN `41-VBHN-BCA.bocongan.doc` (theo quyết định ở ticket 02, ADR-0002 + ADR-0012). Cần chuyển file này sang HTML **một lần** bằng LibreOffice headless, commit file kết quả cạnh file `.doc` (ADR-0010), rồi ghi lệnh + phiên bản LibreOffice vào `docs/corpus/manifest.md` để có thể tái tạo.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Chuyển đổi: `soffice --headless --convert-to html docs/corpus/sources/41-VBHN-BCA.bocongan.doc --outdir docs/corpus/sources/`; commit file HTML kết quả cạnh `.doc`; ghi lệnh + phiên bản LibreOffice vào manifest
- [ ] **Không tự giải mã `.doc` bằng tay**: file là Word 97 OLE binary với 149 revision; Word "fast save" có thể còn text đã xoá trong binary — phải dùng bộ đọc Word thật (LibreOffice), rồi kiểm theo acceptance bên dưới
- [ ] Acceptance khi chuyển xong:
  - [ ] Đủ tiêu đề Điều 1 → Điều 40 (đo thô trên file gốc: 41 dòng tiêu đề, gồm "Điều 3. Điều khoản thi hành" của VBHN)
  - [ ] Dấu tiếng Việt đúng (thân văn bản Word 97 lưu UTF-16; đo thô đọc đúng "Điều 1. Phạm vi điều chỉnh")
  - [ ] Footnote VBHN tách khỏi thân văn bản — giả định ~21 chỗ "được sửa đổi", ~17 "bãi bỏ", **phải kiểm chứng khi làm**
  - [ ] Đối chiếu ngẫu nhiên vài khoản với HTML thành phần 79/2024 + 13/2025 + 51/2025
- [ ] Nếu bản chuyển lỗi (mất Điều, sai dấu, lẫn text cũ): **dừng, ghi lại, chờ chủ dự án** — không tự chuyển sang văn bản thành phần (quyết định dùng 41/VBHN-BCA đã chốt ở ticket 02)
- [ ] `41-VBHN-BCA.bocongan-bieumau.doc` (biểu mẫu): bỏ qua ở v1 — không phải provision; PLAN.md đã hoãn xử lý bảng/hình

## Comments

- Môi trường: máy Ubuntu hiện chưa có LibreOffice (`soffice` không tìm thấy); cài cần sudo, chủ dự án quyết định. Có thể chạy bước này trên máy Arch.
- Bằng chứng đo ngày 06/10/2026 (`file`): Word 97 OLE, 149 revision, metadata `Code page: -535` (= 65001, UTF-8; file biểu mẫu mới là 1258). Tiêu đề metadata hiện thành "CNG HA X HI CH NGHA" chỉ là cách `file` in metadata, không phản ánh thân văn bản.
- 06/10/2026: chủ dự án chốt chạy ticket này trên máy Arch ở nhà (không cài LibreOffice trên máy Ubuntu).
