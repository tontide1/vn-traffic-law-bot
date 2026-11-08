# TODO — đầu việc ngắn hạn (tới freeze 20/11/2026)

Danh sách **thứ tự thực hiện** các đầu việc ngắn hạn còn lại. Nguồn chuẩn vẫn là `PLAN.md` và ticket trong `.scratch/`:
file này **không** đổi phạm vi, không đổi đăng ký trước, không thay quyết định nào trong `docs/adr/`. Mục nào xong thì tick
và ghi Commit/ngày (một dòng); khi hết việc thì xoá mục đã xong.

Trạng thái RQ chốt ngày 06/11/2026 tại `544e5b8`:

| RQ | Số đo | Chương | Thiếu |
|---|---|---|---|
| RQ1 cấu trúc | ✅ dev 255 câu + gold 95 câu (`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:111-135`) | ❌ | kiểm chứng độc lập P3-18; câu chữ S3b |
| RQ2 rerank | ✅ **xong** — 4 cấu hình trên cùng trục `--rerank-candidates` (K1: `b2r1`/`b2r2` {10,20,50}; P6-07: `b2rj` {10,20,35}); số + bảng ở `.scratch/p6-measurement/issues/07-rq2-rj-row.md:217-307` | ❌ | — |
| RQ3 trích dẫn | ✅ | ✅ `docs/report/chuong-rq3.md` | — |
| RQ4 chunking | ✅ dev + gold + theo tầng (`.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:85-125`, §Comments "cắt số theo tầng") | ❌ | — (P7-03 `--group` còn, không chặn RQ4) |

**Định nghĩa "xong RQ" (chủ dự án chốt 06/11/2026): có số + bảng trong ticket.** Chương **không** thuộc định nghĩa xong — viết
sau freeze như `PLAN.md:3`. Vì vậy đường găng trước 20/11 là **Khối 1 + Khối 2 + Khối 3**; Khối 4 để sau.

**Quy ước bắt buộc (từ `AGENTS.md` + `PLAN.md`):** đăng ký trước phải **commit trước** lượt đo; số phải chạy trên **Arch**;
không chạy hai job GPU cùng lúc; `.env` không đọc (dùng `set -a; . ./.env; set +a` rồi in masked); không sửa sau khi có số.

---

## Khối 1 — RQ2: đường cong thời gian theo `--rerank-candidates`

**Đã duyệt 06/11/2026 — làm**, không dùng nhãn "không đo được".

Lý do: ticket 06 tự kết luận trục thời gian đúng là `--rerank-candidates`, **không phải** `pool`
(`.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:57-59`). Trong repo **không có** bảng số 12/20/50 — câu
"P0 đo 12/20/50" chỉ là help text của cờ (`scripts/eval_retrieval.py`, commit `96e1a4f`). Số thật đang có: pool 10 vs 20 chỉ
R@5 (`p3-retrieval-seam/issues/12-…md:59-61`), độ trễ chỉ ở pool 20 (p50 8,9 s dev / 10,3–10,5 s gold).

- [x] **K1-1** Mở ticket `P6-10` trong `.scratch/p6-measurement/issues/`: lưới `--rerank-candidates {10, 20, 50}` ×
      `{b2r1, b2r2}`, dev 255 câu, metric R@5/R@10/MRR/nDCG + p50/p95 **cả lượt truy hồi** (`--out` không lưu `steps` nên
      không có p50 riêng bước rerank), câu mô tả `ΔRecall mỗi 100 ms`.
      Đăng ký trước các điểm lưới và **commit trước khi chạy**. Ticket `10-…md` đã commit `bb0d912`; QA 2 vòng + 1 vòng số, số tái lập 36/36 ô.
- [x] **K1-2** Chạy lưới trên Arch, **chạy qua đêm** bằng `nohup`: ước **≈6,3 h chạy / ≈7,5 h wall-clock**, **$0** (rerank cục bộ).
      Xong 06/11 06:38:57: **5 h 33** (nhanh hơn ước vì `rc=50` chỉ chấm ~35 ứng viên — pool 20/nguồn chặn ở ~40).
- [x] **K1-3** Bảng + kết luận vào Comments ticket; nếu trục thời gian không đủ ý nghĩa thì ghi thẳng "không đo được" theo
      mẫu P6-08 (TTFT), không suy diễn. **Xong:** điểm gối `rc=20`; `b2r1` 10→20 = +0,000926 R@10/100 ms; 20→50 không đọc được;
      `b2r2` 20→50 = −0,000401 (hại, p=0,046) và MRR ủng hộ `rc=10`.

**Điều kiện xong:** có bảng 2 cấu hình × 3 pool, mỗi ô có Δ + CI 95%, p50/p95 và câu trả lời bằng số cho "bao nhiêu
Recall@10 mỗi 100 ms" — hoặc nhãn "không đo được" kèm lý do.

## Khối 2 — RQ2: hàng RJ (Jev qua API, ADR-0026)

Chặn thật: `rj`/`b2rj` **chưa có trong code** (`src/traffic_law_chatbot/retrieval/retriever.py:1359-1381` — `VARIANTS` không
có khoá nào cho Jev) ⇒ đây là code của P4-15, không phải chỉ chạy lệnh.

- [x] **K2-1** **P4-15** — backend `rj` + biến thể `rj`/`b2rj` theo hợp đồng `_step_rerank`; đóng băng câu hỏi Noul + ghi mã
      băm; ghim `JEV_MODEL` (không dùng alias `jev-latest`); hạ cấp `degraded_reason` khi Jev lỗi/timeout/hết quota (có test).
      Nguồn: `.scratch/p4-answer-product/issues/15-rq2-rj-rerank-variant.md`. **Xong:** commit `9951460` + `a735b80` (2 vòng review,
      9/9 mục). Hash `b2rj` `6641849036d6118e`, `rj` `8dd7d48034967167`; mode `batch` theo probe.
- [x] **K2-2** Duyệt chi phí 06/11/2026: **≈ $0,67 cho P6-07**, chủ dự án xác nhận số dư OpenRouter **> $2,5**. Khi chạy vẫn ước
      trên ~5 câu trước lượt thật.
- [x] **K2-3** **P6-07** — **xong 06/11:** 4 lượt hợp lệ (`rc10`/`rc20`/`rc20c`/`rc35`) + 1 lượt thay thế bị loại (`rc20b`,
      `degraded 7/255`); 4 cấu hình × 3 pool ⇒ **đổi thành** lưới `--rerank-candidates` {10,20,35} (chủ dự án duyệt, vì ticket 06
      đã chứng minh mở hybrid pool không mua Recall). Tiền **$0,511/$0,65** (probe $0,025 + 5 lượt $0,486). Số + bảng + Δ + độ
      ổn định ở ticket 07 §Comments. Điểm gối `rc=20`; `rc35` = `trần là pool` + `trong nhiễu` mà đắt hơn 62 %.

**Điều kiện xong:** bảng RQ2 đủ 4 cấu hình (`b2`, `b2r1`, `b2r2`, `rj`) × 3 pool, hoặc ghi rõ RJ **chưa đo** nếu chủ dự án
không duyệt chi phí.

## Khối 3 — RQ4 + P7: hai bảng cross-ref + phân tích theo tầng

Cả ba việc **không cần GPU, không tốn tiền**. Chỉ **K3-3** nằm trong định nghĩa xong của RQ4; **K3-1/K3-2** là điều kiện của
**P7** và là cổng PLAN đặt trước khi viết chương RQ4 (`PLAN.md:39`).

- [x] **K3-1** **P7-02** `scripts/crossref_metrics.py`: 3 cột `phủ@tautology`/`@200`/`@full` + bảng "trần cấu trúc" trên **dev
      và** gold-100. **Xong 06/11, QA độc lập 4/4 PASS — 0 số lệch; 60 cặp đọc tay 0 sai, precision 100 % [94,0; 100,0]:** 3 bảng (số chính có tổ tiên · đối chiếu chỉ hậu duệ · 4 định nghĩa chunk-có-
      tham-chiếu) + trần cấu trúc **0 provision > 512** (dev max 185, gold max 230) ⇒ A2/A3 không bị chặn bởi cắt cụt. Số chính
      `291/3276 = 8,9 %`; `tautology = 0` trên dữ liệu thật. Nguồn: ticket 02 §Comments.
- [x] **K3-3** Cắt số RQ4 **theo tầng**: A3 hơn A0 rõ ở **L1** (+0,3590 p=0,000) và **compound** (+0,2750 p=0,000), tầng đời thường/
      LLM trong nhiễu; ở **equal-token gần như biến mất** (A3 **âm** ở L3/llm-ref −0,1154 p=0,044). Không số nào lệch ticket 04/05.
      Nguồn: ticket 05 §Comments "cắt số theo tầng". Tầng <20 câu (L1/llm-addr 6 · L2/llm-addr 7 · L3 19) chỉ báo mô tả.
      **Tái lập:** `scripts/rq4_by_tier.py` (commit `0852ec9`) in đúng 112/112 dòng bảng của `ket-qua.txt`; trước đó logic nằm
      trong `artifacts/` (gitignored) nên không tái lập được từ repo.
- [x] **K3-2** **P7-03** cờ `--group` (`ref`/`plain`) + lượt baseline nhóm — commit `06fd8c3`, QA độc lập 7/7 PASS.
      Luật: `ref` khi một gold provision có `tham_chieu` đi ra trong `relations.jsonl` (hai đầu khác rỗng) ⇒ **ref 105/256 (41 %)**,
      plain 151, **46 câu gold lẫn** (vào ref); trong mẫu số còn ref 104 vì `devset-v1-llm-addr:4` bị loại là
      `excluded_unretrievable` (gold của nó đúng là nguồn `tham_chieu`).
      Số `b2` (hash `da7cd78817744376`): ref n=104 **R@5 0,4135 · R@10 0,5240 · MRR 0,4329**; plain n=151 **0,3444 · 0,4272 · 0,2337**;
      all 0,3725/0,4667/0,3149 — **khớp bit-for-bit `artifacts/p6-pool/b2-pool20.json`** (đúng bất biến của ticket).
      Số `b2s1` (hash `29a849f0636ab4dd`): Δ R@10 **ref +0,2212** vs **plain +0,2483**, Δ R@5 +0,2596 vs +0,2682 ⇒ **CI chồng lấn,
      chưa có bằng chứng S1 nghiêng về nhóm ref** (all +0,2647/+0,2373/+0,3214/+0,2803 khớp `bang.md` hàng S1).
      Bài học ghi luôn: câu `ref` **dễ hơn** cho b2 (+9,7 điểm R@10, MRR gần gấp đôi), nhưng `ref` không đồng nhất — tầng
      llm/llm-ref ≈ 0,67-0,77 R@10 còn L4/compound **0,09**, L1 **0,29**.
      Nguồn: `.scratch/p7-crossref-augment/issues/03-eval-cross-ref-group.md` (Comments + bảng chéo `ref × tier`).
      **Nợ kỹ thuật:** #1 (Δ hardcode) + #5 (`--baseline` ngoài `--variant` ⇒ Δ im lặng) **đã đóng** ở `0689170` — cảnh báo ra
      stderr, stdout không đổi byte nào, có test canh bằng mutation. Còn #2/#3/#4 (câu không nhãn rơi vào `plain`; `mixed`
      đếm trên gold đã nạp; cảnh báo power lặp) — ghi ở cuối ticket 03, không chặn.
**Điều kiện xong:** hai bảng số + tầng nhóm nằm trong ticket, không còn mục "chưa kiểm / còn nợ" nào thuộc RQ4.

## Khối 4 — Chương RQ1 / RQ2 / RQ4 (sau freeze, không thuộc định nghĩa xong RQ)

Khuôn theo `docs/report/chuong-rq3.md` (293 dòng, §1–§8: câu hỏi → thiết kế đo → điều kiện chạy → kết quả → đọc kết quả →
bất thường → hạn chế → kết luận). Chỉ dùng số đã có, không chạy lại.

- [ ] **K4-1** Chương RQ1 — dùng bảng gold 10 hàng + bảng theo tầng. **Phải nói rõ giá của S3a** (câu chữ đã chốt 06/11/2026:
      nói thẳng, không grill lại): `b2s1s3a` MRR **0,3797**
      so `b2` 0,5362 (Δ −0,1565, p=0,004) và R@5 0,6509 so `b2s1` 0,7158 — S3a bật vì **đúng đắn**, trả giá bằng thứ hạng
      (ADR-0020 addendum 01/11). Kèm kết quả âm S2/S3b và hạn chế cỡ mẫu tầng.
- [ ] **K4-2** Chương RQ2 — chỉ viết sau Khối 1 + Khối 2. Nếu RJ không chạy được thì ghi lựa chọn API là **chưa đo**.
      **Đã có sẵn vật liệu để bê:** `docs/report/ghi-chu-ha-cap-rj.md` — cổng ADR-0026, 5 lượt `b2rj`, lượt chẩn đoán `rc20d`
      (1/255 = 0,39 %, lý do `timeout`, loại trừ 429/schema), đoạn văn mẫu ở §7, và danh sách điều **không** được nói ở §6.
- [ ] **K4-3** Chương RQ4 — chỉ viết sau Khối 3. Kết luận đã hình thành: ở N=10 A3 hơn A0 (+0,1549 dev; gold +0,0632 CI chứa 0
      ⇒ **chưa đủ lực**), ở equal-token Δ≈0 ⇒ ưu thế là **ngân sách token**, không phải ranh giới cắt; A2 giảm `money_kept`
      (603/607) nên không bao giờ là mặc định.

---

## Khối 5 — Slide báo cáo (06/11, yêu cầu của chủ dự án)

- [x] **K5-1** Bộ slide HTML + Tailwind trong **`slide/`**: `index.html` (**24 slide** — có slide “Cách đọc: ký hiệu + chỉ số”, mở bằng `file://`, ←/→/Space, in ra 24 trang
      960×540 pt) + `README.md` (bản đồ bằng chứng cho từng con số). Nội dung: 4 RQ giải thích bằng lời thường · kết quả · hạn
      chế · **13 quyết định agent tự làm** (kèm cột “ai phải trả giá” và trích dẫn) · việc còn lại. Do agent riêng (`slides`,
      pane `w5:p8`) làm; đã render kiểm 1440/1024/390. Commit `4fd04ec`.

## Việc nhỏ đang treo

- [x] Tick lại trạng thái `P6-04`/`P6-05` từ `needs-triage` → `done` (06/11/2026, chưa commit).
- [x] Kiểm chứng độc lập **P3-18** — **xong 08/11/2026**: agent khác soát 4 phép kiểm (đăng ký trước, số khớp JSON thô, mặc định chỉ bật bước đã qua, chạy lại `b2` khớp bit) đều ĐẠT; SA đối chiếu lại từng phép. Bắt được 1 lỗi thật: **hàng R2 chạy `rerank_pool=20` chứ không phải 10 như đăng ký** (CLI ghi đè) — đã sửa `scripts/eval_retrieval.py` + test; **kết luận "R2 không qua" không đổi**. Chi tiết: `p3-retrieval-seam/issues/18-…md` §"Đính chính 08/11/2026".
- [x] Duyệt dòng S3b "nón bảo hiểm" — **chủ dự án duyệt 06/11/2026**, đã thêm dòng `status = "đã duyệt"` vào `docs/corpus/query_normalization.toml`.
- [ ] (mới) Đo lại `b2s3b` sau khi thêm dòng "nón bảo hiểm" nếu chương RQ1 cần — **đã đo lại 07/11/2026 (`0ec6819`): no-op, số y hệt**; chỉ còn việc quyết định có thêm câu "nón bảo hiểm" vào dev set hay không.
- [ ] Push commit đang chờ trên `main` — **chỉ khi chủ dự án bảo**.
- [ ] Xoá `reference/` (257 MB, đang được git track) trước khi public repo — **chủ dự án**.

## Đã chốt 06/11/2026 (chủ dự án)

1. **"Xong RQ" = có số + bảng** trong ticket; chương viết sau freeze, không chặn việc đóng RQ.
2. **Làm Khối 1** — không khai báo trục thời gian RQ2 là "không đo được".
3. **Duyệt $0,67** cho P6-07; số dư OpenRouter hiện **> $2,5**.
4. **S3a: nói thẳng** như K4-1.
5. **Duyệt dòng S3b "nón bảo hiểm → mũ bảo hiểm"** — đã thêm vào bảng với `status = "đã duyệt"`; muốn số S3b mới thì phải đo lại.
6. **`JEV_TIMEOUT_SECONDS=3`** (chủ dự án nâng) + **duyệt vượt trần $0,65** để xác nhận cơ chế hạ cấp: lượt `rc20e` → **0/255**
   hạ cấp (trước đó `rc20d` 1/255, lý do `timeout`). Tổng chi hàng RJ **$0,7012**. ~~Còn treo sổ sách~~ **xong 07/11/2026**:
   mặc định 3 s đã vào code + `.env.example` + addendum ADR-0026.

Thứ tự thực hiện từ đây: **K1-1 → K1-2 → K1-3** (không có code, chỉ ticket + chạy) song song được với **K2-1** (code P4-15,
không cần GPU); sau đó **K2-3** (cần GPU + tiền) và **K3**; cuối cùng mới tới **K4**.

**Cập nhật 07/11:** **P6-09 xong** — bảng 8 nhóm × ba nhãn, chủ dự án duyệt cả 8 nhãn và xác nhận chấm nhóm (g); ô Arch của P4-13
đã chạy (40 câu, model thật, $0,029, `degraded 0/40`) ⇒ `security` và phần đối kháng của `robustness` có số thật. **P6 hết việc**;
còn lại đúng **chương** (sau freeze 20/11) và việc của chủ dự án (P5-01, push, purge `reference/`).

**Cập nhật 06/11 cuối phiên:** K1 ✅ · K2 ✅ (RQ2 đóng) · K3-1/K3-3 ✅ (chờ QA độc lập) · K5-1 ✅ (slide, chưa commit). RQ1–RQ4
**đều đã có số + bảng**; K3-2 (`--group`) **xong 06/11** (`06fd8c3`); còn lại **chương** (sau freeze), **P6-09** (bảng 8 nhóm, cần chủ dự án duyệt nhãn) và các việc của chủ dự án.
