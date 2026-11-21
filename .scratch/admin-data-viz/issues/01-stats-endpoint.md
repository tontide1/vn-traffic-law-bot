**Status:** done

# 01 — Endpoint gộp số liệu cho biểu đồ: `GET /api/admin/stats/daily`

## Việc

- `db/app.py`: `stats_daily(conn, *, days)` — một truy vấn `GROUPING SETS ((day), ())` trên cửa sổ `days` ngày (giờ VN) trả
  dòng theo ngày + dòng tổng: lượt, chi phí, guest/tài khoản, 6 trạng thái, token (analyzer + generations), `cost_unknown`,
  `degraded`, p50/p95 (bỏ `error`/`budget`/`latency_ms = 0`), feedback up/down (truy vấn riêng, cộng theo ngày).
- Ngày không có lượt vẫn có dòng 0: dựng spine `days` ngày liên tiếp kết thúc hôm nay (giờ VN).
- `api/admin.py`: `GET /api/admin/stats/daily?days=30` (1..365), đọc-only, đi qua `require_admin` sẵn có.

## Xong khi

- `tests/test_admin.py` có test seed trace lùi 300 ngày và khẳng định đúng số từng trường (kể cả p50/p95 và token), dòng ngày
  trống, 401 khi chưa đăng nhập, 422 khi `days` ngoài khoảng.

## Comments

- p95 = `percentile_cont(0.95)`. Độ trễ của lượt có `latency_ms = 0` bị loại để không kéo p50 xuống.
- Seed lùi 300 ngày nằm ngoài dữ liệu thật (trace thật bắt đầu 2026-10-29) nên dòng ngày đó chỉ chứa dữ liệu test.
