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

### 05/11/2026 — ĐĂNG KÝ TRƯỚC lượt chạy gold (SA ghi **trước** khi chạy, không sửa sau)

Gold-100 cũng lệch mẫu số giữa arm y như bảng dev: A0 tự loại **5** gold không thể trúng (95 câu / 130 tuple / 118
provision) trong khi A2/A3/A3b chỉ loại 2 (98/133/121). Áp đúng nguyên tắc addendum ADR-0013 04/11/2026 (phép so nhiều arm
phải cùng mẫu số), **chỉ** cho bảng RQ4:

- **Drop chung cho CẢ 5 arm** — hợp của các gold không thể trúng, đúng 5 cặp đã ghi ở addendum ADR-0013 12/10/2026:
  ```
  --drop-gold 55 151/2024/NĐ-CP:Điều18
  --drop-gold 56 151/2024/NĐ-CP:Điều8
  --drop-gold 96 72/2024/TT-BCA:Điều5.Khoản3.Điểmb
  --drop-gold 97 151/2024/NĐ-CP:Điều12.Khoản3
  --drop-gold 98 151/2024/NĐ-CP:Điều25.Khoản1
  ```
- **Mẫu số chung:** **95 câu / 130 gold tuple / 118 provision gold duy nhất** cho A0, A1, A2, A3, A3b. Lệch ⇒ bỏ số, không đọc.
- **Mốc kiểm A0 (không cần cờ vẫn phải ra đúng số này):** `artifacts/p3-ablation/gold-100.json` `results.b2` =
  `recall@10 0.7000`, `recall@5 0.6000`, `mrr 0.5362`, `ndcg@10 0.5488`, `questions_scored 95`, `config_hash da7cd78817744376`.
  Lượt gold mới phải trùng **từng bit** với tệp đó (trừ `latency_ms`) — lệch là dừng.
- Hai ngân sách như bảng dev: `--k 5,10` (N=10) và `--k <k_arm>` (equal-token; k_arm 12/7/5/5/5). Cột equal-token báo
  `Recall@k_arm`.
- Vẫn là **một lượt duy nhất** trên gold (ADR-0009). Không tune, không chạy lại để chọn tham số.
