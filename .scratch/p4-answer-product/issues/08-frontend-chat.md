# 08: Frontend React: trang chủ, chat, panel trích dẫn, guest localStorage

**What to build:** `frontend/` (React + Vite). Trang chủ theo mockup (+ màn của ticket 01 nếu có): ô hỏi, 4 câu gợi ý lấy từ dev set (không gold, sửa nhóm sai), **không** badge/số đếm corpus (ADR-0023), "Hướng dẫn" (modal tĩnh), dark mode bằng token CSS (cắt được). Chat: tiến trình SSE, bằng chứng hiện ngay khi có, câu trả lời với `[n]` bấm được, phần Căn cứ do UI render (địa chỉ, ngày hiệu lực, Ghi chú hiệu lực), panel nguyên văn (desktop phải, mobile sheet), banner cảnh báo + tô vàng số trượt, banner chế độ hạn chế, Từ chối, thông báo hết ngân sách/hạn mức, 👍/👎 + ghi chú. Guest: lịch sử ở localStorage, sidebar nhóm theo ngày, gửi 6 lượt gần nhất. **Mọi chức năng chưa có backend** (đính kèm ảnh, tra cứu văn bản trong ô nhập, Ctrl K, mục bị cắt) disabled, tooltip "(SẮP CÓ)". Dòng thông báo câu hỏi được lưu trong trace.

**Đọc trước:** [spec](../spec.md) (mục "API và SSE" — Bảng hợp đồng sự kiện SSE và Bảng quy ước lỗi/huỷ), [spec](../spec.md) (UI), `CONTEXT.md`, ADR-0011, ADR-0023, **mockup `docs/mockup/` 00–18** (nguồn HTML + token màu ở `docs/mockup/src/`, `shell.css`/`shell.js`).

**Chạy trên:** Ubuntu.

**Blocked by:** 07 (ticket 01 không chặn)

**Status:** ready-for-agent

**Bổ sung 16/10 (ADR-0025, lớp 5):** câu trả lời hiển thị **như văn bản** — chỉ biến `[n]` thành chip trích dẫn và giữ xuống
dòng / gạch đầu dòng; **không** render HTML hay markdown thô từ đầu ra model (chặn XSS). Áp cho cả câu trả lời lấy từ Câu trả
lời dựng sẵn (ticket 14).

- [ ] Chạy thật (skill `run`) luồng chính và đủ các trạng thái banner; ảnh chụp vào Comments — **CHƯA tick**: mới chụp với mock SSE (xem Comments), chưa chạy backend thật
- [x] Lịch sử guest còn sau khi tải lại trang — `frontend/dev/shoot.mjs` (mock): PASS "lịch sử guest còn sau reload", ảnh `05-desktop-sau-reload-lich-su.png`
- [x] Các mục "(SẮP CÓ)" hiện đúng tooltip — `shoot.mjs`: 6 phần tử `[data-soon]` đều `title="(SẮP CÓ)"` + button disabled; ảnh `01-desktop-trang-chu.png`
- [x] Bố cục mobile không cuộn ngang — `shoot.mjs` kiểm `scrollWidth <= innerWidth` ở 390px: trang chủ, sidebar, đã trả lời, panel sheet, cảnh báo, lỗi, hướng dẫn (ảnh `20`–`26`)

## Comments

### 31/10/2026 — Bốn banner chụp bằng backend THẬT (Arch)

Backend+frontend thật (uvicorn :8000, vite :5173, PG+Qdrant), không dùng `dev/mock-sse.mjs`. Dựng tình huống bằng
biến môi trường, không sửa code, không đốt lượt gọi model cho ba trạng thái đầu:

| Trạng thái | Cách dựng | Ảnh |
|---|---|---|
| Hết ngân sách | `DAILY_BUDGET_USD=0` (nhánh `budget`, chặn trước khi gọi LLM) | `34-real-banner-het-ngan-sach.png` |
| Hết hạn mức guest | `GUEST_HOURLY_LIMIT=0` → 429 `vuot_han_muc` | `35-real-banner-het-han-muc.png` |
| Hệ thống bận | `MAX_CONCURRENT_REQUESTS=1`, một lượt đang chạy → 429 `he_thong_ban` (log: `POST /api/chat 429`) | `36-real-banner-he-thong-ban.png` |
| Chế độ hạn chế | `docker compose stop qdrant` ⇒ dense lỗi, BM25 vẫn trả lời | `37-real-banner-che-do-han-che.png` |

Sau khi chụp đã khôi phục: backend chạy lại với môi trường thường (chỉ `APP_PROFILE=benchmark`), Qdrant `Up (healthy)`.

**Chưa tái hiện được banner "số trượt" với model hiện tại**: thử 2 câu ("nộp muộn 30 ngày" → truy hồi không ra căn cứ;
"không đội mũ + vượt đèn đỏ, tổng phạt" → mọi con số đều khớp nguyên văn). Không dựng được `answer_warning` một cách
chân thật trong 2 lượt thử nên dừng (hạn mức $2.96). Trạng thái này vẫn chỉ có ảnh mock `06-canh-bao-con-so.png`.
⇒ ô "Chạy thật … đủ các trạng thái banner" **giữ nguyên chưa tick** vì thiếu đúng trạng thái này.

### 16/10/2026 — P4-08 (Claude, nhánh `p4-08-frontend`)

**Quyết định stack (chủ dự án chốt 16/10):** React + Vite (ADR-0005) + TypeScript + Tailwind CSS 3.4 (khớp mockup `docs/mockup/src`, token màu = biến CSS trong `frontend/src/index.css`, sao từ `shell.css`) + npm (commit `package-lock.json`) + Vitest. Icon: `lucide-react` (cùng bộ icon với mockup). SSE: POST nên `fetch` + `ReadableStream` + parser tự viết (`src/lib/sse.ts`), không thêm thư viện.

**Test (Vitest, `npx vitest run`: 9 pass):** `src/lib/sse.test.ts` (parser: cắt giữa dòng/UTF-8/CRLF, bỏ comment + sự kiện lạ, khối cuối thiếu dòng trống); `src/components/AnswerView.test.tsx` (lớp 5 ADR-0025: HTML/markdown bị escape, `[n]` hợp lệ → chip, `[9]` ngoài 1..N giữ chữ, gạch đầu dòng, tô vàng đúng vị trí); `src/lib/turn.test.ts` (trace_id từ `done`, gửi 6 lượt gần nhất, nhóm sidebar theo ngày).

**Ảnh chụp — TẤT CẢ chụp với MOCK SSE** (`frontend/dev/mock-sse.mjs`, phát đúng chuỗi sự kiện theo bảng hợp đồng; nội dung chunk là minh hoạ), không có ảnh nào từ backend thật. Thư mục `.scratch/p4-answer-product/screenshots/p4-08/`: `01` trang chủ · `02` đang trả lời (tiến trình + bằng chứng) · `02b` đã dừng · `03` đã trả lời · `04`/`04b` panel + feedback · `05` sau reload · `06` cảnh báo con số · `07` chế độ hạn chế · `08` từ chối ngoài phạm vi · `09` từ chối không đạt cổng · `10` timeout · `11` lỗi hệ thống · `12` 429 bận · `13` 429 hết hạn mức · `14` xã giao · `15` hết ngân sách · `16` câu quá dài · `17` hướng dẫn · `18` dark + panel · mobile `20`–`26`.

**Chưa chạy backend thật:** cần khoá LLM trong `.env` (không đọc) và retriever nặng (Qdrant/embedding) — cấm trên Ubuntu. Chờ chủ dự án quyết (chạy trên Arch?).

### 16/10/2026 — Việc mở chuyển từ HANDOFF (kiến trúc sư)

- **HTTP 422 bị hiển thị như "mất kết nối".** Khi server từ chối câu quá dài/không hợp lệ bằng 422, frontend coi như lỗi mạng thay vì báo "câu hỏi quá dài/không hợp lệ" (cần phân biệt theo status/`code`, như đã làm với 429 ở `d58acb5`). Chưa sửa; kiểm lại trên `frontend/src` trước khi làm.

### 21/10/2026 — Chạy thật trên Arch (backend + frontend thật, không mock)

Hạ tầng: PostgreSQL (32040 provisions) + Qdrant (`traffic_law_chunks`) + CLIProxyAPI `127.0.0.1:8317` + `uvicorn
--factory traffic_law_chatbot.api:create_app` (:8000) + `npm run dev` (:5173, proxy `/api` → :8000). Lượt thật: 2 câu
(1 câu gợi ý trong trang chủ + 1 câu có địa chỉ pháp lý), không dùng mock SSE.

**Ảnh thật** (`.scratch/p4-answer-product/screenshots/p4-08/`): `27-real-trang-chu.png` · `28-real-dang-tra-loi.png`
(tiến trình + "Đã tìm thấy 10 điều khoản" + danh sách có "Hiệu lực từ") · `29-real-da-tra-loi.png` ("không tìm thấy
căn cứ") · `30-real-bang-chung-dang-viet.png` · `31-real-da-tra-loi-co-trich-dan.png` (chip `[3]` + "Căn cứ pháp lý" +
"Đã kiểm tra 1 trích dẫn với nguyên văn") · `32-real-panel-nguyen-van.png` (panel phải: địa chỉ pháp lý, hiệu lực
01/01/2025, nguyên văn, 3/10) · `33-real-sau-reload-lich-su-khach.png` (lịch sử khách còn sau reload, nhóm "Hôm nay").

**Đạt:** SSE tiến trình 5 bước; bằng chứng hiện ngay khi có (kèm "Hiệu lực từ"); `[n]` bấm được → panel nguyên văn;
Căn cứ pháp lý do UI render; 👍/👎/sao chép; tooltip `(SẮP CÓ)` + button disabled; lịch sử khách ở localStorage còn sau
reload; trace ghi vào PG thật (`traces` 1 dòng, `detail.cau_hoi_tho` + `model` + `chi_phi`, `latency_ms=24918`).

**Chưa có điều kiện chụp** (cần lượt gọi đắt hoặc dữ liệu đặc biệt, để lần sau): banner tô vàng số trượt, banner chế
độ hạn chế, 429 bận/hết hạn mức, hết ngân sách. ⇒ **ô "Chạy thật" vẫn CHƯA tick** (mới đạt luồng chính + banner
timeout).

**Phát hiện lúc chạy với model cũ — đã xử lý, giữ lại chỉ để tra vết:**
1. Timeout lượt: đã nâng `REQUEST_TIMEOUT_SECONDS` 60 → 180 s; model cũ (OAuth Antigravity) cũng không còn dùng.
2. Câu gợi ý "cà vẹt xe đi Campuchia": câu do LLM sinh trộn hai khái niệm; nguyên nhân gốc + câu viết lại ở ticket 17.
3. ~~Trích dẫn đúng định dạng nhưng sai khoản~~ — **do model cũ, không phải lỗi pipeline**: chạy lại 29/10 với
   `deepseek/deepseek-v4.1-flash-1017` trả đúng `Điều 7 Khoản 7 Điểm c` (ticket 17, Comments 29/10).

### 19/10/2026 — Hai việc mở từ HANDOFF §8

- **`refusal.reason="injection"`:** `TurnView.tsx` có nhánh riêng "Mình không xử lý được yêu cầu này" + gợi ý hỏi thẳng về luật
  giao thông; không nói lý do chặn (khỏi gợi ý cho người dò cách lách), không hiện danh sách "ngoài phạm vi". Kiểm: `tsc --noEmit`
  sạch, `vitest run` 12 passed; chưa chạy thật trên trình duyệt.
- **HTTP 422 → "mất kết nối": không sửa, không xảy ra từ UI.** Câu quá dài **không** trả 422: API trả SSE
  `refusal.reason="vuot_tran_do_dai"` (`api/app.py:211-238`), UI đã có câu riêng. 422 chỉ đến từ Pydantic (`api/schemas.py`): câu
  rỗng/chỉ khoảng trắng (Composer đã `trim()` và khoá nút gửi) hoặc `history` sai kiểu (UI tự dựng từ các lượt). Gặp 422 nghĩa là
  lỗi client, hiện "mất kết nối" chấp nhận được.
