# 08: Trích bảng / hình / ký hiệu trong corpus sang text bằng model vision

**What to build:** Thay vì hoãn hoặc bỏ (PLAN.md trước đây), chủ dự án chốt (07/10/2026) dùng model `opencode-go/muse-spark-1.3-contributor` (thinking xhigh; CLI: `opencode run -m opencode-go/muse-spark-1.3-contributor#xhigh -f <ảnh>`) để đọc bảng biểu / ký tự / hình ảnh trong các file corpus và trích sang text (giải pháp thay thế OCR tối ưu). Trọng tâm: Phụ lục dạng bảng và bảng biểu trong thân văn bản (vd: bảng tốc độ và khoảng cách ở 74-VBHN Điều 6/11, bảng khung chương trình tập huấn ở 58-p1 Điều 12, các bảng biểu trong Phụ lục của 27, 29, 65). Bỏ qua: `51-2024-TT-BGTVT.congbao-p5.pdf` (chủ dự án chốt bỏ 07/10/2026 vì chỉ mô tả hình biển báo chỉ dẫn không cần thiết); 58-p2 trang 27–28 (mẫu GMS tiếng Anh, chủ dự án chốt bỏ).

**Blocked by:** 07 (cần parser PDF cho phần text; ticket này chỉ xử lý phần bảng biểu/ảnh)

**Status:** done (07/10/2026; còn 1 việc chờ chủ dự án: duyệt ADR-0015)

- [x] **Pilot trước (bắt buộc):** 6 lượt gọi, 5 trang ảnh của 74-VBHN (p4, p5, p7, p8) + 58-p1 (p21), rồi
  kiểm chứng cách gộp trang (p4+p5 trong 1 lượt). Thời gian 7–40 giây/lượt (riêng lượt 5 trang 93 giây).
  **Không có số bịa**: 20/20 giá trị số khớp trang gốc khi đối chiếu tay
  (60/50; 90/80/80/70/70/60/60/50; 35/55/70/100; 02/16/02/02/02 + tổng 24 giờ).
  Kiểu lỗi duy nhất: bảng vắt trang khi gửi **tách từng trang** thì header/tên bảng thành `[?]` — khắc phục
  bằng cách gửi cả unit trong một lượt (đã kiểm chứng: Bảng 2 khớp hoàn toàn). Chi phí $ không đo được
  từ CLI (nhà cung cấp `opencode-go`); chỉ tốn hạn mức gói, 6 lượt nhỏ.
- [x] Chạy tiếp cho các bảng giá trị cao: 3 bảng của 27/VBHN-BXD (Điều 5 p4–5, Điều 6 p6–7, Điều 7 p8–12).
  Kết quả lưu tại `docs/corpus/extracted/*.md` (commit theo ADR-0010), mỗi file chép nguyên văn prompt +
  model/variant + ngày chạy + trang nguồn; quy ước và cách chạy lại ở `docs/corpus/extracted/README.md`.
  Driver tái tạo: `src/traffic_law_chatbot/corpus/vision_extract.py` (`--raw` để đóng gói lại không gọi model).
- [x] **Gắn nhãn nguồn gốc:** mọi artifact có `kind: annex_extracted`, `extracted_by`, `source_pages`,
  `auto_check`; README nêu rõ **không trích dẫn như nguyên văn**. Node do parser sinh ra vẫn chờ (xem ADR-0015).
- [x] Văn bản thuần vẫn do parser text xử lý (driver chỉ nhận đúng các trang bảng, không nhận trang điều khoản).
- [x] Kiểm tự động: `check_numbers` — mọi số trong bản trích phải có trong text layer của chính các trang nguồn;
  không khớp thì `auto_check: needs-review` (không index). Cả 6 artifact hiện `pass`. Test: `tests/test_vision_extract.py`.
  Giới hạn đã ghi trong ADR-0015: kiểm này **không** bắt lỗi gán sai cột — và ngày 07/10 nó đã bỏ lọt một ca
  sót 3/4 nhóm cột của bảng Điều 7 (xem Comments).
- [x] Quyết định index: đã soạn `docs/adr/0015-index-annex-extracted.md` (**status: proposed**) — index có nhãn,
  chỉ node `pass`, không trích dẫn như nguyên văn. Chờ chủ dự án xác nhận để chuyển `accepted`.

## Comments

- **Lỗi đã bắt được khi tự kiểm (07/10/2026), ghi lại để lần sau tránh:** lượt trích đầu cho bảng Điều 7
  (27/VBHN-BXD, p8–12) chỉ trả về **nhóm cột đầu** (B lên C1/C/D1/D2/BE), bỏ sót 3 nhóm cột còn lại
  (C1 lên …, C/D1/D2 …, D1/D2/D …) mà `auto_check` vẫn `pass` — vì kiểm tự động chỉ so **sự có mặt của số**
  trong nguồn, không biết số đó thuộc cột nào. Phát hiện nhờ đối chiếu text layer từng trang (p9/p10/p11 có
  header nhóm cột khác). Khắc phục: gửi kèm chỉ dẫn "trích đủ tất cả nhóm cột, mỗi nhóm một bảng"
  (`--extra-prompt`); lượt thứ hai trả đủ 4 nhóm, số khớp text layer. Prompt bổ sung được ghi nguyên văn
  trong artifact. **Bài học: bảng nhiều nhóm cột phải đếm cột đối chiếu ảnh, không tin `auto_check`.**
- Pilot chạy ngày 07/10/2026 trên máy Arch, trong pane `pi` `w6:p1`; ảnh render ở `/tmp` (không commit),
  artifact commit ở `docs/corpus/extracted/`.
- Chủ động KHÔNG trích (có lý do, ghi ở README): `51-2024-TT-BGTVT.congbao-p5.pdf` (chủ dự án đã bỏ),
  58-p2 p27–28 (mẫu GMS tiếng Anh), Phụ lục mẫu biểu của 27/29/65 (biểu mẫu không mang quy định dạng số,
  lại chính là nguồn gây trùng ID provision).
- Bảng Phụ lục **có text layer** (vd bảng tốc độ) tách thành node `kind="annex"` do ticket 05 làm (commit `a2c28c9`);
  phần nào text layer cắt cụt nhãn hàng thì model vision mới cần (bằng chứng: 27/VBHN-BXD trang 6).
- Xung đột đã nêu: `PLAN.md` (rủi ro + out-of-scope) ghi "bảng và hình QCVN để sau"; chủ dự án chủ động đổi. PLAN đã sửa theo.
- Lưu ý nội dung: QCVN 51/2024 mô tả biển báo/quy tắc báo hiệu; mức xử phạt nằm ở NĐ 168, không nằm trong QCVN.
- Rủi ro: trích bằng model có thể bịa/sai số; P1 hạn 12/10 → làm pilot nhỏ trước, không để chặn đường găng.
  (Đã giảm thiểu bằng `check_numbers` + đối chiếu tay 4 bảng.)

## Comments

- Xung đột đã nêu: `PLAN.md` (rủi ro + out-of-scope) ghi "bảng và hình QCVN để sau"; chủ dự án chủ động đổi. PLAN đã sửa theo.
- Lưu ý nội dung: QCVN 51/2024 mô tả biển báo/quy tắc báo hiệu; mức xử phạt nằm ở NĐ 168, không nằm trong QCVN.
- Rủi ro: trích bằng model có thể bịa/sai số; P1 hạn 12/10 → làm pilot nhỏ trước, không để chặn đường găng.
- **Audit bằng mắt do omp (Muse Spark, QA độc lập) chạy ngày 07/10/2026, tôi tự kiểm lại bằng text layer và ảnh trang:** 5/6 artifact đúng; `74-VBHN-TT-BXD.congbao.dieu6-p4-5.md` **thiếu hẳn Bảng 1** (khoản 1, trong khu vực đông dân cư, hàng 60/50) mà tiêu đề vẫn ghi "Bảng 1 + Bảng 2" và `auto_check` vẫn `pass`, vì 60/50 cũng có ở Bảng 2. Lần trích đầu dùng prompt "MỘT bảng Markdown duy nhất" cho hai trang chứa hai bảng. Đã trích lại bằng driver với `--extra-prompt` ("hai bảng riêng, mỗi bảng một table, đếm lại số bảng"); bản mới có đủ hai bảng, 4 hàng Bảng 2 giống hệt bản cũ, tiêu đề hai tầng giờ là hai dòng (nhóm cột, rồi cột con). Báo cáo omp: `/tmp/omp/vision-audit-report.md` (không commit).
- **Bài học: `auto_check` không bắt được thiếu cả một bảng** (số trùng với bảng khác). Pilot "20/20 giá trị số khớp" chỉ chứng minh không bịa, không chứng minh đủ. Với trang có nhãn "Bảng N" trong text layer, đề xuất kiểm xác định: mọi nhãn `Bảng N` ở text layer của trang nguồn phải có mặt trong bản trích (đã đo: chỉ 74 Điều 6 và Điều 11 có nhãn; bản cũ thiếu "Bảng 1", bản mới đủ). Chưa làm; xếp vào việc nhỏ cho một agent (sửa `check_numbers` hoặc thêm hàm cạnh nó trong `vision_extract.py` + test trong `tests/test_vision_extract.py`).
