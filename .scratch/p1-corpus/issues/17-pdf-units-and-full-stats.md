# 17: Đơn vị chỉ có PDF vào corpus và thống kê đủ 19 đơn vị (cổng đóng băng tham số chunk)

**What to build:** Đưa **toàn bộ đơn vị index chỉ có PDF** vào corpus bằng cùng đường ống (registry → provision sạch → chunk): 49/VBHN-VPQH, 55/VBHN-VPQH, 58/VBHN-BXD (2 phần), 65/2026/VBHN-BXD, 74/2026/VBHN-TT-BXD, 27/VBHN-BXD, 29/VBHN-BXD, 47/2024/TT-BGTVT, 36/2024/TT-BYT, 51/2024/TT-BGTVT (p1..p4: 2 Điều của Thông tư; QCVN là annex, không index), cùng văn bản +P bằng PDF: 62/2026/TT-BCA, 71/2025/TT-BXD (Chương VII, +P của 47/2024). Đây là phần tôi chưa đo được (Ubuntu cấm parse nặng): gồm cả hai Luật VBHN, nơi Điều có thể dài và ít Điểm hơn văn bản HTML.

Kèm **thống kê chunk trên đủ 19 đơn vị**: số chunk, token (trung vị, p90, p99, tối đa), tỷ lệ chunk bị header chiếm hơn hai lần phần thân, số chunk tách, số lá vượt trần; so với số đo HTML trong ADR-0016. Từ đó **chốt và đóng băng** trần (512 hay giá trị khác), kèm các trục ablation còn lại. **Chưa tham số nào được đóng băng trước ticket này.** Ngân sách bằng chứng cố định là điều kiện khi tune sau này (ADR-0013 làm chunk lớn trúng gold dễ hơn).

Kèm **kiểm mẫu trang đối chiếu ảnh** cho các đơn vị chỉ có PDF (lớp OCR không dấu, footnote 1:1, Chương/Điều liên tục), theo cách đã dùng ở ticket 03/07.

**Việc nặng: chỉ chạy trên máy Arch** (AGENTS.md); parse đủ 19 đơn vị ~90–180 giây. Agent trên Ubuntu viết code và test bằng fixture nhỏ; bạn chạy lệnh đủ một lần trên Arch (hoặc chuyển pane sang Arch).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0017, `docs/corpus/manifest.md`, `MEMORY.md` (Lessons), ticket 07 (`.scratch/p1-corpus/issues/07-parse-pdf-only-units.md`).

**Blocked by:** 12.

**Status:** ready-for-agent

- [ ] Registry khai báo đủ 10 đơn vị PDF cộng 62/2026 và 71/2025 (bộ lọc Chương VII); test đối chiếu `candidates.md` ✅ và file nguồn xanh
- [ ] `provisions.jsonl` có đủ 19 đơn vị index; số Chương/Điều liên tục, không ID trùng (ngoại lệ đã ghi), footnote 1:1, mã Bản corpus
- [ ] Bất biến không mất chữ và bất biến chunk (ticket 12) xanh trên đủ 19 đơn vị
- [ ] Kiểm mẫu trang đối chiếu ảnh cho từng đơn vị PDF, kết quả ghi vào `## Comments`
- [ ] **Báo cáo thống kê chunk đủ 19 đơn vị** chạy trên Arch, đính vào `## Comments` và so với ADR-0016; nêu rõ chênh lệch
- [ ] Trần chunk và các tham số chốt/đóng băng (hoặc đề xuất điều chỉnh ADR-0016 nếu số đo mới chỉ ra điều khác); không đóng băng trước khi báo cáo xong
- [ ] Review chéo: agent còn lại đọc diff trước khi đóng; tôi review bằng `/code-review`
- [ ] Hai lần dựng liên tiếp cho artifact byte-identical; `ruff check` sạch

## Comments
