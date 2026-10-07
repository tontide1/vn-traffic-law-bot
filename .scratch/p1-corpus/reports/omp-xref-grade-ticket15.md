# Chấm chéo ticket 15 — tham chiếu chéo mức provision (omp, QA chỉ-đọc, 2026-10-07)

Dựng độc lập trên dòng artifact (bỏ khóa `id: null` trước khi gọi — đúng TASK):
2.628 quan hệ, 2.356 có `target_id` (khớp số kiến trúc sư). Dump:
`/tmp/omp/xref15.pkl`; mẫu 82 (`/tmp/omp/xref_sample.pkl`, seed 20261007 +
ép tầng yếu); bảng làm việc `/tmp/omp/xref_work.md`. Bảng opencode chỉ mở sau
khi chấm xong. Không sửa repo.

## 1. Kết quả: 74/82 ĐÚNG đích+địa chỉ, 7 SAI, 1 MƠ HỒ

Tỷ lệ theo tầng (đích | địa chỉ viết riêng khi khác nhau):

| Tầng | n | ĐÚNG | SAI | Ghi chú |
|---|---|---|---|---|
| 151-Điều1 (lời dẫn Luật) | 7 | 0 | 7 (đích) | §2 — lỗi hệ thống đã biết, opencode đang sửa |
| tuong_doi null (sửa đổi 168-Đ52) | 12 | 12 | 0 | đích 123/2021, 100/2019 ngoài corpus đúng |
| ten_thuong_goi (Luật gốc) | 11 | 11 | 0 | 36/2024/QH15, 15/2012/QH13 null "ngoài corpus" đúng |
| tuong_minh có tid | 8 | 8 | 0 | 105→65 (8 đích, nguyên tử đủ) |
| tuong_minh null | 8 | 8 | 0 | 10/2020, 28/2024, 118/2021, 135/2021 ngoài corpus đúng |
| noi_dung_sua_doi | 20 | 20 | 0 | 238→168 (K12.K3→K26.K7.Đa…), 236→151, 184→151 đúng provision bị sửa |
| cung_van_ban | 16 | 15 | 0 (+1 MƠ HỒ X24) | X61/X63/X68/X70/X74… nguyên tử đủ |

### SAI — 7 (cùng 1 lỗi: đích ngầm ở lời dẫn Điều, gán vào văn bản hiện tại)

X1–X7 (151-Điều1.K1–K7): "Điều 6 về…", "Khoản 3 Điều 7 về…", "Khoản 6 Điều 27
về…", "Khoản 5 Điều 35 về…", "Điểm a khoản 1 Điều 46 về…", "Điểm đ khoản 4
Điều 52 về…", "Khoản 4 Điều 55 về…" — cả 7 là Điều của **Luật 36/2024/QH15**
(theo lời dẫn Điều 1 "Nghị định này quy định chi tiết…Luật…bao gồm:"), nhưng
code gán `target_doc=151` (X1→151:Điều6, X4→151:Điều35.Khoản5 là 2 `target_id`
hợp lệ SAI — đích thật 151:Điều6 là "trách nhiệm hướng dẫn kỹ năng lái xe",
không khớp "giáo dục kiến thức pháp luật"; 5 null còn lại note "địa chỉ không có
trong 151" cũng SAI note — phải là "thuộc Luật 36/2024"). Xác nhận lỗi kiến trúc
sư đã nêu; code hiện có `_lead_in_docs` nhưng docstring tự ghi "Quét toàn bộ 25
HTML: chỉ 151-Điều1 đủ chắc chắn" mà vẫn không áp cho 7 quan hệ này (lead_docs
chỉ dùng khi `_ADDR_HEAD_RE` khớp + `tuong_doi` — X1–X7 mở bằng "Điều N/Khoản N"
nên đủ điều kiện hình thức, cần kiểm vì sao không ăn).

### MƠ HỒ — 1
X24 (73-Điều8, tiêu đề "Nội dung kiểm soát", SRC chỉ có tiêu đề): span "điểm a"
`ten_thuong_goi`→36/2024 null. Tiêu đề Điều không chứa tham chiếu; span "điểm a"
lấy từ content con nào? Không truy được ngữ cảnh — cần opencode cho biết node
nguồn đầy đủ. Không tính sai.

### ĐÚNG đáng nêu
- Atomicity danh sách: X62 (19 đích Đ7 từ 1 câu Đ41), X68 (6 đích "Điều 5,6,7,8,9
  và Điều 10"), X61/X63 (dãy "Khoản 1,2,3…") — tách đủ, đúng từng ID; đã đếm
  câu↔quan hệ ở 4 nguồn liệt kê, không thiếu.
- `noi_dung_sua_doi` phân giải theo provision bị sửa: X50–X55 (238-Đ12.K3 →
  Đ39/Đ26 của 168 qua scope 238-Điều12), X46/X49/X54/X56 (236 → Đ25/Đ23/Đ17/Đ21
  của 151) — đúng văn bản đích lẫn địa chỉ.
- "điều" viết thường là tham chiếu thật (MEMORY): code vẫn trích (không lọc hoa/
  thường) — đúng, không phát hiện sót ở 927 câu "Điều này"/63 "khoản này" trong
  mẫu (chúng là quy chiếu nội bộ, ticket 14 không yêu cầu trích — ghi nhận, không
  tính sót).
- Phạm vi "Phạm vi điều chỉnh": 168/94/12/73-Điều1 không chứa tham chiếu nào
  (đúng — không trích bừa); chỉ 151-Điều1 có 7 và sai cả 7 (§SAI).

## 2. Tìm riêng theo TASK

(i) Từ khóa phạm vi: "từ…đến" (158 quan hệ chứa câu) — kiểm X60/X66/X67 (khoản 2;
khoản 3 Điều 34; khoản 2,4 Điều 20): tách nguyên tử đúng, không gộp khoảng.
"Điều này/khoản này/Chương/Mục": không sót có hệ thống trong mẫu.
(ii) Đích đúng địa chỉ nhưng sai chủ đề: X1 (151:Điều6 sai chủ đề — đã tính SAI),
X4 (151:Điều35.Khoản5 là "xử lý chi phí xe nước ngoài", không phải "giám sát hành
trình" — đã tính SAI). Ngoài 2 này, các đích hợp lệ đã đọc DST đều khớp chủ đề.
(iii) Nhóm 151-Điều1: **xác nhận 7/7 sai đích** (Luật, không phải 151). Điều khác
cùng kiểu "lời dẫn liệt kê + con mở bằng địa chỉ": quét 16 VB — chỉ 151-Điều1 có
mẫu này (`_lead_in_docs` cũng chỉ nhận 1 ca); các "Phạm vi điều chỉnh" khác không
có con địa chỉ. Không còn Điều nào cùng kiểu.

## 3. Đối chiếu opencode (giao 11 quan hệ)

10/11 đồng verdict ĐÚNG (X30–X37 105→65, X51 184→151, X45/X50 trong bảng).
**1 bất đồng**: hàng 45 & 50 của opencode (`151-Điều1.Khoản1→Điều6`,
`151-Điều1.Khoản4→Điều35.Khoản5`) opencode chấm **ĐÚNG**, tôi chấm **SAI** (đích
phải là Luật 36/2024, đã đối chiếu DST sai chủ đề). Đây chính là 2 `target_id`
hợp lệ sai mà kiến trúc sư đã nêu — opencode ghi "Nguồn mơ hồ (trích đúng cấu
trúc)" nhưng verdict ĐÚNG là sai: cấu trúc trích đúng không cứu được văn bản đích
sai. Đề nghị sửa 2 verdict này thành SAI (cùng họ 5 null còn lại).
Miss opencode ghi (105-Đ6.K3.Đa "Điểm a khoản 1 Điều 6" trần) không nằm trong mẫu
của tôi — không xác nhận/bác.

## 4. Phương pháp tái lập

`target_index` từ artifact 16 VB + `index_map = build_index_map(load_documents(),
load_relations())` + `amend_relations` (238→168, 184/236→151, 105→65 theo
`test_amendments.py`, known gồm 82/2024+02/2018) + `known_docs` = 16 VB + Luật gốc;
bỏ khóa `id` null trước khi gọi. Mẫu: 7 (151-Đ1) + 12 tuong_doi-null + 11
ten_thuong_goi + 8/8 tuong_minh + 20 noi_dung_sua_doi + 10 Phạm-vi + top-up
seed 20261007 đến 82.
