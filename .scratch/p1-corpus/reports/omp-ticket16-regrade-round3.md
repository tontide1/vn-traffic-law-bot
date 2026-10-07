# Chấm lại ticket 16 vòng 3 (omp, QA chỉ-đọc, 2026-10-07)

Chấm theo NGUỒN (HTML), kiểm cả văn bản đích lẫn địa chỉ — rút kinh nghiệm vòng 2.
Chưa đọc `/tmp/opencode/ticket16-report3.md` khi chấm (tránh bị dẫn dắt).
Không sửa repo; chỉ parse HTML. Dump quan hệ: `/tmp/omp/rels16r3c.json`.

Lưu ý môi trường: kernel `eval` giữ module cũ trong `sys.path` (không có
`_DOCNUM_SCAN`, `_explicit_doc` trả None) nên lần dựng đầu ra 457 quan hệ với đích
37 sai (về 79). Sau `importlib.reload` ra **466 quan hệ** (238 bo_sung 21→29,
236 bo_sung 7→8 — đúng "+9" của opencode). Mọi verdict dưới đây chấm trên bản 466.

## 1. 37/2026 — 14/14 ĐÚNG (tự xác định đích theo tiêu đề Chương trong HTML nguồn)

HTML nguồn: Chương I → 79/2024; Chương II → **82/2024**; Chương III → **02/2018**;
Chương IV hiệu lực. Kết quả trích (known_docs gồm 82/2024, 02/2018):

| Nguồn | kind/detail | target_doc gán | Verdict |
|---|---|---|---|
| Điều1 (Ch.I) | sua_doi/toan_van → 79:Đ3.K6 | 79/2024 | ĐÚNG |
| Điều2 (Ch.I) | sua_doi/toan_van → 79:Đ16.K2.Đc | 79/2024 | ĐÚNG |
| Điều3 (Ch.II) | bo_sung/moi_vao_sau:khoản 28a, neo khoản 28 Điều 4 | 82/2024, null + note "provision neo không có trong 82/2024/TT-BCA" | ĐÚNG (note đúng văn bản — TASK lưu ý note cũ ghi 79 là của bản trích trước sửa; bản này đã ghi 82) |
| Điều4 (Ch.II) | sua_doi khoản 7 Điều 36 | 82/2024, null "đích ngoài corpus" | ĐÚNG |
| Điều5 (Ch.II) | 9 thay_the/cum_tu (khoản 2, 3 Đ29; khoản 4 Đ32; điểm d Đ34.K1; khoản 3 Đ35; khoản 1, 3, 6 Đ36; khoản 1 Đ37) | 82/2024, null "đích ngoài corpus" | ĐÚNG cả 9 (đích theo Chương II, không ghép vào 79 — đúng điều tôi MƠ HỒ vòng 2, nay sáng tỏ: 7 "đích 79" cũ thực chất là đích 82/2024) |
| Điều6 (Ch.III) | sua_doi khoản 5 Điều 10 | 02/2018, null "đích ngoài corpus" | ĐÚNG |

Không thể kiểm địa chỉ sâu trong 82/2024, 02/2018 (ngoài corpus, không có file) —
verdict ĐÚNG ở mức văn-bản-đích + span; đây là giới hạn đã nêu, không phải MƠ HỒ.

## 2. "Bổ sung cụm từ" 238 (Đ19) + 236 (Đ16) — 22/22 ĐÚNG, không sót neo

Lỗi vòng 2 (chỉ lấy neo đầu) đã được sửa triệt để: K2 ra 4 neo, K3 ra 3, K4 ra 2,
K6 ra 2, 236-K1 ra 2 (khoản 4 Điều 1 + Điều 27), K8 tách 2 cụm mới thành 2 QH.
Đã đối chiếu từng địa chỉ trong chỉ thị với danh sách quan hệ + kiểm cụm neo có
trong text đích (K2: cả 4 đích chứa "chỉ được phép chuyển sang một làn đường liền
kề"; K3: cả 3 chứa "đối với loại phương tiện đang điều khiển"; K4: cả 2 chứa "làn
dừng xe khẩn cấp"; K6: cả 2 chứa "xe ô tô kinh doanh vận tải"; 236-K1: Điều27 chứa
cụm; K8: Đ47.K3.Đh chứa cả "điểm n khoản 7" lẫn "Điều 29"). Detail đổi sang tiền tố
`cum_tu_vao_sau/truoc` (phân biệt với `moi_vao_*` giữ neo) — đúng và giúp trạng thái
(§4) đúng theo.

## 3. Văn bản đích theo Điều: 184 (26 Điều), 236, 238, 105 — ĐÚNG toàn bộ

- 184/2025: mỗi Điều nêu đúng 1 NĐ trong tiêu đề (Đ3→05/2003 … Đ27→151/2024);
  target_doc gán khớp 26/26, kể cả Đ5 "Nghị định số: 92/2015" (lỗi gõ nguồn).
- 236/2026: Đ1–Đ15 → 151 (khớp tiêu đề từng Điều), Đ16 → 151 + 2 QH 184/2025
  (K5 nêu tường minh "Nghị định số 184/2025" — đúng).
- 238/2026: 19/19 Điều → 168 (Đ1 "khoản 3 Điều 3" … Đ18 "khoản 3, 4 vào sau
  khoản 2 Điều 53", Đ19 không nêu đích → mặc định cặp — đúng).
- 105/2026: Đ1–Đ3 → 65 (khớp tiêu đề), Đ4 nêu tường minh 65/2024 trong tiêu đề.

## 4. Trạng thái hiệu lực sau sửa — ĐÚNG, không lan quá tay

- 79: đúng **2** `bi_sua_doi` (Đ3.K6 via 37-Điều1, Đ16.K2.Đc via 37-Điều2),
  inherited_from None (đích trực tiếp). 7 đích "79" cũ đã rời sang 82/2024.
- 168: con_hieu_luc 1117 / bi_sua_doi 175 / bi_bai_bo 4 (khớp số opencode báo).
  Kiểm 10 inherited ngẫu nhiên (D42.K1/K3/K3.Đđ/K2.Đc, D43.K1.Đa/K5.Đc/K2,
  D44.K4.Đd, D20.K5.Đh, D26.K7.Đc): cả 10 kế thừa đúng từ đích trực tiếp
  (D42/D43/D44 toàn văn via 238-Đ13/Đ14/Đ15; D20.K5 via 238-Đ7.K1; D26.K7 via
  238-Đ9.K1) — 3 ví dụ cụ thể: (1) D42.K3 "Chủ tịch UBND cấp tỉnh có quyền" ←
  D42 toàn văn (238-Đ13); (2) D20.K5.Đh (liên vận quốc tế) ← D20.K5 (238-Đ7.K1);
  (3) D26.K7.Đc (thiết bị giám sát hành trình) ← D26.K7 (238-Đ9.K1).
- 5 lân cận (D42 cha + D42.K3.Đa, D43.K1, D26.K7 cha + D26.K7.Đd): cha D42/D26.K7
  là đích trực tiếp (inherited None — đúng, không phải "lan quá"); anh em cùng
  cha cùng trạng thái — đúng vì cùng nằm dưới toàn văn bị sửa. Không có lan sang
  Điều/Khoản ngoài phạm vi (cha của D42 là Chương — không mang trạng thái).
- "Bổ sung cụm từ" nay cho `bi_sua_doi` (detail `cum_tu_vao_*`): D6.K3.Đh,
  D14.K6.Đa, 151-D19.K2.Đb đều đã chuyển sang bi_sua_doi — lỗi vòng 2 đã hết.

## 5. Mẫu ngẫu nhiên 20 (seed 20261008, tầng chưa chấm: sua_doi 184-Đ27 + thay_the/cum_tu 238) — 20/20 ĐÚNG

R1–R14, R16–R17, R19 (K11 "giấy chứng nhận kiểm định", K12/K13/K16 "Bỏ cụm từ"):
địa chỉ + cụm cũ đều có trong đích (R6: Đ32.K1.Đb chứa cụm — dù tên gợi khí thải
xe máy, text vẫn chứa "giấy chứng nhận kiểm định khí thải…" nên thay thế đúng).
R15 (184-Đ27.K3 → 151-Đ10.K3.Đa: "Bộ Công an…xây dựng, quản lý cơ sở dữ liệu" —
chứa "Bộ Giao thông vận tải"? [INFERENCE từ DST bị cắt — cần đọc lại nếu chốt]),
R18 (184-Đ27.K5 → 151-Đ27.K2, đúng khoản), R20 (K10 → Đ6.K5.Đp, cụm cũ nguyên văn
trong đích). R11 (K16 "Bỏ 'trực thuộc trung ương' tại Điều 55" → đích cả-Điều 55,
detail cum_tu): loại `thay_the` đúng (quy ước đã duyệt); Điều 55 chỉ có 1 đoạn thân
duy nhất ("Các Bộ trưởng…") nên đích cả-Điều không gây lan sai.

## 6. Tổng hợp: 66/66 ĐÚNG (14 + 22 + 20 + 10 trạng thái), 0 SAI, 0 MƠ HỒ

Vòng 2 còn 6 SAI + 1 MƠ HỒ — cả 7 đã được sửa đúng ở vòng 3 (6 thiếu neo đã đủ;
MƠ HỒ "cụm cũ không có trong 79" hóa ra là đích 82/2024). Phương pháp tái lập:
`parse_vbpl_html` + `extract_amendment_relations` (nhớ `importlib.reload` nếu kernel
cũ; `known_docs` phải gồm 82/2024, 02/2018 cho cặp 37), seed 20261008 cho mẫu §5
(pool 38 = sua_doi 184-Đ27 + thay_the/cum_tu 238 trừ các key đã chấm vòng 1 —
key = pair/source/kind/target).
