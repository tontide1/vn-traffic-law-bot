# 08: Đo VRAM embedding + reranker trên GTX 1660S

**What to build:** Biết cấu hình nào cho phép chạy đồng thời AITeamVN/Vietnamese_Embedding và AITeamVN/Vietnamese_Reranker in-process (ADR-0005) trong 6 GB VRAM, kèm latency, để chốt cấu hình cho profile `gpu`.

**Blocked by:** 01

**Status:** done

- [x] Nạp model theo model card, tra thư viện và cách gọi qua ctx7, giống cách backend sẽ chạy thật để số đo khớp
- [x] Bảng peak VRAM và latency theo: fp16 / fp32; `max_len` 512 / 1024; rerank 12 / 20 / 50 ứng viên, với cả hai model cùng nạp
- [x] Đề xuất một cấu hình vừa 6 GB còn dư an toàn, ghi rõ lý do
- [x] Bảng kết quả và lệnh chạy ghi vào mục Comments

**Việc nặng: chỉ chạy trên máy Arch** (`AGENTS.md`). GPU phải trống (không chạy cùng 04, 06, 07).

## Comments

- 06/10/2026: xong trên máy Arch (GTX 1660S 6GB, driver 610.57.04, VRAM baseline ~700MB). Model đúng ticket: `AITeamVN/Vietnamese_Embedding` (SentenceTransformer, card ghi `max_seq_length=2048`) + `AITeamVN/Vietnamese_Reranker` (model card dùng `AutoModelForSequenceClassification`, `MAX_LENGTH=2304` — script đo dùng đúng class này vì `CrossEncoder` đời mới đòi processor mà repo không có). Nạp fp16 qua `torch_dtype`, ứng viên là câu thật từ fixture NĐ 168. Môi trường đo: venv riêng `/tmp/vram`, torch 2.14.1+cu126, sentence-transformers 6.1.0, transformers 5.18.0 (không vào deps project). Mỗi cấu hình chạy 1 process riêng, peak = `torch.cuda.max_memory_allocated`.

  | dtype | max_len | peak 2 model (MB) | embed 1 câu | rerank 12 / 20 / 50 | peak rerank 50 (MB) |
  |---|---|---|---|---|---|
  | fp16 | 512 | 2174 | 236ms | 2.2s / 5.3s / 13.0s | 2437 |
  | fp16 | 1024 | 2174 | 244ms | 2.1s / 5.5s / 13.3s | 2437 |
  | fp32 | 512 | 4340 | 163ms | 0.45s / 1.1s / OOM | OOM |
  | fp32 | 1024 | 4340 | 168ms | 0.45s / 1.1s / OOM | OOM |

  Nhận xét: 512 vs 1024 không đổi VRAM (ứng viên ngắn, peak do weight). fp16 giảm một nửa VRAM nhưng rerank chậm ~5x so với fp32 trên card này (kernel eager fp16). fp32 nhanh nhưng OOM ở 50 ứng viên và ăn 4.8GB ngay ở 20.
- Đề xuất cho profile `gpu`: **fp16 + max_len 512 + rerank ≤ 20** — peak ~2.3GB (~38% VRAM), còn dư ~3.7GB cho backend và an toàn trước spike; latency rerank ~5s ở 20 ứng viên, tối ưu sau ở P3/P4 (giảm ứng viên, batch, kernel). Lý do loại fp32: OOM ở 50 và chỉ còn ~1.6GB dư ở 20 — quá sát trần 6GB.
- Lệnh chạy: `/tmp/vram/bin/python /tmp/measure_vram.py <fp16|fp32> <512|1024>` (script chỉ ở /tmp, không commit). Hết đo VRAM về baseline, GPU trống.
