# 03: Kiểm mẫu giả định "bản hợp nhất đã gồm nội dung sửa đổi" (nghiên cứu)

**What to build:** Bước Hiệu lực (S3a, ticket 14) dựa trên một giả định chưa đối chiếu từng chữ: với chunk `bi_sua_doi` mà nội dung sửa đổi (`via`) **đã nằm trong chính bản hợp nhất** chứa nó (209 chunk, nhóm "G1" trong spec), chữ của bản hợp nhất đã là chữ sau sửa đổi, nên Bằng chứng chỉ cần một Ghi chú hiệu lực, không cần thêm chunk. (209 chunk còn lại, nhóm "G2", có văn bản sửa đổi riêng nằm trong index và được xử lý khác.) Ticket này đối chiếu giả định với dữ liệu thật và kết luận có phải chỉnh quy tắc S3a hay không. **Không sửa code truy hồi.**

Rủi ro cần soi riêng: sửa đổi có hiệu lực **sau** ngày của bản hợp nhất (khoảng 6 dòng hiệu lực 2027–2029 ở Bản corpus chốt, trạng thái vẫn "còn hiệu lực"), và sửa đổi một phần mà chunk mang cả phần cũ lẫn phần mới.

**Đọc trước:** [spec](../spec.md) (mục Hiệu lực và Ghi chú hiệu lực; Rủi ro số 1), ADR-0002, ADR-0018, `CONTEXT.md` (Provision sửa đổi, Trạng thái hiệu lực).

**Chạy trên:** Ubuntu (đọc dữ liệu, không nặng). Nếu dùng subagent từ Claude Code thì chỉ `haiku` với `effort: high` (CLAUDE.md).

**Blocked by:** None (can start immediately).

**Status:** done (08/10/2026; còn việc của chủ dự án: xem ca lệch thật và quyết mục 2 ở kết luận)

- [x] Tái hiện phân nhóm 418 chunk `bi_sua_doi` thành 209 (có văn bản sửa đổi riêng trong index) + 209 (`via` nằm trong bản hợp nhất) từ dữ liệu của Bản corpus chốt; nếu số khác thì ghi số thật và nguyên nhân trước khi làm tiếp.
- [x] Quét tự động toàn bộ nhóm "`via` trong bản hợp nhất": tỉ lệ chunk mà con số pháp lý và cụm then chốt của nội dung sửa đổi có mặt trong chữ chunk; liệt kê mọi ca không khớp.
- [x] Đọc tay một mẫu có seed (≥ 30 chunk, phủ nhiều bản hợp nhất khác nhau) cộng **mọi** ca lệch của bước quét; mỗi ca ghi chunk ID, nội dung sửa đổi, đoạn chữ hợp nhất tương ứng, phán quyết (đã phản ánh / chưa / không xác định được).
- [x] Nhóm sửa đổi có hiệu lực sau ngày bản hợp nhất được tách ra báo riêng.
- [x] Kết luận trong `## Comments`: giả định đúng đến mức nào; quy tắc S3a "chỉ Ghi chú" giữ nguyên hay cần coi một số ca như nhóm G2. Nếu đề xuất đổi quy tắc thì ghi đề xuất sửa spec/ADR, **không tự sửa**; chủ dự án xem các ca lệch.
- [x] Kiến trúc sư kiểm độc lập ít nhất 5 ca của mẫu trước khi nhận kết luận (không tin báo cáo của subagent).

## Comments

### Kết quả kiểm giả định (haiku, 2026-10-08)

**Phạm vi và nguồn.** Dựng lại chunk bằng code của repo (`chunker.chunk_document` + `ChunkIndex.build(rows=...)`): 3.199 chunk thô → 3.190 chunk giữ lại, 418 `bi_sua_doi`, khớp đúng từng id/`via`/`status`/text với `docs/corpus/artifacts/chunks.jsonl` (kiểm 0 chênh). Lưu ý: `scripts/eval_retrieval.py` đổi lúc đang làm (15:51–15:52), nên `load_chunks` được chép lại trong script riêng. Chỉ chạy script nhẹ (đọc jsonl, không pytest, không PDF, không nhúng).

**1. Phân nhóm (bước A): tái hiện đúng 209/209.**
- G1 = `bi_sua_doi` mà mọi `via` nằm ở văn bản `index=false`: **209** chunk (VBHN 58/VBHN-BXD 141; 29/VBHN-BXD 36; 41/VBHN-BCA 12; 27/VBHN-BXD 18; 74/2026/VBHN-TT-BXD 2).
- G2 = có ít nhất một `via` ở văn bản `index=true`: **209** (208 thuần + 1 ca hỗn hợp `41/VBHN-BCA@2025-09-11:Điều3.Khoản6`, `via` = 37/2026 (index) + 51/2025 (không index) + 62/2026 (index); theo quy tắc "có index" nên tính G2).
- Chốt: 209 + 209 = 418, khớp con số ticket.

**2. Quét tự động G1 (bước B)** — `scan.py`, so số pháp lý (có chuẩn hoá số 0 đứng đầu và dấu nhóm nghìn), cặp "thay thế cụm từ A bằng B", và độ phủ 8-gram của chữ sửa đổi (chỉ thị "Sửa đổi… như sau:" bỏ, chú thích/footnote bỏ):

| Kết quả tự động (scan.py) | Số chunk | Tỉ lệ |
|---|---|---|
| khớp (độ phủ ≥0,5 hoặc đủ cặp thay thế) | 138 | 66,0% |
| lệch (thiếu số hoặc cụm, hoặc độ phủ <0,5) | 24 | 11,5% |
| không có chữ sửa đổi để so (chỉ chỉ thị + chú thích/phụ lục) | 47 | 22,5% |

Phân lớp theo mục đoạn (`scan2.py`, so từng đoạn sửa đổi với chunk, 8-gram ≥0,8 coi là khớp đoạn): khớp đoạn 113; khớp cụm thay thế 32; lệch số/cụm ở cấp via 1; chữ bảng khác định dạng 3; không so được 60 (47 + 13 đoạn quá ngắn <8 từ-gram). Tổng 209.

**Ca lệch tự động (24) và phán quyết thủ công.** Chữ "lệch" của scan.py thường do so ở cấp `via` (toàn bộ Điều/Khoản sửa) với chunk chỉ là một điểm/khoản con.
- *Liên kết thô, chunk không bị sửa (7):* `41/VBHN-BCA@2025-09-11:Điều3.Khoản1`, `…Khoản2`, `…Khoản3`, `…Khoản4`, `…Khoản5`, `…Khoản7`, `…Khoản10`. Nguồn `51/2025/TT-BCA:Điều1.Khoản1` ("Sửa đổi, bổ sung một số khoản của Điều 3 như sau:") chỉ có điểm a (khoản 8) và điểm b (khoản 9) làm nội dung (`relations.jsonl`: thay đổi nhắm `…Điều3.Khoản8`, `…Điều3.Khoản9`). Quan hệ `sua_doi` của chính `51…Điều1.Khoản1` trỏ tới cấp **Điều 3**, nên `bi_sua_doi` lan xuống mọi khoản. Phán quyết: **không liên quan — cờ sai** (không phải lệch chữ).
- *Đúng theo mục, lệch do so cả Điều/Khoản (16):* `41/VBHN-BCA@2025-09-11:Điều3.Khoản9` (đoạn khoản 9 khớp độ phủ 1,0; cờ lệch do so cả khoản 8+9); `58/…#p1:Điều12.Khoản5.Điểma`, `…Điểmb`, `…Điểmd` (số "20 ngày", "30 ngày" nằm ở `…Điểmc`, xác nhận bằng grep); `58/…Điều23.Khoản6.Điểma` (chữ khớp), `…Điểmb` ("02 ngày làm việc" khớp nguyên văn), `…Điểmc` (không có cụm "Sở" và số "01 ngày" nằm ở điểm a); `58/…Điều45.Khoản5.Điểma`, `…Điểmb`, `…Điểmc` (cụm "Sở Xây dựng" đã bị 218/2026 Điều 20 K4 viết toàn văn ghi đè, nên chỉ thị thay thế thành no-op; chữ điểm c dùng "cơ quan"), `…Điểmd` ("01 ngày" nằm ở điểm c); `58/…Điều73.Khoản2` (chữ khớp nguyên văn 218/2026 Điều 35; cặp "Bộ GTVT→Bộ XD" của Điều 38 K1 không có trong khoản này); `58/…Điều12.Khoản8` (xem dưới: bãi bỏ); bảng: `27/VBHN-BXD@2026-06-12:Điều5.Khoản1` (33/33 số khớp), `…Điều6.Khoản1` (65/65), `…Điều7.Khoản1.Điểmc` (72/72). Phán quyết: **đã phản ánh**.
- *Lệch thật (1):* `29/VBHN-BXD@2026-06-12:Điều38.Khoản6` (VBHN 29, 12/06/2026). Sửa đổi `72/2025/TT-BXD:Điều1.Khoản4` (toàn văn): "a) Trong thời hạn **03 ngày làm việc**, kể từ ngày nhận đủ hồ sơ đúng quy định, Sở Xây dựng tổ chức kiểm tra…". Chunk: "a) Trong thời hạn **02 (hai) ngày làm việc**, kể từ ngày nhận đủ hồ sơ đúng quy định, Sở Xây dựng tổ chức kiểm tra các tiêu chí phân loại bến xe theo Quy chuẩn kỹ thuật quốc gia…". Không có sửa đổi thứ hai nào trong `relations.jsonl` cho khoản này (hai quan hệ đều là 72/2025). Phán quyết: **không xác định được** (chữ VBHN khác chữ sửa đổi trong corpus; cần đối chiếu PDF gốc).

**Kiểm cặp thay thế ở cấp đích (`pairs_rel.py`, dùng quan hệ `thay_the`/`sua_doi` có target trong chunk).** 59 cặp trên 52 chunk G1. Chữ mới có trong thân chunk: 56/59. Chữ cũ còn lại trong **thân**: **0/59** (các cụm cũ còn xuất hiện đều nằm trong chú thích footnote dạng "Cụm từ “Sở Giao thông vận tải” được thay thế bởi cụm từ “Sở Xây dựng”…"). 3 ca không có chữ mới: `58/…Điều12.Khoản8`, `58/…Điều45.Khoản5.Điểmc`, `58/…Điều73.Khoản2`, đều đã giải thích ở trên.

**3. Mẫu đọc tay (seed 20261008, 30 chunk, `random.Random(20261008).sample` trên 209 id) + 1 chunk bổ sung ngoài seed để phủ VBHN 74/2026.** Mẫu có 23 chunk từ 58/VBHN, 4 từ 29, 2 từ 41, 1 từ 27: VBHN 74 không có trong seed nên thêm `74/2026/VBHN-TT-BXD@2026-09-15:Điều10.Khoản3`. Mọi ca lệch của bước B đã đưa vào mục 2 (không lặp lại ở đây).

| # | Chunk ID | Sửa đổi (via, trích ≤300 ký tự) | Chữ hợp nhất (trích ≤300 ký tự) | Phán quyết |
|---|---|---|---|---|
| 1 | `58/…#p1:Điều37.Khoản2` | 218/2026 Điều15 K1: "Sửa đổi khoản 2 như sau:" + "2. Thành phần hồ sơ… a) Bản chính… Mẫu số 03 Phụ lục VIII" | "a) Bản chính hoặc biểu mẫu điện tử… GMS hoặc sổ TAD theo Mẫu số 03 Phụ lục VIII…" | đã phản ánh |
| 2 | `41/VBHN-BCA@2025-09-11:Điều40` | 51/2025 Điều1 K5: "Bỏ cụm từ 'trực thuộc Trung ương' tại khoản 2 Điều 40…" | chunk không chứa "trực thuộc Trung ương" | đã phản ánh |
| 3 | `58/…#p1:Điều53.Khoản4` | 218/2026 Điều38 K3: "Thay thế cụm từ 'Sở Giao thông vận tải' bằng 'Sở Xây dựng' tại… khoản 4 Điều 53…" (liệt kê) | "a) Sở Xây dựng các tỉnh, thành phố trực thuộc trung ương cấp Giấy phép liên vận…" | đã phản ánh |
| 4 | `58/…#p1:Điều23.Khoản10` | 218/2026 Điều10 K5: "Sửa đổi điểm e khoản 10 như sau:" + "e) Thu hồi phù hiệu khi… báo cáo gửi Sở Xây dựng…" | chunk có nguyên văn điểm e | đã phản ánh |
| 5 | `58/…#p1:Điều22.Khoản1` | 218/2026 Điều38 K1: "Thay thế cụm từ 'Bộ Giao thông vận tải' bằng 'Bộ Xây dựng'…" | "…danh mục tuyến… của Bộ Xây dựng…" (cụm cũ chỉ ở chú thích) | đã phản ánh |
| 6 | `58/…#p1:Điều35.Khoản2` | 218/2026 Điều14 K1: "Sửa đổi, bổ sung khoản 2 như sau:" + "2. Thành phần hồ sơ: Bản chính… GMS theo Mẫu số 01 Phụ lục VIII" | khớp nguyên văn | đã phản ánh |
| 7 | `58/…#p1:Điều12.Khoản6` | 218/2026 Điều4 K2: "Sửa đổi, bổ sung khoản 6 như sau:" + "6. Hình thức tập huấn: trực tiếp hoặc trực tuyến." | "6. Hình thức tập huấn: trực tiếp hoặc trực tuyến." | đã phản ánh |
| 8 | `29/VBHN-BXD@2026-06-12:Điều12.Khoản5` | 72/2025 Điều2 K3: "Thay thế cụm từ 'Sở Giao thông vận tải'…khoản 3, 4, 5 Điều 12…" (liệt kê, không có quan hệ đích) | "5. Trong thời gian xe được bố trí tăng cường, Sở Xây dựng đầu tuyến chủ trì…" | đã phản ánh (theo liệt kê) |
| 9 | `58/…#p1:Điều23.Khoản2` | 218/2026 Điều38 K3 (cặp Sở GTVT→Sở XD, quan hệ đích điểm b khoản 2 Điều 23) | "a) Tại một thời điểm…; b) …được Sở Xây dựng hai đầu tuyến cấp phù hiệu…" | đã phản ánh |
| 10 | `58/…#p1:Điều40.Khoản3` | 218/2026 Điều17 K2: "Sửa đổi, bổ sung khoản 3 như sau:" + "a) Bản chính… Mẫu số 02 Phụ lục IX" | khớp nguyên văn | đã phản ánh |
| 11 | `27/VBHN-BXD@2026-06-12:Điều31.Khoản2` | 17/2026 Điều13: "Sửa đổi, bổ sung khoản 2 của Điều 31" + "a) Đầu tư, bảo trì, nâng cấp Hệ thống thông tin…" | khớp | đã phản ánh |
| 12 | `29/VBHN-BXD@2026-06-12:Điều12.Khoản3` | 72/2025 Điều2 K3 (liệt kê khoản 3 Điều 12, không có quan hệ đích) | "3. Sở Xây dựng chủ trì, phối hợp… lập kế hoạch tăng cường phương tiện…" | đã phản ánh (theo liệt kê) |
| 13 | `58/…#p1:Điều23.Khoản5` | 218/2026 Điều10 K1: "Sửa đổi khoản 5 như sau:" + "a) Bản chính hoặc biểu mẫu điện tử của giấy đề nghị cấp phù hiệu… Phụ lục V" | khớp | đã phản ánh |
| 14 | `58/…#p1:Điều50.Khoản2` | 218/2026 Điều24 K1: "Sửa đổi, bổ sung khoản 2 như sau:" + "2. Thành phần hồ sơ… Mẫu số 13 Phụ lục X" | "a) Bản chính… Mẫu số 13 Phụ lục X…" | đã phản ánh |
| 15 | `58/…#p1:Điều20.Khoản2` | 218/2026 Điều7 K2: "Sửa đổi, bổ sung điểm a khoản 2 như sau:" + "a) Bản chính… Phụ lục I" | khớp | đã phản ánh |
| 16 | `58/…#p1:Điều69` | 218/2026 Điều38 K1 và K6 (cặp Bộ GTVT→Bộ XD; cặp Bộ LĐ-TBXH→Bộ Nội vụ tên Điều 69) | "1. Phối hợp với Bộ Xây dựng hướng dẫn thực hiện pháp luật lao động…" | đã phản ánh |
| 17 | `29/VBHN-BXD@2026-06-12:Điều37.Khoản1.Điểmi` | 72/2025 Điều2 K3 (liệt kê khoản 1 Điều 37) | "i) Báo cáo Sở Xây dựng địa phương…" (cụm cũ chỉ ở chú thích) | đã phản ánh (theo liệt kê) |
| 18 | `58/…#p1:Điều57.Khoản2` | 218/2026 Điều29 K1: "…khoản 2…" + "a) Bản chính… Mẫu số 01 Phụ lục XII" | khớp | đã phản ánh |
| 19 | `41/VBHN-BCA@2025-09-11:Điều3.Khoản9` | 51/2025 Điều1 K1 điểm b: "Sửa đổi, bổ sung khoản 9 Điều 3 như sau:" + "9. Tổ chức, cá nhân trong nước được lựa chọn đăng ký xe tại Phòng Cảnh sát giao thông hoặc Công an cấp xã…" | khớp (độ phủ 1,0) | đã phản ánh |
| 20 | `58/…#p1:Điều47.Khoản4` | 218/2026 Điều22 K3: "…" + "a) Tổ chức, đơn vị kinh doanh vận tải nộp 01 bộ hồ sơ…" | khớp | đã phản ánh |
| 21 | `58/…#p1:Điều45.Khoản5.Điểmb` | 218/2026 Điều20 K4 (toàn văn khoản 5) | khớp điểm b | đã phản ánh |
| 22 | `58/…#p1:Điều23.Khoản6.Điểmb` | 218/2026 Điều10 K2 (toàn văn khoản 6): "b) Trong thời hạn 02 ngày làm việc…" | "b) Trong thời hạn 02 ngày làm việc, kể từ khi nhận hồ sơ…" | đã phản ánh |
| 23 | `58/…#p1:Điều23.Khoản9` | 218/2026 Điều10 K4 + cặp Sở GTVT→Sở XD (Điều 38 K3, có quan hệ đích khoản 9) | "a) Quản lý, tổ chức thực hiện việc cấp, cấp lại các loại phù hiệu…" | đã phản ánh |
| 24 | `58/…#p1:Điều35.Khoản4` | 218/2026 Điều14 K3 + "a) Đơn vị kinh doanh vận tải nộp 01 bộ hồ sơ đề nghị cấp, cấp lại Giấy phép vận tải đường bộ quốc tế GMS…" | khớp | đã phản ánh |
| 25 | `58/…#p1:Điều56.Khoản2` | 218/2026 Điều28 K1: "2. Thành phần hồ sơ đăng ký khai thác tuyến… Mẫu số 08 Phụ lục XI" | "a) Bản chính hoặc biểu mẫu điện tử văn bản đề nghị đăng ký khai thác tuyến… Mẫu số 08 Phụ lục XI…" | đã phản ánh |
| 26 | `58/…#p1:Điều6.Khoản7` | 218/2026 Điều38 K3 (cặp Sở GTVT→Sở XD, quan hệ đích khoản 7 Điều 6) | "7. Đơn vị kinh doanh vận tải hành khách bằng xe taxi phải thông báo đến Sở Xây dựng…" | đã phản ánh |
| 27 | `58/…#p1:Điều22.Khoản4#tail` | 218/2026 Điều38 K3 (quan hệ đích khoản 4 Điều 22) | "Trường hợp có nhiều hồ sơ cùng đăng ký trùng tuyến… Sở Xây dựng xử lý hồ sơ…" | đã phản ánh |
| 28 | `58/…#p1:Điều12.Khoản7` | 218/2026 Điều4 K3 (toàn văn khoản 7) | "a) Việc tổ chức kiểm tra… Người dự tập huấn phải bảo đảm…" | đã phản ánh |
| 29 | `58/…#p1:Điều64.Khoản8` | 218/2026 Điều34 K2: "2. Bổ sung khoản 8 vào Điều 64 như sau:" + "8. Kết nối, chia sẻ dữ liệu hoạt động vận tải đường bộ tới Bộ Công an để phối hợp quản lý." | khớp nguyên văn | đã phản ánh |
| 30 | `29/VBHN-BXD@2026-06-12:Điều46.Khoản2` | 72/2025 Điều2 K1 ("Thay thế cụm từ 'Bộ Giao thông vận tải'… điểm c, điểm d khoản 2 Điều 46…") + K3 | chunk gồm điểm a, b, c; cụm cũ không có trong chữ; "Bộ Xây dựng" không có trong chunk; điểm d không thấy trong chunk | **không xác định được** |
| 31 (thêm) | `74/2026/VBHN-TT-BXD@2026-09-15:Điều10.Khoản3` | 09/2025 Điều26 K1: "3. Cơ quan có thẩm quyền quyết định đặt biển báo…" | khớp dòng khoản 3 | đã phản ánh |

Tổng mẫu: 29 đã phản ánh, 1 không xác định được, 0 chưa phản ánh (trong 31 ca đọc tay, gồm 30 ca seed và 1 ca thêm).

**4. Hiệu lực sau ngày bản hợp nhất (bước D).**
- *D1: sửa đổi có hiệu lực SAU ngày VBHN nhưng TRƯỚC hôm nay (08/10/2026).* Theo `documents.jsonl`: `58/VBHN-BXD@2026-07-02` (issued 02/07/2026) hợp nhất `218/2026/NĐ-CP` (effective 10/08/2026; 218 Điều39 K1 "có hiệu lực thi hành từ ngày 10 tháng 8 năm 2026"). **Toàn bộ 141 chunk bi_sua_doi của VBHN 58 đều đến từ 218**, hiện đã có hiệu lực. `27/VBHN-BXD@2026-06-12` (issued 12/06/2026) hợp nhất `17/2026/TT-BXD` (effective 2026-07-01): 18 chunk G1. Các VBHN còn lại (29, 41, 74) có nguồn đã có hiệu lực trước ngày VBHN. Ý nghĩa: hôm nay chữ đã có hiệu lực, nên giả định đúng tại thời điểm truy vấn; không đúng với ngày VBHN.
- *D2: có hiệu lực 2027–2029 (text provision, tìm bằng regex "ngày … tháng … năm 202[7-9]").* Không có chunk G1 hay G2 nào có `via` trỏ tới các dòng sau (đã kiểm), nên chúng không bị gắn `bi_sua_doi`:
  - `236/2026/NĐ-CP:Điều18.Khoản2`, `…Khoản3` (từ 01/07/2027);
  - `105/2026/TT-BCA:Điều6.Khoản6` (từ 01/07/2027; sửa Điều 6 K1–3 Thông tư 65/2024 theo quan hệ `sua_doi 105/2026…Điều1 → 65/2024…Điều6`); `105/2026/TT-BCA:Điều6.Khoản3` (hạn đến 30/06/2027);
  - `238/2026/NĐ-CP:Điều18.Khoản4` (từ 01/01/2029); `238/2026/NĐ-CP` Điều 18 K3 (chú thích/nội dung, từ 01/01/2028);
  - `55/VBHN-VPQH@2026-03-23:Điều88.Khoản2a` (từ 01/01/2028 và 01/01/2029);
  - **`58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản11`** (status `con_hieu_luc`, text "11. Từ ngày 01 tháng 01 năm 2028, đơn vị kinh doanh vận tải hành khách theo hợp đồng phải thực hiện kết nối…"). Đây là ca rủi ro nhất: nội dung do `218/2026/NĐ-CP:Điều3.Khoản2` ("2. Bổ sung khoản 11 vào Điều 7 như sau:") thêm vào, nhưng chunk không có `via`, không có Ghi chú. Chunk nằm trong VBHN 58 nên nó không thuộc G1 của chỉ thị, và cũng không thuộc G2.
  - Thêm (mốc thời hạn, không phải ngày hiệu lực): `41/VBHN-BCA@2025-09-11:Điều39.Khoản7` và `79/2024/TT-BCA:Điều39.Khoản7` ("từ ngày 01 tháng 01 năm 2027 phải sử dụng…"); các mốc 2027 trong 94/2026 và 65/2026 VBHN.
  - Bảng ghi chú thủ công trong spec "khoảng 6 dòng" chưa có trong repo (`grep` không thấy). Danh sách trên là kết quả dò từ dữ liệu, không phải đối chiếu với bảng.

**5. Phát hiện bổ sung (ngoài câu hỏi giả định nhưng ảnh hưởng S3a).**
- *Bi_sua_doi lan theo cấp cha (over-propagation).* Chunk G1 có dòng provision cha `Điều` là `bi_sua_doi` vì liên kết cấp Điều: 41/VBHN Điều3 (7 khoản không bị sửa, xem mục 2) và 58/VBHN Điều64 (`218/2026 Điều34` chỉ bổ sung K7, K8; các khoản K1–K4, K6 của Điều 64 không đổi chữ — kiểm: không có cụm "Bộ Giao thông vận tải" trong thân chunk; chúng vẫn `bi_sua_doi` vì kế thừa từ cha, `status_inherited_from`). Số chunk có dòng provision không phải `bi_sua_doi` nhưng chunk bi_sua_doi: 62/209 G1 (`scan` đo bằng `D["pid"]` row status).
- *Chunk bãi bỏ còn lại dạng stub:* `58/…#p1:Điều12.Khoản8` = "8. (Được bãi bỏ)" vẫn trong index với `status=bi_sua_doi`, dù `218/2026 Điều38 K8` bãi bỏ khoản 8 Điều 12. Đề xuất để chủ dự án xem: stub "(Được bãi bỏ)" nên thành `bi_bai_bo` (hoặc bỏ khỏi index).
- *Liên kết không đầy đủ:* `relations.jsonl` có 1.059 quan hệ sửa đổi/thay thế/bổ sung/bãi bỏ ở cấp provision, 524 quan hệ có `target_id = None` (chưa phân giải). Đây là giới hạn thật của `via` (ngoài phạm vi kiểm, không sửa).
- *Footnote chứa phụ lục của văn bản khác:* dưới `51/2025/TT-BCA:Điều1.Khoản1.Điểma`, `…Điểmb` có chú thích mở đầu "PHỤ LỤC (Ban hành kèm theo Thông tư số 71/2025/TT-BXD…)"; cùng nội dung được gắn ở nhiều provision (không xác định được nguyên nhân).

**6. Kết luận.**
- *Giả định:* đúng ở mức chấp nhận được cho các chunk có chữ để đối chiếu. Trong 138 chunk khớp tự động (scan.py) và 16 ca lệch-tự-động đã xác minh đúng theo mục, chữ cũ không còn trong thân ở 59/59 cặp thay thế đích; chữ mới có ở 56/59 (3 ca no-op/bãi bỏ đã giải thích). Mẫu 31 ca: 29 đã phản ánh, 1 không xác định được, 0 chưa phản ánh. Chỉ 1 ca lệch thật (`29/VBHN-BXD@2026-06-12:Điều38.Khoản6`, "03" so với "02 (hai)" ngày). 60 chunk E (không có chữ để đối chiếu tự động) là phần chưa kiểm được tự động; trong mẫu có 7 ca E: 6 đã phản ánh, 1 không xác định được (`29/…Điều46.Khoản2`), không có ca chưa phản ánh.
- *Rủi ro thật không nằm ở "chữ chưa sửa" mà ở cờ `bi_sua_doi` quá rộng* (liên kết cấp cha, mục 5) và ở hiệu lực tương lai không được gắn (`58/…Điều7.Khoản11`, mục 4 D2).
- *Quy tắc S3a "chỉ Ghi chú" cho G1:* **giữ nguyên về chữ** (không cần thêm chunk). **Đề xuất (không sửa spec/ADR):** (a) ca liên kết chỉ ở cấp cha (22 chunk có `rel_own = False`; 7 chunk 41/VBHN Điều3 đã xác nhận là không bị sửa) nên coi như G2 hoặc bỏ cờ, không chỉ ghi chú; (b) chunk stub "(Được bãi bỏ)" nên chuyển `bi_bai_bo`; (c) thêm Ghi chú "có hiệu lực từ …" cho D2, trong đó có chunk G-type không liên kết `58/…Điều7.Khoản11`; (d) ca lệch thật `29/…Điều38.Khoản6` cần đọc PDF gốc trước khi kết luận.

**Ca để kiến trúc sư kiểm độc lập (ghi ID chính xác).**
1. `29/VBHN-BXD@2026-06-12:Điều38.Khoản6` (lệch thật: "02 (hai)" vs "03", 72/2025 Điều1 K4).
2. `41/VBHN-BCA@2025-09-11:Điều3.Khoản1` (liên kết cấp cha; nguồn `51/2025/TT-BCA:Điều1.Khoản1`).
3. `58/VBHN-BXD@2026-07-02#p1:Điều12.Khoản8` (stub "(Được bãi bỏ)").
4. `58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản11` (2028, không có `via`; nguồn `218/2026/NĐ-CP:Điều3.Khoản2`).
5. `58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản6.Điểmb` (khớp "02 ngày làm việc").
6. `58/VBHN-BXD@2026-07-02#p1:Điều64.Khoản8` (khớp nguyên văn; cùng VBHN, Điều 64 K1–K4, K6 là ca over-propagation).

**Script và dữ liệu đã dùng** (thư mục `/tmp/claude-1000/-home-intern-pttai4-coding-traffic-law-chatbot/3cf96d0b-c998-49fa-8b90-b2b4aa686544/scratchpad/t03/`): `common.py` (loader, nhóm G1/G2, bản sao `load_chunks`), `scan.py` (bước B; kết quả `scan_g1.jsonl`), `scan2.py` (phân lớp; `scan2.json`), `pairs_rel.py` (cặp thay thế ở đích; `pairs_rel.json`), `sample.py` (seed; `sample.json`), `view.py`/`show.py` (in ngữ cảnh đọc tay). Không sửa `src/`, `scripts/`, `tests/`, `docs/`; không dùng git; ticket chỉ thêm mục này, không tích ô.

### Kiểm độc lập và kết luận của kiến trúc sư (08/10/2026)

**Đã tự kiểm 6 ca (không dùng script của subagent)**, đọc nguyên văn `provisions.jsonl` và `chunks.jsonl`:

| Ca | Kết quả kiểm |
|---|---|
| `29/VBHN-BXD@2026-06-12:Điều38.Khoản6` | **Lệch thật, xác nhận.** 72/2025 Điều 1 K4 (chữ trích) ghi điểm a "03 ngày làm việc" và đoạn cuối "03 ngày làm việc kể từ ngày kết thúc kiểm tra"; chữ của bản hợp nhất ghi "02 (hai) ngày" và "02 ngày", dù điểm c đã có chữ mới "VneID". Chưa biết do bản hợp nhất sai hay do corpus thiếu một sửa đổi khác: **cần đọc PDF gốc** |
| `41/VBHN-BCA@2025-09-11:Điều3.Khoản1` | **Cờ sai, xác nhận.** `bi_sua_doi` chỉ do kế thừa từ `Điều3` (`status_inherited_from`), vì chỉ thị "Sửa đổi, bổ sung một số khoản của Điều 3 như sau:" trỏ cấp Điều; chữ khoản 1 không bị sửa. Đối chứng: `…Điều3.Khoản8` có `via` riêng (`…Điểma`) nên đúng |
| `58/VBHN-BXD@2026-07-02#p1:Điều12.Khoản8` | **Stub, xác nhận.** Thân chunk chỉ là "8. (Được bãi bỏ)" nhưng `status = bi_sua_doi`; 218/2026 Điều 38 K8 bãi bỏ khoản này. Đếm lại: ít nhất 4 chunk thuần stub (cùng loại: `Điều20.Khoản3`, `Điều21.Khoản3`, `Điều40.Khoản4`) đều `bi_sua_doi`, không có Ghi chú "đã bị bãi bỏ" |
| `58/VBHN-BXD@2026-07-02#p1:Điều7.Khoản11` | **Hiệu lực tương lai, xác nhận.** "11. Từ ngày 01 tháng 01 năm 2028, …", `con_hieu_luc`, không `via`, không Ghi chú; chú thích nói khoản được bổ sung theo 218/2026 (hiệu lực 10/08/2026), nên mốc 2028 là mốc **trong** chữ điều khoản |
| `29/VBHN-BXD@2026-06-12:Điều46.Khoản2` | Subagent ghi "không xác định được"; tôi xác định được: chữ cũ "Sở Giao thông vận tải" và "Bộ Giao thông vận tải" không còn trong chunk, "Sở Xây dựng" có ⇒ **đã phản ánh** |
| `58/VBHN-BXD@2026-07-02#p1:Điều23.Khoản6.Điểmb` (đối chứng khớp) | "02 ngày làm việc" khớp 218/2026 Điều 10 K2: **đã phản ánh** |

Đếm lại độc lập: 418 chunk `bi_sua_doi` = 209 (G1) + 209 (G2) (G1 theo bản hợp nhất: 58 → 141, 29 → 36, 27 → 18, 41 → 12, 74 → 2, đúng như subagent). Có 70 chunk (16 G1, 54 G2) mà provision gốc chỉ nhận `bi_sua_doi` **do kế thừa từ cha**.

**Kết luận.**
- Giả định "bản hợp nhất đã là chữ sau sửa đổi" **đúng ở mọi chunk đủ chữ để đối chiếu** trừ 1 ca lệch thật (1/209); 60 chunk không có chữ để so tự động nên chưa kiểm hết bằng máy. Quy tắc S3a cho G1 **giữ nguyên: chỉ Ghi chú, không thêm chunk**.
- Rủi ro thật nằm ở dữ liệu trạng thái, không ở "chữ chưa sửa". Ba việc cho ticket 14 và cho chủ dự án (chưa sửa spec/ADR):
  1. **Phân biệt sửa đổi trực tiếp và gián tiếp:** chunk mà provision chỉ thừa hưởng `bi_sua_doi` từ cha (khoảng 70/418) nên mang Ghi chú loại gián tiếp ("Điều chứa nội dung này đã bị sửa đổi bởi …") thay vì khẳng định chính nó bị sửa; và không đặt chunk sửa đổi lên trước chỉ vì cờ thừa hưởng.
  2. **Stub "(Được bãi bỏ)":** nên là `bi_bai_bo` và rời index. Sửa ở tầng trạng thái P1 làm đổi số chunk, tức phải **mint Bản corpus mới**: chủ dự án quyết; trước đó S3a làm việc với dữ liệu hiện tại.
  3. **Hiệu lực tương lai:** bảng "khoảng 6 dòng" chưa có trong repo; mục D2 ở trên là danh sách dò từ dữ liệu (236/2026 Điều 18 K2–3; 105/2026 Điều 6 K3, K6; 238/2026 Điều 18 K3–4; 55/VBHN Điều 88 K2a; 58/VBHN Điều 7 K11; 41/VBHN Điều 39 K7), dùng làm điểm xuất phát cho ticket 14.
- Còn 524/1.059 quan hệ sửa đổi có `target_id = None` (giới hạn có sẵn của `via`), ngoài phạm vi kiểm này.

**Việc cho chủ dự án:** xem ca lệch thật `29/VBHN-BXD@2026-06-12:Điều38.Khoản6` (đối chiếu PDF gốc Công báo của 29/VBHN-BXD) và quyết mục 2 ở trên.
