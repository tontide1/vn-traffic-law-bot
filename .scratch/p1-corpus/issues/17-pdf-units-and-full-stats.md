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
- [ ] Nhật ký làm sạch cho **nhiễu riêng của PDF Công báo** (`_is_noise`: header CÔNG BÁO, khối người ký, số trang), theo cùng nguyên tắc ADR-0017 (khớp nguyên văn, có nhật ký); ticket 09 chỉ phủ nhánh HTML. Cổng **tập ID không đổi** và **không mất chữ** hiện mới phủ HTML, phải mở rộng cho nhánh PDF
- [ ] **Audit tiêu đề Chương/Mục của nhánh PDF**: luật gom tiêu đề của ticket 09 (run dòng chữ HOA, dừng ở dòng có chữ thường) chỉ mới kiểm trên HTML; mọi `title` PDF phải là tiêu đề thật, không phải số trang, ký hiệu hay đoạn viết hoa khác (cross-review chỉ ra dòng chỉ gồm số/ký hiệu có thể bị nuốt)
- [ ] Cổng "không mất chữ" phải phủ cả những đoạn bị cắt **trước** seam của `classify_text_blocks` (bảng Nơi nhận do `_cut_signature` ở nhánh HTML, nhiễu PDF `_is_noise`), vì cổng của ticket 09 đứng ở seam nên không thấy chúng
- [ ] Hồi quy parser PDF sau thay đổi của ticket 09 (luật gom tiêu đề Chương/Mục chữ hoa, `parent` mới của đoạn nối): `tests/test_vbpl_pdf_parser.py` và `tests/test_pdf_only_units.py` xanh trên Arch (nếu chưa chạy ở ticket 09)
- [ ] Bất biến không mất chữ và bất biến chunk (ticket 12) xanh trên đủ 19 đơn vị
- [ ] Kiểm mẫu trang đối chiếu ảnh cho từng đơn vị PDF, kết quả ghi vào `## Comments`
- [ ] **Báo cáo thống kê chunk đủ 19 đơn vị** chạy trên Arch, đính vào `## Comments` và so với ADR-0016; nêu rõ chênh lệch
- [ ] Trần chunk và các tham số chốt/đóng băng (hoặc đề xuất điều chỉnh ADR-0016 nếu số đo mới chỉ ra điều khác); không đóng băng trước khi báo cáo xong
- [ ] Review chéo: agent còn lại đọc diff trước khi đóng; tôi review bằng `/code-review`
- [ ] Hai lần dựng liên tiếp cho artifact byte-identical; `ruff check` sạch

## Comments

### Nhận từ ticket 11 (vòng 2, chủ dự án giao)

25 hàng `loaded = false` trong `docs/corpus/artifacts/documents.jsonl` hiện đang để trống
`issued`/`effective`. Khi nạp nhóm PDF, **điền bằng `corpus/document_meta.py`** trích từ
chính văn bản (cùng phương pháp đã đối chiếu 25/25 ở `tests/test_registry.py`), **không**
chép tay từ `candidates.md`:

- `issued` = dòng "Hà Nội, ngày …" của văn bản;
- `effective` = ngày hiệu lực của Điều hiệu lực/điều khoản thi hành, sớm nhất và không sớm
  hơn `issued`; VBHN dùng `document_meta.effective_date(..., consolidated=True)` — lấy
  ngày hiệu lực của **văn bản gốc** đã hợp nhất (có thể trước ngày ký VBHN, ADR-0002);
- `title` trích từ dòng loại văn bản; nếu nhánh PDF hỏng dòng đó (tiền lệ 41/VBHN-BCA:
  "T HÔNG TƯ") thì lấy tiêu đề của văn bản gốc và ghi ngoại lệ **có lý do** trong test,
  không nới phép so;
- cờ `index` đã chốt sẵn cho cả 25 hàng (12 `true`: 49/55/58/65-2026/74/27/29-VBHN,
  51/2024/TT-BGTVT, 36/2024/TT-BYT, 62/2026/TT-BCA, 47/2024/TT-BGTVT, 71/2025/TT-BXD;
  13 `false`, trong đó 14/18/19-VBHN-BCA vì đơn vị 13/16/17 dựng từ văn bản thành phần).

### Danh sách việc CODE làm được trên Ubuntu (agent đề xuất 07/10/2026, chưa làm — chờ chủ dự án duyệt)

Phần dưới đây **không chạy được** trên Ubuntu (cần PDF nặng), nhưng code/test thì viết và
kiểm được bằng fixture nhỏ hoặc bằng trang mẫu đã đo; chủ dự án duyệt rồi giao thì agent
làm trước, phần chạy đủ 19 đơn vị vẫn để máy Arch.

1. **Registry 12 văn bản PDF** (`docs/corpus/units.toml`): điền `source`/`parser = "vbpl_pdf"`/
   `issued`/`effective` cho 12 hàng `loaded = false` (49/55-VBHN-VPQH, 58/65/2026/74/2026/27/29-VBHN-BXD,
   47/2024/TT-BGTVT, 36/2024/TT-BYT, 51/2024/TT-BGTVT, 62/2026/TT-BCA, 71/2025/TT-BXD),
   giữ nguyên `doc_id` (hậu tố `#pN` cho part Công báo); test đối chiếu lại với
   `manifest.md` lưu ý 1/10 và với 65 file trong `sources/`.
2. **Điền ngày ban hành/hiệu lực cho 25 hàng `loaded = false`** bằng `corpus/document_meta.py`
   trích từ chính văn bản (không chép tay `candidates.md`), theo đúng mục "Nhận từ ticket
   11 (vòng 2)" ở trên; test mở rộng `tests/test_registry.py` cho nhóm PDF.
3. **Nhật ký nhiễu riêng của PDF** (`vbpl_pdf_parser._is_noise`: header CÔNG BÁO, khối
   người ký, số trang) theo ADR-0017 (khớp nguyên văn, có nhật ký) + test bằng 2–3 trang
   mẫu đã cắt ra fixture (không cần chạy cả file).
4. **Audit tiêu đề Chương/Mục nhánh PDF**: mở rộng luật ticket 09 cho PDF, test bằng
   fixture trang có tiêu đề thật + dòng chỉ gồm số/ký hiệu (đã có ca trong `tests/test_pdf_only_units.py`).
5. **Cổng "không mất chữ" cho phần cắt trước seam**: hôm nay `_cut_signature` (HTML) và
   `_is_noise` (PDF) cắt trước `classify_text_blocks` nên cổng của ticket 09 không thấy;
   viết cổng đối chiếu "trang đọc được = trang parse + trang trong errata/nhật ký" cho
   nhánh PDF bằng code (không cần máy mạnh).
6. **Mở rộng `tests/test_chunk_invariants.py` cho đơn vị PDF**: cùng bộ bất biến (a)–(f)
   chạy trên `chunk_document` của 12 văn bản PDF, ghim số chunk sau khi đo trên Arch.
7. **Bộ lọc theo Điều cho văn bản PDF sửa nhiều văn bản** (nếu cần): 24/2026 đã xong; các
   văn bản PDF khác chưa thấy ca cần lọc.
