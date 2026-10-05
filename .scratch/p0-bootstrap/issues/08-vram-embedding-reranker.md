# 08: Đo VRAM embedding + reranker trên GTX 1660S

**What to build:** Biết cấu hình nào cho phép chạy đồng thời AITeamVN/Vietnamese_Embedding và AITeamVN/Vietnamese_Reranker in-process (ADR-0005) trong 6 GB VRAM, kèm latency, để chốt cấu hình cho profile `gpu`.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Nạp model theo model card, tra thư viện và cách gọi qua ctx7, giống cách backend sẽ chạy thật để số đo khớp
- [ ] Bảng peak VRAM và latency theo: fp16 / fp32; `max_len` 512 / 1024; rerank 12 / 20 / 50 ứng viên, với cả hai model cùng nạp
- [ ] Đề xuất một cấu hình vừa 6 GB còn dư an toàn, ghi rõ lý do
- [ ] Bảng kết quả và lệnh chạy ghi vào mục Comments

**Việc nặng: chỉ chạy trên máy Arch** (`AGENTS.md`). GPU phải trống (không chạy cùng 04, 06, 07).
