# Chính sách bảo mật

## Báo cáo lỗ hổng

Vui lòng báo cáo riêng tư qua GitHub Private Vulnerability Reporting (tab
**Security → Report a vulnerability** của repository). Không mở issue công
khai cho lỗ hổng chưa được xử lý, và không đính kèm khoá bí mật thật vào báo cáo.

## Lưu ý khi tự triển khai

- Sao chép `.env.example` thành `.env`, điền giá trị thật và đặt quyền riêng tư
  cho tệp (`chmod 600 .env`); tuyệt đối không commit `.env`.
- Đổi `POSTGRES_PASSWORD` mặc định trong `docker-compose.yml` nếu bind dịch vụ
  ra ngoài `127.0.0.1`.
- Trước khi push, repository quét secret bằng gitleaks trong CI
  (`.github/workflows/security.yml`) và pre-commit (`.gitleaks.toml`).
