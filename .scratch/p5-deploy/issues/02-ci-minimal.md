# 02: CI tối thiểu trên GitHub Actions

**What to build:** một workflow chạy mỗi push lên `main` và mỗi PR: `ruff check .`, `pytest -m "not integration"` (kèm
service Postgres 16 cho marker `pg`), frontend `npm run build` (gồm `tsc --noEmit`) + `vitest`. Chạy bộ test sẵn có, không
viết test riêng cho CI (AGENTS.md). Không làm CD: deploy PC nhà vẫn bằng tay qua `docker compose` (ADR-0008).

**Phần còn lại của hạng mục CI ở PLAN P5** (retrieval regression trên fixture nhỏ, build image) làm khi có Dockerfile.

**Chạy trên:** GitHub Actions (repo private: tính vào phút Actions miễn phí của tài khoản).

**Status:** ready-for-human (chờ push để có lần chạy đầu)

- [x] `.github/workflows/ci.yml`: 2 job `python`, `frontend`; action ghim SHA; `permissions: contents: read`
- [ ] Lần chạy đầu xanh trên GitHub; ghi thời gian job `python` và 15 test chậm nhất (`--durations=15`) vào Comments
- [ ] Test nào đỏ chỉ vì thiếu dữ liệu/tệp cục bộ (không phải lỗi code): sửa test tự skip hoặc gắn marker, ghi lý do

## Comments

### 21/10/2026 — Viết workflow trên Ubuntu

- Postgres trong CI dùng mặc định `db/dsn.py` (`traffic`/`traffic`/`traffic_law`) nên không cần secret nào. `test_db_corpus`
  tự nạp Bản corpus đã commit vào DB trống.
- Action: `actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.3.0, `actions/setup-node` v7.1.0 (Node 24), ghim SHA tra bằng
  `gh api` ngày 21/10/2026.
- Kiểm cục bộ: YAML parse được; `uv lock --check` khớp; `npm run build` xanh. Chưa có lần chạy GitHub thật (chưa push).
- Chưa đo: thời gian `pytest -m "not integration"` trên runner (bộ đầy đủ ~17 phút trên Arch), nên `timeout-minutes: 60`.
