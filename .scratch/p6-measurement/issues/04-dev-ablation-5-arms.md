# 04: Dev A0–A3 + A3b × 2 ngân sách + cổng đổi mặc định (RQ4)

**What to build:** index **bốn arm đăng ký trước (A0, A1, A2, A3)** cộng **lượt nhạy cảm A3b** rồi chạy bảng ablation RQ4 trên
**dev set** — cùng variant, cùng model nhúng, cùng tokenizer BM25, **retrieval-only**.

Cách gọi tên phải giữ đúng đăng ký trước: ADR-0029 ghi "**bốn arm** A0–A3" và A3b là "lượt nhạy cảm của A3, **không phải
arm thứ năm**". Ticket này và các ticket sau không được gọi A3b là arm thứ năm — cổng đổi mặc định chỉ xét **A1 hoặc A3**.

- **Index mỗi arm:** `python -m traffic_law_chatbot.retrieval.embed_index index --artifacts <dir> --collection <arm>
  --recreate`, cộng một `ChunkIndex` BM25 riêng (BM25 không đi Qdrant). Mã Bản corpus lệch ⇒ cần
  `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1`. RQ4 **không** đụng PG.
- **Eval:** `scripts/eval_retrieval.py --artifacts <dir> --collection <arm> --variant b2` (ADR-0029: cả bốn arm chạy `b2`), trên
  **hai ngân sách**: `N = 10` chunk (ngân sách sản phẩm, ADR-0018) và equal-token ~2.000 vì ADR-0018 buộc so theo token khi
  đổi trần. Equal-token: `k_arm = max(5, floor(2000 / token trung vị của arm))` — **làm tròn xuống**, sàn 5 để metric còn nghĩa;
  ghi rõ công thức này vào Comments **trước** lượt đo đầu. Ở ngân sách equal-token metric báo là **Recall@k_arm** (k khác nhau
  giữa các arm) — **không** dán nhãn "Recall@10".
- **Báo:** Recall@10 (chính), Recall@5, MRR, nDCG ở `X = 1,0` và `X = 0,5`; Δ so **A0** kèm khoảng tin cậy 95% (paired
  bootstrap); p50/p95 độ trễ; token trung vị mỗi chunk của từng arm (bất đối xứng A3: header ngoài trần 512).
- **Cổng đăng ký trước (ADR-0029):** A1 hoặc A3 chỉ được **đề xuất** làm mặc định mới khi, trên dev set, **cận dưới** CI 95%
  của ΔRecall@10 so A0 **lớn hơn 0** **và** `money_kept` **không giảm**. **A2 không bao giờ là mặc định** (không có địa chỉ pháp
  lý thì không trích dẫn được — ADR-0012, ADR-0021). Kết quả âm vẫn nằm trong bảng và được báo cáo (ADR-0019).
- **Chưa chạy A3b thì** mọi kết luận về A3 chỉ được nêu ở ngân sách equal-token.

**Đọc trước:** ADR-0029 (toàn bộ), ADR-0018, ADR-0019, ADR-0020, ADR-0009, `PLAN.md` khối "P6 — ràng buộc kỹ thuật".

**Tiêu chí:**

- [ ] 4 collection Qdrant (+1 cho A3b) và 4 ChunkIndex BM25 (+1) dựng lại được bằng lệnh, ghi `config_hash` + mã corpus từng arm
- [ ] Bảng đủ A0/A1/A2/A3 + A3b × 2 ngân sách, mỗi ô có Δ + CI 95% → Comments (và `artifacts/`, không commit); cột equal-token ghi `k_arm` của từng arm
- [ ] Bảng `money_kept` cho A0–A3 + A3b, baseline A0 đặt cạnh
- [ ] Kết luận cổng ghi rõ **đề xuất hay không**, kèm lý do theo ba điều kiện; dòng A2 ghi "không bao giờ là mặc định"
- [ ] Không số nào của arm nào bị trích từ probe cũ (`/tmp/a1-probe`) hay từ ADR-0016

**Blocked by:** 01 (luật trúng), 02 (artifact A2/A3/A3b), 03 (artifact A1)

**Chạy trên:** Arch (dense thật + Qdrant).

**Status:** needs-triage

## Comments
