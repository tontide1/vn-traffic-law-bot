> **Cập nhật 08/10/2026:** đây là bản đo trên 16 văn bản HTML. Bản chạy lại trên đủ 19 đơn vị ở Comments ticket 17, mục "Mốc (7)": còn đúng 4 cụm 0 hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"); "xe tải" và "xe đạp điện" hết 0 hit; viết tắt GPLX có 0 lần trong 3.199 chunk.

# Kiểm từ vựng đời thường ↔ chữ luật vs BM25 (omp, QA chỉ-đọc, 2026-10-07)

Engine: tokenizer pháp lý (âm tiết, giữ số hiệu + `điều_5`, không stopword) +
BM25 tự viết (bigram khoảng trắng, k1=1.5/b=0.75). Index 1.512 chunk 16 VB
(`ChunkIndex.build`, không `rows` → chưa áp trạng thái; không ảnh hưởng so sánh
tương đối hai cách hỏi). Phương pháp tái lập: `/tmp/omp/pairs_lex.json`,
`/tmp/omp/runs_lex2.json`, pickle chunk `/tmp/omp/chunks_lex.pkl`.

## 1. 45 cặp chữ (25 cặp chạy BM25 + 20 cặp bằng chứng): đời thường ↔ luật + bằng chứng chunk

Nhóm phương tiện: xe máy↔xe mô tô (57 chunk, VD Đ7.K1.Đa); xe máy↔xe gắn máy (84);
xe ô tô con↔xe ô tô (324; "xe ô tô con" chỉ 1 chunk 41-Đ37.K8 — luật 거의 không
dùng); xe tải↔xe ô tô tải (17, VD Đ13.K4)/ô tô chở hàng/xe chở hàng bốn bánh (116);
xe đạp điện↔(luật không có cụm này — 151-Đ4.K3 chỉ "xe đạp máy, xe thô sơ"; 1 hit
"xe đạp điện" là nhiễu).
Nhóm giấy tờ: bằng lái↔giấy phép lái xe (420); cà vẹt↔chứng nhận đăng ký xe (106,
"cà vẹt" 0 hit — tiếng lóng Sài Gòn, không tra được nguồn chính thống);
đăng kiểm↔giấy chứng nhận kiểm định ATKT & BVMT (38).
Nhóm hành vi: vượt đèn đỏ↔không chấp hành hiệu lệnh đèn tín hiệu (19 chunk "đèn
tín hiệu", "vượt đèn đỏ" 0 hit); uống rượu bia↔trong máu/hơi thở có nồng độ cồn
(12–14); đi ngược chiều↔đi ngược chiều (17 — trùng nhau); chạy quá tốc độ↔chạy quá
tốc độ (14 — trùng); dừng đỗ sai↔dừng xe, đỗ xe (20); dùng điện thoại↔dùng tay cầm
và sử dụng điện thoại (3, Đ6.K5.Đh); chở quá người↔vượt quá số người được phép chở;
bóp còi↔sử dụng còi (4, "bấm còi" 0 hit); quay đầu/lùi xe↔quay đầu/lùi xe (trùng);
lạng lách/đánh võng/đua xe↔lạng lách/đánh võng (8/8/1 — trùng); vào đường cấm↔đi vào
khu vực cấm… (6); chở người trên nóc↔để người nằm, ngồi, đu bám bên ngoài xe
(238 đã sửa cụm — chữ luật MỚI, Đ6.K5.Đp).
Nhóm biện pháp: phạt nguội↔xử lý qua phương tiện/thiết bị kỹ thuật nghiệp vụ
(48; "phạt nguội" 0 hit — báo chí: thuvienphapluat.vn "phạt nguội là gì");
tước bằng↔tước quyền sử dụng GPLX (32); giữ xe↔tạm giữ phương tiện (45)/thu hồi
(53)/tịch thu (18); trừ điểm↔trừ điểm (322 — trùng).
Nhóm người/cơ quan: CSGT↔Cảnh sát giao thông (281; "CSGT" 5 hit ở 73); công an
xã↔Công an cấp xã (34 — "công an xã" là cách gọi thường, văn bản dùng "cấp xã").

## 2. Kết quả BM25 (hạng gold trong top-50; gold = chunk đúng Điều/Khoản/Điểm + phương tiện)

| Cặp | Đời thường | Theo luật | Chênh | Nguyên nhân chính |
|---|---|---|---|---|
| P01 mũ BH xe máy | 2 | 1 | -1 | giao nhau tốt |
| P02 vượt đèn đỏ | >50 | 7 | — | "vượt đèn đỏ" 0 hit (cả hai); luật thắng nhờ "hiệu lệnh…đèn tín hiệu" |
| P03 nồng độ cồn ô tô | >50 | 2 | — | thiếu "80 miligam" + "xe máy" nhiễu |
| P04 quá tốc độ | 3 | 1 | -2 | giao nhau tốt |
| P05 ngược chiều | 2 | 2 | 0 | cụm trùng |
| P06 dừng đỗ | 5 | 2 | -3 | "sai quy định" thừa |
| P07 điện thoại | 2 | 1 | -1 | giao nhau tốt |
| P08 chở quá người | >50 | 6 | — | **sai phương tiện**: top là Đ20 xe khách, gold Đ32 chủ phương tiện hạng 6 |
| P09 phạt nguội | >50 | 9 | — | "phạt nguội" 0 hit (cả hai); luật cũng chỉ hạng 9 (câu dài loãng) |
| P10 tước bằng rượu | 3 | 16 | +13 | **đời thường thắng**: "tước/bằng/lái" idf cao, luật dài loãng |
| P11 giữ xe | >50 | >50 | 0 | gold `#tail` ngắn + "giữ" không trong luật ("tạm giữ") |
| P12 trừ điểm đèn đỏ | 2 | 18 | +16 | đời thường thắng (lý do như P10) |
| P13 lạng lách | 3 | 1 | -2 | cụm trùng |
| P14 CSGT | >50 | 4 | — | "CSGT" 5 hit nhưng gold 73-Đ30.K1 không chứa; luật thắng |
| P15 cấp lại GPLX | 4 | 5 | +1 | cả hai trúng (gold 12-Đ20) |
| P16 xe tải quá tải | 11 | 5 | -6 | "xe tải" 0 hit trong luật |
| P17 xe đạp điện | 23 | 1 | -22 | luật không có khái niệm xe đạp điện |
| P18 hạng bằng 150cc | >50 | >50 | 0 | cả hai trượt (gold Đ3 giải thích từ ngữ — truy vấn hạng xe không khớp) |
| P19 quay đầu trên cầu | 1 | 1 | 0 | cụm trùng |
| P20 còi khu dân cư | 6 | 2 | -4 | giao nhau ("sử dụng còi", "đông dân cư") |
| P21 đăng kiểm | 13 | >50 | — | **ngược**: "đăng kiểm" (30 hit) thắng "kiểm định" trong câu luật dài |
| P22 cà vẹt | 43 | 1 | -42 | "cà vẹt" 0 hit |
| P23 gương chiếu hậu | 1 | 1 | 0 | cụm trùng (sau khi sửa gold Đ14.K1) |
| P24 nóc xe | 2 | 1 | -1 | giao nhau ("nóc xe", "đu bám") |
| P25 đường cấm | 7 | 2 | -5 | luật thắng (cụm dài nguyên văn) |

Đời thường top-5: 13/25; theo luật top-5: 14/25 (3 cả hai >50: P11, P18 và P23-trước-sửa).

## 3. Phân tích nguyên nhân (tỷ lệ trên 25 cặp)

1. **Từ vựng không giao nhau (9/25 = 36%)**: P02 (vượt đèn đỏ), P09 (phạt nguội),
   P11 (giữ xe), P14 (CSGT), P16 (xe tải), P17 (xe đạp điện), P22 (cà vẹt),
   P03/P08 một phần. Triệu chứng: 0 hit cụm đời thường trong corpus. Đây là
   khoảng cách lớn nhất — BM25 không thể bắc qua ("phạt nguội", "cà vẹt", "xe tải",
   "xe đạp điện" đều 0 hit).
2. **Tokenizer/từ ghép (4/25 = 16%, nhưng bigram đã che phần lớn)**: "giấy phép lái
   xe" → 4 unigram + bigram `giấy phép/_phép lái/_lái xe` (đã kiểm `BM25._terms`).
   Bigram CHE ĐƯỢC từ ghép 2 âm tiết kề nhau ("lái xe", "nồng độ", "tạm giữ"), nhưng
   KHÔNG che được: (a) cụm 3–4 âm tiết không kề bigram đủ ("tước quyền sử dụng" cần
   3 bigram rời; P10/P12 đời thường thắng chính vì bigram ngắn idf cao hơn);
   (b) từ Hán Việt 1 âm tiết đa nghĩa ("đình chỉ", "thu hồi", "tạm giữ" — "giữ" của
   người dùng không khớp "tạm_giữ" vì tokenizer không nối tiền tố Hán Việt).
   Ví dụ trước/sau: query "tước bằng lái" (tokens tước/bằng/lái) trúng Đ6.K15 hạng 3
   nhờ unigram "tước" idf cao; query luật dài 20 token hạng 16 vì loãng + "quyền_sử"
   không có bigram tương ứng.
3. **Thứ hạng sai phương tiện (3/25 = 12%)**: P08 (Đ20 xe khách vs Đ32 chủ phương
   tiện), P03 (nhiễu xe máy khi hỏi ô tô), P18 (hạng xe). Cùng họ với ADR-0013
   (gold cùng nhánh) — BM25 không phân biệt được khi cụm hành vi giống nhau.
4. **Ngược đời (3/25)**: P10, P12, P21 — câu đời thường NGẮN, từ idf cao nên thắng
   câu luật dài. Cảnh báo: viết lại truy vấn theo chữ luật (dài) có thể LÀM TỆ HƠN
   BM25 — chuẩn hoá truy vấn phải ngắn gọn, không diễn giải dài.

## 4. Giới hạn + chữ KHÔNG chắc nghĩa

- KHÔNG phải đánh giá retrieval cuối: không tập gold (gold do tôi tự đặt theo
  nguồn, có 3 ca đặt sai đã sửa: P02/P20/P23), chưa embedding, chưa S1/S3, chưa áp
  trạng thái (P24 gold Đ6.K5.Đp là chữ MỚI sau 238 — BM25 vẫn trúng vì text đã gồm).
- "xe đạp điện": luật không định nghĩa trong 16 VB (chỉ "xe đạp máy, xe thô sơ") —
  không rõ thuộc hạng nào, KHÔNG đoán; cần hỏi chủ dự án hoặc tra QCVN.
- "cà vẹt": tiếng lóng, không tra được nguồn chính thống — ghi nhận, không đồng nghĩa.
- "phạt nguội": báo chí dùng, luật dùng "xử lý vi phạm qua phương tiện/thiết bị kỹ
  thuật nghiệp vụ" — nguồn thuvienphapluat.vn, cần đối chiếu Điều 24 73/2024 trước
  khi chốt đồng nghĩa.
