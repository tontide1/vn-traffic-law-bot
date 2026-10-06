# Corpus — danh sách văn bản ứng viên

Phạm vi và nguyên tắc: ADR-0001, ADR-0002. Cột **Kiểm chứng** do chủ dự án điền (✅ đúng số hiệu và còn hiệu lực, ❌ loại, ❓ chưa tra). Tra ngày 05/10/2026 theo nguồn chính thống: vanban.chinhphu.vn, congbao.chinhphu.vn, moc.gov.vn (kèm đọc trực tiếp PDF Công báo/VBHN khi cần). vbpl.vn mở được bằng trình duyệt headless (trang render bằng JavaScript), nhưng tab Lược đồ có thể **chậm cập nhật**: Luật 36/2024 ghi "Văn bản hợp nhất (0)" dù 55/VBHN-VPQH đã ban hành ngày 23/03/2026.
Nguồn ứng viên lấy từ metadata vbpl trong `reference/Agentic-RAG-Traffic-Law/data/metadata/` và bảng văn bản trong `reference/TRAFFIC_LAW_LLM_RAG_AGENTIC/source/ingestion/semantic_chunker.py`. Trạng thái kiểm chứng ghi ở cột cuối.

## Lõi (bắt buộc)

Ba tầng:
- **Luật**, index qua VBHN.
- **Nghị định hướng dẫn và thực thi**: 151, 158, 165, 94/2026 (94/2026 thay 160/2024 đã bị bãi bỏ).
- **Chế tài**: 168 cho trật tự, an toàn giao thông, kèm trừ và phục hồi điểm GPLX; 336 cho hoạt động đường bộ.

| Số hiệu | Nội dung | Hiệu lực từ | Kiểm chứng |
|---|---|---|---|
| 35/2024/QH15 | Luật Đường bộ (văn bản gốc, không index; ADR-0002). Đã bị 118/2025/QH15 sửa đổi (hiệu lực 01/07/2026); 24/2026/QH16 sửa tiếp, **hiệu lực 01/03/2027, chưa có hiệu lực** | 01/01/2025 | ✅ ¹¹ ¹³ |
| 36/2024/QH15 | Luật Trật tự, an toàn giao thông đường bộ (văn bản gốc, không index). Đã bị 118/2025/QH15 sửa đổi (hiệu lực 01/07/2026) | 01/01/2025 | ✅ ¹¹ ¹³ |
| 49/VBHN-VPQH (03/2026) | VBHN Luật Đường bộ = 35/2024 + 118/2025 (index thay cho 35/2024) | — | ✅ ¹³ |
| 55/VBHN-VPQH (23/03/2026) | VBHN Luật TTATGT đường bộ = 36/2024 + 118/2025 (index thay cho 36/2024) | — | ✅ ¹³ |
| 151/2024/NĐ-CP | Quy định chi tiết một số điều và biện pháp thi hành Luật TTATGT đường bộ (đã bị 184/2025 và 236/2026 sửa đổi) | 01/01/2025 ¹ | ✅ ¹ ⁵ |
| 158/2024/NĐ-CP | Hoạt động vận tải đường bộ (đã bị 218/2026 sửa đổi; index qua VBHN 58/VBHN-BXD) | 01/01/2025 ¹ | ✅ ¹ ⁹ |
| 160/2024/NĐ-CP | Hoạt động đào tạo và sát hạch lái xe — **bị 94/2026/NĐ-CP bãi bỏ từ 01/07/2026, không index** | 01/01/2025 ¹ | ❌ ⁸ |
| 94/2026/NĐ-CP | Quy định về hoạt động đào tạo và sát hạch lái xe (thay thế 160/2024) | 01/07/2026 | ✅ ⁸ |
| 165/2024/NĐ-CP | Quy định chi tiết, hướng dẫn thi hành một số điều của Luật Đường bộ và Điều 77 Luật TTATGT đường bộ; index qua VBHN 65/2026/VBHN-BXD (hợp nhất 165 + 243/2025 + 241/2026) | 01/01/2025 ¹ | ✅ ¹ ⁶ |
| 168/2024/NĐ-CP | Xử phạt VPHC về TTATGT đường bộ; trừ điểm, phục hồi điểm GPLX. vbpl: **"Hết hiệu lực một phần"**, do 238/2026/NĐ-CP (sửa đổi, bổ sung) và 336/2025/NĐ-CP (bãi bỏ một phần) | 01/01/2025 | ✅ ¹ ⁷ ¹² |
| 336/2025/NĐ-CP | Xử phạt VPHC trong **hoạt động đường bộ**, ban hành 22/12/2025. Mức phạt tối đa: cá nhân 75 triệu, tổ chức 150 triệu đồng (Điều 3) | 01/03/2026 | ✅ ² ⁷ |

¹ Theo thông tin chủ dự án cung cấp ngày 05/10/2026: các văn bản này đồng loạt có hiệu lực từ 01/01/2025 và hiện còn hiệu lực. Ngày hiệu lực cần đối chiếu lại với văn bản gốc khi ingest.
² Tra web ngày 05/10/2026: [hcc.nghean.gov.vn](https://hcc.nghean.gov.vn/laws/detail/Nghi-dinh-so-336-2025-ND-CP-cua-Chinh-phu-Quy-dinh-xu-phat-vi-pham-hanh-chinh-trong-hoat-dong-duong-bo-2102/), [moc.gov.vn](https://moc.gov.vn/vn/tin-tuc/1176/91018/xay-dung-thong-cao-bao-chi-doi-voi-nghi-dinh-so-3362025nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-trong-hoat-dong-duong-bo.aspx), [thuvienphapluat.vn](https://thuvienphapluat.vn/van-ban/Vi-pham-hanh-chinh/Decree-336-2025-ND-CP-administrative-penalties-in-road-operations-695418.aspx?tab=1).

## Văn bản sửa đổi các Nghị định lõi

| Số hiệu | Sửa đổi / thay thế văn bản nào | Hiệu lực từ | Kiểm chứng |
|---|---|---|---|
| 184/2025/NĐ-CP | 151/2024/NĐ-CP (Điều 27) | 01/07/2025 | ✅ ⁵ |
| 243/2025/NĐ-CP | 165/2024/NĐ-CP (quy định chi tiết Luật Đầu tư theo phương thức PPP) | 11/09/2025 | ✅ ⁶ |
| 336/2025/NĐ-CP | **Không sửa đổi, bổ sung nội dung 168/2024/NĐ-CP** (Điều 25 chỉ bãi bỏ một số điều, khoản, điểm của NĐ 100/2019/NĐ-CP — bản đã được 123/2021 và 168/2024 sửa đổi, bổ sung). vbpl vẫn ghi 336 **bãi bỏ một phần** hiệu lực của 168 (gián tiếp, qua chuỗi 168 → 100/2019) | 01/03/2026 | ✅ ⁷ ¹² |
| 94/2026/NĐ-CP | **Bãi bỏ 160/2024/NĐ-CP** (Điều 41 khoản 2) — văn bản thay thế về đào tạo, sát hạch lái xe | 01/07/2026 | ✅ ⁸ |
| 236/2026/NĐ-CP | 151/2024/NĐ-CP (bản đã sửa bởi 184/2025) | 01/07/2026 | ✅ ⁹ |
| 241/2026/NĐ-CP | 165/2024/NĐ-CP: phân cấp quản lý quốc lộ cho UBND cấp tỉnh, tổ chức giao thông, bảo vệ kết cấu hạ tầng, cải cách thủ tục hành chính (ban hành 26/06/2026) | 01/07/2026 | ✅ ³ |
| 218/2026/NĐ-CP | 158/2024/NĐ-CP | 10/08/2026 | ✅ ⁹ |
| 238/2026/NĐ-CP | 168/2024/NĐ-CP: sửa đổi, bổ sung một số điều (ban hành 26/06/2026) — **đây mới là văn bản sửa 168, không phải 336** | 15/08/2026 | ✅ ⁹ |

Dự thảo "Nghị định sửa đổi, bổ sung một số điều của các Nghị định trong lĩnh vực đường bộ" ⁴ đã được ban hành thành các nghị định riêng: 236/2026 (151), 241/2026 (165), 238/2026 (168), 218/2026 (158), 94/2026 (160).

### VBHN dùng để index (ADR-0002)

| Số hiệu | Hợp nhất văn bản nào | Ngày | Kiểm chứng |
|---|---|---|---|
| 49/VBHN-VPQH | Luật Đường bộ 35/2024/QH15, sửa đổi bởi 118/2025/QH15 (đọc trực tiếp header PDF gốc) | 03/2026 | ✅ ¹³ |
| 55/VBHN-VPQH | Luật TTATGT đường bộ 36/2024/QH15, sửa đổi bởi 118/2025/QH15 (đọc trực tiếp header PDF gốc) | 23/03/2026 | ✅ ¹³ |
| 144/2026/VBHN-LQ-VPQH (?) | Luật Đường bộ, hợp nhất thêm 24/2026/QH16 (hiệu lực 01/03/2027). **Chỉ thấy qua bản tóm tắt kết quả tìm kiếm, chưa đọc văn bản gốc.** Nếu có thật thì v1 vẫn index 49/VBHN-VPQH (văn bản đang có hiệu lực), và phải ingest lại trước 01/03/2027 | 23/09/2026 (?) | ❓ |
| 65/2026/VBHN-BXD | NĐ 165/2024/NĐ-CP, sửa đổi bởi 243/2025/NĐ-CP và 241/2026/NĐ-CP (đọc trực tiếp header VBHN) | 27/08/2026 | ✅ ⁶ |
| 58/VBHN-BXD | NĐ 158/2024/NĐ-CP, sửa đổi bởi 218/2026/NĐ-CP | 02/07/2026 | ✅ ⁹ |
| _chưa có_ | VBHN của NĐ 168 sau 238/2026: tra công khai 05/10/2026 chưa thấy VBHN nào → nhánh fallback ADR-0002: index 168 gốc + 238/2026 như hai văn bản riêng, kèm quan hệ "sửa đổi" | — | ✅ ⁹ (chưa xác nhận trên vbpl.vn) |
| _chưa có_ | VBHN của NĐ 151 sau 184/2025 + 236/2026: chưa tra thấy | — | ❓ |

### Định dạng lấy văn bản từ vbpl.vn (A1)

| Văn bản | Tab "Nội dung" | Tab "Tải về" |
|---|---|---|
| 168/2024/NĐ-CP | HTML toàn văn | `168.2024.NĐ.CP.doc` (0,62 MB) |
| 336/2025/NĐ-CP | HTML toàn văn | `VanBanGoc_336.2025.NĐ-CP.pdf` (14,98 MB, bản scan ký số) |

→ ADR-0001 đúng: vbpl có bản text để parse (HTML toàn văn), không phải PDF-only. Một số văn bản còn có file `.doc` tải về trực tiếp.

³ Tra web ngày 05/10/2026: [tapchitoaan.vn](https://tapchitoaan.vn/chinh-phu-ban-hanh-nghi-dinh-so-2412026nd-cp-sua-doi-quy-dinh-huong-dan-thi-hanh-luat-duong-bo15918.html), [65-vbhn-bxd (chinhphu.vn)](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/8/65-vbhn-bxd.signed.pdf).
⁴ [moc.gov.vn — dự thảo sửa đổi các Nghị định lĩnh vực đường bộ](https://moc.gov.vn/vn/tin-tuc/1176/96127/truyen-thong-chinh-sach--du-thao-nghi-dinh-sua-doi--bo-sung-mot-so-dieu-cua-cac-nghi-dinh-trong-linh-vuc-duong-bo.aspx).
⁵ Đọc trực tiếp Công báo NĐ 184/2025/NĐ-CP ([congbao.chinhphu.vn](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-184-2025-nd-cp-45448.htm)) ngày 05/10/2026 — "Điều 27. Sửa đổi, bổ sung một số điều của Nghị định số 151/2024/NĐ-CP".
⁶ Đọc trực tiếp [65/VBHN-BXD (PDF, datafiles.chinhphu.vn)](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/8/65-vbhn-bxd.signed.pdf) ngày 05/10/2026; header ghi "Nghị định số 165/2024/NĐ-CP ... được sửa đổi, bổ sung bởi: 1. Nghị định số 243/2025/NĐ-CP ...; 2. Nghị định số 241/2026/NĐ-CP ...". Trang văn bản: [vanban.chinhphu.vn (docid 219312)](https://vanban.chinhphu.vn/?docid=219312&pageid=27160), [moc.gov.vn](https://moc.gov.vn/vn/Pages/ChiTietVanBan.aspx?TypeVB=2&vID=5072).
⁷ Đọc trực tiếp [Công báo NĐ 336/2025/NĐ-CP (PDF)](https://congbaocdn.chinhphu.vn/180507251028987904/2026/1/8/336signed-17678729023141607911083.pdf) ngày 05/10/2026 — Điều 25 "Bãi bỏ một số điều, khoản, điểm của Nghị định số 100/2019/NĐ-CP ..."; Điều 26 hiệu lực 01/03/2026. Trang văn bản: [congbao.chinhphu.vn](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-336-2025-nd-cp-467811.htm).
⁸ Đọc trực tiếp Công báo số 212 ngày 14/04/2026 ([congbao.chinhphu.vn](https://congbao.chinhphu.vn/cong-bao/cong-bao-so-212-ngay-14-04-2026-47130.htm)) — NĐ 94/2026/NĐ-CP Điều 41 khoản 2: "Nghị định này bãi bỏ Nghị định số 160/2024/NĐ-CP". Trang văn bản: [vanban.chinhphu.vn (docid 217390)](https://vanban.chinhphu.vn/?docid=217390&pageid=27160).
⁹ Tra ngày 05/10/2026: [NĐ 238/2026](https://vanban.chinhphu.vn/?docid=218613&pageid=27160) (hiệu lực 15/08/2026), [NĐ 218/2026](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-218-2026-nd-cp-469823.htm) (hiệu lực 10/08/2026), [NĐ 236/2026](https://vanban.chinhphu.vn/?docid=218618&orggroupid=2&pageid=27160) (hiệu lực 01/07/2026), [58/VBHN-BXD](https://vanban.chinhphu.vn/?docid=218764&pageid=27160) (02/07/2026).
¹⁰ **Trùng số hiệu khác năm, không phải VBHN cần dùng** (xem ¹³). vbpl.vn, tab Lược đồ/Thuộc tính (tra 05/10/2026): [49/VBHN-VPQH](https://vbpl.vn/van-ban/chi-tiet/van-ban-hop-nhat-so-49-vbhn-vpqh-ve-viec-phe-chuan-bang-luong-chuc-vu-bang-phu-cap-chuc-vu-doi-voi-can-bo-lanh-dao-cua-nha-nuoc-bang-luong-chuyen-mon-nghiep-vu-nganh-toa-an-nganh-kiem-sat--177508); 55/VBHN-VPQH nằm trong danh sách VBHN của Văn phòng Quốc hội với trích yếu "Đo đạc và bản đồ" ([vbpl.vn/TW/Pages/vbpq-vanbanhopnhat.aspx](https://vbpl.vn/TW/Pages/vbpq-vanbanhopnhat.aspx)).
¹¹ vbpl.vn, tab Lược đồ (tra 05/10/2026): [Luật 36/2024/QH15](https://vbpl.vn/van-ban/chi-tiet/luat-so-36-2024-qh15--170620) → "Văn bản hợp nhất (0)", "Văn bản quy định về việc hết hiệu lực một phần (1): Luật 118/2025/QH15 (sửa đổi, bổ sung)"; [Luật 35/2024/QH15](https://vbpl.vn/van-ban/chi-tiet/luat-duong-bo-so-35-2024-qh15--172475) → "Còn hiệu lực", bị 118/2025/QH15 và 24/2026/QH16 sửa đổi một phần.
¹² vbpl.vn, [168/2024/NĐ-CP](https://vbpl.vn/van-ban/chi-tiet/nghi-dinh-so-168-2024-nd-cp--173920) tab Lược đồ: "Văn bản quy định về việc hết hiệu lực một phần (2): NĐ 238/2026/NĐ-CP (sửa đổi, bổ sung), NĐ 336/2025/NĐ-CP (bãi bỏ một phần)"; "Văn bản hợp nhất (0)". Lưu ý: Điều 25 NĐ 336 **không** nêu đích danh provision của NĐ 168 — nó chỉ bãi bỏ điều/khoản/điểm của NĐ 100/2019 (bản đã được 168 sửa đổi qua Điều 52), nên danh sách provision của 168 bị bãi bỏ phải suy ra qua chuỗi 336 → 100/2019 ← 168.
¹³ Đọc trực tiếp PDF gốc ngày 05/10/2026: [49-vbhn-vpqh.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/49-vbhn-vpqh.pdf) (66 trang; header: "LUẬT ĐƯỜNG BỘ — Luật Đường bộ số 35/2024/QH15 … được sửa đổi, bổ sung bởi: Luật số 118/2025/QH15 … có hiệu lực kể từ ngày 01 tháng 7 năm 2026") và [55-vbhn-vpqh.pdf](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf) (74 trang; header: "LUẬT TRẬT TỰ, AN TOÀN GIAO THÔNG ĐƯỜNG BỘ — … số 36/2024/QH15 … được sửa đổi, bổ sung bởi: Luật số 118/2025/QH15"; trang ký: "Số: 55/VBHN-VPQH, Hà Nội, ngày 23 tháng 3 năm 2026"). **Số hiệu VBHN-VPQH không chứa năm**, nên các số 49 và 55 trùng với VBHN của những năm trước (¹⁰). Phải định danh VBHN bằng số hiệu kèm ngày.
¹⁴ [congbao.chinhphu.vn — TT 51/2024/TT-BGTVT](https://congbao.chinhphu.vn/van-ban/thong-tu-so-51-2024-tt-bgtvt-43387.htm); vbpl (ItemID 173121) trạng thái "Còn hiệu lực", thay thế TT 54/2019/TT-BGTVT.
¹⁵ [moc.gov.vn — 74/2026/VBHN-TT-BXD (15/09/2026)](https://moc.gov.vn/vn/Pages/ChiTietVanBan.aspx?TypeVB=2&vID=5060); sửa đổi bởi [TT 09/2025/TT-BXD (13/6/2025, hl 01/7/2025)](https://moc.gov.vn/pl/pages/ChiTietVanBan.aspx?vID=436).
¹⁶ [congbao.chinhphu.vn — TT 12/2025/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-12-2025-tt-bca-44366.htm) (Công báo 471+472, 473+474/2025); vbpl "Còn hiệu lực".
¹⁷ [congbao.chinhphu.vn — VBHN 27/VBHN-BXD (12/06/2026), Công báo 352](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-27-vbhn-bxd-469765.htm); sửa đổi bởi TT 17/2026/TT-BXD (29/4/2026).
¹⁸ vbpl (tìm "14/VBHN-BCA"): "Văn bản hợp nhất số 14/VBHN-BCA ... để được phục hồi điểm giấy phép lái xe — Ngày ký xác thực 26/04/2025"; [TT 105/2026/TT-BCA](https://congbao.chinhphu.vn/van-ban/thong-tu-so-105-2026-tt-bca-470053.htm) (26/6/2026, hl 01/7/2026).
¹⁹ [vanban.chinhphu.vn — TT 36/2024/TT-BYT](https://vanban.chinhphu.vn/?classid=0&docid=211769&pageid=27160); vbpl ItemID 171712.
²⁰ ĐÃ XÁC MINH 06/10/2026: 41/VBHN-BCA (11/09/2025) có thật — CSDL Bộ Công an (vanban.bocongan.gov.vn, kèm file `Văn bản hợp nhất 41.2025.doc`) và xaydungchinhsach.chinhphu.vn; hợp nhất 79/2024 + 13/2025 + 51/2025 (không gồm 37/2026). File VBHN trong manifest. (Trước đó chỉ thấy qua luatvietnam.)
²¹ vbpl (tìm "18/VBHN-BCA", "19/VBHN-BCA"): 18/VBHN-BCA (quy trình điều tra, giải quyết TNGT) và 19/VBHN-BCA (tuần tra, kiểm soát) đều **ký xác thực 26/04/2025**.
²² [congbao.chinhphu.vn — TT 72/2025/TT-BXD](https://congbao.chinhphu.vn/van-ban/thong-tu-so-72-2025-tt-bxd-468850.htm) (31/12/2025, hl 31/12/2025); VBHN 29/VBHN-BXD ngày 12/06/2026 (nguồn moc.gov.vn/luatvietnam).
²³ [congbao.chinhphu.vn — TT 47/2024/TT-BGTVT](https://congbao.chinhphu.vn/van-ban/thong-tu-so-47-2024-tt-bgtvt-43619.htm) (15/11/2024, hl 01/01/2025); [TT 30/2024/TT-BGTVT](https://congbao.chinhphu.vn/van-ban/thong-tu-so-30-2024-tt-bgtvt-42631.htm) đã **bị thay thế bởi 47/2024/TT-BGTVT**.

## Thông tư (khoảng 10–15, chọn theo nhóm câu hỏi)

| Nhóm câu hỏi | Số hiệu | Ban hành / hiệu lực | Sửa đổi bởi | VBHN (số hiệu + ngày) | Kiểm chứng |
|---|---|---|---|---|---|
| Biển báo, vạch kẻ đường | 51/2024/TT-BGTVT | 15/11/2024 / 01/01/2025 (thay thế 54/2019/TT-BGTVT) | chưa phát hiện | chưa thấy VBHN | ✅ ¹⁴ |
| Tốc độ, khoảng cách | 38/2024/TT-BGTVT | 15/11/2024 / 01/01/2025 | 09/2025/TT-BXD (13/6/2025, hl 01/7/2025) | **74/2026/VBHN-TT-BXD ngày 15/09/2026** | ✅ ¹⁵ |
| Sát hạch, cấp GPLX | 12/2025/TT-BCA | 28/02/2025 / 01/03/2025 | chưa có văn bản sửa đổi (mới có dự thảo, bocongan.gov.vn 12/2025) | chưa thấy VBHN | ✅ ¹⁶ |
| Đào tạo lái xe | 14/2025/TT-BXD | 30/6/2025 / 01/9/2025 | 17/2026/TT-BXD (29/4/2026) | **27/VBHN-BXD ngày 12/06/2026** (Công báo 352) | ✅ ¹⁷ |
| Phục hồi điểm GPLX | 65/2024/TT-BCA | 12/11/2024 / 01/01/2025 | 13/2025/TT-BCA (hl 01/3/2025); **105/2026/TT-BCA** (26/6/2026, hl 01/7/2026) | **14/VBHN-BCA ngày ký xác thực 26/04/2025** — chưa gồm sửa đổi 2026 | ✅ ¹⁸ |
| Sức khỏe người lái | 36/2024/TT-BYT | 16/11/2024 / 01/01/2025 (thay thế 24/2015/TTLT-BYT-BGTVT) | chưa phát hiện | chưa thấy VBHN | ✅ ¹⁹ |
| Đăng ký xe, biển số | 79/2024/TT-BCA | 15/11/2024 / 01/01/2025 | 13/2025/TT-BCA; 51/2025/TT-BCA (hl 01/7/2025); **37/2026/TT-BCA** (24/4/2026, hl 08/6/2026); **62/2026/TT-BCA** (18/5/2026, hl 18/5/2026). vbpl: "Hết hiệu lực một phần" | 41/VBHN-BCA (11/9/2025) ✅ (hợp nhất 79 + 13/2025 + 51/2025) | ✅ ²⁰ |
| Đăng ký xe, biển số | 51/2025/TT-BCA | 30/6/2025 / 01/7/2025 | còn hiệu lực | nằm trong VBHN của 79/2024 | ✅ ²⁰ |
| Tuần tra, dừng xe | 73/2024/TT-BCA | 15/11/2024 / 01/01/2025 | 13/2025/TT-BCA (Điều 11, hl 01/3/2025) | **19/VBHN-BCA ngày ký xác thực 26/04/2025** | ✅ ²¹ |
| Tai nạn giao thông | 72/2024/TT-BCA | 13/11/2024 / 01/01/2025 | 13/2025/TT-BCA (Điều 10, hl 01/3/2025) | **18/VBHN-BCA ngày ký xác thực 26/04/2025** | ✅ ²¹ |
| Vận tải | 36/2024/TT-BGTVT | 15/11/2024 / 01/01/2025 | 72/2025/TT-BXD (31/12/2025); 24/2026/TT-BXD ❓ | **29/VBHN-BXD ngày 12/06/2026** | ✅ ²² |
| Vận tải | 72/2025/TT-BXD | 31/12/2025 / 31/12/2025 | sửa 36/2024, 40/2024, 41/2024/TT-BGTVT và 22/2014/TT-BGTVT | — | ✅ ²² |
| Đăng kiểm, khí thải | **47/2024/TT-BGTVT** | 15/11/2024 / 01/01/2025 | 71/2025/TT-BXD (Chương VII); 24/2026/TT-BXD (Chương III) | chưa thấy VBHN | ✅ ²³ |
| ~~30/2024/TT-BGTVT~~ | ❌ đã hết hiệu lực, bị 47/2024/TT-BGTVT thay thế | — | — | — | ❌ ²³ |

## Đơn vị index v1 (tổng hợp)

Đây là danh sách cụ thể sẽ ingest ở P1, theo ADR-0002. Mỗi dòng là một đơn vị index: nếu có VBHN thì index VBHN; nếu không có VBHN, hoặc văn bản sửa đổi ra **sau** ngày của VBHN, thì index văn bản sửa đổi đó riêng và gắn trạng thái hiệu lực ở mức provision (ký hiệu **+P**).

| # | Đơn vị index | Bao gồm | +P (văn bản sửa đổi chưa có trong text được index) |
|---|---|---|---|
| 1 | 49/VBHN-VPQH (03/2026) | Luật 35/2024 + 118/2025 | — |
| 2 | 55/VBHN-VPQH (23/03/2026) | Luật 36/2024 + 118/2025 | — |
| 3 | 151/2024/NĐ-CP (gốc) | — | 184/2025, 236/2026 |
| 4 | 58/VBHN-BXD (02/07/2026) | NĐ 158/2024 + 218/2026 | — |
| 5 | 94/2026/NĐ-CP | thay 160/2024 | — |
| 6 | 65/2026/VBHN-BXD (27/08/2026) | NĐ 165/2024 + 243/2025 + 241/2026 | — |
| 7 | 168/2024/NĐ-CP (gốc) | — | 238/2026 (đồng thời kiểm tra tác động gián tiếp của 336/2025 qua Điều 52) |
| 8 | 336/2025/NĐ-CP | — | — |
| 9 | 51/2024/TT-BGTVT | — | — |
| 10 | 74/2026/VBHN-TT-BXD (15/09/2026) ¹⁵ | TT 38/2024 + 09/2025 | — |
| 11 | 12/2025/TT-BCA | — | — |
| 12 | 27/VBHN-BXD (12/06/2026) | TT 14/2025 + 17/2026 | — |
| 13 | 14/VBHN-BCA (26/04/2025) | TT 65/2024 + 13/2025 | **105/2026/TT-BCA** (VBHN có trước văn bản sửa đổi) |
| 14 | 36/2024/TT-BYT | — | — |
| 15 | 41/VBHN-BCA (11/09/2025) ✅ | TT 79/2024 + 13/2025 + 51/2025 | **37/2026/TT-BCA, 62/2026/TT-BCA** (cả hai sửa 79/2024 sau ngày VBHN) |
| 16 | 19/VBHN-BCA (26/04/2025) | TT 73/2024 + 13/2025 | — |
| 17 | 18/VBHN-BCA (26/04/2025) | TT 72/2024 + 13/2025 | — |
| 18 | 29/VBHN-BXD (12/06/2026) | TT 36/2024/TT-BGTVT + 72/2025 + 24/2026 (VBHN liệt kê cả 24/2026 ở mục 2, đối chiếu 07/10/2026 — xem ticket 07) | — |
| 19 | 47/2024/TT-BGTVT | — | 71/2025/TT-BXD (Chương VII), 24/2026/TT-BXD (Chương III) |

Những ô ❓ đã chốt hết khi tải file ở P1 (xem manifest và ghi chú Nhóm B).

## Nghi vấn

- 35/2024/TT-BGTVT (đào tạo, sát hạch): có thể đã bị 12/2025/TT-BCA và 14/2025/TT-BXD thay thế. Mới là suy đoán, chưa kiểm chứng.
- **Nhóm B đã chốt 06/10/2026 (từ file tải về):** (1) TT 37/2026/TT-BCA có thật (hl 08/06/2026, Chương I sửa 79/2024, Chương II sửa 82/2024) nhưng **không** sửa 47/2024 → đơn vị 19 bỏ +P 37/2026, thay bằng 71/2025/TT-BXD (Chương VII sửa 47/2024) và 24/2026/TT-BXD (Chương III sửa 47/2024); 37/2026 giữ làm +P đơn vị 15. Phát hiện thêm 62/2026/TT-BCA (hl 18/05/2026, Điều 7 sửa 79/2024) → +P đơn vị 15. (2) TT 24/2026/TT-BXD có thật (hl 01/06/2026, sửa 36/2024, 72/2025 và 47/2024); **SỬA 07/10/2026:** VBHN 29/VBHN-BXD (12/06/2026) hợp nhất cả 24/2026 (header VBHN mục 2 + nội dung Điều 14/15 của 24/2026 có trong Điều 38 của VBHN — xem ticket 07) → 24/2026 chỉ còn là +P của đơn vị 19. (3) VBHN 41/VBHN-BCA đã xác minh (xem ²⁰). (4) các dòng "chưa thấy VBHN" giữ nguyên sau khi quét: 51/2024, 12/2025, 36/2024/TT-BYT, 47/2024.
- ~~ADR-0002 dựa trên số hiệu VBHN sai~~ → **Đã giải quyết:** 49/VBHN-VPQH và 55/VBHN-VPQH (03/2026) đúng là VBHN của hai Luật. Kết luận ❌ trước đó là do nhầm với VBHN cũ trùng số (¹⁰, ¹³). ADR-0002 giữ nguyên.
- ~~ADR-0002 addendum cần sửa~~ → **Đã sửa:** các cặp cần gắn trạng thái theo provision là 168 ↔ 238/2026 và 151 ↔ 184/2025 + 236/2026. Cặp 165 ↔ 241 không cần nữa vì đã có 65/2026/VBHN-BXD. Với 336/2025: Điều 25 bãi bỏ các provision của NĐ 100/2019, không nêu đích danh provision nào của 168 → ở P1 kiểm tra xem điều này có ảnh hưởng gì ngoài Điều 52 của 168 không (Điều 52 là điều 168 dùng để sửa NĐ 100/2019).
- **Nhóm A còn lại:** A1 mới kiểm tra mẫu 168 và 336 (có HTML toàn văn); các văn bản lõi còn lại kiểm tra lúc tải file ở P1. A5 (danh sách Điều/Khoản của 168 bị 238/2026 sửa đổi/bãi bỏ — lấy từ điều khoản thi hành của 238/2026 khi có file) chưa làm.
- Nhóm B (Thông tư) đã tra 13 dòng — xem bảng trên.
- **Cấu trúc ngoài Điều/Khoản/Điểm** (từ file tải về 06/10/2026): TT sửa nhiều văn bản chia theo Chương (mỗi chương một TT — parser tách theo Chương trước); 51/2024/TT-BGTVT có Phụ lục/QCVN nặng (part p3–p5, 20–30MB). VBHN 14/18/19-VBHN-BCA chưa lấy được file (dùng văn bản thành phần). Chưa quyết cách tách provision (P1).
