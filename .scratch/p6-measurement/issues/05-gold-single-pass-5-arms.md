# 05: Gold retrieval-only một lượt cho A0–A3 + A3b

**What to build:** chạy gold set **một lượt duy nhất** cho **bốn arm đăng ký trước (A0–A3)** cộng lượt nhạy cảm **A3b**, sau khi
cấu hình của ticket 04 đã đóng băng. Không tune trên gold, không lặp lại để chọn tham số (ADR-0009).

- Cùng variant `b2`, cùng model nhúng, cùng tokenizer BM25, retrieval-only — **không** áp S1/S3a/S2 (cần địa chỉ provision,
  ADR-0021).
- Báo Recall@5/@10, MRR, nDCG ở `X = 1,0` và `X = 0,5`, cả `N = 10` và equal-token; Δ so A0 kèm CI 95% paired bootstrap.
- Ghi ngày chạy, `config_hash`, sha256(`provisions.jsonl`) và mã Bản corpus của từng arm.
- **Nếu một arm thắng thì kết luận là "chunking thô không mất Recall", không phải "nên đổi sang chunking thô"** — sản phẩm vẫn
  cần địa chỉ provision để trích dẫn và hiện nguyên văn trong panel.

**Đọc trước:** ADR-0029, ADR-0009, ADR-0018, ADR-0019.

**Tiêu chí:**

- [ ] Một lượt chạy cho cả A0–A3 + A3b, ghi rõ là lượt duy nhất, kèm ngày + `config_hash` + sha256
- [ ] Bảng số gold đủ A0–A3 + A3b × 2 ngân sách × 2 giá trị X → Comments, cột equal-token ghi `k_arm`
- [ ] Không có lần chạy thứ hai nào trên gold trong Comments/CI/script (kiểm bằng `git log` và `artifacts/`)
- [ ] Giới hạn A2/A3 (chỉ đo truy hồi, không đo trả lời) đã ghi vào phần kết luận

**Blocked by:** 04

**Chạy trên:** Arch.

**Status:** needs-triage

## Comments
