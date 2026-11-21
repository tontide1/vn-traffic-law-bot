**Status:** done

# Admin data visualization — biến trang quản trị từ bảng số thành bảng điều khiển

## Problem Statement

Trang quản trị (`/admin/`, ticket `p9`) hiện chỉ có **bảng + `<pre>` JSON**: tab Chi phí là 30 dòng ba cột, tab Trace là danh
sách 50 dòng và một khối JSON thô, tab Tài khoản là bảng phẳng. Người vận hành không trả lời được bằng mắt những câu hỏi thật:

- Chi phí đang tăng hay giảm, ngày nào đốt tiền, đỉnh ở đâu.
- Tỉ lệ trả lời/refusal/error đang xấu đi hay không; độ trễ đuôi (p95) có vượt ngưỡng chịu đựng.
- Lượt của khách vãng lai áp đảo hay tài khoản; ai dùng nhiều.
- Một trace cụ thể chậm ở bước nào (analyzer, retrieval, Jev, generator, check) và tốn bao nhiêu token.
- Feedback đang nghiêng về đâu.

Dữ liệu để trả lời **đã có** trong `traces.detail` (JSONB: `ms`, `analyzer.usage`, `generations[].usage`, `chi_phi`, `jev`) nhưng
chưa có đường đọc gộp: endpoint hiện tại trả từng dòng thô, tối đa 100 dòng/trang, không percentile, không token.

## Solution

Thêm **một endpoint gộp đọc-only** và một **bộ chart SVG tự viết** (không thêm dependency) dùng cho bốn vùng:

1. **Chi phí & lượt theo ngày** (tab Chi phí): KPI kỳ 30 ngày + vùng chi phí theo ngày + cột lượt theo ngày + bảng chi tiết.
2. **Sức khoẻ trace** (tab Trace): KPI (tỉ lệ trả lời, refusal, error, p50/p95) + cột chồng trạng thái theo ngày + đường p50/p95.
3. **Waterfall trace detail**: khi mở một trace, thanh thời gian từng bước từ `detail.ms` + bảng token/chi phí từng lần gọi.
4. **Guest vs tài khoản + feedback**: cột chồng guest/tài khoản theo ngày, top tài khoản theo lượt, tỉ lệ feedback hữu ích.

## Implementation Decisions

- **Nguồn số liệu là backend, không phải paging.** Thêm `GET /api/admin/stats/daily?days=N` trả `{days: [...], totals: {...}}`,
  mỗi ngày: `turns`, `cost_usd`, `guests`, `accounts`, `by_status` (6 trạng thái của `traces.status`), `latency_p50_ms`,
  `latency_p95_ms`, `tokens{prompt,completion,cached,reasoning}`, `cost_unknown`, `degraded`, `feedback_up`, `feedback_down`.
  Dựng chart từ `/traces?limit=100` sẽ sai khi một ngày có >100 lượt và không lấy được percentile.
- **Cửa sổ là N ngày lịch liên tiếp** (giờ VN), ngày không có lượt vẫn có dòng 0 — biểu đồ không được nối tắt qua lỗ hổng.
  Khác `cost_by_day` (chỉ ngày có lượt) nên endpoint cũ giữ nguyên, không thay thế.
- **Percentile bỏ `error`/`budget` và `latency_ms = 0`**: các lượt đó không đi qua đường trả lời, để chung sẽ kéo p50 xuống
  giả tạo. Percentile gộp toàn kỳ tính bằng một truy vấn `GROUPING SETS ((day), ())`, không cộng dồn percentile từng ngày.
- **Token** = `detail.analyzer.usage` + tổng `detail.generations[].usage`. Jev (System One) chỉ báo `cost_usd`, không có
  `usage`, nên không góp token — ghi rõ trong docstring, không suy diễn.
- **Chart là SVG tự viết**, không thêm thư viện chart: dữ liệu ≤ 365 điểm, cần khớp token màu sáng/tối. Hàm dựng hình
  (`scale.ts`) là hàm thuần, test ở đó; component chỉ kiểm "người dùng thấy gì".
- **Màu trạng thái** dùng token mới `--st-*` (cặp sáng/tối trong `src/index.css`, map ở `tailwind.config.js`), không viết hex
  trong component (theo `DESIGN.md` §Do). Lựa chọn "dashboard đầy đủ" (KPI card, chart lớn, nhiều màu trạng thái) là quyết
  định của chủ dự án; `DESIGN.md` hiện tả ngôn ngữ "hồ sơ giấy" ⇒ cần một dòng ghi nhận ở mục chart khi rảnh.
- **Không thêm endpoint ghi, không đổi schema.** Migration không cần: mọi số liệu suy từ `traces`/`feedback` sẵn có.
- **Waterfall dựng từ `detail.ms`** đã có trong `GET /api/admin/traces/{id}` (không cần endpoint mới); thứ tự bước cố định
  `analyzer → retrieval → jev → generator → check` + `generator_retry`/`check_retry` nếu có, `total` là mốc.

## Testing Decisions

- **Backend** (`tests/test_admin.py`, marker `pg`): seed trace lùi 300 ngày (ngoài mọi dữ liệu thật) rồi khẳng định **đúng số**
  trên dòng ngày đó: lượt, guest/tài khoản, từng trạng thái, token lấy từ `detail`, `cost_unknown`, p50/p95, feedback up/down;
  cộng thêm: ngày trống trong cửa sổ vẫn có dòng, `401` khi không có phiên quản trị, `days` ngoài `1..365` ⇒ 422.
- **Frontend**: hàm thuần trong `scale.ts` (thang trục, path, stack) test riêng; component chart test bằng jsdom ở mức "render
  đúng số cột + `aria-label` + hover đổi readout"; `AdminTabs.test.tsx` stub thêm `/api/admin/stats/daily`.

## Out of Scope

- Alerting/ngưỡng cảnh báo, export CSV, so sánh hai kỳ, chọn khoảng ngày tuỳ ý trên UI (mặc định 30, endpoint đã nhận `days`).
- Chart cho dữ liệu eval/benchmark (`.scratch/p10-evaluation/`), chart cho corpus.
- Realtime/streaming số liệu, cache, pre-aggregation bảng riêng.
- Đổi `DESIGN.md` / token đang chờ triage ở `.scratch/design-tokens-a11y/`.
