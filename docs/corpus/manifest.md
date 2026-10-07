# Corpus v1 — manifest file nguồn

Ngày tải: 06/10/2026. Mọi file đều từ nguồn chính thống (vbpl.vn ưu tiên theo ADR-0001;
Công báo/Văn bản Chính phủ/Bộ Công an khi vbpl không cho tải trực tiếp).
Quy ước tên: `<số-hiệu>.<nguồn>.<định-dạng>` (`vbpl.html` = HTML toàn văn render từ
trang chi tiết vbpl.vn; `congbao` = PDF Công báo; `signed`/`vanban` = PDF ký số;
`bocongan` = CSDL Bộ Công an).

## Lưu ý kiểm chứng (để chủ dự án xem)

1. Các PDF VBHN/Công báo **để trống ô số hiệu** trong file (kể cả bản ký số):
   kiểm chứng số hiệu theo trang nguồn + số trang + nội dung header.
   49/VBHN-VPQH 66 trang, 55/VBHN-VPQH 74 trang (khớp `candidates.md` ¹³);
   27/VBHN-BXD trong Công báo 352; 29/VBHN-BXD trong Công báo 355;
   74/2026/VBHN-TT-BXD trong Công báo 530-VBHN.
2. PDF scan (không có text layer, cần OCR ở P1): `236-2026-ND-CP.vanban.pdf`,
   `238-2026-ND-CP.signed.pdf`, `94-2026-ND-CP.vanban.pdf` — cả ba đều đã có
   HTML toàn văn vbpl tương ứng nên parser dùng HTML.
3. VBHN 14/18/19-VBHN-BCA (26/04/2025) **không lấy được file VBHN** (trang chi tiết
   vbpl không render nội dung; CSDL Bộ Công an chưa có 3 VBHN 2025 này).
   Bù bằng toàn văn từng văn bản thành phần (65/2024 + 13/2025; 73/2024 + 13/2025;
   72/2024 + 13/2025) — đúng nội dung VBHN hợp nhất. Parser P1 chạy được.
4. `14-VBHN-BCA` từng có 2 ID trên vbpl (177981 tiêu đề "đăng ký xe" vs 178043
   "kiểm tra kiến thức"); 177981 không render được để đối chiếu nên **loại**,
   giữ 178043 (shell, không commit) — xem ghi chú ở bảng đơn vị index.
5. Ô ❓ đã chốt từ nội dung file tải về (chi tiết ở `candidates.md`):
   41/VBHN-BCA tồn tại (11/09/2025, hợp nhất 79 + 13/2025 + 51/2025);
   24/2026/TT-BXD tồn tại (hl 01/06/2026, sửa cả 36/2024, 72/2025 **và 47/2024**);
   37/2026/TT-BCA **không** sửa 47/2024 (chỉ sửa 79/2024 + 82/2024).
   Phát hiện thêm: 62/2026/TT-BCA (hl 18/05/2026) sửa 79/2024 → +P đơn vị 15;
   71/2025/TT-BXD (31/12/2025) sửa 47/2024 → +P đơn vị 19.
6. Cấu trúc thật cho câu hỏi treo: các TT sửa đổi nhiều văn bản chia theo
   Chương (mỗi chương một TT); 51/2024/TT-BGTVT gồm 5 part Công báo
   (p3–p5 nặng 20–30MB, là Phụ lục/QCVN). Chưa quyết cách tách provision (P1).

7. **Errata HTML vbpl NĐ 168** (đối chiếu bằng ảnh trang của `168-2024-ND-CP.bocongan.pdf`, không dựa vào lớp OCR):
   HTML vbpl gõ sai ký hiệu điểm ở 3 chỗ, làm trùng provision ID (ADR-0012).
   - Điều 16 khoản 2 "đ) Điều khiển xe gắn biển số không đúng…" → đúng là **d)** (PDF trang 41; khoản 4 điểm a cũng dẫn "điểm d khoản 2").
   - Điều 40 khoản 3 "đ) Sử dụng thiết bị, dụng cụ…" → đúng là **d)** (PDF trang 86).
   - Điều 40 khoản 3 "c) Lưu trữ hồ sơ, tài liệu, dữ liệu chứng nhận…" → đúng là **e)** (PDF trang 86).
   HTML vbpl có thể còn lỗi kiểu này ở văn bản khác: parser phải báo lỗi khi ID trùng hoặc ký hiệu điểm sai thứ tự.
   Errata của `41-VBHN-BCA.bocongan.html` (LibreOffice) ghi ở lưu ý 9.
   **Bản gốc đánh số trùng (không phải lỗi parser): `09/2025/TT-BXD` Điều 2 in "5." hai lần,
   Điều 16 in "11." hai lần** (đối chiếu Công báo 911+912 ngày 17-7-2025, ticket 05).
   ID giữ ký hiệu gốc theo ADR-0012, lần xuất hiện thứ hai thêm hậu tố `#2`
   (`_DUP_NUMBERING` trong `provision_parser`; văn bản khác vẫn raise khi ID trùng):
   - `09/2025/TT-BXD:Điều2.Khoản5` ("…đ) Bãi bỏ Điều 48.") và `…Khoản5#2`
     ("5. Thay thế một số nội dung tại Phụ lục I … 05/2024/TT-BXD", kèm điểm a/b);
   - `09/2025/TT-BXD:Điều16.Khoản11` ("11. Thay thế Phụ lục II … 75/2014/TT-BGTVT")
     và `…Khoản11#2` ("11. Bỏ cụm từ 'Chi cục Đường thủy nội địa'…").

8. **`55-VBHN-VPQH.pdf` trang 74** là ảnh scan, lớp OCR không dấu ("Nguoi h9c lai xe da dugc…").
   Text khoản 4–7 Điều 89 chép từ ảnh trang vào `_PAGE_ERRATA` của parser PDF; khoản 4–6
   đối chiếu khớp nguyên văn toàn văn Luật 36/2024 (hcc.nghean.gov.vn), khoản 7 khớp các số
   liệu (Nghị quyết số 73/2022/QH15, điểm d khoản 1 Điều 38) nhưng chưa đối chiếu nguyên văn.

9. **Errata HTML LibreOffice `41-VBHN-BCA` — "công ích"** (chủ dự án đồng ý 06/10/2026, ticket 06):
   79/2024 khoản 2 Điều 17 có "qua dịch vụ bưu chính **công ích** thì đăng ký với đơn vị dịch vụ
   bưu chính công ích" (điểm c, 2 lần) và "từ đơn vị dịch vụ bưu chính công ích" (điểm d, 1 lần);
   13/2025 khoản 10 Điều 12 yêu cầu bỏ cụm từ "công ích" tại điểm c, điểm d khoản 2 Điều 17;
   VBHN chỉ bỏ lần thứ hai ở điểm c (điểm d đã bỏ đúng) → parser sửa lần còn lại.
   - Nguồn: 13/2025 (khoản 10 Điều 12) + 79/2024 (khoản 2 Điều 17) + 41/VBHN-BCA.
   - Cơ chế: `_ERRATA_SUBSTR` trong `provision_parser` (thay **chuỗi con** giữa đoạn; `_ERRATA` cũ
     chỉ thay đầu đoạn, giữ nguyên cho NĐ 168). File `41-VBHN-BCA.bocongan.html` giữ nguyên.
   - `doc_id` của VBHN: `41/VBHN-BCA@2025-09-11` (VBHN ký xác thực 11/09/2025) theo ADR-0002/0012.
   - Trích dẫn hiển thị: "theo VBHN, đã đối chiếu 13/2025" (dùng ở giai đoạn trích dẫn).

10. **Errata trang PDF (ticket 07, `_PAGE_ERRATA` trong `vbpl_pdf_parser`)** — chốt với chủ dự án
    07/10/2026. Tiêu chí "không mất trang": **trang đọc được = trang parse + trang trong errata**.
    Danh sách rỗng `[]` là trang trắng/bỏ có chủ đích đã ghi nhận; danh sách có nội dung là đoạn
    chép từ ảnh trang của chính PDF. File part Công báo nhiều part đánh số trang riêng nên
    `doc_id` dùng hậu tố `#pN` (mỗi part một entry errata).
    - Trang trắng cuối part (0 dòng text, kèm dòng "(Xem tiếp Công báo số …)" ở trang trước):
      `47-2024-TT-BGTVT.congbao.pdf` p95; `51-2024-TT-BGTVT.congbao-p1..p4.pdf` p95 mỗi part.
    - `65-VBHN-BXD.signed.pdf` p109 (kẹp giữa 2 mẫu biểu Phụ lục): chỉ có số trang `109`.
    - `58-VBHN-BXD.congbao-p2.pdf` p30/31 (chỉ có số trang) và p27/28 (mẫu GMS tiếng Anh,
      vi_ratio ~0): **BỎ có chủ đích**, chỉ dùng bản tiếng Việt của mẫu.
    - `49-VBHN-VPQH.pdf` p66 (ảnh scan, OCR không dấu): gõ lại **Điều 86 (tiêu đề + khoản 1–2)
      + khối chữ ký** từ ảnh trang. Khoản 1–2 đối chiếu khớp nguyên văn Điều 86 Luật 35/2024;
      `doc_id` chốt `49/VBHN-VPQH@2026-03-17` (ngày 17 đọc từ ảnh trang ký). Khối Nơi nhận
      không chép. Sau errata: 6 Chương I–VI, **86 Điều 1..86 liên tục**.
    - `doc_id` errata: `47/2024/TT-BGTVT`, `51/2024/TT-BGTVT#p1..#p4`,
      `65/2026/VBHN-BXD@2026-08-27`, `58/VBHN-BXD@2026-07-02#p2`.
    - Tạm thời (chờ ticket 05 phủ đủ): vùng Phụ lục OCR hỏng của 36-BYT (p6 "PlltJ LUC I")
      latch gộp dòng trong parser PDF để dòng đánh số trong Phụ lục không sinh ID trùng;
      khi 05 nhận header Phụ lục OCR hỏng thành `kind="annex"` thì bỏ latch.

11. **Kết quả parse PDF-only lượt 2 (ticket 07 + 05, 07/10/2026)** — đo bằng parser hiện tại:
    - `27-VBHN-BXD.congbao.pdf`: 34 Điều 1..34 liên tục, Phụ lục chương trình → `annex`.
    - `29-VBHN-BXD.congbao.pdf` và `.signed.pdf`: cùng 47 Điều 1..47 liên tục, Phụ lục mẫu bảng → `annex`.
    - `58-VBHN-BXD.congbao-p1.pdf`: 78 Điều 1..78 liên tục. Ô số của **bảng** khung chương trình
      trong Điều 12 (p21: các dòng chỉ gồm "1." … "4.", "5.") không phải tiêu đề khoản/điểm:
      `_NUM_FRAG_RE` trong `vbpl_pdf_parser` luôn gộp vào đoạn đang mở (trước đây "4. 5."
      thành `Điều12.Khoản4` giả và raise trùng với khoản 4 thật).
    - `65/2026/VBHN-BXD`: 71 article (Điều 1..70 + **Điều 52a** chèn thêm của NĐ sửa đổi),
      mẫu biểu → `annex`. Footnote mở đầu VBHN ("1 Nghị định số 218/2026…") gắn vào preamble
      (cơ chế như footnote 1 của 74-VBHN).
    - Leftover header Công báo/ký số trong provision (không tính `annex` mẫu biểu và
      `footnote`): **0** trên cả 8 file 27, 29 (2 nguồn), 47, 36, 49, 65, 58-p1.
    - Còn raise: **`51-2024-TT-BGTVT.congbao-p1.pdf` ID trùng `Điều1`** (Điều 1 TT "Ban hành kèm
      theo… QCVN" vs Điều 1 QCVN 41:2024 "Phạm vi điều chỉnh"). 1756 đoạn của p1 **không đoạn
      nào khớp `_is_annex`** nên QCVN chưa cắt được phía `provision_parser`; p2/p3 ra `annex`
      sạch (0 Điều), p4 chỉ còn vài dòng bìa (hình biển báo). Cần hook phía 05: từ đoạn bìa
      `QCVN 41:2024/…` (parser PDF đã tách riêng làm mốc ổn định) trở đi → `kind="annex"`.
      Test `test_51p1_qcvn_dup_blocked_pending_hook` ghi nhận blocker này.

12. **Bảng biểu trích bằng model vision (ticket 08, 07/10/2026)** — nguồn: `docs/corpus/extracted/`
    (6 bảng của `74/2026/VBHN-TT-BXD`, `27/VBHN-BXD`, `58/VBHN-BXD`). Model
    `opencode-go/muse-spark-1.3-contributor#xhigh`, ảnh `pdftoppm -r 150`, quy ước **một unit = mọi
    trang bảng vắt qua**, kiểm tự động `check_numbers` (mọi số trong bản trích phải có trong text layer
    của chính các trang nguồn; không khớp → `needs-review`). Prompt nguyên văn + cách chạy lại:
    `docs/corpus/extracted/README.md` và `src/traffic_law_chatbot/corpus/vision_extract.py`.
    Đây là `kind="annex_extracted"`, **không phải** provision gốc; việc index chờ
    `docs/adr/0015-index-annex-extracted.md`.

## Chuyển đổi DOC → HTML (đơn vị 15, ticket 04)

`41-VBHN-BCA.bocongan.doc` là Word 97 OLE (149 revision, fast save) — không tự giải mã
bằng tay; chuyển một lần bằng LibreOffice headless, commit kết quả cạnh file `.doc`
(ADR-0010):

```
soffice --headless --convert-to html docs/corpus/sources/41-VBHN-BCA.bocongan.doc --outdir docs/corpus/sources/
```

- LibreOffice **26.8.0.3 680(Build:3)**, chạy trên máy Arch (Omarchy) ngày 06/10/2026.
- Kết quả: `41-VBHN-BCA.bocongan.html` + 5 file `41-VBHN-BCA.bocongan_html_*.gif`
  (ảnh 1px do HTML tham chiếu — draw object đường kẻ, không phải nội dung).
- Kiểm trên file chuyển: 40 Điều (1..40, đủ, không trùng), 4 Chương, 28 footnote tách
  riêng mỗi cái một `<div id="sdfootnoteN">` ở cuối file (16 bãi bỏ / 11 sửa đổi /
  1 thay thế), dấu tiếng Việt đúng, 0 ký tự lỗi U+FFFD. Đối chiếu 28 khoản có footnote
  với 79/2024 + 13/2025 + 51/2025: 22 khớp nguyên văn, 6 khác đã giải thích hết — chi tiết
  ở ticket `.scratch/p1-corpus/issues/04-convert-41-vbhn-doc.md`.
- **Cần chủ dự án xem:** Điều 17 khoản 2 điểm c — 79/2024 có "công ích" 2 lần, 13/2025
  (khoản 10 Điều 12) yêu cầu bỏ cụm từ "công ích" tại điểm c, điểm d khoản 2 Điều 17,
  nhưng VBHN chỉ bỏ lần thứ hai. File chuyển giữ nguyên VBHN. **Đã chốt (06/10/2026):**
  áp errata theo 13/2025, thực hiện ở ticket 06.
- HTML này không có `ld+json` như HTML vbpl: `parse_document_id` sẽ raise, phải truyền
  `doc_id` tường minh (`41/VBHN-BCA@2025-09-11`, xem lưu ý 9) khi tích hợp parser
  (`parse_vbpl_html(html, doc_id)`, ticket 06).

## Bảng file

| # | File | Số hiệu | Đơn vị index | URL nguồn | Định dạng |
|---|---|---|---|---|---|
| 1 | 49-VBHN-VPQH.pdf | 49/VBHN-VPQH (03/2026) | 1 | https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/49-vbhn-vpqh.pdf | PDF ký số, 66 trang |
| 2 | 55-VBHN-VPQH.pdf | 55/VBHN-VPQH (23/03/2026) | 2 | https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf | PDF ký số, 74 trang |
| 3 | 151-2024-ND-CP.vbpl.html | 151/2024/NĐ-CP | 3 | https://vbpl.vn/van-ban/chi-tiet/x--174961 | HTML toàn văn |
| 4 | 184-2025-ND-CP.vbpl.html + .congbao.pdf | 184/2025/NĐ-CP | 3 (+P) | vbpl x--179825; https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-184-2025-nd-cp-45448.htm | HTML + PDF 73 trang |
| 5 | 236-2026-ND-CP.vbpl.html + .vanban.pdf | 236/2026/NĐ-CP | 3 (+P) | vbpl x--224b21d0…; https://vanban.chinhphu.vn/?docid=218618&orggroupid=2&pageid=27160 | HTML + PDF scan 36 trang |
| 6 | 58-VBHN-BXD.congbao-p1.pdf + p2 | 58/VBHN-BXD (02/07/2026) | 4 | https://vanban.chinhphu.vn/?docid=218764&pageid=27160 | PDF Công báo 2 part |
| 7 | 158-2024-ND-CP.vbpl.html | 158/2024/NĐ-CP (gốc, trong VBHN 58) | 4 | https://vbpl.vn/van-ban/chi-tiet/x--173412 | HTML toàn văn |
| 8 | 218-2026-ND-CP.congbao.pdf | 218/2026/NĐ-CP (trong VBHN 58) | 4 | https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-218-2026-nd-cp-469823.htm | PDF 112 trang |
| 9 | 94-2026-ND-CP.vbpl.html + .vanban.pdf | 94/2026/NĐ-CP | 5 | vbpl x--62779260…; https://vanban.chinhphu.vn/?docid=217390&pageid=27160 | HTML + PDF scan 79 trang |
| 10 | 65-VBHN-BXD.signed.pdf | 65/2026/VBHN-BXD (27/08/2026) | 6 | https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/8/65-vbhn-bxd.signed.pdf | PDF ký số 192 trang (trống ô số, xem lưu ý 1) |
| 11 | 168-2024-ND-CP.vbpl.html + .bocongan.pdf | 168/2024/NĐ-CP (gốc) | 7 | https://vbpl.vn/van-ban/chi-tiet/nghi-dinh-so-168-2024-nd-cp--173920; https://bocongan.gov.vn/media/bca-media/bo-cong-an/documents/legal_documents/1260/168_2024_N%C4%90-CP_26122024.pdf | HTML toàn văn + PDF scan có lớp OCR (ABBYY) 111 trang, tải bổ sung 06/10/2026 để đối chiếu errata (lưu ý 7) |
| 12 | 238-2026-ND-CP.vbpl.html + .signed.pdf | 238/2026/NĐ-CP | 7 (+P) | vbpl x--f4b0c320…; https://vanban.chinhphu.vn/?docid=218613&pageid=27160 | HTML + PDF scan 14 trang |
| 13 | 336-2025-ND-CP.vbpl.html + .signed.pdf + .congbao.pdf | 336/2025/NĐ-CP | 8 | vbpl x--185666; datafiles congbaocdn; https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-336-2025-nd-cp-467811.htm | HTML + 2 PDF 32 trang |
| 14 | 51-2024-TT-BGTVT.congbao-p1..p4.pdf | 51/2024/TT-BGTVT | 9 | https://congbao.chinhphu.vn/van-ban/thong-tu-so-51-2024-tt-bgtvt-43387.htm | PDF 4 part (p3–p4 là Phụ lục/QCVN; part 5 bỏ ngày 07/10/2026 do chỉ chứa hình minh họa biển báo) |
| 15 | 74-VBHN-TT-BXD.congbao.pdf | 74/2026/VBHN-TT-BXD (15/09/2026) | 10 | https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-74-2026-vbhn-tt-bxd-470578/68818.htm | PDF 9 trang (Công báo 530-VBHN) |
| 16 | 38-2024-TT-BGTVT.vbpl.html | 38/2024/TT-BGTVT (trong VBHN 74) | 10 | https://vbpl.vn/van-ban/chi-tiet/x--173068 | HTML toàn văn |
| 17 | 09-2025-TT-BXD.vbpl.html | 09/2025/TT-BXD (trong VBHN 74) | 10 | https://vbpl.vn/van-ban/chi-tiet/x--178499 | HTML toàn văn |
| 18 | 12-2025-TT-BCA.vbpl.html + .congbao-p1/p2.pdf | 12/2025/TT-BCA | 11 | vbpl x--175618; https://congbao.chinhphu.vn/van-ban/thong-tu-so-12-2025-tt-bca-44366.htm | HTML + PDF 2 part |
| 19 | 27-VBHN-BXD.congbao.pdf | 27/VBHN-BXD (12/06/2026) | 12 | https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-27-vbhn-bxd-469765.htm | PDF 151 trang (Công báo 352) |
| 20 | 14-2025-TT-BXD.vbpl.html | 14/2025/TT-BXD (trong VBHN 27) | 12 | https://vbpl.vn/van-ban/chi-tiet/x--179201 | HTML toàn văn |
| 21 | 17-2026-TT-BXD.vbpl.html | 17/2026/TT-BXD (trong VBHN 27) | 12 | vbpl x--e7ca40d0… | HTML toàn văn |
| 22 | 65-2024-TT-BCA.vbpl.html + .congbao.pdf | 65/2024/TT-BCA (trong VBHN 14) | 13 | vbpl x--174888; https://congbao.chinhphu.vn/van-ban/thong-tu-so-65-2024-tt-bca-43251.htm | HTML + PDF 10 trang |
| 23 | 13-2025-TT-BCA.vbpl.html + .congbao-p1/p2.pdf | 13/2025/TT-BCA (trong VBHN 14/18/19) | 13/16/17 | vbpl x--175620; https://congbao.chinhphu.vn/van-ban/thong-tu-so-13-2025-tt-bca-44372/55296.htm | HTML + PDF 2 part |
| 24 | 105-2026-TT-BCA.vbpl.html + .congbao.pdf | 105/2026/TT-BCA | 13 (+P) | vbpl x--ad0b3790…; https://congbao.chinhphu.vn/van-ban/thong-tu-so-105-2026-tt-bca-470053.htm | HTML + PDF 8 trang |
| 25 | 36-2024-TT-BYT.vanban.pdf | 36/2024/TT-BYT | 14 | https://vanban.chinhphu.vn/?classid=0&docid=211769&pageid=27160 | PDF 14 trang |
| 26 | 41-VBHN-BCA.bocongan.doc (+ .bocongan.html, xem mục "Chuyển đổi DOC → HTML") + .bocongan-bieumau.doc | 41/VBHN-BCA (11/09/2025) | 15 | https://vanban.bocongan.gov.vn/co-so-du-lieu-van-ban/van-ban-hop-nhat-thong-tu-quy-dinh-ve-cap-thu-hoi-chung-nhan-dang-ky-xe-bien-so-xe-co-gioi-xe-may-chuyen-dung-1762763470?tab=related | DOC VBHN + HTML (LibreOffice) + biểu mẫu |
| 27 | 79-2024-TT-BCA.vbpl.html | 79/2024/TT-BCA (trong VBHN 41) | 15 | https://vbpl.vn/van-ban/chi-tiet/x--174894 | HTML toàn văn |
| 28 | 51-2025-TT-BCA.vbpl.html | 51/2025/TT-BCA (trong VBHN 41) | 15 | https://vbpl.vn/van-ban/chi-tiet/x--179019 | HTML toàn văn |
| 29 | 37-2026-TT-BCA.vbpl.html | 37/2026/TT-BCA | 15 (+P) | vbpl x--3e1eb010… | HTML (sửa 79/2024 + 82/2024, không sửa 47/2024) |
| 30 | 62-2026-TT-BCA.congbao.pdf | 62/2026/TT-BCA | 15 (+P) | https://congbao.chinhphu.vn/van-ban/thong-tu-so-62-2026-tt-bca-469658.htm | PDF 18 trang (sửa 79/2024, hl 18/05/2026) |
| 31 | 73-2024-TT-BCA.vbpl.html | 73/2024/TT-BCA (trong VBHN 19) | 16 | https://vbpl.vn/van-ban/chi-tiet/x--174932 | HTML toàn văn |
| 32 | (19/VBHN-BCA: dùng file 31 + 23) | 19/VBHN-BCA (26/04/2025) | 16 | vbpl x--178051 (xác thực tồn tại; không lấy được file) | — (xem lưu ý 3) |
| 33 | 72-2024-TT-BCA.vbpl.html + .congbao.pdf | 72/2024/TT-BCA (trong VBHN 18) | 17 | vbpl x--174892; https://congbao.chinhphu.vn/van-ban/thong-tu-so-72-2024-tt-bca-43281/52935.htm | HTML + PDF 82 trang |
| 34 | (18/VBHN-BCA: dùng file 33 + 23) | 18/VBHN-BCA (26/04/2025) | 17 | vbpl x--178050 (xác thực tồn tại; không lấy được file) | — (xem lưu ý 3) |
| 35 | (14/VBHN-BCA: dùng file 22 + 23) | 14/VBHN-BCA (26/04/2025) | 13 | vbpl x--178043 (xác thực tồn tại; không lấy được file) | — (xem lưu ý 3 + 4) |
| 36 | 29-VBHN-BXD.congbao.pdf + .signed.pdf | 29/VBHN-BXD (12/06/2026) | 18 | https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-29-vbhn-bxd-469781/66007.htm ; https://vanban.chinhphu.vn/?docid=218441&pageid=27160 | PDF 90 trang ×2 nguồn |
| 37 | 36-2024-TT-BGTVT.vbpl.html | 36/2024/TT-BGTVT (trong VBHN 29) | 18 | https://vbpl.vn/van-ban/chi-tiet/x--173086 | HTML toàn văn |
| 38 | 72-2025-TT-BXD.vbpl.html + .signed.pdf | 72/2025/TT-BXD (trong VBHN 29) | 18 | vbpl x--187796; https://congbao.chinhphu.vn/van-ban/thong-tu-so-72-2025-tt-bxd-468850.htm | HTML + PDF 100 trang |
| 39 | 24-2026-TT-BXD.vbpl.html | 24/2026/TT-BXD | 18 (+P) và 19 (+P) | vbpl x--3518d520… | HTML (hl 01/06/2026; sửa 36/2024, 72/2025 và 47/2024) |
| 40 | 47-2024-TT-BGTVT.congbao.pdf | 47/2024/TT-BGTVT | 19 | https://congbao.chinhphu.vn/van-ban/thong-tu-so-47-2024-tt-bgtvt-43619.htm | PDF 95 trang (text đầy đủ; HTML vbpl không lấy được qua search) |
| 41 | 71-2025-TT-BXD.signed.pdf | 71/2025/TT-BXD | 19 (+P) | https://congbao.chinhphu.vn/van-ban/thong-tu-so-71-2025-tt-bxd-468849/62205.htm | PDF 39 trang (Chương VII sửa 47/2024) |

Lưu ý 7. (đã đóng) 47/2024/TT-BGTVT dùng PDF Công báo 95 trang (text đầy đủ) —
HTML vbpl không lấy được (search vbpl xếp hạng văn bản cũ thấp; ID legacy 43619
không resolve sang new-UI). Cùng tier PDF-only với các VBHN 49/55/58/65.

## Bộ lọc theo Điều và corpus dựng được (ticket 11)

Registry `docs/corpus/units.toml` (version 2) khai 50 văn bản: **25 văn bản HTML đã
nạp** (16 `index = true`, 9 `index = false` để parse tái lập — văn bản gốc/thành
phần đã nằm trong VBHN được index, ADR-0002) và 25 văn bản chưa nạp (`loaded =
false`, metadata để định danh VBHN và nối quan hệ; nhóm PDF ở ticket 17). 19 đơn vị
index khớp bảng "Đơn vị index v1" của `candidates.md`, id = số thứ tự trong bảng đó.

Bốn văn bản sửa đổi nhiều văn bản chỉ đóng góp một phần Điều cho corpus, nên registry
khai bộ lọc theo cấu trúc (không quét text phẳng, ADR-0017); mọi Điều bị bỏ có dòng
nhật ký `action="filter"` trong `cleaning_log.jsonl`:

| Văn bản nguồn | Bộ lọc | Điều giữ lại / tổng | Node giữ lại / tổng | Điều giữ |
|---|---|---|---|---|
| 184/2025/NĐ-CP | `targets_in_corpus` | 1/28 | 30/612 | Điều 27 (151/2024/NĐ-CP) |
| 13/2025/TT-BCA | `targets_in_corpus` | 3/14 | 53/232 | Điều 6 (65/2024), 10 (72/2024), 11 (73/2024) |
| 37/2026/TT-BCA | `targets_in_corpus` | 2/8 | 16/36 | Điều 1, 2 (Chương I sửa 79/2024/TT-BCA) |
| 24/2026/TT-BXD | `chapters = ["III"]` | 2/26 | 20/237 | Điều 8, 9 (Chương III sửa 47/2024/TT-BGTVT) |

Mốc của `targets_in_corpus` là số hiệu đầy đủ của những văn bản thuộc **chính các
đơn vị của văn bản sửa đổi** (khớp số hiệu đầy đủ, không khớp phần số trần vì
"36/2024" có ở cả Luật 36/2024/QH15 lẫn Thông tư 36/2024/TT-BGTVT). Nhờ vậy 13/2025
giữ Điều 6, 10, 11 (sửa 65/2024, 72/2024, 73/2024) nhưng bỏ **Điều 12 sửa
79/2024/TT-BCA**: 79/2024 thuộc đơn vị 15 và nội dung của nó đã nằm trong
41/VBHN-BCA được index, nên giữ Điều 12 là index trùng nội dung đã hợp nhất
(ADR-0002). 37/2026 thuộc đơn vị 15 nên Điều 1–2 nhắm 79/2024 vẫn được giữ.

Ghi chú: 13/2025 còn sửa 34/2018, 64/2020, 36/2023, 26/2024, 63/2024, 66/2024,
67/2024, 69/2024, 02/2024 — ngoài corpus v1; 37/2026 còn sửa 82/2024 (Chương II) và
02/2018 (Chương III); 24/2026 đã nằm trong VBHN 29/VBHN-BXD nên chỉ còn là +P của
đơn vị 19 (47/2024) — bộ lọc theo Chương bỏ luôn mẫu biểu/phụ lục của các Chương bị
bỏ (node gắn theo vị trí trong văn bản, không chỉ theo cây `parent`).

Bộ lọc bỏ luôn **điều khoản thi hành và điều khoản chuyển tiếp** của các văn bản có
bộ lọc (184/2025 Điều 28, 37/2026 Chương IV, 24/2026 Điều 24–26): ngày ban hành và
ngày hiệu lực đã nằm ở metadata trong `documents.jsonl`. Muốn giữ nguyên văn một văn
bản: bỏ khối `filter` của nó trong `units.toml` rồi dựng lại.

Artifact commit ở `docs/corpus/artifacts/` (lệnh: `uv run python -m
traffic_law_chatbot.corpus.build`; bản markdown xem **không** commit, ở
`artifacts/corpus/`):

| Artifact | Nội dung |
|---|---|
| `documents.jsonl` | 50 văn bản: số hiệu, loại, nhãn hiển thị, tiêu đề, ngày ban hành, ngày hiệu lực, trạng thái máy đọc được + ghi chú, cờ index/loaded, nguồn, đơn vị, `part_of`/`part_of_loaded` (VBHN 14/18/19-BCA không có file), `consolidates`, bộ lọc, số Điều/node trước–sau lọc, mã Bản corpus |
| `provisions.jsonl` | 8.632 provision của 25 văn bản đã nạp (5.013 provision `index = true`); 6.631 provision có ID, **0 ID trùng** ngoài hai ngoại lệ `09/2025/TT-BXD:Điều2.Khoản5#2` và `:Điều16.Khoản11#2` (bản gốc đánh số trùng, ADR-0012) |
| `relations.jsonl` | 53 quan hệ cấp văn bản lấy từ registry (`consolidate` 25, `amend` 25, `repeal` 2, `guide` 2 — không trích từ text) |
| `cleaning_log.jsonl` | 1.037 dòng: 36 footer (`drop`), 3 khối ký (`annex`), 998 node bị bộ lọc bỏ (`filter`) |
| `sources.sha256` | SHA256 của **cả 65 file** trong `docs/corpus/sources/` (định dạng `sha256sum`, kiểm bằng `sha256sum -c`) |

Lưu ý 14. **Errata 41/VBHN-BCA Điều 31 — thiếu dấu cách ở số khoản** (ticket 11 vòng 2,
chủ dự án chốt 07/10/2026): HTML do LibreOffice chuyển viết "1.Các trường hợp đóng lại
số máy, số khung để đăng ký xe", nên parser không nhận ra Khoản 1 và các Điểm a–đ bị
gắn vào Điều 31 (mất ID `41/VBHN-BCA@2025-09-11:Điều31.Khoản1`). Đối chiếu
`79-2024-TT-BCA.vbpl.html` — văn bản gốc mà VBHN hợp nhất — viết đúng "1. Các trường
hợp đóng lại số máy, số khung để đăng ký xe" với ID `79/2024/TT-BCA:Điều31.Khoản1`,
nên đây là lỗi chuyển đổi chứ không phải lỗi bản gốc. Cơ chế `_ERRATA_SUBSTR` trong
`provision_parser` (thay chuỗi con, chỉ thêm một dấu cách); file HTML giữ nguyên; test
hồi quy `test_41_dieu31_missing_space_errata_restores_khoan1` so trực tiếp với 79/2024.
Tập ID đổi đúng ở một văn bản: 400 → 401 (thêm `Điều31.Khoản1` và 5 Điểm a–đ chuyển
từ `Điều31.Điểm*` sang `Điều31.Khoản1.Điểm*`), 24 văn bản còn lại không đổi.

Lưu ý 15. **Đối chiếu hai nguồn 12 văn bản có cả HTML vbpl lẫn PDF** (cổng ADR-0017
mục 3, ticket 13, chạy trên máy Arch 08/10/2026). Công cụ:
`uv run python scripts/crosscheck_html_pdf.py` (`--full`, `--json-out`), logic ở
`src/traffic_law_chatbot/corpus/crosscheck.py`; báo cáo đầy đủ ở
`.scratch/p1-corpus/reports/pi-ticket13-crosscheck-report.md`. Nguồn lấy từ registry
+ quét `sources/`, **không hardcode**; PDF trùng nội dung (Công báo = ký số) chỉ giữ
một; so HTML với **từng part** vì part sau thường là Phụ lục/biểu mẫu.

| Văn bản | Cổng | Kết quả (part thân) | Ghi chú |
|---|---|---|---|
| 336/2025/NĐ-CP | provision | 0/0 ID lệch, 9 khác chữ, 0 khác số | 1 lỗi vbpl + 3 lỗi lớp PDF (dưới) |
| 12/2025/TT-BCA | provision | p1: 0/0 ID lệch, 5 khác chữ, 0 khác số | p2 là Phụ lục VIII biểu mẫu (15 ID chỉ PDF) |
| 105/2026/TT-BCA | provision | 19 ID "phân loại lại" (vùng trích `prov-content`) | 0 khác chữ, 0 khác số |
| 65/2024/TT-BCA | provision | 4 khác chữ (chính tả/viết hoa), 0 khác số | — |
| 184/2025/NĐ-CP | hạ (parser PDF) | 0/0 ID lệch, 0 con số HTML thiếu | parser raise `Điều20.Khoản2` (vùng trích) |
| 13/2025/TT-BCA | hạ (parser PDF) | 0 con số HTML thiếu | p1 raise `Điều1.Khoản1`, p2 là biểu mẫu |
| 72/2024/TT-BCA | hạ (parser PDF) | 0/0 con số HTML thiếu | raise `Điều29.Khoản1` (biểu mẫu Mẫu số 02/TNĐB) |
| 72/2025/TT-BXD | hạ (parser PDF) | 0 con số HTML thiếu | raise `Điều25.Khoản1` (biểu mẫu) — +P, không thuộc danh sách 11 |
| 168/2024/NĐ-CP | hạ (parser PDF) | 8 con số HTML "thiếu"; 7 chứng minh là OCR tách ký tự | raise "Điểm sai thứ tự" (dòng "3." đứng riêng) |
| 236/2026/NĐ-CP, 238/2026, 94/2026 | hạ (không có lớp text) | không đối chiếu được ở mức chữ | PDF scan 100% (chỉ có khối chữ ký), cần OCR |

**Không con số pháp lý nào của nguồn HTML bị thiếu ở PDF** trong 9 văn bản parse được,
trừ 8 con số của NĐ 168 đã giải thích hết: 7 con số nằm trong các dòng bị lớp OCR tách
rời từng ký tự ("đ iề u 3 0", "0 1", "4 5" — công cụ ghi lại ở trường `spaced_digits`),
1 con số ("10.") bị OCR đọc thành "iọ.". Con số **chỉ có ở PDF** của mọi văn bản đều
nằm ở phần PDF không có trong HTML: trang bìa/số hiệu, dòng ký, hoặc Phụ lục/biểu mẫu
của Công báo (Mẫu số 01…/TNĐB, mẫu ĐKXxx, Phụ lục VIII của 12/2025, phụ lục của 65/2024,
184/2025, 105/2026, 336/2025) — xem cột "Chỉ PDF (hợp)" trong báo cáo đầy đủ.

**Errata nguồn vbpl phát hiện được — CHỜ CHỦ DỰ ÁN CHỐT, chưa áp vào `_ERRATA`**
(ADR-0017: chỉ sửa chữ qua errata đã đối chiếu nguồn chính thống):
- `336-2025-ND-CP.vbpl.html` viết "Luật số **56/202/QH15**"; Công báo cùng văn bản
  (tr.1) viết "56/2024/QH15" → thiếu chữ số "4" ở **số hiệu văn bản được dẫn chiếu**.
- Cùng file, `Điều10.Khoản5.Điểmh` viết "hình thức điện tử không **dùng**"; Công báo
  tr.14 viết "điện tử **không dừng**" (ETC).
- Cùng file, `Điều9.Khoản5.Điểmb` viết "điểm **а**" bằng ký tự Kirin `U+0430`
  (Công báo tr.12 dùng "a" Latin). Đây là ký tự Kirin **duy nhất** trong toàn bộ 25
  file HTML nguồn (quét `[\u0400-\u04FF\u0370-\u03FF]`); nếu giữ nguyên thì token
  "а" không khớp "a" khi truy vấn.

**Lỗi lớp text PDF Công báo (không sửa, chỉ ghi — corpus index bản HTML):** cùng
336/2025, Công báo in "hoàn hoàn trả" (tr.28, HTML đúng "hoàn trả"), "giấy phép
trong thì" (tr.30, HTML đúng), "điểm a, b, đ đ, e" (tr.32, HTML đúng).

**`_PAGE_ERRATA` thêm hai trang trắng cuối part** (ticket 13, cùng quy ước lưu ý 10 —
trang trắng đã ghi nhận thì parse được trọn part):
`13/2025/TT-BCA#p1` tr.95 và `12/2025/TT-BCA#p1` tr.78 (mỗi part 95/78 trang, trang
cuối 0 dòng text). Nhờ đó part p1 của 12/2025 parse ra 39 Điều liên tục và đối chiếu
provision với HTML khớp 0/0 ID.

**PDF scan không có lớp text** raise thông báo rõ thay vì `IndexError`
(`94/2026/NĐ-CP`, `236/2026/NĐ-CP`, `238/2026/NĐ-CP`: cả file chỉ có khối "Người ký/
Cơ quan/Thời gian ký" 150 ký tự, thân là ảnh). Muốn đối chiếu ba văn bản này phải làm
OCR/vision ở ticket riêng.
