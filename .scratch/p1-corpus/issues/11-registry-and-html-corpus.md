# 11: Registry đầy đủ và corpus cho mọi văn bản HTML trong phạm vi index

**What to build:** Mở rộng đường ống của ticket 10 ra **16 văn bản HTML thuộc phạm vi index v1** và commit artifact corpus. Phạm vi (theo "Đơn vị index v1" trong `docs/corpus/candidates.md`): 151/2024, 184/2025 (chỉ các Điều sửa đổi 151/2024), 236/2026, 94/2026, 168/2024, 238/2026, 336/2025, 12/2025/TT-BCA, 41/VBHN-BCA@2025-09-11 (HTML do LibreOffice chuyển từ .doc), 37/2026/TT-BCA, 105/2026/TT-BCA, 65/2024/TT-BCA, 13/2025/TT-BCA (các Điều nhắm vào văn bản trong corpus), 72/2024/TT-BCA, 73/2024/TT-BCA, 24/2026/TT-BXD (chỉ Chương III, +P của 47/2024/TT-BGTVT).

Điểm cần biểu diễn được trong registry:

- Một đơn vị gồm **nhiều văn bản nguồn** kèm **bộ lọc theo Điều** (184/2025, 13/2025, 24/2026).
- Đơn vị 13, 16, 17 (14, 18, 19-VBHN-BCA) **không có file VBHN** (manifest lưu ý 3): dựng từ văn bản gốc 65/2024, 73/2024, 72/2024 cộng 13/2025.
- Văn bản **chỉ lưu, không index** (văn bản gốc và văn bản sửa đổi đã nằm trong VBHN, ADR-0002) vẫn được khai báo với cờ `index=false` để parse tái lập được; chunker và index bỏ qua chúng.
- Nhãn của VBHN ghi số hiệu gốc: ví dụ "Luật 36/2024/QH15 (VBHN 55/VBHN-VPQH, 23/03/2026)" (ADR-0002); `doc_id` theo quy ước hiện có (VBHN kèm ngày; hậu tố `#p` cho PDF nhiều phần).
- Quan hệ **cấp văn bản** (VBHN và gốc, các cặp +P, hướng dẫn) lấy từ registry, không trích từ text; emit vào `relations.jsonl` với `kind` cấp văn bản.

Artifact commit: `documents.jsonl`, `provisions.jsonl`, `relations.jsonl` (chỉ hàng cấp văn bản ở ticket này), kèm manifest SHA256 của file nguồn và mã Bản corpus (ngày build + commit; ADR-0009). Bản markdown xem sinh được cho mọi văn bản (không commit). Nhật ký làm sạch toàn bộ.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0002, ADR-0009, ADR-0010, ADR-0012, ADR-0017, `docs/corpus/candidates.md`, `docs/corpus/manifest.md`.

**Blocked by:** 10.

**Status:** ready-for-agent

- [ ] Trường `status` của registry (ticket 10 chép nguyên chữ của vbpl cho 168, gồm "336/2025/NĐ-CP bãi bỏ một phần") đổi thành giá trị máy đọc được + ghi chú riêng; `candidates.md` dòng 36 nói 336 không sửa nội dung 168 (Điều 25 chỉ bãi bỏ một phần NĐ 100/2019), nên không để câu vbpl làm dữ liệu
- [ ] Registry khai báo đủ 16 văn bản HTML (và các văn bản chỉ lưu liên quan); test đối chiếu registry với dấu ✅ trong `candidates.md` và với danh sách file nguồn: lệch thì test đỏ
- [ ] Bộ lọc theo Điều hoạt động: 184/2025 chỉ còn các Điều nêu "151/2024"; 24/2026 chỉ còn Chương III; 13/2025 chỉ còn các Điều nhắm vào văn bản trong corpus; số Điều giữ lại được ghi vào manifest để rà soát
- [ ] Unit 13/16/17 dựng đúng từ văn bản gốc cộng 13/2025; `documents.jsonl` ghi rõ không có VBHN-BCA
- [ ] `documents.jsonl` có số hiệu, loại, tên, ngày ban hành, ngày hiệu lực, trạng thái, nhãn hiển thị (VBHN ghi số hiệu gốc), cờ index
- [ ] `provisions.jsonl` 0 ID trùng (ngoại trừ ngoại lệ đã ghi `#n` của 09/2025 theo ADR-0012), mọi provision mang mã Bản corpus; provision của văn bản `index=false` mang cờ kế thừa
- [ ] Hai lần dựng liên tiếp cho artifact byte-identical; manifest SHA256 khớp file nguồn
- [ ] Nhật ký làm sạch tổng hợp theo văn bản được commit hoặc sinh được; **bất biến không mất chữ** xanh trên cả 16 văn bản
- [ ] Bản markdown xem sinh được cho cả 16 văn bản; agent đọc mẫu và báo bất thường (mảnh rời, Điểm tách sai, header sót) vào `## Comments`
- [ ] Việc parse HTML chạy được trên Ubuntu (đã đo: vài giây cho 25 file); `uv run --extra dev pytest` xanh, `ruff check` sạch

## Comments
