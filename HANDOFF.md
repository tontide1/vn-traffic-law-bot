# HANDOFF — 31/10/2026 (đêm) — chuẩn bị phiên grill RQ3

Phiên này là **thảo luận + tài liệu**, không đổi code sản phẩm. Bản trước (30–31/10, ngày freeze ban đầu):
`git show 318446f:HANDOFF.md`. **Không tự push** (chủ dự án quyết).

## 0. Trạng thái git

Working tree **sạch** (còn `.worktreeinclude`, `paseo.json` — untracked, có từ trước, đừng đụng). `main` hơn
`origin/main` (kiểm số bằng `git log --oneline origin/main..main`), **chưa push**: `c63a2a9` (gold-100), `318446f`
(dời freeze + ADR-0029), `6777815` (số đo probe A1), rồi các commit handoff.

Freeze feature dời **31/10 → 20/11/2026**: P5 kéo tới 20/11, **P6 đo bổ sung chạy song song 01–20/11**, báo cáo sau
freeze. Đã đồng bộ ở `PLAN.md`, `AGENTS.md`, `README.md`, `docs/overview.html`, `docs/explainer.html`.

## 1. Đã xong trong phiên này

- **ADR-0029** (mốc đăng ký trước RQ4) được review độc lập qua pane `agy` (`t8`, antigravity) rồi patch 7 mục:
  hạng mang độ phủ `list[tuple[provision_id, phủ]]` thay `list[list[provision_id]]`; khử trùng theo `chunk_id`;
  **tập dòng cắt cửa sổ** (chỉ `index=true` + `kind ∈ {article, clause, item}` + text sau `apply_status` + không
  vượt `doc_id`); trường của chunk cửa sổ; **A3b** là lượt nhạy cảm (header tính trong 512); A1 phải đo lại;
  `money_kept` baseline trên A0; Consequences nêu đúng phạm vi phải sửa + **bất biến kiểm A0 tái lập số cũ**.
- **Probe A1** (chunk từ `provisions.jsonl` đã commit, **không** parse lại nguồn): 1.680 thô → **1.676** chunk sau
  `apply_status`; trung vị **253**, p90 **659**, p99 **990**, max **1.015**, 0 chunk > 1024; tổng token index
  **536.627** so **628.228** của A0 (**−14,6%**). `sha256(provisions.jsonl)` = `ce1e0f43…d494` không đổi; build 2 lần
  cho `chunks.jsonl` **byte-identical** (`d7e12cd7…`). Số đo đã ghi vào ADR-0029.

## 2. Việc tiếp theo, theo thứ tự

1. **Phiên grill RQ3** (mục 3) — chốt Q1–Q4. Đây là phiên kế tiếp, là **thảo luận**, không code.
2. **Chạy truy hồi gold-100** cho RQ1/RQ2 (0 đồng, ~40 s/biến thể không rerank; truy hồi tất định) — hiện
   `artifacts/p3-ablation/` chỉ có **19 tệp dev set**, `gold-100.json` **không tồn tại** (F1).
3. **A1/A2/A3: HOÃN** (chủ dự án chốt 31/10). A1 mới có `chunks.jsonl` tạm ở `/tmp/a1-probe/artifacts` (mất khi reboot;
   rebuild ~2 s). Chưa index Qdrant/BM25, chưa có số truy hồi ⇒ hoãn **không** vi phạm đăng ký trước.
4. Sau đó: ticket P6 (`.scratch/p6-chunking/` chưa tồn tại), P5-01, ticket 08, ticket 13.

## 3. Đầu vào phiên grill RQ3 (từ phiên thảo luận 31/10)

Nguồn số: `.scratch/p4-answer-product/gold-100/RESULTS.md` + `raw.json`, và `/tmp/gold-100.json` (272 KB, còn nguyên)
⇒ **F2–F5 tính lại được mà không tốn API**.

**Facts** (đánh dấu ✅ = đã kiểm lại trong phiên này; còn lại là số dẫn từ phiên grill):

- **F1** ✅ RQ1/RQ2 chưa có số trên gold: `artifacts/p3-ablation/` = 19 tệp dev; `gold-100.json` không tồn tại.
  Truy hồi tất định, $0; smoke `b2s1s3a` × 3 câu = 20 s (gồm nạp model), hash `0f505b39d692ef31` ⇒ 100 câu ≈ 40 s.
- **F2** 13/35 câu "có số" không có con số pháp lý nào trong gold branch (`16,19,22,30,33,39,58,60,64,65,66,98,99`)
  ⇒ 22,4 % số đã chấm ở g1 không chấm được theo cấu trúc (16,7 % ở g0); giải thích vì sao "số đúng" không tương
  quan với trích trúng gold.
- **F3** Trên 22 câu chấm được: câu đúng hoàn toàn G1 **15/22 (0,682)** vs G0 **12/22 (0,545)** = **+13,6 điểm**,
  paired bootstrap **[+0,0000; +0,3182] p=0,096**; tỷ lệ số 0,844 vs 0,811 (p=0,167) ⇒ **chưa có ý nghĩa**.
- **F4** 14 ca "sai hết số" của g1: 7 ca `cite_r=1,0` + `n_unsupported=0` (ghép nhầm Khoản/loại xe — đúng giới hạn
  ADR-0021 đã ghi) + 6 ca gold branch không có số (F2) + 1 ca `q83`.
- **F5** L3: 30 câu, TB 2,17 gold, cite R 0,483; **S2 đã trượt ADR-0019 và đang tắt** ⇒ trần truy hồi L3 của cấu hình
  đang ship **chưa từng được đo trên gold**.
- **F6** ✅ ADR-0004 bypass có trong code (`answer/turn.py:282`, `_co_dia_chi`): câu bị chặn vì ý định đều không
  có địa chỉ pháp lý phân giải được. Thinking mode bỏ qua temperature (ADR-0022) ⇒ analyzer không tất định.
- **F7** ✅ `trace["chunks"]` có trong `turn.py:312-321` nhưng `_score()` (`scripts/eval_answer.py:133`) không chép ra,
  cũng không lưu text ⇒ hậu kiểm "model sai vì chunk nào" phải đọc lại từ `/tmp/gold-100.json` nếu có.

**Round 1 — câu hỏi đã nêu, khuyến nghị kèm theo (chưa chốt):**

| # | Câu hỏi | Khuyến nghị |
|---|---|---|
| Q1 | Đóng băng đường trả lời sau gold? (a) tuyệt đối, phát hiện thành limitations; (b) chỉ sửa defect + đo lại trên dev và công bố cấu hình khác; (c) tự do, báo cáo ghi khoảng cách | **(a)** — ADR-0022 đặt mục tiêu "thứ người dùng thấy khớp số trong báo cáo"; đổi sau gold làm RQ3 + ADR-0021 mất tính so sánh. Chuyển "tấn công L3" từ sửa sang **giải thích bằng số** (F1 + F5) |
| Q2 | Dồn giờ vào đâu: (a) chạy truy hồi gold ngay ($0, ~1 h); (b) sửa harness trước; (c) viết limitations; (d) P5 demo | **(a) → (c) → (b) nếu còn giờ.** (a) là deliverable báo cáo đang thiếu hoàn toàn và trả lời "L3 hỏng vì truy hồi hay generator" không tốn API |
| Q3 | Trình bày RQ3: (a) giữ ADR-0021 làm metric chính + bảng phụ "22 câu chấm được" nhãn hậu kiểm; (b) đổi metric chính; (c) chỉ limitations | **(a)** — F2 không phải "model sai" mà là metric không chấm được 22 % số; đổi metric chính phá ADR-0009/0021 |
| Q4 | Ghi F2 ở đâu: (a) addendum ADR-0021 (31/10, nhãn hậu kiểm); (b) RESULTS + báo cáo; (c) ADR mới | **(a)** — ADR-0021 là nơi định nghĩa "con số đúng" nên giới hạn của nó phải ở cùng chỗ |

**Round 2 dự kiến:** chạy biến thể nào trên gold (b2s1s3a hiện ship? có bật lại S2?), pool/k có giống ablation dev
không, và cách viết limitations cho L3 + từ chối oan.

## 4. Đọc trước khi vào phiên grill

`AGENTS.md` → `PLAN.md` → `.scratch/p4-answer-product/gold-100/RESULTS.md` → `docs/adr/0021` (định nghĩa con số +
RQ3) → `docs/adr/0009` (protocol, gold chạy một lần) → `docs/adr/0022` (model/thinking/prompt đóng băng) →
`docs/adr/0019` (cổng ship S2) → `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:97` (lệnh gold
bị trì hoãn).

## 5. Chặn / việc chủ dự án

- **`JEV_API_KEY` không có trong `.env`** (không có dòng `JEV_*` nào) trong khi `PLAN.md` đang tick `[x]` ⇒ ticket 13,
  14, 15 bị chặn và RQ2 thiếu hàng RJ. Cần chốt: thêm key, hoặc bỏ hàng RJ + 30 câu dựng sẵn và ghi lý do.
- Hạn mức OpenRouter: còn **$2,96** (31/10). Đo truy hồi gold **không tốn tiền**; P5-01 + diễn tập 150 lượt ≈ $0,3–0,6.
- `docs/explainer.html` vẫn lệch nội dung cũ (RQ1–RQ3, "P0–P5", "18 ticket P3") — sửa trước khi đem đi thuyết trình.

## 6. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask.
- Máy này là **Arch** ⇒ được chạy workload nặng (probe A1 ~2 s chunk, CI ~20 phút).
- Mọi khẳng định phải có lệnh đã chạy; số đo ghi ngày. Peer agent là ngữ cảnh, **không** là thẩm quyền — tự kiểm lại.
- Giao việc giữa pane: skill `herdr-orch` / `herdr-app-orch`, địa chỉ bằng pane ID, peer phải `idle`/`done`.
