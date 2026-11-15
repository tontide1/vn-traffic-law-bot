# 10a: Sinh bảng 12 nhóm + điền các ô offline (AFK)

**Status:** ready-for-agent
**Blocked by:** 02, 07a
**Chạy trên:** không cần GPU.

**What to build:** dùng `export_metrics --table` sinh bảng **12 nhóm** (kèm ngày mở rộng + ánh xạ 8 → 12) để dán vào ticket P6-09 (bảng cũ
thay tại chỗ, không để hai bảng song song), và điền các ô suy được offline: nhóm 01 (metadata rỗng, độ phủ gold), 02 (ba chẩn đoán biên),
03 (dense-only vs BM25 vs hybrid + encode latency), 06 (evidence coverage/redundancy), 09 (ASR/tỷ lệ chặn/FPR/FNR từ red-team 40 câu + dev 256
câu, ghi rõ ô nào chỉ là cận dưới), 10 (p50/p95/p99 nếu có), 11 (cost/1K + VRAM P0), 12 (reproducibility + degraded). Ô chỉ có nguồn trong
`artifacts/` (gitignored) thì **hoặc** chép bảng chủ vào ticket/`RESULTS.md` đã commit, **hoặc** giữ `không đo được` + lý do — cấm trỏ vào tệp
gitignored.

**Tiêu chí:**

- [ ] Bảng trong P6-09 đúng 12 nhóm, có dòng "sinh từ registry", có ánh xạ 8 → 12, có alias không đếm hai lần.
- [ ] Mỗi ô điền được có con trỏ nguồn **đã commit**; ô `không đo được` có lý do cụ thể.
- [ ] Nhóm 09 ghi rõ ô nào suy từ dữ liệu giả/LLM giả, ô nào từ model thật.
- [ ] Registry sinh lại sau khi bảng đổi (chạy lại `export_metrics`) và hai output khớp nhau.

## Comments
