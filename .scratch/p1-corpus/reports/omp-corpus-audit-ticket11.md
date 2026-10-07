# Soát độc lập corpus HTML ticket 11 (omp, QA chỉ-đọc, 2026-10-07)

Dữ liệu: `docs/corpus/artifacts/provisions.jsonl` + `documents.jsonl` (CHỈ ĐỌC —
không chạy lệnh dựng vì pi đang dựng lại trong cùng working tree), bản xem
`artifacts/corpus/*.md` (gitignore), nguồn `docs/corpus/sources/*.vbpl.html`
(+ `41-VBHN-BCA.bocongan.html`). Không PDF, không embedding, không sửa repo.

Ghi nhận về bài học chấm 37/2026 của tôi ở ticket 16: đúng là tôi đã chấm theo
văn bản đích do phép trích gán sẵn (79) mà không kiểm tiêu đề Chương — tiêu đề
Chương II/III của 37 nêu rõ 82/2024 và 02/2018. Lượt này đã kiểm cả văn bản đích
lẫn địa chỉ ở mọi chỗ (§4 phát hiện mới từ chính bài học này).

## 1. Bảng tổng hợp theo văn bản (16 VB `index=true`)

| Văn bản | Điều (corpus/nguồn) | Chương/Mục | chapter_title | Bất thường | Mức |
|---|---|---|---|---|---|
| 168/2024 | 55/55 (nguồn đếm 54 do "Điều&nbsp;2." — không phải lỗi) | I–IV, Mục 1–5/1–3 | đủ, thật | 0 | — |
| 238/2026 | 21/21 | I–II | đủ, thật | 0 | — |
| 236/2026 | 19/19 | — (NĐ sửa đổi, không chia chương) | — | Nơi nhận + chữ ký mẫu biểu ở `annex` (§2.1) | nhẹ |
| 184/2025 (lọc) | 1/28 (giữ Điều 27, đúng manifest) | — | — | 0 | — |
| 151/2024 | 39/39 | I–VII | đủ, thật | 0 | — |
| 336/2025 | 28/28 | I–IV (dính chữ "Chương INHỮNG…", §2.2) | thật, do nguồn dán liền (§24 MEMORY) | khối ký "TM. CHÍNH PHỦ…Trần Hồng Hà" ở `annex` (§2.1) | nhẹ |
| 94/2026 | 43/43 | I–V | đủ, thật | 0 | — |
| 41/VBHN-BCA | 40/40 (nguồn LO không có dòng "Điều N." sạch để đếm độc lập — cấu trúc bảng) | I–IV, Mục 1–8 | đủ, thật | Điều 31 đã SỬA ĐÚNG (Khoản1 + a–đ có parent đúng, §2.3); footnote 28/28 đúng (§5) | — (đã sửa) |
| 12/2025 | 39/39 | I–VII (V, VI in hoa — đúng nguồn) | thật | Điều 3 NHẢY 3→5 (đúng nguồn, §2.4) | — (nguồn) |
| 24/2026 (lọc Ch.III) | 2/29 (Điều 8, 9, đúng manifest) | CHƯƠNG III | thật | 0 | — |
| 13/2025 (lọc) | 3/14 (Điều 6, 10, 11 — Điều 12 đâu? §3.1) | — | — | **Điều 12 (79/2024) vắng mặt: corpus ghi giữ 4/14 Điều 6,10,11,12 nhưng chỉ còn 3 article** | **cần pi giải thích** |
| 37/2026 (lọc) | 2/8 (Điều 1, 2 Chương I — đúng; còn lại là Chương II→82/2024, III→02/2018, IV hiệu lực) | Chương I | thật | **Tiêu đề Chương I trong corpus CẮT MẤT "SỬA ĐỔI, BỔ SUNG" (§3.2)**; Chương II/III/IV bị lọc (đúng luật nhưng mất ngữ cảnh đích 82/2024, 02/2018) | nhẹ–trung bình |
| 105/2026 | 7/7 | — (không chương) | — | preamble chẻ 12 dòng + mất "CỘNG HÒA…" (đúng nguồn có, §2.5) | nhẹ |
| 65/2024 | 11/11 | I–III | đủ, thật | 0 | — |
| 72/2024 | 29/29 | I–III, Mục 1–4 | đủ, thật | khối ký "BỘ TRƯỞNG (Đã ký)…Lương Tam Quang" ở `annex` (§2.1) | nhẹ |
| 73/2024 | 33/33 | I–V, Mục đúng | đủ, thật | 0 | — |

Kiểm chung 16 VB: Khoản trong Điều tăng dần, không trùng; Điểm a,b,c… (đ sau d)
đúng thứ tự — **0 ca sai**; **0 parent treo**; **0 node clause/item/article id=None**;
**0 footer vbpl** ("CƠ SỞ DỮ LIỆU…", CSS `.anticon`… không lọt vào preamble);
không có ca "N.Câu" thiếu dấu cách cùng họ 41-Điều31 (đã grep toàn corpus).

## 2. Bất thường đã xác minh (có bằng chứng nguồn)

### 2.1. Khối ký/Nơi nhận còn trong `annex` — nhẹ (đã pi báo, tôi xác nhận + bổ sung vị trí)
- 336: `annex` no-id "TM. CHÍNH PHỦKT. THỦ TƯỚNGPHÓ THỦ TƯỚNG(đã ký)Trần Hồng Hà".
- 72/2024: `annex` no-id "BỘ TRƯỞNG (Đã ký) Đại tướng Lương Tam Quang".
- 236: `annex` "Nơi nhận:- Ban Bí thư…" đứng TRƯỚC Phụ lục I (giữa văn bản) + 4
  "Nơi nhận:" trong mẫu biểu 02b/02d/04a/04b (cuối mẫu — hợp lệ nhưng chunker bỏ
  `annex` nên không index; đúng ý đồ).
 chunker bỏ `annex` nên không vào index — hệ quả retrieval thấp; vẫn nên mở rộng
 luật ký như pi đề xuất (ticket 05/17).

### 2.2. Tiêu đề Chương/Mục dán liền — đúng nguồn, parser giữ nguyên (nhẹ, theo §24 MEMORY)
- 336: "Chương INHỮNG QUY ĐỊNH CHUNG", "Chương IIITHẨM QUYỀN…", "Chương IVĐIỀU KHOẢN…",
  "Mục 1 VI PHẠM…", "Mục 3 VI PHẠM…" — nguồn vbpl dán liền, corpus giữ nguyên cả
  `address`/`chapter`. Không sửa (ADR-0017: không sửa chữ pháp lý).

### 2.3. 41/VBHN-BCA Điều 31 — pi ĐÃ SỬA ĐÚNG (xác nhận độc lập)
Corpus hiện tại: `Điều31.Khoản1` ("1. Các trường hợp đóng lại số máy…") với 5 Điểm
a–đ parent đúng, Khoản2–4 đầy đủ. Ca "1.Các" thiếu dấu cách đã được xử lý (errata) —
không còn di chứng; grep toàn 16 VB không thấy ca cùng họ.

### 2.4. 12/2025 Điều 3 nhảy Khoản 3→5 — ĐÚNG NGUỒN (không phải lỗi)
HTML nguồn: "1. Số phôi… 2. GPLX điện tử 3. Hồ sơ điện tử… 5. GPLX quốc tế…" (không có
khoản 4). Corpus giữ nguyên. Ghi nhận để ticket 14/15 không "sửa" thành liên tục.

### 2.5. 105 preamble chẻ dòng + thiếu "CỘNG HÒA XÃ HỘI…" — nhẹ
Corpus 12 preamble, dòng đầu là "Số: 105/2026/TT-BCA" (thiếu "CỘNG HÒA XÃ HỘI CHỦ
NGHĨA VIỆT NAM / Độc lập - Tự do - Hạnh phúc" có ở nguồn), tiêu đề chẻ 7 dòng
("Sửa đổi… / ngày 12 tháng… / kiểm tra… / đường bộ…"). Đủ chữ để đọc, nhưng
`document_meta` lấy title từ nguồn khác nên không ảnh hưởng metadata. Mức nhẹ.

## 3. Phát hiện mới (chưa có trong Comments của pi)

### 3.1. 13/2025: Điều 12 (sửa 79/2024) VẮNG MẶT — cần pi giải thích (trung bình)
`documents.jsonl`: 13/2025 `articles_total=14, articles_kept=4`? (cần đối chiếu:
manifest "Bộ lọc" ghi giữ Điều 6, 10, 11, 12); nhưng `provisions.jsonl` chỉ có
**3 article**: Điều 6, Điều 10, Điều 11 — **không có Điều 12**. `cleaning_log`
cần kiểm: Điều 12 bị `filter` (vì sao? Điều 12 sửa 79/2024 — trong corpus, phải giữ)
hay bị rớt ở parser? Đây là Điều sửa 79/2024 — đơn vị 15 (41/VBHN-BCA) cần nó cho
truy xuất nguồn. Yêu cầu: pi cho biết Điều 12 của 13/2025 ở đâu (log filter hay lỗi parse).

### 3.2. 37/2026: tiêu đề Chương I bị CẮT MẤT "SỬA ĐỔI, BỔ SUNG" — nhẹ (nhưng đúng bài học ticket 16)
Corpus: chapter_title Chương I = "SỬA ĐỔI, BỔ SUNG MỘT SỐ ĐIỀU CỦA THÔNG TƯ SỐ
79/2024…" — nguồn HTML: "Chương I / SỬA ĐỔI, BỔ SUNG / MỘT SỐ ĐIỀU CỦA / THÔNG TƯ
SỐ 79/2024…". Hai dòng "SỬA ĐỔI, BỔ SUNG" + "MỘT SỐ ĐIỀU CỦA" bị coi là tiêu đề
chương trùng/gộp? Kết quả vẫn đọc được đích 79/2024, nhưng chương II (82/2024) và
III (02/2018) bị lọc bỏ nên corpus 37/2026 mất hẳn ngữ cảnh "ba Chương sửa ba
Thông tư" — chính cái bẫy tôi đã sập ở ticket 16. Đề xuất: `documents.jsonl`/log
giữ lại tiêu đề đầy đủ 4 Chương (kể cả Chương bị lọc) để người chấm sau không phải
mở HTML nguồn mới biết đích.

### 3.3. Quan hệ registry 37→82/2024 đã khai đúng (ghi nhận tốt)
`units.toml` đã có `amend 37/2026→82/2024` (note "Chương II; 82/2024 ngoài phạm vi
index v1") và 82/2024 `loaded=false, index=false` — quyết định lọc của pi có cơ sở
registry. Chỉ thiếu 02/2018 (Chương III) trong registry? (tôi chỉ grep thấy 82/2024;
pi kiểm lại quan hệ 37→02/2018).

## 4. Đọc bằng mắt (đã đọc thật, đối chiếu HTML nguồn từng đoạn)

- **168 Điều 6 toàn bộ (16 Khoản, ~90 Điểm) + Điều 7 Khoản1–2**: cấu trúc, parent,
  text khớp nguồn; thứ tự Điểm đúng (kể cả K3 e→g→h không có f — đúng nguồn);
  mức phạt tăng dần 400k→70tr khớp; tham chiếu chéo trong Điểm (K10.Đb liệt kê
  điểm/khoản) nguyên văn. Không phát hiện lệch.
- **168 Điều 7**: đã đọc K1–K2 (K1 thiếu điểm c — đối chiếu nguồn? xem §6 hạn chế).
- **238 Điều 7** (4 Khoản) **+ Điều 19 toàn bộ (17 Khoản)**: khớp nguồn từng chỉ thị;
  K8 hai cụm mới, K12/K16 "Bỏ cụm từ" (đúng loại `thay_the` theo quy ước đã duyệt).
- **41/VBHN Điều 15** (ngắn nhất, 2 Khoản) **+ Điều 33** (dài nhất, 19 node con):
  khớp nguồn; các đoạn không đánh số ("Riêng đối với xe…", "Trường hợp xe chưa
  đăng ký…") gắn `content` no-id parent đúng Khoản chứa nó (ADR-0017) — đọc đúng
  ngữ cảnh, không tách sai.
- **37/2026 + 105/2026 toàn bộ**: khớp nguồn (trừ §2.5, §3.2 nhẹ). 105-Điều6.K6
  hiệu lực 01/07/2027 vs K1 01/07/2026 — giữ nguyên, đúng nguồn (chuyển tiếp).
- **5 Điều**: 151-Điều18 (8 Khoản, đúng), 236-Điều16 (6 Khoản, 4 Điểm a–d, đúng),
  12/2025-Điều3 (nhảy số đúng nguồn), 94-Điều1 + 65-Điều4 (lời dẫn `content` + Khoản,
  đúng).
- Thuật ngữ: không có từ Hán Việt/pháp lý nào phải tra thêm (tước/thu hồi/tạm giữ/
  tịch thu xuất hiện đúng ngữ cảnh xử phạt, không nhầm động từ sửa đổi).

## 5. Footnote 41/VBHN-BCA: 28/28 gắn đúng (đối chiếu từng anchor `sdfootnoteNanc` trong nguồn)

26 footnote gắn đúng Điều/Khoản/Điểm chứa anchor (FN2→Đ3.K6 … FN28→Đ40.K2);
FN1 (tổng chú thích 13/2025) parent None trước Chương I — đúng; FN27 (Điều 14 của
13/2025) parent None trước Điều 38 (Chương IV) — đúng (pi đã nêu "một footnote gắn
vào Chương IV"). FN6 anchor ở "3. (được bãi bỏ)" — parent corpus Đ4.K3 (khoản đã
bãi bỏ) đúng. Nội dung FN15/16 khớp errata "công ích" (manifest lưu ý 9).

## 6. Phương pháp tái lập + những gì CHƯA đọc

- Script chỉ-đọc trên `provisions.jsonl`/`documents.jsonl` (không qua parser repo,
  không chạy build): dãy Điều (regex `Điều\s*(\d+)`), đếm dòng "Điều N." thô từ HTML
  (`re.sub(<[^>]+>)` + `^Điều\s+\d+` — lưu ý `&nbsp;` như 168-Điều2), thứ tự Khoản/Điểm
  (regex đầu text, bảng chữ cái gồm đ), Chương/Mục + chapter_title, annex/content lạc
  chỗ (regex Nơi nhận/TM./Đã ký), parent treo, id None, footnote↔anchor.
- Chưa đọc mắt: toàn bộ Điều 7 (K3+), các Điều 168 còn lại, 151-Điều27, 236-Phụ lục
  I–IV (227 node annex — chỉ quét regex, không đọc nội dung từng mẫu), 94/12/72/73
  ngoài các Điều mẫu. 41 nguồn LO là HTML bảng nên đếm Điều độc lập không áp dụng
  (ghi rõ để không ai dùng số 0/16 của script thô làm bằng chứng thiếu Điều).

## 7. Khuyến nghị (mức + người xử lý)

1. **13/2025 Điều 12 ở đâu?** (trung bình, pi trả lời) — §3.1.
2. Giữ tiêu đề Chương bị lọc vào log/documents để lần sau biết đích (nhẹ, pi; §3.2);
   kiểm quan hệ 37→02/2018 còn thiếu trong registry (pi).
3. Mở rộng luật khối ký/annex như pi đề xuất (nhẹ, ticket 05/17) — §2.1.
4. Không "sửa" các chỗ đúng nguồn: 336 dán liền, 12/2025 nhảy số, 105 chẻ preamble
   (trừ khi có errata đối chiếu).
