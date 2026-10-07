# REPORT ticket 16 vòng 2 (opencode, 08/10/2026)

Phạm vi đúng 2 file: `amendments.py`, `tests/test_amendments.py`. Không commit/push.

## LỖI 1 — lan trạng thái xuống con cháu (đã sửa)

- Luật: quan hệ kind ∈ {sua_doi, thay_the, bai_bo} + detail == toan_van lan cùng
  trạng thái xuống mọi ID bắt đầu bằng `<target_id>.`; `via` hợp nhất nguồn;
  `inherited_from` = ID đích trực tiếp gần nhất (None với đích trực tiếp).
  Không lan với cum_tu/doan/ten/moi_vao_*. Bãi bỏ thắng sửa đổi (cả trực tiếp lẫn kế thừa).
- Test mới (đỏ trước, xanh sau): 168 Điều20.Khoản5 + Điểma (via 238-Điều7.Khoản1,
  inherited_from Khoản5); 151 Điều18 + Khoản1/2/8 (bi_bai_bo, via 236-Điều16.Khoản4).
- Số thật (script /tmp/opencode/status_before_after.py, logic cũ mô phỏng inline):
  - 168: cũ con/sửa/bãi = 1221/71/4 → mới **1124/168/4**. Con giảm 97 =
    88 kế thừa (7 quan hệ toàn văn có con: Điều42:17, Điều43:29, Điều44:23,
    Điều20.Khoản5:12, Điều21.Khoản8:5, Điều26.Khoản7:9, Điều41.Khoản5:2 — khớp số
    reviewer) + 9 chèn cụm từ (LỖI 2). Trong 168 bi_sua_doi mới: 80 trực tiếp + 88 kế thừa.
  - 151 (236+184): cũ 303/44/9 → mới **256/76/24**. Riêng 236: 39 quan hệ lan được,
    10 có con với 43 descendants (khớp reviewer); kế thừa mới: 15 bi_bai_bo + 30 bi_sua_doi.

## LỖI 2 — tách chèn cụm từ khỏi bổ sung provision mới (đã sửa)

- `detail` mới `cum_tu_vao_sau:<nhãn>` / `cum_tu_vao_truoc:<nhãn>` (phân biệt bằng
  "cụm từ" trong phần X, nhãn lấy từ text trích, span neo tính lại trên text gốc);
  `moi_vao_*` giữ nguyên cho provision mới. Status: `cum_tu*` ⇒ bi_sua_doi,
  `moi_vao_*` ⇒ bỏ qua.
- Test mới: 168 Điều14.Khoản6.Điểma bi_sua_doi (238-Điều19.Khoản5,
  detail cum_tu_vao_truoc); neo khoản 8a (168 Điều20.Khoản8) vẫn con_hieu_luc.
- 9 provision 168 + 2 provision 151 chuyển con_hieu_luc → bi_sua_doi đúng như
  reviewer đo (168: Điều14.Khoản6.Điểma + 8 ca tương tự; 151: Điều1.Khoản4,
  Điều19.Khoản2.Điểmb).

## Kiểm cụm trích (test hồi quy, ngoại lệ tường minh)

- Quy tắc: mọi quan hệ thay_the/cum_tu có đích → ≥1 cụm ngoặc kép của chỉ thị
  (lấy từ text nguồn; origin noi_dung thì lấy thêm body cùng Điều) phải có trong
  text đích/con cháu (kể cả content, so không phân biệt hoa thường). Quét 55 quan hệ.
- 3 ca reviewer nêu đều PASS, không cần ngoại lệ: Khoản16→Điều55 (cụm trong content
  con của Điều55); Khoản12→32.K18.đ (cụm 2 trong đích); 184-K6.Điểmb→151:Điều25.Khoản1
  (cụm trong content con của đích — trái với dự đoán "không xuất hiện", đã đối chiếu).
- Ngoại lệ thật (7, đều là 37-Điều5): cụm cũ vắng mặt ở mọi đích liệt kê trong 79
  gốc lẫn VBHN-41 (cụm chỉ có ở 79-Điều3.K8/K9, Điều4.K2.điểma/K4.điểma/K5, Điều40.K2
  — ngoài danh sách 37 nêu). Giữ quan hệ + note, ghi trong QUOTE_CHECK_EXCEPTIONS
  của test. Liên hệ câu hỏi 1 vòng 1 (đích 37/62-2026).

## Trả lời 3 câu hỏi: đã nhận — (2) DUYỆT giữ neo con_hieu_luc (đã cài moi_vao_* bỏ
qua); (3) DUYỆT thay_the cho Bỏ cụm từ (đã cài từ vòng 1); (1) GIỮ null + note
(không đoán; chờ 62/2026 PDF Arch, owner ghi HANDOFF).

## Validation

- `pytest tests/test_amendments.py` → **22 passed** (4 status mới + 1 quote-sweep +
 pin counts); `pytest` 6 file nhẹ (amendments, legal_address, vbpl_html_parser,
  smoke, bm25, tokenizer) → **199 passed**; `ruff check` 2 file → sạch.
- Chấm mẫu 100 vòng 1 giữ nguyên (không sửa bảng, chờ omp chấm chéo).
- Vùng pi: chỉ đọc; ruff lỗi duy nhất vẫn ở `tests/test_registry.py` (ngoài phạm vi).
