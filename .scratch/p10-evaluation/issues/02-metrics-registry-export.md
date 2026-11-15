# 02: Registry 12 nhóm + script sinh idempotent (kèm `--table`)

**Status:** ready-for-agent
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU.

**What to build:** script sinh `docs/research/metrics.md` từ nguồn: `artifacts/` **khi có**, và các `RESULTS.md`/ticket `Comments` **đã commit**.
Mỗi ô `đã đo`/`chưa chạy` một con trỏ (tệp + mục); ô `không đo được` trỏ **lý do**. Không số nào thiếu nguồn. Nhận `--date` để test
idempotent. Chạy trên clone sạch (không có `artifacts/`) vẫn ra tệp hợp lệ: ô thiếu nguồn mang nhãn + lý do, **không bịa số**. Thêm chế độ
`--table` in bảng Markdown đúng khuôn của ticket P6-09 (`| nhóm | nhãn | con trỏ nguồn số | ghi chú |`) để ticket 10a dán vào ticket đó.

**Tiêu chí:**

- [ ] Registry đủ 12 nhóm đúng tên/thứ tự đã chốt, kèm ánh xạ 8 → 12 và alias (`Context Recall` ≡ `Recall@K`, `Recall@K` 03≡04,
      `Precision@K` 05≡04, `Citation Accuracy` mức câu trả lời = không đo được).
- [ ] `--table` in bảng Markdown 4 cột đúng khuôn P6-09, `--date` đi vào cả hai output.
- [ ] Chạy hai lần với cùng `--date` ⇒ byte-identical.
- [ ] Chạy khi `artifacts/` không tồn tại ⇒ vẫn sinh tệp, ô thiếu nguồn mang nhãn + lý do.
- [ ] Test: mọi dòng có số đều chứa đường dẫn nguồn; ô `không đo được` không chứa số.
- [ ] Ghi ngày sinh + danh sách nguồn đã quét ở đầu tệp.

## Comments
