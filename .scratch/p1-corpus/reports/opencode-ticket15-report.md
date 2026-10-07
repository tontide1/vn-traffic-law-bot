# REPORT ticket 15 (trích xuất): /tmp/opencode/ticket15-report.md

(Mục A + Mục B. Không commit/push. Phạm vi file: cross_references.py +
test_cross_references.py mới; common_names.py + legal_address.py + test của
chúng (tách bảng); amendments.py +1 test VIỆC A. Không đụng registry/build/
filters/document_meta/chunker/parser.)

## Mục A (nhất quán note ngoài cặp — xong)

`_extract_bosung_new`: `target_doc != target_doc` của cặp ⇒ note "đích ngoài
corpus (<số hiệu>)", chỉ "provision neo không có trong" khi có tập ID kiểm
chứng. Test chuỗi thật 37-Điều3 → note "đích ngoài corpus (82/2024/TT-BCA)".

## Mục B (trích xuất — xong phần trích, chờ tích hợp build)

- Module mới `corpus/cross_references.py`: `build_index_map` (số gốc → ID index
  từ registry documents + consolidate, test trên registry thật),
  `extract_cross_references` (tái dùng ticket-14 + quan hệ ticket-16 cho nội
  dung trích dẫn). Loại bỏ: chỉ thị động từ (kể cả tiêu đề Điều + content mang
  động từ; "Ban hành" chỉ bỏ khi kèm phụ lục/biểu mẫu/mẫu — hồi quy 158 vs 184).
- Tách bảng (review ticket 14): `common_names` tên → số hiệu gốc; luật gốc
  ("Luật số 36/2024…") và tên → VBHN qua `index_map`; hiển thị giữ số gốc
  (`target_doc` gốc, `target_id` theo index). Test ticket-14 cập nhật theo.
- 3 tầng đích (chỉ thị tường minh > tiêu đề Điều/Chương > mặc định) + ngữ cảnh
  trích dẫn (quan hệ-16 > tiêu đề/chương > hiện tại) + content đuôi thường.
  `target_id` chỉ khi thuộc tập ID của ĐÚNG văn bản đích.

## Lệnh + kết quả thật

- `pytest` 7 file nhẹ (cross_references, amendments, legal_address,
  vbpl_html_parser, smoke, bm25, tokenizer) → **xanh** (cross_references 12 test).
- `ruff check` các file đụng → sạch.
- Trích đúng phạm vi index (16 văn bản HTML đã parse; VBHN/PDF chờ ticket 17):
  **2929 quan hệ, 2366 hợp lệ**: tuong_doi-ok 699, cung_van_ban-ok 1653,
  tuong_minh-ok 14, ten_thuong_goi-null 165, tuong_doi-null 141,
  cung_van_ban-null 39, tuong_minh-null 31, khong_phan_giai 113;
  context noi_dung_sua_doi 739.
- Demo chiều ngược (in-memory, chưa phải build): 168:Điều6.Khoản5.Điểmh ←
  Khoản16.Điểmb (trừ 4đ) + Khoản10.Điểmb; Điều6.Khoản3.Điểmh ← Khoản16.Điểma
  (trừ 2đ); Điều7.Khoản2.Điểmđ ← Khoản12.Điểma.

## Luật nhận dạng đã chốt (quét toàn bộ 25 HTML trước)

- Động từ bỏ qua: sửa đổi/bổ sung/thay thế/bãi bỏ/bỏ (+ban hành kèm phụ lục/
  biểu mẫu/mẫu). "Ban hành quyết định/quy chế/giáo trình" GIỮ (158-Điều23.K11.Đa
  bắt được 2 đích — hồi quy đỏ-trước).
- Tên: bảng số-hiệu-gốc (35/36/2024, XLVPHC, BLHS, TTCPCĐP, TCTCQĐPĐP + NĐ
  168/151/336/100/10/123); "quyết định/quy chế/điều lệ …" KHÔNG vào bảng
  (quyết định hành chính cá biệt) — quét 25 văn bản: 0 ca nhiễu từ chúng
  (khong_phan_giai duy nhất từ "Bộ luật TTHS", đúng-trung thực).
- "điều" thường vẫn trích (bài học MEMORY 26, giữ nguyên ticket 14).
- Neo ngoại cướp đích ("Điều 6 …, Điều 6 TT 13/2025", 105-Đ6.K3.Đa): chặn lan
  qua đầu trần trùng số (fix ticket-14 + test; ca này thành null trung thực).

## Bỏ sót "tại điều/khoản…" (phạm vi index, đã phân loại)

- 108 nhiễu cụm cố định (điều khiển/điều kiện…), 78 mơ hồ không số (thiếu số →
  đúng ra không đích), 4 chỉ thị sửa đổi (ticket 16), **0 ca có số không giải
  thích được**. 1 miss đích-hợp-lệ: 105-Điều6.Khoản3.Điểma "Điểm a khoản 1
  Điều 6" trần (đích đúng 65:Điều6.Khoản1.Điểma; cần phạm vi chủ đề tổ tiên —
  việc sau, S2 vẫn tới được qua quan hệ anh em).
- Nguồn mơ hồ (trích đúng cấu trúc, ghi nhận): 151-Điều1.Khoản4→Điều35.Khoản5
  và Khoản5→"Điều 46" (151 không có Điều46; Điều35.K5 không khớp mô tả).

## Mẫu chấm 100 (file `.scratch/p1-corpus/grading-15-crossref-sample.md`)

- Rút seed 20261009, phân tầng: tuong_minh-ok 14 +null 8, ten_thuong_goi 12,
  khong 10, tuong_doi-ok 12 +null 8, cung-ok 30 +null 6; quoted 35; ép tầng yếu
  (tương đối, tên, luật gốc 36/2024×~8/15/2012/100/2015/35, trích dẫn, null).
- Tôi chấm (đọc nguồn): **100/100 ĐÚNG** (miss #105-Đa tính ngoài metric
  resolved; omp chấm chéo độc lập sau).
- Ngoại lệ duy nhất trong luật: không (QUOTE sweep vòng trước đã về rỗng).

## Ca ngoại lệ / ghi chú tích hợp (cho người dựng relations.jsonl)

- Gọi `extract_cross_references` KÈM `amend_relations` theo văn bản (ticket 16):
  không kèm → trích dẫn trong quote rò về văn bản sửa đổi (đã chứng minh
  105-Điều1 'Điều 6'→105 sai vs 65-đúng; 54 quan hệ đổi doc đúng khi kèm).
- `target_index` chỉ gồm văn bản index=true đã parse (hiện 16 HTML). Khi VBHN/PDF vào (ticket 17), các null dạng này thành valid mà không đổi code.
- Chiều ngược dựng khi nạp (không lưu).

## Câu hỏi cần quyết

1. Miss 105-Điểma (phạm vi chủ đề tổ tiên): làm luật mới hay ghi nhận bỏ sót?
2. Hai "Điều 46/Điều35" của 151-Điều1: lỗi nguồn (giữ nguyên trích cấu trúc)?
3. Mở tích hợp relations.jsonl + status khi nào (chờ pi Việc A + commit)?
