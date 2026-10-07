# REPORT ticket 16 vòng 3 (opencode, 08/10/2026)

Phạm vi đúng 2 file (`amendments.py`, `tests/test_amendments.py`). Không commit/push.
Bảng chấm 100 không sửa (omp chấm chéo độc lập).

## Đích theo Chương (lỗi lặng lẽ đã sửa)

- Thứ tự ưu tiên: chỉ thị tường minh > tiêu đề Điều > **tiêu đề Chương gần nhất**
  (`title` node chapter; 37-Ch.I→79/2024, Ch.II→82/2024, Ch.III→02/2018) > mặc định
  cặp. Đích khác cặp ⇒ `target_id=null`, `target_doc` thật, note "ngoài corpus".
- Sửa kèm: `_explicit_doc` thêm quét số hiệu thô (tiêu đề Chương không có
  đầu Điều/Khoản nên parse ticket 14 ra rỗng — nguyên nhân gốc).
- Test mới (đỏ trước): 37-Điều1→79 hợp lệ; Điều3→82 null; Điều6→02/2018 null;
  Điều5 → 9 null-82 (không ghép 79); 79 còn đúng **2** `bi_sua_doi`
  (Điều3.Khoản6, Điều16.Khoản2.Điểmc).
- Rescan cả 5 VB (bảng Điều×Chương×đích×số QH trong REPORT-backup, khớp yêu cầu):
  238 toàn 168 (Chương I xác nhận mặc định); 184 mỗi Điều đúng 1 NĐ nêu tên
  (24 NĐ + 151-Điều27 — chứng minh tiêu đề Điều ổn);
  236 toàn 151 trừ Điều16.Khoản5→184/2025 (chỉ thị thắng); 105 toàn 65;
  37: Điều1–2→79, Điều3–5→82/2024, Điều6→02/2018. Mọi lệch đã sửa, không còn.

## LỖI 3 omp (đa neo Bổ sung cụm từ — đã sửa)

- `_extract_bosung_new` tách chỉ thị thành từng phép chèn theo từ khóa `vào`
  (neo cắt ở `cụm từ` của phép kế; phép cuối tới hết text) + fallback phạm vi
  trailing khi neo là text trích; mỗi neo một quan hệ.
- Test hồi quy chuỗi thật (đỏ dưới mô hình lỗi cũ, đã demo): K2→4 đích, K3→3,
  K4→2, K6→2, K8→2 quan hệ cùng neo 168:Điều47.Khoản3.Điểmh (2 detail),
  236-K1→Điều1.Khoản4 + Điều27. Tăng thật **+9 quan hệ** (466 TK: 238: 96→105,
  236: 54→55). `moi_vao_*` (provision mới): quét 21 quan hệ/21 nguồn,
  **0 ca đa neo** — chứng minh luận omp.
- S60 (điểm k1): detail giữ nhãn mới; nội dung trích ở Khoản3 không có ID để link
  (ghi nhận, mức nhẹ).

## Số quan hệ sau sửa

- Tổng **466** (457 + 9). Theo `target_doc`: 168:104, 151:71, 65:5, **79:2**,
  82/2024:11, 02/2018:1, 184/2025:2, còn lại 270 ngoài corpus (24 NĐ 184).
- Status 79: đúng 2 `bi_sua_doi`, 0 `bi_bai_bo` ngoài ý.

## Kiểm cụm trích sau sửa

- Sweep 48 quan hệ thay_the/cum_tu có đích: sạch (7 ngoại lệ 37-Điều5 cũ biến mất
  cùng đích-79 sai; QUOTE_CHECK_EXCEPTIONS về rỗng + comment).
- 3 ca nêu: Khoản16→55 và Khoản12→32.K18.đ PASS (cụm trong đích/con);
  184-K6.Điểmb→151 PASS (cụm trong content-con của đích) — trái dự đoán lỗi nguồn.

## Thấy gì ở 37/2026 (mẫu 100, không sửa bảng)

- 19 hàng 105+37: 105 giữ nguyên 5 ĐÚNG. 37: chỉ Điều1, Điều2 còn đích-79
  (2 ĐÚNG); 12 hàng Điều3–6 đổi target_doc (82/02-2018, null) — verdict địa chỉ
  của tôi vẫn đứng (đúng tới Điểm/Khoản), nhưng 7 hàng từng "hợp lệ 79" nay là
  null-đúng-doc; omp chấm MƠ HỒ "cụm không có trong 79" được giải thích:
  Điều 5 thuộc 82/2024 nên cụm cũ đương nhiên vắng ở 79 (cả 5 null "không tồn
  tại" cũng vậy). Đề nghị omp chấm lại 12 hàng theo doc mới.

## Validation

- `pytest` 6 file nhẹ → **205 passed** (test_amendments 28); `ruff check` 2 file → sạch.
- Cắn đã demo: chapter-test đỏ trước; LỖI-3 test đỏ dưới cả hai mô hình lỗi cũ.
- Vùng pi: chỉ đọc (r Working tree có sửa registry/build/filters của pi — không đụng).
