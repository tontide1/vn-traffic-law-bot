# Chấm chéo độc lập ticket 16 — quan hệ sửa đổi/bổ sung/thay thế/bãi bỏ (omp, QA)

Ngày: 2026-10-07. Người chấm: omp (wA:p4, QA độc lập, chỉ đọc; không sửa repo).
Đọc trước khi chấm: MEMORY.md (dòng 34), ticket 16 (cả Comments review kiến trúc sư 08/10/2026),
ADR-0002 (+addendum), ADR-0012, `amendments.py` (AmendmentRelation), `/tmp/opencode/ticket16-report.md`.
Bảng chấm của opencode (`.scratch/p1-corpus/grading-16-amendment-sample.md`) chỉ mở
SAU khi chấm xong mẫu của mình (tránh bị dẫn dắt) — phần đối chiếu ở §5.

## 1. Phương pháp (tái lập được)

1. Script chỉ-đọc (parse HTML bằng `parse_vbpl_html` đúng cách gọi trong
   `tests/test_amendments.py`, gọi `extract_amendment_relations` cho 5 cặp
   238→168, 184→151, 236→151, 105→65, 37→79; known_docs = {đích, sửa đổi}).
   Kết quả: **457 quan hệ**, khớp con số của opencode theo từng cặp/kind
   (238: 96 = 35/21/36/4; 184: 288 = 186/35/63/4 — gồm 35 `bai_bo` trong đó 33
   ngoài corpus + 2 vào 151; 236: 54 = 32/7/6/9; 105: 5; 37: 14). Dump đầy đủ:
   `/tmp/omp/rels16.json`.
2. Rút mẫu độc lập seed **20261007** (khác 20261008 của opencode), n = **62**:
   - BẮT BUỘC theo TASK: toàn bộ 105+37 (**19**); toàn bộ nhóm "Bổ sung cụm từ"
     (238-Điều19.K1–K9 + 236-Điều16.K1–K2 → **11** quan hệ); toàn bộ `bai_bo`
     đích trong corpus (238-K17 ×4, 184-Điều27.K7b ×2, 236-Điều16.K4 ×7 = **13**);
     toàn bộ null của 238/236/105/37 (**13**: 236-K5 ×2 ngoài-corpus 184/2025,
     236-K6 + 4 điểm × Phụ lục, 105-K2 Phụ lục, 37 ×5 đích không tồn tại).
     Hợp các tầng bắt buộc = **50**.
   - Top-up ngẫu nhiên 12 theo cặp×kind từ phần còn lại (đích trong corpus).
   Chỉ số mẫu: `/tmp/omp/sample16.json`; bảng làm việc (chỉ thị + đích):
   `/tmp/omp/grade16_work.md`.
3. Mỗi quan hệ đọc chỉ thị gốc + provision đích, chấm ĐÚNG/SAI/MƠ HỒ theo tiêu chí:
   loại động từ, đích đúng tới Điểm/Khoản (không lệch kế cận), null có thật sự
   ngoài corpus/không tồn tại, note ngoại lệ có đúng.
4. Chấm thêm trạng thái hiệu lực bằng mắt qua `infer_provision_status` hiện tại
   (chưa có fix vòng 2 của opencode) — §6.

## 2. Kết quả chấm: 55/62 ĐÚNG, 6 SAI, 1 MƠ HỒ

Tỷ lệ đúng theo tầng:

| Tầng | n | ĐÚNG | SAI | MƠ HỒ |
|---|---|---|---|---|
| 105 toàn bộ | 5 | 5 | 0 | 0 |
| 37 toàn bộ | 14 | 13 | 0 | 1 (S10–S15/S18, §4) |
| "Bổ sung cụm từ" (238-K1–K9, 236-K1–K2) | 11 | 6 | 5 (S21/S22/S23/S25/S29) | 0 |
| `bai_bo` đích trong corpus | 13 | 13 | 0 | 0 |
| null 238/236/105/37 | 13 | 13 | 0 | 0 |
| top-up ngẫu nhiên | 12 | 11 | 1 (S60) | 0 (S62 ĐÚNG) |

(6 quan hệ vừa thuộc "Bổ sung cụm từ" vừa thuộc top-up/null được tính một lần ở tổng.)

### 2.1. SAI — 6 quan hệ (1 lỗi hệ thống: `_extract_bosung_new` chỉ lấy neo ĐẦU TIÊN, bỏ các đích còn lại)

| # | Nguồn | Quan hệ trích | Chỉ thị gốc nói gì | Bằng chứng |
|---|---|---|---|---|
| S21 | 238-Đ19.K2 | 1 QH → 168:Đ6.K2.Đa | Chỉ thị liệt kê 4 đích: Đ6.K2.Đa, **Đ6.K5.Điểmg, Đ7.K1.Điểme, Đ8.K6.Điểmh** (cùng chứa cụm "chỉ được phép chuyển sang một làn đường liền kề" — đã kiểm cả 3 đích còn lại tồn tại và chứa cụm) | Thiếu 3 đích |
| S22 | 238-Đ19.K3 | 1 QH → 168:Đ6.K5.Đi | Chỉ thị liệt kê 3 đích: Đ6.K5.Đi, **Đ7.K6.Điểmb, Đ8.K6.Điểmd** (cả 2 còn lại tồn tại, chứa cụm "đối với loại phương tiện đang điều khiển" — đã kiểm) | Thiếu 2 đích |
| S23 | 238-Đ19.K4 | 1 QH → 168:Đ6.K7.Điểmc | Chỉ thị liệt kê 2 đích: Đ6.K7.Điểmc, **Đ8.K6.Điểmb** (tồn tại, chứa "làn dừng xe khẩn cấp" — đã kiểm) | Thiếu 1 đích |
| S25 | 238-Đ19.K6 | 1 QH → 168:Đ20.K6.Điểmd | Chỉ thị liệt kê 2 đích: Đ20.K6.Điểmd, **Đ21.K5.Điểmb** (tồn tại, chứa "xe ô tô kinh doanh vận tải" — đã kiểm) | Thiếu 1 đích |
| S29 | 236-Đ16.K1 | 1 QH → 151:Đ1.K4 | Chỉ thị: "tại khoản 4 Điều 1, **Điều 27**" — 151:Điều27 tồn tại và chứa cụm "xe ô tô kinh doanh vận tải" (tên Điều) | Thiếu 1 đích (Điều27) |
| S60 | 238-Đ12.K2 | 1 QH → 168:Đ41.K4.Điểmk | Chỉ thị: "Bổ sung **điểm k1** vào sau điểm k khoản 4" (tiêu đề Điều12 238: sửa đổi Điều 41) — neo điểm k tồn tại; nhưng trích 1 QH `moi_vao_sau:điểm k1` là **thiếu một nửa**: điểm k1 mới còn được nội dung trích dẫn ở Khoản3 gán nghĩa (= Điểm b khoản 3 Điều 20), quan hệ không ghi nhận nội dung mới này | Thiếu nội dung điểm mới (mức nhẹ) |

Nguyên nhân chung (đã đọc code): `_extract_bosung_new` (`amendments.py:389-391`) chỉ lấy
`_remap(...)[0]` — neo đầu tiên — rồi return; không vòng lặp như `_extract_directive`.
Hệ quả pháp lý: **trung bình–cao**. Các đích bị sót không bao giờ nhận trạng thái
`bi_sua_doi` và retrieval ưu tiên provision mới (ADR-0002 addendum) sẽ bỏ qua chúng —
người dùng tra đúng Điểm đó vẫn thấy text cũ. Tổng số đích bị sót trên toàn corpus:
S21 3 + S22 2 + S23 1 + S25 1 + K8-phần-2 (1, §3) + 236-K1 1 = **9 đích** (toàn bộ là
"Bổ sung cụm từ" nhiều-đích; các chỉ thị "Bổ sung khoản/điểm mới" một-neo không ảnh hưởng).
mẫu của opencode chỉ lấy 6 `bo_sung` (trong đó chỉ 2 "Bổ sung cụm từ": Đ19.K5 một-đích
và Đ11.K2 một-neo) nên không chạm nhóm yếu này — đúng như TASK dự đoán.

### 2.2. MƠ HỒ — 1 nhóm (cần chủ dự án quyết, trùng câu hỏi 1 của ticket 16)

S10–S15/S18 (37-Điều5, 7 quan hệ `thay_the/cum_tu` → 79:Đ29.K2/K3, Đ32.K4, Đ34.K1.Đd,
Đ35.K3, Đ36.K1, Đ37.K1): địa chỉ đích ĐÚNG theo chỉ thị, nhưng **cụm cũ
"Công an tỉnh, thành phố trực thuộc Trung ương" không có trong text 7 đích này ở HTML
79 gốc** (đã grep toàn bộ 79: cụm đầy đủ chỉ còn ở Đ3.K8/K9, Đ4.K2.Đa/K4.Đa/K5, Đ40.K2 —
không đích nào thuộc Điều 29/32/34/35/36/37; trong VBHN-41 cụm này cũng chỉ còn ở
điều khoản thi hành). Khả năng: 79 đã được 62/2026/TT-BCA (hoặc VB khác) sửa các đích
này trước 37/2026, nên chỉ thị 37 "thay thế" một cụm đã không còn. Quan hệ vẫn phát
`thay_the` + trạng thái `bi_sua_doi` cho 7 đích — text đích không đổi gì nhưng bị gắn
"đã sửa đổi". Mức: trung bình (gắn cờ dư, không mất nội dung). Đề xuất: giữ quan hệ
(đúng theo chỉ thị), nhưng ghi chú vào note/provenance rằng cụm cũ không tìm thấy
trong text đích hiện hành; chủ dự án quyết khi đọc 62/2026 (HANDOFF đã nêu).

### 2.3. ĐÚNG đáng nêu (đã kiểm kỹ, dễ nhầm nhưng code làm đúng)

- S8/S9/S16/S17/S19 (37 null "không có trong 79"): 79-Điều4 chỉ 6 khoản, Điều10 chỉ
  4 khoản, Điều36 chỉ Khoản1–2 (đã liệt kê toàn bộ subtree) — null + note đúng.
- S31–S34 (238 bãi bỏ 4 điểm Đ32.K17): đủ 4 QH nguyên tử, đúng từng Điểm d/đ/e/g.
- S35/S36 (184 bãi bỏ Đ6.K3 + Điều8 của 151): Điều8 là Điều độc lập (trách nhiệm
  Bộ LĐ-TB&XH) — tách đúng 2 QH.
- S44/S45 (236 bãi bỏ khoản 3, 4 Điều 27 của **184/2025**): target_doc ngoài corpus
  đúng, không đổi trạng thái provision nào trong corpus.
- S52 (236 "Bãi bỏ cụm từ 'sở hữu' tại tên khoản 8 Điều 11" → `thay_the/cum_tu`,
  không phải `bai_bo`): đúng quy ước đã duyệt (provision còn tồn tại).
- S54 (236 "Bổ sung Điều 25a vào sau Điều 25" → neo 151:Điều25): đúng.
- S62 (238-Đ7.K1.Đc "Sửa đổi, bổ sung điểm l, điểm m" → 2 QH Đ20.K5.Đl + Đm):
  đúng, chi tiết thắng tiêu đề Điều.
- S24 (238-Đ19.K5 "Bổ sung cụm từ 'khoản 1; điểm d,' vào trước 'điểm đ'…"):
  neo Đ14.K6.Đa đúng (địa chỉ trích dẫn "điểm đ" bị loại đúng).
- S26/S27/S28 (K7 một-đích, K8 neo Đ47.K3.Đh, K9 neo Đ53.K1): loại + neo đúng
  (K8 xem §3 về phần bị sót).

## 3. Ghi chú kiểm thử bổ sung (ngoài mẫu, phát hiện khi chấm)

`_extract_bosung_new` còn bỏ sót **phần mới thứ hai** trong cùng chỉ thị:
238-Đ19.K8 có hai cụm mới ("Điều 20 (…), Điều 21 (…)…" vào trước "Điều 29" **và**
"'; khoản 9a' vào sau 'điểm n khoản 7'") nhưng chỉ 1 QH được phát (detail chỉ mang
cụm thứ nhất). Cùng một lỗi "lấy phần đầu, bỏ phần sau" như §2.1.

## 4. Đối chiếu với bảng 100 của opencode

- Phần giao nhau với mẫu của tôi: 18/19 hàng 105+37 của opencode (hàng null thứ hai
  của Điều5 — "khoản 6" — gộp key với hàng "khoản 3" trong so sánh thô; cả hai đều
  có trong mẫu của tôi và đều ĐÚNG). **Không có bất đồng**: 18 hàng giao nhau tôi
  cũng chấm ĐÚNG (kể cả 7 hàng S10–S15/S18 mà tôi đánh MƠ HỒ ở mức "cụm cũ không có
  trong đích" — opencode ghi "đích trong corpus" là đúng ở mức địa chỉ; phần MƠ HỒ
  của tôi là tầng sâu hơn, không mâu thuẫn).
- 81 hàng còn lại của opencode nằm ngoài mẫu của tôi (chủ yếu `sua_doi` ngoài corpus
  của 184 và `thay_the` Đ19.K11) — không đủ cơ sở xác nhận/bác từng hàng, nhưng 2
  hàng tôi抽查 chéo qua mẫu top-up của mình cùng nguồn (S55/S61 Đ19.K11, S53 184-Đ27)
  đều ĐÚNG, nhất quán với 100/100 của opencode trên các tầng đó.
- Kết luận đối chiếu: **0 bất đồng về verdict**; phát hiện của tôi (thiếu đích
  "Bổ sung cụm từ", §2.1) nằm ở tầng opencode chấm ít (2/100), không phải bác bỏ
  100/100 mà là bổ sung điểm mù của mẫu.

## 5. Chấm trạng thái hiệu lực (§5 TASK: xác nhận 2 lỗi `infer_provision_status`)

Chạy `infer_provision_status` hiện tại trên quan hệ đã trích — **xác nhận cả hai lỗi
đều gây sai pháp lý thật**, với ví dụ cụ thể:

1. **Không lan xuống provision con** (đúng như kiến trúc sư đã đo):
   - 151:Điều18 **bị bãi bỏ toàn văn** (236-Đ16.K4) → Điều18 = `bi_bai_bo`, nhưng
     **Khoản1–Khoản8 vẫn `con_hieu_luc`**. Pháp lý sai: Điều18 liệt kê xe được lắp
     còi/đèn ưu tiên (xe chữa cháy K1, xe quân sự K2, xe công an K3, xe kiểm sát K4,
     xe dẫn đường K5, xe cứu thương K6, xe hộ đê K7, xe tình trạng khẩn cấp K8) —
     chatbot vẫn trích dẫn các Khoản này như còn hiệu lực dù cả Điều đã bị bãi bỏ.
   - 168:Điều20.Khoản5 **bị sửa đổi** (238-Điều7.K1) → Khoản5 = `bi_sua_doi`, nhưng
     các Điểm a/b/c/d/e/h/i/k (không bị chạm trực tiếp) vẫn `con_hieu_luc`, gồm các
     mức phạt 1–2 triệu (để người lên xuống khi xe chạy, xếp hàng lệch xe, đón trả
     khách sai nơi…). Đây là ca "sửa đổi toàn văn Khoản nhưng con giữ hiệu lực" —
     sai cùng họ với ca Điều18 (mức: cao với Điều bị bãi bỏ, trung bình với Khoản
     bị sửa đổi).
   - 168:Điều32.Khoản17 cha vẫn `con_hieu_luc` trong khi 4 Điểm d/đ/e/g
     `bi_bai_bo` — đúng ở mức kỹ thuật (cha còn 3 Điểm a/b/c), nhưng retrieval theo
     Khoản cha sẽ trả cả nội dung đã bị bãi bỏ nếu không lọc con.
2. **"Bổ sung cụm từ" giữ đích `con_hieu_luc`** (đúng như đã đo: 9 provision 168 + 2 của 151):
   - 168:Đ6.K3.Đh, 168:Đ14.K6.Đa, 151:Đ19.K2.Đb (3 đích trong mẫu) text đã bị chèn
     cụm mới nhưng trạng thái `con_hieu_luc`, via rỗng — hệ quả: bước dựng index
     (ticket 18/19) sẽ index text CŨ mà không gắn quan hệ tới provision sửa đổi,
     người dùng không được ưu tiên text mới. Pháp lý sai ở mức trung bình (thiếu
     cập nhật, không phải trích luật đã bỏ).

## 6. Khuyến nghị

1. Sửa `_extract_bosung_new`: vòng lặp qua TẤT CẢ neo "Bổ sung cụm từ" nhiều-đích
   (mỗi neo một QH `bo_sung`, detail `cum_tu`-kèm-cụm-mới), và tách nhiều cụm mới
   trong một chỉ thị (K8). Không ảnh hưởng "Bổ sung khoản/điểm mới" một-neo.
   Dự kiến +9 QH đích (+1 tách cụm K8) trên toàn corpus; viết regression test trên
   chuỗi thật 238-Đ19.K2/K3/K4/K6/K8 + 236-Đ16.K1.
2. Giữ verdict MƠ HỒ §2.2 chờ 62/2026/TT-BCA (HANDOFF); khi có thì kiểm lại cụm cũ
   ở 7 đích 79 trước khi chốt note.
3. Fix vòng 2 `infer_provision_status` (opencode đang sửa): lan trạng thái xuống con
   + coi "Bổ sung cụm từ" là sửa text đích — tôi xác nhận cả hai đều cần (§5).
