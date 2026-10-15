# 01: Màn trả lời trên Stitch MCP (timebox 0,5 ngày)

**What to build:** Mockup hiện chỉ có trang chủ (`docs/mockup/00-home-start.png`). Dựng trên **Stitch MCP** các màn còn thiếu theo phong cách mockup: (1) đang trả lời (tiến trình SSE + danh sách bằng chứng); (2) đã trả lời, có dấu `[n]` và panel nguyên văn mở (desktop: panel phải; mobile: sheet trượt từ dưới); biến thể (3) banner cảnh báo con số chưa đối chiếu được + con số tô vàng, (4) banner chế độ hạn chế, (5) Từ chối. Trên mọi màn, chức năng chưa có backend ở trạng thái disabled, tooltip "(SẮP CÓ)". Badge trang chủ đổi chữ theo spec.

**Timebox 0,5 ngày; không chặn ticket 08** (trễ thì 08 code theo mockup trang chủ).

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (mục UI), mockup trang chủ.

**Chạy trên:** Máy nào cũng được (chỉ dùng Stitch MCP).

**Blocked by:** —

**Status:** done (chủ dự án duyệt 15/10/2026 — Trang chủ v6 làm gốc phong cách)

- [x] Có màn (1)–(5) trên Stitch, đường dẫn/ID project ghi vào `## Comments`
- [x] Ảnh xuất của các màn lưu ở `docs/mockup/` (tên rõ trạng thái)
- [x] Panel hiển thị địa chỉ theo thứ tự tự nhiên, ngày hiệu lực văn bản, Ghi chú hiệu lực dưới trích dẫn
- [x] Chủ dự án xem và đồng ý (ghi vào Comments)

## Comments

**14/10/2026 (pi, phiên Arch):** đã dựng đủ các màn còn thiếu trên project Stitch "Trợ lý luật giao thông — Mockup" (`12219483896834243305`, design system `assets/14399755381043049639`). Cách làm theo MEMORY: tải `htmlCode`, sửa tay, upload HTML bằng `upload_to_stitch.py` (mỗi lần upload tạo màn mới — `edit_screens` không lưu).

### Màn trên Stitch

| Màn | ID | Ảnh xuất |
|---|---|---|
| Trang chủ v3 (badge + gợi ý dev set + SẮP CÓ) | `9168889063901789650` | `docs/mockup/page-home-v3.png` |
| Cuộc trò chuyện — đang trả lời (5 bước + danh sách bằng chứng) | `11591446753769581311` | `docs/mockup/page-chat-streaming-evidence.png` |
| Cuộc trò chuyện — đã trả lời + panel nguyên văn (desktop) | `1348332777801457195` | `docs/mockup/page-chat-panel-nguyen-van.png` |
| Cuộc trò chuyện — cảnh báo con số chưa đối chiếu + tô vàng | `3241743470081379269` | `docs/mockup/page-chat-warning-so-chua-doi-chieu.png` |
| Cuộc trò chuyện — chế độ hạn chế | `2351183490372799402` | `docs/mockup/page-chat-che-do-han-che.png` |
| Cuộc trò chuyện — từ chối (ngoài phạm vi) | `15569781372903574642` | `docs/mockup/page-chat-tu-choi.png` |
| Cuộc trò chuyện — mobile, panel nguyên văn dạng sheet | `6197103604239174361` | `docs/mockup/page-chat-mobile-panel-nguyen-van.png` |

ID cũ bị thay bởi bản mới (không xoá được, coi như superseded): đang trả lời `808962325488574494`, `7838988591869605568`.

### Chi tiết theo ô kiểm

- **Màn (1) đang trả lời:** tiến trình 5 bước "Phân tích › Tra cứu › Bằng chứng › Viết › Kiểm tra trích dẫn" theo sự kiện SSE; danh sách bằng chứng (2 điều khoản, địa chỉ tự nhiên + ngày hiệu lực + ghi chú sửa đổi) xuất hiện ngay khi truy hồi xong, trước khi có câu trả lời; còn con trỏ stream và nút "Dừng tạo".
- **Màn (2) panel nguyên văn:** desktop panel phải 400px với: địa chỉ thứ tự tự nhiên "Điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP", ID máy, badge trạng thái provision, "Hiệu lực từ 01/01/2025", **Ghi chú hiệu lực** (văn bản đã bị NĐ 238/2026 sửa đổi, bổ sung — tra từ PG, `documents.status_note`), nguyên văn Điều 7 / Khoản 7 / Điểm c, chunk_id + hạng, "Mở toàn văn văn bản" ở trạng thái disabled **SẮP CÓ**. Mobile: sheet trượt từ dưới cùng nội dung.
- **Thẻ nguồn cả các màn:** đổi thành một chuỗi thứ tự tự nhiên kèm loại văn bản + ngày hiệu lực + dòng ghi chú hiệu lực dưới trích dẫn (nội dung trích thật từ corpus: `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc` — phạt 4–6 triệu, `Điều7.Khoản13.Điểmb` — trừ 04 điểm).
- **Màn (3) cảnh báo số:** banner "Một số con số chưa đối chiếu được với văn bản trích dẫn…" + con số trượt ("07 ngày") tô vàng, chip citation 3 kèm chú thích. Con số 07 ngày là dữ liệu mẫu cố ý không có trong chunk được trích để minh hoạ trạng thái.
- **Màn (4) chế độ hạn chế:** banner "Đang tra cứu ở chế độ hạn chế. Kết quả có thể thiếu…", nút chấm vàng, `Evidence.degraded`.
- **Màn (5) từ chối:** câu hỏi ngoài phạm vi ("Giá xăng…"), khối từ chối mẫu ghi phạm vi 50 văn bản · cập nhật 08/10/2026, kèm 3 chip gợi ý hỏi lại (không tốn lần gọi generator).
- **Trang chủ v3:** badge "50 văn bản giao thông đường bộ · cập nhật 08/10/2026" (theo mã Bản corpus); 4 câu gợi ý lấy nguyên văn từ `docs/gold/devset-v1-colloquial.jsonl`, nhóm đúng chủ đề: "Xử phạt vi phạm" (vượt đèn đỏ, bấm còi), "Thủ tục & phạt nguội" (phạt nguội qua camera, cà vẹt xe) — đã bỏ cặp "quá tốc độ" vào nhóm Giấy phép lái xe.
- **Disabled + tooltip:** "Đính kèm ảnh/biên bản", "Tra cứu văn bản", ô tìm kiếm Ctrl K (cả hai nháy trang chủ + hội thoại) và "Mở toàn văn văn bản" trong panel: disabled, `title="(Sắp có)"` và nhãn đẹp `SẮP CÓ` ngay trên pill để thấy trong ảnh tĩnh (tooltip tĩnh không chụp được).

### Còn thiếu

- **Dark mode chưa có** — tách sang vòng sau nếu chủ dự án muốn (timebox 0,5 ngày đã hết cho ~9 màn).
- **Chưa duyệt:** chờ chủ dự án xem ảnh ở `docs/mockup/` và các màn trên Stitch; đồng ý thì tick ô kiểm và đổi status ticket.

---

**15/10/2026 (pi, phiên Arch) — Trang chủ v4, phong cách mới:** chủ dự án thích frontend của aitracuuluat.vn (screenshot ở `docs/screenshot_frontend/`) và yêu cầu làm bản riêng: giữ bố cục gốc `docs/mockup/00-home-start.png` (sidebar lịch sử + hero + composer + gợi ý), mượn chất aitracuuluat. Chốt của chủ dự án: **chỉ trang chủ trước**, màu nhấn **teal/xanh ngọc phẳng — không gradient**, font **Be Vietnam Pro**.

- Màn: **"Trợ lý luật giao thông — Trang chủ v4 (teal, Be Vietnam Pro)"** ID `2250371016614024592` (bản trước `11040751256679418267` thiếu footer trong khung, coi là superseded). Ảnh xuất: `docs/mockup/page-home-v4-teal.png`; nguồn HTML `.stitch/designs/home-v4.html`.
- Đã mượn từ aitracuuluat: nền trắng sữa + chấm bi nhạt, chip teal nhạt/chữ teal, nút gửi tròn teal, gợi ý dạng **dòng danh sách** có icon bút + chip "Hỏi thử" bên phải (thay thẻ 2 cột), nhãn nhóm chữ hoa nhạt. Giữ của chúng ta: logo đèn 3 màu, lịch sử hội thoại, thẻ Khách, badge "50 văn bản giao thông đường bộ · cập nhật 08/10/2026", 4 câu gợi ý từ dev set, quy tắc disabled + "(SẮP CÓ)" (Đính kèm ảnh/biên bản, Tra cứu văn bản, Ctrl K).
- Bảng màu phẳng (không gradient): primary `#0E9488` (hover `#0B7C72`), ink `#0F2E30`, nền `#F7FAFA`, viền `#E4EEED`, chip `#E9F6F5`, chữ phụ `#51656C`.
- **Chờ chủ dự án:** duyệt phong cách mới thì quyết định có roll sang 7 màn hội thoại/panel không (bản chat hiện vẫn IBM Plex Sans + xanh dương).

**15/10/2026 — Trang chủ v5 (chốt màu của chủ dự án):** chủ dự án chọn **quay lại gam xanh dương, nhưng vừa phải — không đậm**, hài hoà với nền trắng; đồng thời **bỏ badge "50 văn bản…"** ở trang chủ.

- Màn: **"Trợ lý luật giao thông — Trang chủ v5 (blue vừa, Be Vietnam Pro)"** ID `673669541860603742` (không badge). ID trước bị thay: `18084371193456579002` (v5 còn badge), `2250371016614024592` (v4 teal — chỉ còn là tham chiếu). Ảnh xuất: `docs/mockup/page-home-v5-blue.png`; nguồn `.stitch/designs/home-v5.html`.
- Bảng màu phẳng (không gradient): primary `#3B82F6` (blue-500, hover `#2563EB`), ink `#17233D`, nền `#F8FAFC`, viền `#E6EEF6`, chip "Hỏi thử" `#EFF6FF`/`#2563EB`. Font giữ **Be Vietnam Pro**; bố cục giữ nguyên v4 (sidebar + hero + composer + gợi ý dạng dòng có chip).

**15/10/2026 — Trang chủ v6 (blue pastel) + ADR-0023:** chủ dự án chốt tiếp: (1) blue **dịu nhẹ / pastel hơn**; (2) **bỏ hẳn câu "50 văn bản … · cập nhật 08/10/2026" khỏi frontend** — đã chốt thành **ADR-0023** (`docs/adr/0023-remove-corpus-count-from-frontend.md`) và sửa spec P4 mục UI (thay điều badge bằng quy chiếu ADR-0023).

- Màn dùng làm gốc: **"Trang chủ v6 (blue pastel, Be Vietnam Pro)"** ID `15997858390773088230`, ảnh xuất `docs/mockup/01-home-v6-blue-pastel.png`, nguồn `.stitch/designs/home-v6.html`. Tham chiếu bị thay: v5 `673669541860603742`, v5-có-badge `18084371193456579002`, v4 teal `2250371016614024592`.
- Bảng màu v6 (phẳng, không gradient): primary `#60A5FA` (blue-400, hover `#4D94F2`), ink `#2E3E58`, nền `#FAFCFE`, viền `#EDF3FB`, chip "Hỏi thử" `#F2F7FE`/`#4D94F2`.
- **Việc nối theo ADR-0023 khi roll phong cách sang màn khác:** sửa màn "Từ chối" (`15569781372903574642`) — hiện câu từ chối còn nêu "50 văn bản (cập nhật 08/10/2026)"; phải đổi thành mô tả phạm vi bằng lời, không số đếm/ngày.

**15/10/2026 — ROLL v6 SANG 7 MÀN HỘI THOẠI (đã làm, chủ dự án duyệt "làm 1, 2"):** cả 7 màn chuyển sang **blue pastel + Be Vietnam Pro** (cùng bảng màu Trang chủ v6). Cách làm: swap bảng màu + font trên HTML rồi upload lại (mỗi lần upload tạo màn mới).

| Màn | ID mới (dùng làm gốc) | ID cũ (superseded) |
|---|---|---|
| Đang trả lời | `6078239319028810769` | `11591446753769581311` |
| Panel nguyên văn (desktop) | `4067330738190538743` | `1348332777801457195`, `8752714896543866113`, `7945779893733910219` |
| Cảnh báo con số | `14423470053585239437` | `3241743470081379269`, `9151191990863872128`, `12708044409540979287` |
| Chế độ hạn chế | `3608599791073448712` | `2351183490372799402` |
| Từ chối | `4940227511215880923` | `15569781372903574642` |
| Mobile, panel sheet | `12789148824852541199` | `6197103604239174361` |

- Màn "Từ chối" đã sửa theo **ADR-0023**: bỏ "cơ sở dữ liệu gồm 50 văn bản (cập nhật 08/10/2026)", thay bằng "(luật, nghị định, thông tư giao thông đường bộ)" — mô tả bằng lời, không số đếm/ngày.
- Ảnh xuất `docs/mockup/` (6 tệp chat) đã cập nhật theo bản mới; Ticket 08 (frontend) code theo bản blue pastel này.
- Nit đã vá: pill "Đính kèm ảnh/biên bản" / "Tra cứu văn bản" trong composer của 2 màn cột hẹp (panel, cảnh báo) từng xuống 2 dòng — đã thêm `whitespace-nowrap` và upload lại (ID mới ở bảng trên).

**15/10/2026 — CHỦ DỰ ÁN DUYỆT:** "duyệt" (chủ dự án, phiên Arch). Trang chủ v6 blue pastel là **gốc phong cách cho các màn sau**. Ticket đóng (`done`). Còn mở (không thuộc 4 ô kiểm): dark mode; quyết định roll v6 sang 7 màn hội thoại/panel; sửa màn "Từ chối" theo ADR-0023 khi roll.

**15/10/2026 — TINH CHỈNH HOME v5 (Chủ dự án chốt v5 blue vừa, Be Vietnam Pro):**
- Chủ dự án yêu cầu tinh chỉnh v5 để loại bỏ "AI slop" và hướng tới phong cách ChatGPT + Legal Research:
  1. P0: Bỏ hoàn toàn dotted background (dùng nền phẳng `#F8FAFC`).
  2. P0: Giảm card và viền xanh (gom gợi ý câu hỏi thành list nhóm tối giản, bỏ viền xanh/chip xanh "Hỏi thử" lặp lại trên từng hàng; làm sạch composer).
  3. P1: Tăng phân cấp typography (Be Vietnam Pro, thu nhỏ đèn hero cân đối 48px, tiêu đề 26px, phân cấp text sắc nét).
  4. P2: Chuẩn hóa radius (8px/12px) và spacing.
  5. Tuân thủ ADR-0023: không hiển thị badge đếm văn bản corpus.
- Đã upload screen mới: `4738846550568229222` ("Trợ lý luật giao thông — Trang chủ v5 (tinh giản: không dots, giảm card viền xanh)").
- Ảnh render: `docs/mockup/page-home-v5-blue.png`. Nguồn HTML: `.stitch/designs/home-v5.html`.

**15/10/2026 — TINH CHỈNH PRODUCTION & CHUẨN HÓA ĐỘ PHÂN GIẢI 1920 × 1080 PX:**
Thực hiện 4 tinh chỉnh đạt chuẩn Production và khử AI slop trên toàn bộ các màn hình:
1. **Ẩn thông tin kỹ thuật nội bộ (Internal Metadata Leak):** Đã loại bỏ dòng ID máy (`168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`) và `chunk_id / hạng 1` khỏi Panel trích dẫn và Mobile sheet; người dùng phổ thông chỉ thấy địa chỉ pháp lý tự nhiên và nguồn Công báo điện tử.
2. **Đồng bộ Avatar Bot:** Đổi toàn bộ icon bot tối màu cũ sang icon vector phẳng nền `slate-900` sắc nét, đồng bộ với Trang chủ v5.
3. **Bổ sung dòng trạng thái đối soát (ADR-0011):** Thêm huy hiệu xác minh phía trên câu Kết luận (`✓ Đã đối soát 2 căn cứ pháp lý từ Công báo` hoặc cảnh báo đối soát một phần) nhằm khẳng định cơ chế kiểm chứng chống ảo giác.
4. **Nút "Báo lỗi trích dẫn" (ADR-0004):** Thay icon xoay vòng (Regenerate) bằng nút `Báo lỗi trích dẫn` (icon flag), phù hợp với kiến trúc Deterministic Retrieval (cùng câu hỏi ra cùng kết quả).
5. **Normalization & Typography:** Xóa bỏ toàn bộ pixel lẻ (`text-[10.5px]`, `py-0.2`,...), snap lưới 4px/8px, giới hạn độ dài dòng đọc `max-w-[65ch]`.
6. **Kích thước ảnh xuất:** Toàn bộ 6 màn Desktop xuất chuẩn **1920 × 1080 px** Full HD; 1 màn Mobile xuất chuẩn **412 × 915 px**.

| Tệp | Màn | Screen ID mới | Ảnh xuất (docs/mockup/) |
|---|---|---|---|
| home-v5.html | Trang chủ v5 — blue vừa / Be Vietnam Pro | `4738846550568229222` | page-home-v5-blue.png (1920x1080) |
| chat-panel.html | Cuộc trò chuyện — panel nguyên văn (desktop) | `902298676024556752` | page-chat-panel-nguyen-van.png (1920x1080) |
| chat-streaming.html | Cuộc trò chuyện — đang trả lời (tiến trình 5 bước) | `6617146208433251569` | page-chat-streaming-evidence.png (1920x1080) |
| chat-warning.html | Cuộc trò chuyện — cảnh báo con số (banner amber) | `14106646215892056934` | page-chat-warning-so-chua-doi-chieu.png (1920x1080) |
| chat-restricted.html | Cuộc trò chuyện — chế độ hạn chế (banner xám/vàng) | `12270018288821734710` | page-chat-che-do-han-che.png (1920x1080) |
| chat-refusal.html | Cuộc trò chuyện — từ chối (ADR-0023) | `2641733568819060832` | page-chat-tu-choi.png (1920x1080) |
| chat-panel-mobile.html | Cuộc trò chuyện — mobile panel sheet | `12926514663135696638` | page-chat-mobile-panel-nguyen-van.png (412x915) |

**15/10/2026 — CHUYỂN SANG MOCKUP LOCAL (chủ dự án + claude):** chủ dự án bỏ Stitch, xoá các ảnh cũ ở `docs/mockup/` (v3, v4, v5, 6 ảnh chat), giữ `00-home-start.png` (gốc) và v6 làm gốc phong cách; mượn UI/UX aitracuuluat.vn (`docs/screenshot_frontend/`). Bộ mới dựng bằng HTML + Tailwind CDN, chụp bằng Chrome headless (`docs/mockup/src/render.sh`).

- Quy tắc chủ dự án chốt: 90% trung tính / 10% nhấn **xanh pastel `#60A5FA`** (không dùng `#2563EB`); viền 1px thay đổ bóng, không glow/gradient; bo ≤12px; vùng đọc ≤70ch; Be Vietnam Pro + JetBrains Mono cho số hiệu văn bản; `tabular-nums`; chỉ Lucide; không lộ biến nội bộ ngoài admin. Giữ quy tắc "Sắp có" của spec; **không** thêm bộ lọc phương tiện.
- Màn (ảnh `docs/mockup/NN-*.png`, nguồn `docs/mockup/src/NN-*.html`): 01 trang chủ · 02 đang trả lời · 03 đã trả lời · 04 panel nguyên văn · 05 cảnh báo con số · 06 chế độ hạn chế · 07 từ chối + xã giao + hết lượt Khách · 08 mobile sheet · 09 văn bản pháp luật · 10 modal Hướng dẫn · 11 lỗi (timeout/429/hết ngân sách) · 12 mobile trang chủ · 13 mobile sidebar · 14 đăng nhập · 15 cài đặt · 16 góp ý 👎 · 17 admin trace · 18 dark mode (màn 04).
- Màu là token CSS (`shell.css` `:root` / `[data-theme="dark"]`) để ticket 08 dùng lại cho dark mode.
- Giả định chờ chủ dự án chốt: câu chữ các thông báo (11, 14–16), mật khẩu tối thiểu 8 ký tự, ngày ban hành 27/06/2024 của Luật 35/2024 và 36/2024 (chưa đối chiếu).
