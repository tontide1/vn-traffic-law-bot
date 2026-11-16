**Status:** ready-for-agent

# P9 — Trang quản trị thành ứng dụng riêng, và composer mở rộng theo câu hỏi

## Problem Statement

Người vận hành sản phẩm (chủ dự án) hiện phải dùng chung một ứng dụng với người hỏi luật: trang quản trị là một trạng thái
`view` trong app chat, cùng bundle JavaScript, cùng modal đăng nhập, cùng cookie phiên 7 ngày. Hệ quả:

- Mã trang quản trị được tải xuống cho **mọi khách** vào web, làm bundle chat phình và mở thêm bề mặt tấn công.
- Không thể triển khai/vận hành phần quản trị độc lập: sửa một tab là phải build và deploy lại cả chatbot.
- Phiên quản trị dùng chung cookie chat: một admin đăng nhập qua chat giữ quyền quản trị **7 ngày**, không giới hạn đường
  đi (path), không rút ngắn thời gian sống.
- Khi soạn câu hỏi dài, hộp soạn tin chỉ cao 2 dòng và cuộn bên trong, người dùng không đọc lại được câu hỏi trước khi gửi.

## Solution

Tách trang quản trị thành **một ứng dụng riêng** phục vụ tại `/admin/`: màn đăng nhập riêng, sidebar riêng, đúng năm tab
nghiệp vụ hiện có (Tài khoản, Trace, Feedback, Chi phí, Cấu hình). Ứng dụng là một container riêng nhưng **cùng origin** với
API, dùng **phiên quản trị riêng**: cookie chỉ gửi tới `/api/admin`, sống 8 giờ, chỉ tài khoản quản trị đăng nhập được, và
cookie chat **không** được chấp nhận ở đường quản trị. Ứng dụng chat **không còn** mã hay nút nào của trang quản trị.
Composer của chat mở rộng tới sáu dòng theo **nội dung** câu hỏi rồi mới cuộn bên trong.

## User Stories

1. Là chủ dự án, tôi muốn mở `/admin/` và thấy màn đăng nhập riêng, để phần vận hành không trộn với sản phẩm cho người hỏi luật.
2. Là chủ dự án, tôi muốn đăng nhập bằng email và mật khẩu quản trị, để vào thẳng trang quản trị mà không phải qua giao diện chat.
3. Là chủ dự án, tôi muốn phiên quản trị chỉ sống 8 giờ, để một máy dùng chung không giữ quyền quản trị cả tuần.
4. Là chủ dự án, tôi muốn cookie quản trị chỉ được gửi tới `/api/admin`, để mọi request chat không mang theo quyền quản trị.
5. Là người dùng thường, tôi muốn bị từ chối rõ ràng khi đăng nhập trang quản trị, để không phải đoán mình gõ sai hay không có quyền.
6. Là chủ dự án, tôi muốn thấy danh sách tài khoản kèm lượt dùng 30 ngày, để biết ai đang dùng sản phẩm.
7. Là chủ dự án, tôi muốn cấp/thu quyền quản trị, khoá/mở khoá, đặt mật khẩu tạm và xoá tài khoản, để xử lý sự cố tài khoản tại chỗ.
8. Là chủ dự án, tôi muốn không thể tự thu quyền hay tự khoá chính mình, để không tự giam mình ngoài hệ thống.
9. Là chủ dự án, tôi muốn xem trace có lọc theo trạng thái và mở chi tiết JSON, để điều tra một câu trả lời bất thường.
10. Là chủ dự án, tôi muốn xem feedback người dùng kèm câu hỏi và trace tương ứng, để biết câu trả lời nào bị chê.
11. Là chủ dự án, tôi muốn xem chi phí theo ngày trong 30 ngày, để kiểm soát ngân sách.
12. Là chủ dự án, tôi muốn xem khoá OpenRouter đang dùng (đã che), nguồn khoá và trạng thái Jev, để biết cấu hình nào đang chạy.
13. Là chủ dự án, tôi muốn thay khoá OpenRouter ngay trên giao diện và áp dụng không cần restart, để xử lý khi khoá cũ hết hạn.
14. Là chủ dự án, tôi muốn giữ nguyên cảnh báo "chưa cấu hình khoá chủ" khi thiếu khoá mã hoá, để không mất hành vi đang tốt.
15. Là chủ dự án, tôi muốn đăng xuất khỏi trang quản trị mà **không** xoá cookie phiên chat trong cùng trình duyệt, để chuyển máy an toàn.
16. Là chủ dự án, tôi muốn reload `/admin/` vẫn vào đúng ứng dụng quản trị, để đánh dấu bookmark.
17. Là khách vào chatbot, tôi muốn không thấy nút "Quản trị" hay mã quản trị nào, để giao diện chỉ nói về việc tra cứu luật.
18. Là khách, tôi muốn hộp soạn câu hỏi cao lên khi tôi viết dài, để đọc lại được toàn bộ câu hỏi trước khi gửi.
19. Là khách, tôi muốn hộp soạn trở lại hai dòng sau khi gửi, để khung chat không chiếm màn hình.
20. Là chủ dự án, tôi muốn trang quản trị dùng được ở bề rộng 412 px, để kiểm tra sự cố bằng điện thoại.
21. Là khách, tôi muốn composer và khung chat dùng được ở bề rộng 412 px, để không phải phóng to.
22. Là khách và chủ dự án, tôi muốn cả hai ứng dụng giữ đúng tông màu ở chế độ tối, để không bị chói khi đọc ban đêm.
23. Là người bảo trì, tôi muốn phần quản trị có bộ test riêng, để sửa tab quản trị không đụng sản phẩm.
24. Là người bảo trì, tôi muốn bundle chat **không chứa** mã quản trị, để bảo đảm việc tách là thật chứ không chỉ ẩn bằng cờ.

## Implementation Decisions

- **Hai ứng dụng, một origin.** Chat và quản trị là hai entry build riêng; quản trị build với base `/admin/`; nginx ngoài
  định tuyến `/admin/` cho ứng dụng quản trị và giữ fallback SPA cho chat. Không subdomain, không cổng công khai riêng.
  Chat và quản trị **không import chéo** trong mã nguồn.
- **Phiên quản trị tách khỏi phiên chat.** Ba hợp đồng `POST` / `GET` / `DELETE` dưới tiền tố `/api/admin`, đăng ký trên router
  **không** mang `require_admin` (nếu mang, chính endpoint đăng nhập sẽ bị 401). `POST` và `DELETE` vẫn đi qua `require_csrf`,
  nên client gửi `X-Requested-With: XMLHttpRequest`; thiếu ⇒ **403** ở cả hai (đăng nhập không đặt cookie, đăng xuất không xoá gì).
- **Cookie quản trị**: tên riêng, `httponly`, `samesite=lax`, `secure` theo `COOKIE_SECURE` như cookie chat, `path=/api/admin`,
  `Max-Age=28800` (8 giờ, cả JWT `exp` và `max_age`). Chỉ tài khoản có cờ quản trị đăng nhập được: sai mật khẩu 401, không đủ
  quyền 403, thông điệp không tiết lộ tài khoản có tồn tại.
- **Không chấp nhận cookie chat ở đường quản trị** (cắt hẳn, không giai đoạn chuyển tiếp): cookie chat sống 7 ngày, chấp nhận nó
  là vô hiệu hoá chính bảo đảm 8 giờ.
- **Giới hạn tần suất đăng nhập quản trị**: bucket riêng, 10 lượt/phút/IP như bucket đăng nhập chat, không dùng chung bucket.
- **Không thêm endpoint nghiệp vụ**: năm tab dùng đúng endpoint quản trị đang có; chỉ thêm ba endpoint phiên.
- **Ứng dụng quản trị không dùng `/api/auth/me`** (cookie quản trị không được gửi tới path đó): danh tính lấy từ
  `GET /api/admin/session`. 401 ⇒ về màn đăng nhập; 403 ⇒ thông báo không có quyền; đăng xuất gọi `DELETE` rồi xoá trạng thái cục bộ.
- **Chat bỏ hẳn quản trị**: bỏ trạng thái view quản trị, bỏ nút ở sidebar, chuyển component và test sang ứng dụng mới.
- **Composer**: số dòng tính từ **nội dung** (số dòng logic + ước lượng wrap), không đọc layout; 2 → tối đa **6 dòng** là trần duy
  nhất; quá thì cuộn trong hộp; reset về 2 dòng sau khi gửi; giữ `Enter` gửi / `Shift+Enter` xuống dòng; không thêm bộ đếm ký tự.
- **Giao diện** theo skill `impeccable`: giữ token màu hiện có và font **Be Vietnam Pro** (sans) / **JetBrains Mono** (code);
  không thêm thư viện UI, không đổi ngôn ngữ thiết kế của chat.
- **Test UI**: thêm `jsdom` + `@testing-library/react` làm devDependency, bật theo từng tệp bằng `@vitest-environment jsdom`;
  không đổi `environment` mặc định của vitest.
- **Triển khai**: một service quản trị riêng trong compose (image build từ cùng frontend với entry quản trị), healthcheck,
  không publish cổng; nginx ngoài là nơi duy nhất định tuyến `/admin/` với `location = /admin { return 301 /admin/; }` và
  `location /admin/ { proxy_pass …/; }` (bỏ tiền tố, container phục vụ dist ở root).

## Testing Decisions

- **Chỉ test hành vi ngoài.** Với backend là "HTTP client thấy gì"; với UI là "người dùng thấy gì"; không test hàm nội bộ.
- **Seam 1 — HTTP của phiên quản trị** — dùng `httpx.AsyncClient` + `ASGITransport` như `tests/test_admin.py` (marker `pg`,
  CI đã có service postgres). Khẳng định: đăng nhập admin ⇒ 200 và `Set-Cookie` có `path=/api/admin`, `HttpOnly`, `Secure`,
  `Max-Age=28800`; sai mật khẩu ⇒ 401; người dùng thường ⇒ 403; `POST`/`DELETE` thiếu `X-Requested-With` ⇒ 403 cả hai; có cookie
  quản trị gọi endpoint quản trị ⇒ 200; không cookie ⇒ 401; `DELETE` ⇒ lần sau 401; và **cách ly path**: sau khi đăng nhập quản
  trị, `GET /api/auth/me` vẫn 401 (cookie chat không đi ra ngoài `/api/admin`).
- **Seam 2 — root ứng dụng quản trị** (jsdom + testing-library, `fetch` mock): đăng nhập thành công ⇒ khung quản trị; 401 ⇒ màn
  đăng nhập; 403 ⇒ thông báo không có quyền; năm tab render đúng dữ liệu giả. Prior art về mock `fetch` + header: `frontend/src/lib/admin.test.ts`.
- **Seam 3 — composer**: hàm thuần `rowsFor(text, maxRows = 6)` (nội dung → số dòng) test trước; component test khẳng định giá trị
  dài ⇒ 6 dòng, quá nữa ⇒ ngừng tăng, sau khi gửi ⇒ 2 dòng, `Enter` gửi và `Shift+Enter` xuống dòng.
- **Seam 4 — cách ly bundle**: sau build, grep `dist/` của chat không chứa chuỗi đánh dấu của app quản trị (ví dụ `api/admin` và
  tên component quản trị); `dist-admin/` chứa chúng.
- **Seam 5 — routing/deploy** (rẻ, không cần e2e): `docker compose config -q`; `curl -sI /admin` ⇒ 301; `curl -sI /admin/` ⇒ 200
  `text/html` của app quản trị; `curl -sI /assets/…` của chat ⇒ 200 (không bị location mới nuốt).
- **Nghiệm thu thiết kế là HITL**: `impeccable detect` sạch (hoặc finding còn lại có lý do ghi rõ) + chủ dự án duyệt 2 ảnh chụp mỗi
  app (sáng/tối, 412 px). Điều kiện tiên quyết do chủ dự án làm: `ADMIN_EMAIL`/`ADMIN_PASSWORD` trong `.env` + `make seed-admin`.

## Out of Scope

- RBAC nhiều vai, 2FA, allowlist IP, đăng nhập SSO.
- Tab benchmark/đánh giá trong trang quản trị (số đánh giá nằm trong `.scratch/p10-evaluation/`).
- Đổi cookie phiên chat, đổi endpoint `/api/auth/*` hiện có, đổi mô hình tài khoản.
- Đa ngôn ngữ, redesign toàn bộ chatbot, đổi thư viện UI.
- Xác minh email, quên mật khẩu qua SMTP.
- Cloudflare Access cho `/admin/` (chỉ ghi chú tài liệu, không thi công).

## Further Notes

- **Song song hoá** (dùng cho cách chạy 4b): nhánh A = phiên quản trị (backend) ⟂ nhánh B = composer ⟂ nhánh C = khung deploy;
  nhánh D = app quản trị + 5 tab sau A; nhánh E = bỏ quản trị khỏi chat sau D. Đường găng là A → D → E → deploy nghiệm thu.
- **Thứ tự cắt khi trễ**: bỏ "test UI bằng jsdom" (giữ test hàm thuần + ảnh chụp) → bỏ deploy riêng (phục vụ `/admin/` từ chính
  nginx chat) → bỏ tab Chi phí/Cấu hình khỏi app mới (giữ 3 tab) — không bao giờ bỏ nhánh A và E.
- Phiên bản này **cắt hẳn** chấp nhận cookie chat ở đường quản trị; hệ quả: admin phải đăng nhập lại sau khi deploy, và hành vi cũ
  của route quản trị (nhận cookie chat) biến mất — chấp nhận được vì UI quản trị cũ cũng bị xoá trong cùng đợt.
- **Nợ tài liệu phải sửa cùng đợt**: `docs/note/step-by-step-cf-domain.md` §7 (UI quản trị nay ở `/admin/`, có thể đặt Access cho
  path đó thay vì chỉ chặn API); `HANDOFF.md` §2.2 (Access `/api/admin*`).
- Rollback: giữ commit tách bundle độc lập với commit xoá quản trị khỏi chat để lùi từng bước.
- Ước lượng: ~2 ngày là cận trên khả thi (backend 0,5–1; app quản trị 1–1,5; deploy 0,5; bỏ khỏi chat 0,25; composer 0,25), **1 ngày
  là không**.
