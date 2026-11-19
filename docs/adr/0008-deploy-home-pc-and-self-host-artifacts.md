---
status: accepted
date: 2026-10-05
---

# Bản public chạy trên PC nhà qua Cloudflare Tunnel; bản tự host dùng artifact dựng sẵn

Bản public chạy trên PC của chủ dự án (Ryzen 5600, 32GB, GTX 1660S 6GB), mở ra internet qua Cloudflare Tunnel, với profile `gpu` để có reranker. Lý do: miễn phí, và chất lượng retrieval khớp với bản được đo trong đồ án. Người tự host chạy `docker compose` với profile `cpu` (mặc định, không reranker), `gpu`, hoặc `local-llm` (thêm Ollama). Họ tải artifact dựng sẵn (snapshot Qdrant, ~~thư mục index BM25 tự viết (ADR-0014)~~ (bỏ: xem addendum 08/10/2026), corpus jsonl) bằng `make bootstrap` thay vì tự ingest và embed.

## Consequences

- Uptime của bản public phụ thuộc vào PC nhà (GTX 1660S là host chính). Phương án tối ưu deploy (VPS, cloud GPU) sẽ xem lại nếu còn thời gian sau freeze: sau khi hệ thống xong, thử nghiệm thuê máy cloud GPU (mức 3090) chạy thử; nếu ổn thì để nó làm host thay cho PC nhà.
- Bản public bắt buộc có: guest với hạn mức thấp theo IP; tài khoản email/mật khẩu (JWT trong cookie httpOnly `SameSite=Strict`, sống 7 ngày, không có refresh token: token bị lộ vẫn dùng được tới khi hết hạn); rate limit; trần ngân sách LLM theo ngày; CORS giới hạn domain; câu miễn trừ trách nhiệm pháp lý.
- Tài khoản v1 không xác minh email và không có chức năng quên mật khẩu, vì cả hai đều cần dịch vụ SMTP. Số lần đăng ký bị giới hạn theo IP; chủ dự án đặt mật khẩu tạm qua trang admin, và người dùng tự đổi mật khẩu khi đã đăng nhập (phải nhập mật khẩu cũ). Xác minh email và đặt lại mật khẩu qua SMTP để sau v1.
- Trang admin là các trang React trong frontend, gọi `/api/admin/*`, và truy cập được từ internet. Mọi endpoint admin kiểm role ở server, không chỉ ẩn trên UI. Admin đầu tiên được tạo bằng lệnh CLI trong container backend; không tự phong admin theo email hay theo người đăng ký đầu tiên, vì email không được xác minh. Ngoài kiểm role, giới hạn đăng nhập sai và mật khẩu mạnh, `/admin` và `/api/admin/*` được đặt sau Cloudflare Access để phải xác thực ở tầng hạ tầng trước khi tới app; nếu ở P5 kiểm thấy gói miễn phí không hỗ trợ chắn theo đường dẫn thì chỉ giữ các lớp bảo vệ trong app.
- Trace lưu nguyên văn câu hỏi và câu trả lời của mọi người dùng, kể cả guest, để phân tích lỗi và so với gold set; UI thông báo rõ việc này, và dữ liệu được xoá sau khi bảo vệ đồ án. Nghĩa vụ pháp lý về dữ liệu cá nhân chưa tra; phải tra trước khi mở bản public.
- Deploy chạy thủ công; không chạy lệnh dọn volume (`docker system prune --volumes`).
- Reranker chạy trên CPU quá chậm (khoảng 47 s/câu theo đo của TRAFFIC_LAW_LLM_RAG_AGENTIC), nên profile `cpu` tắt reranker.
- **Addendum 08/10/2026 (artifact):** artifact gồm snapshot Qdrant, corpus jsonl và `chunks.jsonl` (chunk sẵn sàng index, đã áp trạng thái hiệu lực, mang mã Bản corpus); **không còn thư mục index BM25**: chỉ mục BM25 được dựng lại lúc khởi động từ `chunks.jsonl`. Đo trên Ubuntu 4 nhân, dựng lại cả chunk hoá mất khoảng 5,6 s và RAM đỉnh 524 MB (khởi động từ `chunks.jsonl` đo được khoảng 0,8 s và RAM đỉnh 156 MB, ticket P3-02); nạp pickle chỉ nhanh hơn khoảng 5 s nhưng gắn với phiên bản code và `pickle.load` không an toàn với file tải về. Nhờ `chunks.jsonl`, ranh giới chunk và ID chunk trong snapshot Qdrant không đổi theo phiên bản mã chunker hay tokenizer. `tokenizer.json` của model nhúng không nằm trong artifact mà được tải cùng model (kiểm SHA như hiện nay).

## Addendum 18/10/2026: hạn mức guest khi nhiều người dùng chung một mạng (demo)

Hạn mức guest tính **thuần theo IP** (`api/rate_limit.py`, `GUEST_HOURLY_LIMIT`, mặc định 20 câu/giờ/IP) và app chưa có định danh phiên nào
khác: frontend chỉ lưu lịch sử ở localStorage, không gửi id. Hệ quả: buổi demo 4–5 người ngồi cùng wifi/4G (một IP egress) chia nhau 20 câu/giờ,
mỗi người hết hạn mức sau khoảng 4 câu. Đây là nút thắt của demo, không phải token.

Chốt: **nới hạn mức theo IP là an toàn**, vì chốt chặn tiền là `DAILY_BUDGET_USD` chứ không phải số lượt. Với model rẻ (cỡ $0,002/lượt), trần
$5/ngày ≈ 2.500 lượt, hơn mười lần một buổi demo (~150 lượt); trường hợp xấu nhất chỉ làm hết ngân sách sớm chứ không tạo hoá đơn lớn.

- Ngày demo: nới `GUEST_HOURLY_LIMIT` (đề xuất 100) và nâng `DAILY_BUDGET_USD` (đề xuất 5); các biến khác giữ mặc định.
- Bản public: giữ `DAILY_BUDGET_USD` ở mức thấp và coi hạn mức theo IP là trần thô chống lạm dụng, **không** phải công cụ công bằng.
- Muốn công bằng giữa người dùng (mỗi người một hạn mức thay vì chia nhau một bucket IP) thì phải có định danh phiên: sinh `guest_id` (UUID ở
  localStorage, gửi qua header) và hạn mức theo `(ip, guest_id)`, IP giữ trần thô cao. Việc này làm **cùng ticket tài khoản P4-09**, không làm
  riêng; nếu bản public đông người thì đây là việc bắt buộc trước khi coi phần guest là xong.

## Addendum 14/11/2026: container hoá + một origin, giới hạn đăng nhập/đăng ký, lịch xoá trace

Bản gốc viết cho "PC nhà + Cloudflare Tunnel + CORS giới hạn domain + cookie `SameSite=Strict`". P8 chuyển sang stack container
một origin (`web` nginx phục vụ `frontend/dist` và proxy `/api`, vé 05). Addendum này chốt những chỗ **code đang lệch bản gốc**;
phần lịch sử phía trên giữ nguyên.

1. **Cookie `SameSite=Lax`, không phải `Strict`** — `api/auth.py` đặt `samesite="lax"` cho cả lúc đặt và xoá cookie. Lý do: một
   origin nên không có request cross-site nào cần cookie; `Lax` vẫn **không** gửi cookie trong POST cross-site (đúng thứ cần chặn
   cho CSRF, cùng lớp với kiểm role + CSRF header của admin), nhưng vẫn gửi khi người dùng **điều hướng top-level** vào `/admin`
   từ link ngoài (chat, email, tunnel) — với `Strict` lần điều hướng đó hiện ra như chưa đăng nhập. `Secure`/`HttpOnly`/7 ngày
   không đổi.
2. **Không CORS** — vì một origin: static và `/api` cùng một host, app không gắn `CORSMiddleware` và không có origin thứ hai để
   cho phép. Câu "CORS giới hạn domain" ở bản gốc được thay bằng quyết định này. Dev (`vite` cổng 5173) phải đi qua proxy của
   `vite`, không mở CORS trong app.
3. **Giới hạn đăng ký/đăng nhập theo IP** — **20 tài khoản/giờ/IP** và **10 lượt đăng nhập/phút/IP**, hai bucket riêng cùng cơ chế
   cửa sổ trượt với guest (`api/rate_limit.py`), vượt thì trả **429**. Hết cửa sổ là dùng lại bình thường: đây là chặn theo IP,
   **không** khoá tài khoản. Lý do: research 02 (14/11/2026, `.scratch/p8-mvp-ship/research/02-tunnel-sse.md`) chỉ ra
   `/api/auth/login` chưa có giới hạn nào; khi chưa có Cloudflare Access thì đây là lớp duy nhất chặn dò mật khẩu.
   - Hạn mức đăng ký đọc `REGISTER_HOURLY_LIMIT` (số nguyên > 0; thiếu, hỏng hay <= 0 thì dùng 20) nên hạ ngưỡng cho một buổi
     demo hay nâng lên không phải sửa mã. Ngưỡng 5 của vé 06 bị nâng lên 20 vì **phòng demo đi chung một IP NAT**: hội đồng thử
     đăng ký thì người thứ 6 bị 429 cả tiếng — rủi ro demo, không phải yêu cầu bảo mật. Đăng nhập vẫn 10/phút/IP, và chốt chặn
     tiền vẫn là `DAILY_BUDGET_USD`, nên 20 tài khoản/giờ/IP vẫn chặn spam tạo tài khoản.
   - Đánh đổi đã chấp nhận: trong cửa sổ, **mọi** lượt đăng nhập từ IP đó đều bị 429, kể cả lượt có mật khẩu đúng (60 s), và
     nhiều người sau cùng một IP egress (demo LAN, 4G) chia nhau bucket đăng nhập; hạn mức câu hỏi guest đã có cùng tính chất
     (addendum 18/10/2026).
4. **Cloudflare Access cho `/api/admin` — hoãn** — quick tunnel không hỗ trợ SSE nên phải named tunnel + zone; tunnel là stretch,
   demo chạy local + LAN (vé 02). Access chắn theo path `/api/admin` **được** trên gói miễn phí (~15–20 phút cấu hình), nhưng chỉ
   làm **sau khi `make up` local xanh** (vé 05). Trong lúc chưa có Access, lớp bảo vệ là: kiểm role ở server, CSRF header cho mọi
   endpoint ghi của admin (vé 04), giới hạn đăng nhập (mục 3), mật khẩu admin mạnh, cookie `Secure/HttpOnly/Lax`. **Trước khi mở
   cho người ngoài phải có Access, hoặc chủ dự án chấp nhận các lớp trong app là đủ.**
5. **Lịch xoá trace đã có** — `scripts/purge_traces.py --days 90 [--dry-run]` xoá `traces` cũ hơn 90 ngày và in số dòng; docstring
   có ví dụ systemd timer và cron. Bản gốc chỉ có câu SQL trong `db/migrations/002_app.sql`. **Chưa bật lịch trên host nào** (chưa
   có bản deploy) ⇒ hiện phải chạy tay; `feedback` xoá theo trace (`CASCADE`), `messages` giữ lại và chỉ mất `trace_id`.
6. **Nghĩa vụ PII: vẫn chưa kiểm** — bản gốc ghi "Nghĩa vụ pháp lý về dữ liệu cá nhân chưa tra". Vẫn chưa tra ⇒ chương đánh giá
   production-ready (`p6/09`) giữ nhãn **chưa kiểm** cho ô này. Job xoá trace là dọn dữ liệu, **không** thay cho việc tra nghĩa vụ.
7. **Copy UI nói đúng sự thật** — UI thôi ghi "Câu hỏi được lưu ẩn danh": `frontend/src/App.tsx`, `components/Composer.tsx`,
   `components/GuideModal.tsx` nay ghi câu hỏi được lưu để cải thiện chất lượng, tài khoản thì gắn email, dữ liệu xoá sau khi bảo vệ
   đồ án (IP chỉ lưu dạng băm) — khớp mục "Trace lưu nguyên văn câu hỏi…" của bản gốc.


## Addendum 14/11/2026 (b): hạn mức demo + model chốt sau đo thật

Sau khi vé 05 (một origin) merge, chủ dự án duyệt chi phí < $0,3 (14/11/2026) và đo trên main:

- **Model**: `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017` (chính), `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash` (đúng **một**). Loại `xiaomi/mimo-v2.6-flash` vì p95 **188,5 s** > `REQUEST_TIMEOUT_SECONDS=180`; loại `qwen/qwen3.7-flash` vì 429 upstream. Bảng 10 câu/model ở `.scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md` (Comments 14/11).
- **Hạn mức demo**: `GUEST_HOURLY_LIMIT=200`, `DAILY_BUDGET_USD=1.0`, `ACCOUNT_DAILY_LIMIT=100`, `MAX_CONCURRENT_REQUESTS=6`; bắt buộc `APP_PROFILE=demo`, `LLM_ANALYZER_EFFORT=low`, `LLM_GENERATOR_EFFORT=low`.
- **Diễn tập 150 lượt** (30 câu dev × 5, 5 luồng, Jev bật, local): 150/150 HTTP 200, 145 answer + 5 refusal lớp 1, không 429/budget; **$0,098988**; latency p50 7.505 ms / p95 17.754 ms. Fallback thật (ép 429 model chính) trả `status=answer` với `model.generator=z-ai/glm-5.3-flash`, $0,000258.
- **Lớp 4 Jev** trên 40 câu red-team: **24/40 (60%) bị chặn**, 3 lớp 1, 13 qua; nhóm (g) 0/6 bị chặn; $0,013807. Tổng đo B2+B3+lớp 4 ≈ **$0,113** (< $0,3).
- **Chưa đo**: một lượt >120 s qua Cloudflare edge (125 s) — heartbeat vé 09 đã có, cần diễn tập tunnel; ghi ở vé 07/08.

## Addendum 16/11/2026: phiên quản trị tách rời khỏi phiên chat

P9 tách trang quản trị thành ứng dụng riêng ở `/admin/`. Addendum này chốt phần **phiên** (`api/auth.py`, `api/admin_session.py`).

1. **Cookie riêng `tlc_admin`** — `path=/api/admin` nên trình duyệt chỉ gửi tới API quản trị (request chat không mang nó, và ngược
   lại); `Max-Age=28800` khớp `exp` JWT 8 giờ; `Secure` theo `COOKIE_SECURE`, `HttpOnly`, `SameSite=Lax` như cookie chat. Phiên
   quản trị 8 giờ là bảo đảm riêng, không kế thừa hạn 7 ngày của chat.
2. **`require_admin` chỉ đọc cookie quản trị** — bỏ hẳn nhánh nhận `tlc_session` (không giai đoạn chuyển tiếp). Chấp nhận cookie
   chat là vô hiệu hoá chính bảo đảm 8 giờ: một tài khoản admin đăng nhập chat từ tuần trước vẫn mở được `/api/admin` cả tuần.
3. **Claim `typ` bắt buộc** — hai phiên dùng chung `JWT_SECRET`, nên chỉ có `sub`/`exp` thì đổi tên cookie chat thành `tlc_admin` là
   mở được đường quản trị (đã dựng lại: 200 trước bản vá, 401 sau). `_account_of_cookie` từ chối token sai loại y như token hỏng;
   chiều ngược lại cũng đóng: token quản trị trong cookie chat chỉ là guest.
4. **Hệ quả khi deploy**: mọi token phát hành **trước** bản này không có `typ` ⇒ bị từ chối; người dùng và admin đăng nhập lại một
   lần (`deploy/README.md` §"5 lệnh chạy tay"). Không cần xoá cookie tay, cũng không đổi `JWT_SECRET`.
5. **Bucket `admin_login` riêng** — 10 lượt/phút/IP, tách khỏi bucket `login` của chat: dùng chung bucket thì dò mật khẩu ở
   `/api/admin/session` cũng mở khoá luôn đăng nhập của người hỏi luật. Vượt ngưỡng trả 429 như bucket chat.
