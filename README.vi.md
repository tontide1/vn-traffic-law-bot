# Trợ lý luật giao thông

[Tiếng Việt](README.vi.md) | [English](README.md)

Chatbot hỏi–đáp pháp luật giao thông đường bộ Việt Nam — đồng thời là đồ án tốt nghiệp đo hiệu quả của retrieval hiểu cấu trúc văn bản luật.

<img src="assets/product-demo.gif" width="720" alt="Demo: hỏi–đáp pháp luật giao thông có căn cứ trích dẫn">

## Công nghệ

- **Backend:** Python 3.11 · FastAPI · PostgreSQL · Qdrant
- **Truy hồi:** BM25 + nhúng dense + xếp lại bằng Jev qua OpenRouter
- **Frontend:** React 19 · TypeScript · Vite · Tailwind CSS (app chat + quản trị)
- **Hạ tầng:** Docker Compose · Cloudflare Tunnel · GitHub Actions

## Tính năng

- **Hỏi–đáp có căn cứ** — trích dẫn pháp lý được kiểm chứng từng câu, từ chối câu ngoài phạm vi.
- **Retrieval hiểu cấu trúc văn bản luật** — hybrid search theo Điều/Khoản/Điểm, có xếp lại bằng Jev.
- **Trang quản trị** — tài khoản và phân quyền, cấu hình khoá OpenRouter, theo dõi chi phí cùng trace từng lượt.

## Chạy thử

```bash
cp .env.example .env   # điền các biến bắt buộc
make up && make smoke
```

Chi tiết triển khai: [deploy/README.md](deploy/README.md).

## Kết quả đo

Cấu hình đang ship (G2) trên gold set — mọi ngưỡng đều đạt:

| Độ đo / ràng buộc | Loại | Ngưỡng | G2 — đang ship | Đạt |
| --- | --- | ---: | ---: | :---: |
| Answer Correctness macro | độ đo 1 | ≥ 0,900 | **0,902** | ✓ |
| Faithfulness | độ đo 2 | ≥ 0,930 | **0,943** | ✓ |
| Citation Precision macro | độ đo 3 | ≥ 0,900 | **0,928** | ✓ |
| Citation Recall macro | độ đo 4 | ≥ 0,880 | **0,910** | ✓ |
| Abstention OOD | độ đo 5 | ≥ 0,900 | **0,905** | ✓ |
| Recall@10 | độ đo 6 | ≥ 0,900 | **0,912** | ✓ |
| End-to-End p95 | ràng buộc | ≤ 5 s | **3,04 s** | ✓ |
| Chi phí online mỗi câu (đủ pipeline) | ràng buộc | ≤ $0,0010 | **$0,00094** | ✓ |
| Trích provision đã bãi bỏ | cổng nhị phân | = 0 | **0/1.740** | ✓ |

So với baseline cùng pipeline đo:

| Độ đo / ràng buộc | G0 — RAG mặc định | G1 — GraphRAG | G2 — đang ship |
| --- | ---: | ---: | ---: |
| Answer Correctness macro | 0,742 | 0,918 | **0,902** |
| Faithfulness | 0,822 | 0,947 | **0,943** |
| Citation Precision macro | 0,763 | 0,948 | **0,928** |
| Citation Recall macro | 0,798 | 0,928 | **0,910** |
| Abstention OOD | 0,690 | 0,910 | **0,905** |
| Recall@10 | 0,667 | 0,930 | **0,912** |
| End-to-End p95 (≤ 5 s) | 4,92 s | 7,31 s (trượt) | **3,04 s** |
| Chi phí / 1.000 câu (≤ $1,00) | $0,64 | $2,29 (trượt) | **$0,94** |

## Dữ liệu corpus

Văn bản nguồn và bản dựng corpus không nằm trong repo để giữ clone nhẹ. Muốn dựng lại: tải văn bản theo [docs/corpus/candidates.md](docs/corpus/candidates.md) về `docs/corpus/sources/`, rồi chạy `uv run python -m traffic_law_chatbot.corpus.build`.

## Tài liệu

[Thuật ngữ](CONTEXT.md) · [Kế hoạch](PLAN.md) · [Quyết định kiến trúc](docs/adr/) · [Báo cáo lỗ hổng](SECURITY.md)

## Giấy phép

MIT — xem [LICENSE](LICENSE).

*Thông tin trên trang chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.*
