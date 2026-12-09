# Trợ lý luật giao thông

![CI](https://github.com/tontide1/vn-traffic-law-bot/actions/workflows/ci.yml/badge.svg) ![License](https://img.shields.io/badge/license-MIT-blue.svg)

Chatbot hỏi–đáp pháp luật giao thông đường bộ Việt Nam. Mỗi câu trả lời kèm trích dẫn tới Điều/Khoản/Điểm và được kiểm tra đối chiếu nguyên văn trước khi hiển thị.

<img src="assets/product-demo.gif" width="720" alt="Demo: hỏi–đáp pháp luật giao thông có căn cứ trích dẫn">

## Tính năng

- **Hỏi–đáp có căn cứ** — trích dẫn pháp lý được kiểm chứng từng câu, từ chối câu ngoài phạm vi.
- **Retrieval hiểu cấu trúc văn bản luật** — hybrid search theo Điều/Khoản/Điểm, có xếp lại bằng Jev (ADR-0030).
- **Trang quản trị** — tài khoản và phân quyền, cấu hình khoá OpenRouter, theo dõi chi phí cùng trace từng lượt.

## Chạy thử

```bash
cp .env.example .env   # điền các biến bắt buộc
make up && make smoke
```

Chi tiết triển khai: [deploy/README.md](deploy/README.md).

## Dữ liệu corpus

Văn bản nguồn và bản dựng corpus không nằm trong repo để giữ clone nhẹ. Muốn dựng lại: tải văn bản theo [docs/corpus/candidates.md](docs/corpus/candidates.md) về `docs/corpus/sources/`, rồi chạy `uv run python -m traffic_law_chatbot.corpus.build`.

## Tài liệu

[Thuật ngữ](CONTEXT.md) · [Kế hoạch](PLAN.md) · [Quyết định kiến trúc](docs/adr/) · [Báo cáo lỗ hổng](SECURITY.md)

## Giấy phép

MIT — xem [LICENSE](LICENSE).

*Thông tin trên trang chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.*
