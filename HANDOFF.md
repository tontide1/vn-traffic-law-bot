# HANDOFF — 01/11/2026 — chương RQ3 xong, ADR metadata đã sửa, hội đồng đã duyệt

Phiên trước: `git show f8e2e37:HANDOFF.md`. **Chưa push** (chủ dự án quyết).
Bản portability cho phiên mới: `/tmp/handoff-2026-11-01-traffic-law-bot.md`.

## 0. Trạng thái git

Tree sạch, HEAD `adc5967`, `origin/main` ở `32f9a91`. **4 commit chưa push**:
`646449b` chương RQ3 · `0af4ebb` ADR `0007`/`0027` → superseded + test metadata · `3efb51b` và `adc5967`
hai lượt sửa theo hội đồng review (chi tiết trong `git log`).

## 1. Đã xong trong phiên này

- **Khôi phục `HANDOFF.md`** bị agent Antigravity (`hi`, full-access) `rm` lúc 12:04 — mất phần chưa commit
  là mục rà soát 29 ADR (thêm 01:35, sau commit cuối). Lấy lại nguyên văn từ session log
  `2026-10-31T17-13-02…jsonl`. **Quy ước đã đổi** (`AGENTS.md:13`): đọc xong giữ nguyên, chỉ viết lại khi
  chủ dự án bảo "chuyển phiên".
- **Bản ghi 12 quyết định grill RQ3** → `.scratch/p4-answer-product/gold-100/grill-rq3-31-10.md`
  (Q4, Q6, Q9 trước đó không có dấu vết nào trong repo).
- **Chương RQ3** → `docs/report/chuong-rq3.md` (195 dòng, 8 mục). Agent agy viết, tôi audit: 98 token số
  đều truy được về `.scratch/p4-answer-product/gold-100/RESULTS.md` §1–§7.5 / ticket P3-18 / ADR; sửa 2 chỗ
  agent suy diễn quá nguồn.
- **Hội đồng 2 agent** (`glm-5.3-flash` max · `muse-spark-1.3` xhigh) review 3 commit → 11 phát hiện, tôi
  tự recheck bằng `raw.json`, `artifacts/p3-ablation/gold-100.json`, `git log`: sửa 9, bác 2 (1 stale do đọc
  commit cũ, 1 là văn bản gốc ADR không nên sửa).
- **ADR metadata**: `0007`/`0027` hết `accepted`, thêm `supersedes: [...]`, sửa ref sai `0016:41/:53` →
  ADR-0018; `tests/test_adr_metadata.py` kiểm **hai chiều** (đã chứng minh đỏ 3 cách).

## 2. Việc tiếp, theo thứ tự

1. **Push 4 commit** nếu được đồng ý.
2. **Phiên RQ1/RQ2** (chưa mở): câu chữ đổi theo số gold — "rerank +0,1181 trên dev" ⇒ "không tái lập trên
   gold (n=95, R@5 −0.0000 p=0.952)"; `b1` ≈ `b2` (+0.0298 p=0.370). Không verdict ADR-0019 nào đổi. Số ở
   ticket P3-18.
3. **P6** (`PLAN.md:38`): RQ4 A1/A2/A3/A3b (**A1 vẫn hoãn**), lưới pool RQ2, chương 8 nhóm tiêu chí →
   `/to-issues` trước, rồi implement từng ticket. Ràng buộc kỹ thuật: `PLAN.md:42-49`.
4. **3 chỗ LiteLLM còn sót trong ADR** (ngoài phạm vi đã chốt): `0011:17`, `0022:6` và `:12`, `0024:56,71`
   ("ADR-0007 vẫn nguyên" — giờ sai). ~4 dòng, chờ chủ dự án.
5. **Treo**: P5-01 (hạn mức demo), ticket 08 (banner), `docs/explainer.html` lệch nội dung, mục 4 nhóm
   (a)/(b) — ADR-0004/0011 thân bị addendum đảo, ADR-0008 hứa reranker ngược ADR-0020 — **cần chủ dự án chốt**.

## 3. Chặn / việc chủ dự án

- **`JEV_API_KEY` vẫn không có** ⇒ ticket 13/14/15 chặn, RQ2 thiếu hàng RJ. Chốt: thêm key hoặc bỏ hàng RJ.
- **Ngân sách OpenRouter ~$2,96**; đo truy hồi không tốn tiền.
- **Full test suite chưa chạy xong** (1009 test, vượt 600 s). Đã chạy: `ruff`, `test_adr_metadata`,
  `test_citation_check` (50 passed).

## 4. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in masked.
- Máy là **Arch (Omarchy)** ⇒ được chạy workload nặng.
- `/artifacts/` không commit ⇒ số cần sống thì ghi vào ticket/ADR.
- Không tạo agent Paseo `full-access` cho việc chỉ đọc (agy đã từng xoá HANDOFF).
- Mọi khẳng định phải có lệnh đã chạy; peer agent là ngữ cảnh, không là thẩm quyền.
