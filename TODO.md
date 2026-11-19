# TODO — đầu việc ngắn hạn (tới freeze 20/11/2026)

Danh sách **thứ tự thực hiện**. Nguồn chuẩn vẫn là `PLAN.md`, `docs/adr/` và ticket trong `.scratch/`: file này **không**
đổi phạm vi, không đổi đăng ký trước, không thay quyết định nào. Xong thì tick + ghi Commit/ngày (một dòng).

**Định nghĩa "xong RQ" (chốt 06/11): có số + bảng trong ticket.** Chương viết sau freeze (`PLAN.md:3`).
**Kiểm 13/11: cả 4 RQ đã đạt định nghĩa này**; còn 3 chương (RQ3 đã có).

**Quy ước (từ `AGENTS.md` + `PLAN.md`):** đăng ký trước phải **commit trước** lượt đo; số chạy trên **Arch**; không chạy hai
job GPU cùng lúc; `.env` không đọc (dùng `set -a; . ./.env; set +a` rồi in masked); không sửa sau khi có số.

Trạng thái RQ (cập nhật 14/11/2026 — kiểm lại 13/11):

| RQ | Số đo | Chương | Thiếu |
|---|---|---|---|
| RQ1 cấu trúc | ✅ dev 255 + gold 95 (`.scratch/p3-retrieval-seam/issues/18-…md:111-135`); bảng dev đầy đủ **chỉ ở** `artifacts/p3-ablation/bang.md` (gitignored) | ❌ | câu chữ S3b; chép bảng dev vào git; tính lại p/CI bảng tầng |
| RQ2 rerank | ✅ 4 cấu hình trên trục `--rerank-candidates` (`.scratch/p6-measurement/issues/07-…md:217-307`) **+ mặc định mới `rjs3a`** (`docs/adr/0030-…md:29-52`) | ❌ | chương; nói **Q2 đã bật 0,9**; 3 lỗ hổng: gold thiếu hàng `b2r1/b2r2/b2rj`, thiếu bảng tầng cho RJ, hàng `rc20e` (trần 3 s = sản phẩm, `artifacts/p6-rj/b2rj-rc20e.json`) chưa vào bảng |
| RQ3 trích dẫn | ✅ micro `.610 → .583` (PDF đã nộp) + **macro 28 câu `.637 → .663`, p=0,169** (metric chính từ 02/11) | ✅ `docs/research/chuong-rq3.md` | chương phải in **cả hai** bảng, không trích “−2,7 điểm” |
| RQ4 chunking | ✅ dev 255 `.4667 → .6216 (+.1549)` (`04-…md:262-266`) + gold `.7000 → .7632 (+.0632 p=.158)` (`05-…md:85-125`) + cắt theo tầng (`05-…md:163-199`) | ❌ | — |

**Sản phẩm đang chạy khác mốc đo:** bước xếp lại mặc định = **Jev `rjs3a`**; cổng Jev bật với **Q1 tắt (1,01), Q2 = 0,90,
Q4 = 0,7** (`src/traffic_law_chatbot/answer/jev.py:105-109`). Gold R@10 0,8000 → **0,8825**, MRR 0,3797 → **0,4630** (p=0,000). Chi tiết + hệ quả:
`HANDOFF.md` §3.

---

## Khối 11 — P9/P10: đóng sổ 16/11, **chốt 19/11** (K11-1…K11-7 xong; chỉ còn K11-3 hoãn sau freeze)

Bối cảnh: PR **#8 (P9 `/admin`)** và **#9 (P10 lưới chunking)** đã merge; nhánh super-admin merge ở `7623c75` (= `origin/main`).
**P9 9/9 vé `done`**; P10 **15/15 `done`** (19/11: `08b` có bảng quyết định RQ4 ở `docs/research/rq4-ma-tran.md` §6b). `K11-1` đã ghi sổ `p10-07b`.
Chi tiết + bẫy phiên: `HANDOFF.md` §0–§4.

**Đã xong 16/11 (giữ để tra):**

- [x] QA `p9-07` bằng trình duyệt thật (6/6 ĐẠT, `artifacts/p9-07-qa/` 28 PNG + `artifacts/p9-07/` 8 PNG); vá F1 a11y;
      **phát hiện + sửa hồi quy tràn ngang 412 px do chính bản vá**; sửa font `font-mono` → JetBrains Mono.
- [x] Review độc lập PR #8 vòng 4 (0 finding chặn merge) + đóng R2 (test canh đủ 3 nút, mutation đỏ) — `95428c7`, `38afb65`.
- [x] Đóng vé `p9-07` (`4cdbb42`), điền bản duyệt `.scratch/APPROVAL-2026-11-16.md`, **bỏ mật khẩu plaintext** (`7babfc6`).
- [x] `p10-07b`: chấm 20 câu bằng 5 bộ nhãn độc lập + 2 review riêng cho Câu 13; **20/20 ô đã tick** trong
      `artifacts/p10-07a/cham-tay-20-dien.md`. Kết quả: 18 `du_can_cu` · 1 `thieu_can_cu` (Câu 20 `llm:30`) ·
      1 `trai_bang_chung` (Câu 13 `compound:16`); **đồng thuận judge 18/20 = 90 %**, κ vô nghĩa (judge 1 nhãn).
- [x] Ticket `design-tokens-a11y/01` (`needs-triage`) cho 6 finding tương phản + `DESIGN.md` tự mâu thuẫn `:166` vs `:292`.
- [x] Dọn 25 worktree (79 GB) + 24 nhánh đã merge.

**Còn mở:**

- [x] **K11-1** Ghi Comments `p10-07b` (mẫu số 20, 18/20, 2 ca lệch kèm lý do) → nâng `Faithfulness` = `đã đo`
      **kèm cảnh báo κ**, `Status: done`. **17/11/2026** — chủ dự án xác nhận 20 nhãn; registry sinh lại (`--date 2026-11-17`,
      chạy hai lần byte-identical); nhóm 07 còn `ô chưa đo: Relevance, Completeness`. Registry sinh lại cả tệp nên coi như xong
      phần registry của `K11-4`; `PLAN.md` đã được sửa ở `K11-4` (17/11).
- [x] **K11-2** Vé lỗi trả lời — **17/11/2026**: dir mới `.scratch/answer-legal-reference/` với `01` (sai quy chiếu văn bản
      `compound:16`) + `02` (lưu ý "Điều 17 đã được sửa đổi" không căn cứ, `llm:30`). Mỗi vé có repro, nguyên văn Bằng
      chứng, và vì sao `citation_check` lẫn judge đều trượt.
- [ ] **K11-3** Ngữ cảnh chương tới chỗ model đọc — **vé `.scratch/answer-legal-reference/issues/03-…md`** (`ready-for-human`).
      **Không làm trước freeze 20/11**: tầng A (đưa `chapter_title` vào payload Bằng chứng, không re-embed) đổi
      `prompt_sha256` ⇒ phải đo lại số phía sinh ≈ $0,1; tầng B (`include_chapter_in_text`, `chunker.py:82`) đã bị
      ADR-0016:12,49 loại bằng số ⇒ cần addendum ADR + re-embed GPU (Arch).
- [x] **K11-4** `p10-11`: **17/11/2026** — chủ dự án cho phép; sửa 8 chỗ trong `PLAN.md` (bảng §5.1 + 2 chỗ cùng loại),
      registry sinh lại `--date 2026-11-17` hai lần byte-identical; vé `11` `done`.
- [x] **K11-5** `p9-08`: **17/11/2026** — sửa `cf-domain` §7 (UI ở `/admin/`; Access bắt buộc `api/admin*`, tuỳ chọn `admin*`);
      tệp trước đó untracked nay được track; `HANDOFF.md` không sửa (bản 16/11 không còn §2.2, chờ “chuyển phiên”).
- [x] **K11-6** `R1` a11y: **17/11/2026** — dòng của chính mình ẩn hoàn toàn các nút không dùng được (Thu quyền, Khoá, Xoá) thay vì disable kèm `sr-only`; đóng nợ a11y R1 trong vé `p9/09` (ADR-0034).
- [x] **`p9/09` phân vai quản trị** — **18/11/2026**: `super_admin` toàn quyền + `admin` **chỉ đọc** (ADR-0034, migration
      `006` backfill mọi `is_admin` cũ thành `super_admin`); `require_super_admin` 403 trên 5 endpoint ghi; guard
      "super_admin cuối cùng" **cùng transaction** với lệnh ghi (`FOR UPDATE` giữ tới commit); UI ẩn nút ghi với `admin`.
      Merged **`7623c75`** sau 2 vòng reviewer độc lập (F1–F7 đóng; mutation: bỏ guard ⇒ test đỏ, bỏ `role` ⇒ 4 test đỏ).
      *Known gap đã ghi trong vé*: race hai super_admin xoá/khoá nhau đồng thời **không có test tái hiện** (cần 2 connection).
- [x] **K11-7** Chủ dự án **ký** khối "Chữ ký" `.scratch/APPROVAL-2026-11-16.md` — **19/11/2026** (tontide1). Agent làm tiếp §7:
      điền **16 ô** `phán quyết` + **§4b** ba đoạn kết luận RQ1/RQ2/RQ3 trong `docs/research/bang-quyet-dinh-rq.md` (đổi trạng thái
      NHÁP → **ĐÃ CHỐT 19/11/2026**; mọi cặp mang nhãn `so sánh hậu định` + p thô theo A11.1); đóng vé `p10/09b` và `p10/10b`
      (nhãn 12 nhóm khớp registry, `Faithfulness` = `đã đo` kèm cảnh báo κ); ghi nhận duyệt vào `p6-09`. **`p10/08b` còn mở**:
      bảng quyết định RQ4 **6 cột** (12 cấu hình × độ trễ × tiền) chưa tồn tại — §3 bản duyệt chỉ chốt 4 câu định hướng.

---

## Khối 0 — Báo cáo 10/11 + video (ƯU TIÊN 1)

Đặc tả: `docs/reports/AGENTS.md` (§3 tỉ lệ 6 trang, §4 hình, §5 video, §6 nguồn số) + `docs/reports/DESIGN.md` (video).
Vị trí: `docs/reports/tien-do-10-11/`.

- [x] **K0-1** Chốt nội dung 6 trang — `main.tex` (thứ tự mục 1–5; bảng RQ1 **3 hàng** trên gold 95; bảng RQ2 4 hàng).
      **09/11, `d0fb5ce`** — chủ dự án soát lại thứ tự trang khi đọc PDF.
- [x] **K0-2** Dựng hình theo ngưỡng mới: H1 `h1-pipeline`, H2 `h2-pipeline-rag` (gộp H2+H3 cũ), H3 `h3-tien-do`;
      nguồn HTML+SVG ở `hinh/nguon/ban-b/` (Arial, canvas 1600). **10/11, chốt bản B, xoá bản A và C**
- [x] **K0-3** `main.tex` + `nguon-so.md` (81 dòng, mỗi số một dòng `giá trị — path:line`); RQ2 có hàng "Cấu hình đang
      dùng 0,7314"; không ADR/PLAN/ticket/`path:line` trong PDF (đã grep). **09/11, `d0fb5ce`**
- [x] **K0-4** `tectonic -X compile main.tex`; `pdfinfo` = **6 trang**. **09/11, `d0fb5ce`** — soát lại **12/11**: 6 trang
      A4, PDF khớp `main.tex` mới nhất (`pdftotext` có `Giảng viên hướng dẫn` + `1. Giới thiệu`, chỉ xuất hiện từ
      `c0f4ade`), font nhúng = **Liberation Sans**.
      *Tiêu chí cũ "font Arial nhúng" **hết đúng**: `main.tex:11` dùng `\IfFontExistsTF{Arial}{…}{Liberation Sans}`
      và máy Arch này không có Arial (`fc-list | grep -ci arial` = 0) — xem `docs/reports/AGENTS.md` §3.*
      *Bản **đã gửi** giảng viên là `báo-cáo-đồ-án-chatbot-luật-2026-11-10.pdf` (`LiberationSans*`); `main.pdf`
      sinh lại mỗi lần compile ⇒ phải đổi tên lại trước khi nộp.*
      *Còn chưa kiểm: `pdftoppm` từng trang xem có tràn bảng/hình; ngưỡng chữ ≥ 35 px trên 3 PNG.*
- [ ] **K0-5** **Video 5–6 phút**: dựng `video-tien-do-10-11/` (Remotion, bê cấu trúc `slide-video/` — composition
      `Report` 1280×720 + `scripts/tts.py`, **không sửa** thư mục đó), 5 mục theo §5, chữ trên cảnh ≤ 12 từ, cảnh ≤ 40 s,
      có cảnh đính chính P3-18 ≤ 25 s.
      *10/11: chủ dự án hoãn tới khi xong project; 12/11 soát lại — vẫn chưa có `video-tien-do-10-11/`. **13/11: chủ dự án
      chốt làm sau khi xong MVP** — không còn là đường găng.*
- [x] **K0-6** Chốt **3 hình** (H1–H3), bỏ H4; sửa đặc tả tự mâu thuẫn + số lệch. **10/11, `8eadc47`** — kiểm lại 12/11:
      `AGENTS.md` không còn "Bốn hình"/`H4`; `:77` "3 hình PNG", `:181` "1.075 test … 15.047 dòng" (bản nộp 10/11 ghi
      1.073), `:149,183` "72/83" (mốc bản nộp), `:221` checklist "Đủ **3 hình** H1–H3".
- [ ] **K0-7** Sửa lỗi câu trong `main.tex` (phát hiện 12/11): `:36-37` câu cụt — "Phạm vi là 50 văn bản … thư viện pháp
      luật. **quan trọng ngang phần trả lời.**" (mất chủ ngữ); §3 Lớp 1 và §5 lẫn tiếng Anh giữa câu (`benchmark`,
      `rag`, `user`, `feedback`); §3 còn "Dùng để tìm phân tích hệ thống"; §5 "Ba việc còn lại" nhưng liệt kê **4** mục.
- [x] **K0-8** Deck slide báo cáo tiến độ: **14 slide 16:9** dựng bằng pptxgenjs ở `slide/tien-do-14-11/`, đặc tả
      `slide/DESIGN.md`; hình H1–H3 đổi sang palette lam. **12/11** — `check-pptx.py` PASSED; artifact (`deck.pptx`,
      `deck.pdf`, `render/`) bị gitignore ⇒ tái tạo bằng `node build.js` + `render.sh` rồi mới kiểm `pdfinfo` 14 trang.
- [x] **K0-9** Deck cho buổi **14/11**: ít chữ, chữ to (32 / 18–20 / 13 pt, bảng 18, KPI 44–54, ≤ 4 bullet),
      thuật ngữ ML/IR giữ **tiếng Anh** (rerank, embedding, chunk, gold set, dev set, Recall@10, MRR…); mốc ngày
      14/11 ở bìa + footer; đổi tên `slide/tien-do-10-11/` → `slide/tien-do-14-11/`. **13/11**, `bc464a9` + `8decf07`
      — `check-pptx.py` PASSED, `pdfinfo` 14 trang, đã xem cả 14 ảnh.

**Điều kiện xong:** `main.pdf` (đổi tên trước khi nộp) đúng 6 trang, font nhúng đúng nhánh `\IfFontExistsTF` (Arial nếu máy có,
không thì Liberation Sans) + **3 hình** đúng ngưỡng + video 5–6 phút 1920×1080, không cảnh nào quay giao diện, không có
`ADR`/`PLAN`/ticket trong PDF và lời bình.

## Khối 1–3, 5 — đã xong (giữ để tra commit)

| việc | xong | commit / nguồn |
|---|---|---|
| **K1** RQ2 đường cong `--rerank-candidates` 10/20/50 | 06/11, 5 h 33, $0 | ticket `p6-measurement/10-…md` |
| **K2** RQ2 hàng Jev (`b2rj`) + lưới `rc` 10/20/35 | 06–07/11, **$0,7012** | `9951460`, `a735b80`; `p6-measurement/07-…md` |
| **K3-1** `crossref_metrics.py` (3 cột + trần cấu trúc) | 06/11, QA 4/4 | `p7-crossref-augment/02-…md` |
| **K3-3** RQ4 cắt số theo tầng | 06/11 | ticket `p6-measurement/05-…md` |
| **K3-2** cờ `--group` (`ref`/`plain`) + 2 bảng | 06/11, QA 7/7 | `06fd8c3`, `0689170` |
| **K5-1** 24 slide HTML (`slide/`) | 06/11 | `4fd04ec` |
| P6-09 bảng 8 nhóm × ba nhãn | 07/11, 7/8 `đã đo` | ticket `p6-measurement/09-…md` |
| P3-18 kiểm chứng độc lập | 08/11, 4/4 ĐẠT, bắt lỗi R2 pool | `e5a797b`, `13d3ea6` |
| **Jev bật mặc định** (`rjs3a` + cổng, ADR-0030) | 08/11, $0,128 đo | `3633af5`; ADR-0030 |
| Ngưỡng Q1/Q2 đo trên dev → **Q1 tắt, Q2 = 0,9** | 09/11, $0,0114 | `67c0000`; ticket 14 (Status `done`) |
| Q3: bỏ miễn `khong_ro` + nhãn `pb03/pb08/pb23` | 09/11, đối chứng xấu 2/6 → 0/6 | `19735f9`, `bf25822` |
| **Lỗi phạm vi analyzer**: đo $0,0775 + sửa `_co_dia_chi` | 09/11, cứu 11/256, chặn thật 21 → 18/256 | `d9f24d7`, `4b2d27f`, `76e01cf`, `c44e240` |
| **Đổi định nghĩa phạm vi analyzer → corpus 50 văn bản** (ADR-0031) | 11/11, **18 → 6/256**, $0,0723 | `60e1d56`, `7a3ac24`; ticket `p4-answer-product/20` |
| **Ngưỡng vào default của code** (`intent=1.01`, `match=0.9`) | 09/11 | `d0fb5ce`; `src/traffic_law_chatbot/answer/jev.py:105-109` |
| **Báo cáo 10/11** (`main.tex`, 3 hình, `nguon-so.md`) | 09/11, `pdfinfo` 6 trang | `d0fb5ce` |
| **Báo cáo 10/11 bản B**: bộ hình HTML+SVG, chốt 3 hình, chữ theo giọng chủ dự án, font có điều kiện | 10/11 | `045eac7`, `10fe068`, `309c880`, `8eadc47`, `481272f`, `c0f4ade` |

## Khối 4 — Chương RQ1 / RQ2 / RQ4 (hoãn tới sau MVP, 13/11; không thuộc định nghĩa xong RQ)

Khuôn theo `docs/research/chuong-rq3.md` (§1–§8). Chỉ dùng số đã có, không chạy lại.

- [ ] **K4-1** Chương RQ1 — bảng gold 10 hàng + bảng theo tầng; **nói thẳng giá của S3a** (`b2s1s3a` MRR **0,3797** so `b2`
      0,5362, Δ −0,1565, p=0,004): S3a bật vì **đúng đắn**, trả giá bằng thứ hạng (ADR-0020 addendum 01/11).
- [ ] **K4-2** Chương RQ2 — gồm cả **quyết định bật Jev làm mặc định**: vì sao Jev thay được rerank cục bộ (759 ms so
      11 147 ms, $0,37/1.000 câu), **vì sao Q1 tắt** (câu bị chặn vẫn có gold trong corpus) và **Q2 bật 0,9** (A2 30/30,
      dev 0 lần đi tắt).
- [ ] **K4-3** Chương RQ4 — A3 hơn A0 ở N=10 (+0,1549 dev; gold +0,0632 CI chứa 0 ⇒ **chưa đủ lực**), equal-token Δ≈0
      ⇒ ưu thế là **ngân sách token**; A2 giảm `money_kept` (603/607) nên không bao giờ là mặc định.

## Khối 12 — RECALL@K đầy đủ (K = 1, 3, 5, 10, 20) — lên lịch sau freeze 20/11

Bối cảnh (trao đổi 18/11): harness chỉ báo `recall@5`/`recall@10` (`scripts/eval_retrieval.py:629`). `recall_at_k` là **coverage
toàn bộ gold**, nên câu nhiều gold (gold-100: 25 câu 2 gold, 5 câu 3 gold) sẽ ra `R@1`/`R@3` ≈ 0 một cách máy móc — phải
nói rõ khi in. **Dev cũng không phải 1 gold/câu**: 255 câu tính điểm = **176 câu 1 gold + 79 câu 2 gold** ⇒ trần trung bình
`R@1` trên dev = **0,8451** (phát hiện 19/11, sửa lại câu sai trước đó). `k` **không** nằm trong `config_hash`
(`retrieval/retriever.py:203-211`) ⇒ thêm k không phá số đã công bố;
còn `--depth` ghi vào `budget` ⇒ **đổi hash và đổi pipeline** (`cap_structural = budget // 2` ở `retriever.py:198`,
`part_quota = ceil(budget/n_parts)` ở `:287`).

- [x] **K12-1** `R@1` + `R@3` cho hàng Jev **từ khoá `top10` đã lưu** — **19/11/2026, $0**: **11 tệp / 12 cặp biến thể**
      (không phải 8), phép kiểm tái lập **12/12 khớp tuyệt đối** `recall@5`/`recall@10` đã lưu, **0/255 câu lệch**
      (script + log ngoài repo: `~/.herdr-orch/vn-traffic-law-bot/task-k12/{recompute.py,recompute.log}`).
      Số đo: `rjs3a` dev **R@1 0,2745 / R@3 0,4863** · `rjs3a` gold-95 **0,2386 / 0,5105** · `rj` **0,5235 / 0,6588** ·
      `rjs3b` **0,5176 / 0,6412** · `b2rj` rc10 **0,3078 / 0,4059** · rc20 **0,3275 / 0,4529** · rc35 **0,3392 / 0,4510**.
      **Đính chính câu cũ** ("R@1 = 0,3176 vì dev 100 % 1 gold, R@1 ≡ tỷ lệ `mrr == 1`") — **sai cả ba vế**: 0,3176 là tỷ lệ
      `mrr == 1` (81/255), còn R@1 thật là 70/255 = 0,2745 vì **22 câu `mrr == 1` chỉ được R@1 = 0,5** (2 gold).
- [x] **K12-2** `R@1` + `R@3` cho **12 cấu hình RQ4** — **19/11/2026, $0 API** (20 phút máy, 24 lượt): tệp mới
      `artifacts/p10-k13/`, **không** ghi đè số cũ; phép kiểm tái lập **12/12 cấu hình × 2 ngân sách khớp tuyệt đối**
      `recall@5`/`recall@10`/`recall@k_arm`. Ma trận mới: `artifacts/p10-k13/pairwise-{n10,eq}.json` (7 họ/ngân sách).
      Kết quả + đọc số ở `docs/research/rq4-ma-tran.md` **§6c**: `A3` **hơn `A0` ở `R@3`** (+0,0882, p Holm 0,000) nhưng
      **không tách được ở `R@1`** (p Holm 1,000); không cấu hình nào tách được khỏi `A0` ở `R@1`; `R@1`/`R@3` trùng giữa hai
      ngân sách nên **không** dùng để nói về ngân sách token. Trần `R@1` = 0,8451.
- [x] **K12-3** `R@20` — **19/11/2026, $0 API** (embedding local, không Jev; ước $0,13 trước đó là **sai**): 12 arm,
      519 s + 67 s, `artifacts/p10-k20/` (gitignored). Đo ở ngân sách **20 chunk / 20 parent**, **chưa đăng ký** ⇒ không
      Holm, không hơn/kém (ADR-0033 thêm mục 19/11). Số + luật đọc: `docs/research/rq4-ma-tran.md` **§6d**. Kết quả: 11 arm
      chunk tái lập `R@1/3/5` tuyệt đối và `R@10` chỉ lệch ở câu compound ±0,5 (16 câu/3 arm đầu, đến 16 câu/arm về sau);
      **A8 miễn** phép kiểm mức câu vì `depth = max(budget,pool)` làm bể ứng viên 40→80 (`--depth 40` tái lập tuyệt đối),
      và `R@20` của A8 **phụ thuộc `part_quota`** (0,1625 → 0,1125). `A3` cao nhất `R@20 = 0,7549`.
      **Hai nợ P11 ghi nhận, chưa mở ticket:** (a) tách `pool` khỏi `budget` trong `eval_retrieval.py` (`--pool`) để ngân
      sách parent lớn lên mà không đổi bể ứng viên; (b) `part_quota = ceil(budget/n_parts)` làm gộp câu 2 phần **một phía**
      khi `budget ≫ n_parts` (A8: quota 40 ở budget 80) — cần luật chia khác nếu P11 nâng ngân sách.
- [x] **K12-4** `hit@k` = "**có ≥ 1 gold trong top-k**" — **19/11/2026**: `hit_at_k()` trong `retrieval/eval.py` (cùng luật
      trúng của `recall_at_k`, **không** đổi định nghĩa recall), phát `hit@{k}`/`hit@{k}@0.5`; họ Holm mới `hit@10`
      (N=10) + `hit@k_arm` (equal-token) ⇒ **9 họ**/ngân sách (ADR-0033 addendum 19/11), ghim sha mới ở ADR-0032 A11.5;
      registry có ô `Hit@K` (nhóm 04). Đo: RQ4 24 lượt ($0, `recall@*` và `config_hash` **khớp tuyệt đối** bản cũ) + RQ1
      Jev 1 lượt 3 biến thể ($0,28614293, trần $0,32). Số + luật đọc: `docs/research/rq4-ma-tran.md` **§6e**. Kết quả:
      N=10 `hit@10` — `A3` +0,1647 và `A3b` +0,1490 **hơn** `A0` (p Holm 0,000), `A1`/`A9` p thô 0,004 nhưng **Holm 0,124**
      (không tách được); equal-token: `A2/A4/A5/A6/A7` **kém** `A0` (p Holm 0,000). RQ1: `rjs3a` `hit@10` 0,8157 **bằng**
      `rjs3b` nhưng `hit@1` 0,3176 so `rj` 0,6157.
      **Nợ P11 (F4, chưa mở ticket):** Jev **không tất định** giữa hai lượt gọi y hệt (owner tự kiểm: 2/3 câu `top10` giống,
      1 câu lệch từ hạng 6, cùng cost/`noul_sha`) ⇒ mọi số RQ1–RQ3 mang nhiễu giữa lượt, **không** dùng lượt chạy lại làm
      "phép kiểm tái lập", chênh lệch nhỏ hơn nhiễu không được gọi là khác biệt; hướng xử lý: ghim RJ bằng nhiều lượt + CI
      hoặc cache điểm Jev theo `(qid, chunk_id)`.

**Đăng ký đã chốt 19/11/2026 (chủ dự án):** mở **họ Holm mới** cho `R@1`/`R@3` ⇒ ADR-0033 **Addendum 19/11/2026** (14 họ, mỗi họ
66 cặp), sha mới `scripts/pairwise_matrix.py` = `c67a9ecd…7a5a7` ghi ở ADR-0032 A11.5. Họ Holm **chỉ** áp cho ma trận RQ4;
RQ1–RQ3 vẫn so sánh hậu định với p thô (ADR-0032 A11.4 — không hồi tố). `--k` nay **chặn `k < 1`**
(`scripts/eval_retrieval.py:723-727`), không thêm test (chủ dự án chốt).

## Việc nhỏ đang treo

- [x] **RQ1 §2.1 phương án (b)** — **19/11/2026**: thêm biến thể `rjs3b` (`retrieval/retriever.py`) rồi chạy dev 255 câu
      `rj` + `rjs3b` (Jev rc20), chi phí thật **$0,190708** (bản duyệt ghi "$0" là sai). Kết quả ở `bang-quyet-dinh-rq.md` §2.1:
      bỏ `S3a` (`rj`) so cấu hình ship `rjs3a` được **MRR +0,2302** (p=0,000) · **nDCG@10 +0,1610** · **R@5 +0,0706**, còn
      **R@10 không đổi** (−0,0059, p=0,522); `rjs3b` so `rj` **trong nhiễu** cả 4 metric. Cả ba cặp là **hậu định** và `rjs3a`
      đo khác lượt (Jev không tất định); đối chứng độc lập `b2s3a` gold-95 MRR −0,2207 ⇒ thủ phạm là **S3a**, không phải Jev.
      **Chủ dự án chốt 19/11/2026: GIỮ `rjs3a`** — R@10 (metric chính) không đổi, còn bỏ `S3a` thì mất `ghi_chu` hiệu lực ở
      **132/255 câu dev** và mất hẳn tín hiệu cho provision bãi bỏ tra bằng địa chỉ, trong khi **chưa có eval nào** so chất lượng
      sinh có/không `ghi_chu`. Hướng còn lại **không phải bỏ** mà là **tách** phần *promote* (gây hại thứ hạng, kể cả ở 38 câu gold
      bị sửa/bãi bỏ: `rj` vẫn +0,3132) khỏi phần *ghi chú* — để **P11**, chưa mở vé. Mọi thay đổi mặc định vẫn bị ADR-0009 chặn
      (gold chạy một lần) ⇒ cần addendum + một lượt gold-100 + red-team.
- [x] **`p10/08b`** — **19/11/2026**: bảng quyết định RQ4 sáu cột ở `docs/research/rq4-ma-tran.md` §6b (hai bảng: `N = 10`
      11 cấu hình + equal-token 12 cấu hình; độ trễ tính lại từ `latency_ms`, tiền $0, mẫu số 255/334/237); 4 câu định hướng
      của bản duyệt §3 nằm ở `### Kết luận`.
- [x] **Rotate mật khẩu admin** — **19/11: chủ dự án quyết KHÔNG rotate** và không dọn `git filter-repo`. Ghi lại rủi ro
      đã biết: mật khẩu cũ từng nằm plaintext trong `HANDOFF.md`/bản duyệt và **vẫn còn trong git history**.
- [x] **Xoá nhánh đã merge** — **19/11**: xoá remote `p9/integration`, `p10/integration`, `p4-adr0022` (kiểm
      `merge-base --is-ancestor` trước) + local `feat/super-admin-roles`. Còn `task/ui-qa` (worktree của peer) và
      `p8/05-container-deploy` (chưa merge, upstream `gone`) — chờ chủ dự án xác nhận P8 xong.
- [x] **`npm ci` trước khi sửa frontend** — **18/11: `frontend/node_modules` đã có sẵn** (`npx vitest run` chạy thẳng);
      chỉ `npm ci` khi vắng.
- [x] **Rebuild image + dựng `web`/`web-admin`** — **19/11 00:24–00:27**: build `traffic-law-{api,web,admin}:dev`, stack 5
      service healthy; image mới có `require_super_admin` (7 chỗ) + migration `006`. Giữ nguyên bẫy: **đừng suy ra
      "đã deploy"** từ việc DB có migration.
- [x] **Xoá nhánh local đã merge**: `feat/super-admin-roles` (`f41b308`) — xoá 19/11/2026.
- [x] **`p4/17` chốt chuẩn đạt ô cuối** — **13/11: chuẩn đạt = “gold trong top-10 + câu trả lời trích đúng”**; đo lại
      trên biến thể ship `rjs3a` (tầng `S1/*` của gold 95: R@10 1,0000, MRR 0,5250, 4/12 câu hạng 1 — y hét `b2s1s3a`
      vì `rerank` chạy trước `s1`). Điều kiện “hạng 1” thành vé
      `.scratch/p3-retrieval-seam/issues/19-structural-insert-order.md` (sau freeze; field `structural_insert` ⇒
      `config_hash` mới + `code_rev` + test đỏ trước). Vế “giấy phép liên vận” đã bỏ khỏi trang chủ từ 31/10
      (`Home.tsx:5-12`).
- [x] **`p5/01`** (chặn cổng P5): 5 bước trong vé — đo 10 lượt/model, chốt `LLM_MODEL` + `LLM_FALLBACK_MODELS` (≥1 provider
      khác), `curl ifconfig.me` từ 2 máy ⇒ `GUEST_HOURLY_LIMIT` (150 lượt ⇒ **200**) và `DAILY_BUDGET_USD` (150 × $/lượt × 2–3),
      kiểm fallback bằng slug sai, diễn tập 150 lượt. **< $0,3**. Bẫy: mặc định `GUEST_HOURLY_LIMIT=20` ⇒ 429 từ lượt 21.
- [x] **Đóng `p6/01`** — 19/11/2026: `Status: done` + dòng Comments đóng vé; `PLAN.md:54` bỏ câu "Còn lại của ticket 01"
      (đã kiểm: `1bd0910` có trên `main`, không còn nhánh `p6-01-span-aware` local lẫn remote).
- [x] **`p4/13` lớp 4 (Jev)** — `scripts/redteam_real.py` với `JEV_ENABLED=1`, `--max-usd` (~$0,1); chặn 1 hàng của bảng 8 nhóm.
- [x] **Nợ tài liệu (7 chỗ)** — **19/11/2026**: sửa 5 chỗ còn sai, 2 chỗ đã đúng từ trước. Nguồn danh sách: `git show
      d6f431f:HANDOFF.md` §4.2 (con trỏ cũ `7babfc6` không có mục này — đã sửa luôn).
      1. `adr/0020:12` số dev của S1 `.6378/.2677` → **`.6373/.3725`** (đọc từ `artifacts/p3-ablation/norerank-b2{,s1}.json`).
      2. `adr/0026:33` "mặc định vẫn `b2s1s3a` không rerank" → ghi rõ **đã bị thay** 08/11/2026 (ADR-0030 = `rjs3a`).
      3. `PLAN.md` §RQ2 ×2 + hàng P6: lưới hybrid pool 20/50/100 → **trục thật `--rerank-candidates` 10/20/35**, kèm lý do
         (`p6-measurement/07-rq2-rj-row.md:60-65`).
      4. `PLAN.md` hàng P6: "10 ticket" đã đúng; bổ sung **01 đóng hẳn 19/11/2026**.
      5. `PLAN.md:54` "còn lại ticket 01" → đã sửa cùng lúc đóng `p6/01`.
      6. `TODO.md` bảng RQ4: **đã đúng** (dev → `04-…md:262-266`, gold → `05-…md:85-125`).
      7. `p4/15` "addendum ADR-0020 không cần nữa" → trỏ đúng addendum 08/11/2026 đã có.
- [ ] **Prebuilt vs dev set** — câu “Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?” đang là **câu dev**
      (`devset-v1-bo-sung.jsonl`, gold `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`); ADR-0009 không cho vừa đo vừa làm câu dựng sẵn.
- [x] **Xoá `reference/`** — **19/11: chủ dự án quyết GIỮ** (không xoá trước khi public repo).
- [ ] (nhỏ) Quyết định có thêm câu “nón bảo hiểm” vào dev set hay không (`b2s3b` đo lại 07/11: no-op).
- [x] **Soát Status của 11 vé mở** — **10/11**: đóng 3 vé lệch thực tế; còn **7 vé mở** = 5 `ready-for-agent` + 2 `ready-for-human`.
- [x] **Lỗi phạm vi analyzer** — đổi câu hỏi định nghĩa sang **corpus 50 văn bản** (ADR-0031, ticket 20): chặn thật
      **18/256 → 6/256 (2,3 %)**, 40/40 câu ngoài corpus vẫn bị chặn, $0,0723/$0,25. 6 ca còn lại đều ở `devset-v1-llm`,
      không tiền ngữ (dị tật dev set, không phải lỗi cổng). Tiêu chí đạt chốt **hậu nghiệm** 11/11 (4 tiêu chí, đều đạt);
      **không** trích "giảm chặn nhầm trên câu thật" — 179 câu ngoài `-llm`/`-llm-ref` có chặn thật 0 → 0. **11/11**
- [x] **`slide/DESIGN.md`** — chủ dự án chốt **giữ**, đã track; gom deck vào `slide/` (`deck-html/` + `tien-do-14-11/`).
- [x] **`p4/17` code + test + chạy thật** — S1 đảo “Điều → khoản → điểm” + nhận `NĐ`/`TT`; chạy 29/10; chuẩn đạt chốt
      13/11 = gold trong top-10 + trích đúng (điều kiện “bằng chứng đầu” chuyển sang vé `p3/19`).

## Đã chốt (mới nhất ở trên)

**18/11/2026** — **phân vai quản trị** (`p9/09`, ADR-0034): `super_admin` toàn quyền, `admin` **chỉ đọc**; chỉ `super_admin`
đổi được khoá OpenRouter; cấm xoá/khoá/hạ vai **super_admin cuối cùng** (cửa thoát bằng SQL trong `deploy/README.md`, không
cần restart phiên); `is_admin` giữ nghĩa "được vào `/admin`". Đóng nợ `R1` bằng cách **ẩn** nút dòng của chính mình.
Chốt **không đổi corpus/prompt trước freeze 20/11** (chunk header chương ⇒ `config_hash` mới + re-embed GPU + ADR).

**13/11/2026** — **đóng `p4/17`** theo chuẩn “gold trong top-10 + trích đúng”; việc bỏ chèn đầu của khối cấu trúc thành
vé `p3/19` (sau freeze, hash mới + `code_rev`). **deck** ít chữ/chữ to (32 / 18–20 / 13 pt, ≤ 4 bullet), thuật ngữ
ML/IR **giữ tiếng Anh**; mốc ngày **14/11**; thư mục `slide/tien-do-14-11/`. **4 RQ đã đủ số**, chỉ còn 3 chương
(RQ3 đã có). Nợ tài liệu 7 chỗ: `git show 7babfc6:HANDOFF.md` §4.2.

**10/11/2026** — **chốt 3 hình** (H1–H3), không dựng H4; PDF không phải nguồn sự thật, `main.tex` là nguồn sống.

**09/11/2026** — 8 quyết định: Jev bật mặc định; nói "thêm bước xếp lại" chứ không "thay
rerank"; **Q1 tắt (1,01) / Q2 bật (0,90) — đưa vào default của code**; Q4 = 0,7; sửa `_co_dia_chi` nhận mức văn bản
(ADR-0004) dù chỉ cứu ~1,2 % dev; báo cáo/video dùng ngôn ngữ tự nhiên + bảng quy đổi; hình ≤ 60 từ / chữ ≥ 35 px /
không ghi chú dưới hình; video ≤ 12 từ mỗi cảnh.

**07/11/2026** — duyệt cả 8 nhãn bảng 8 nhóm + xác nhận chấm nhóm (g); ngưỡng Q4 = 0,7 (đăng ký trước, tie-break lấy
ngưỡng cao hơn).

**06/11/2026** — "xong RQ" = có số + bảng; làm Khối 1 (không khai "không đo được" cho trục thời gian RQ2); duyệt $0,67 cho
P6-07; S3a nói thẳng; duyệt dòng S3b "nón bảo hiểm"; `JEV_TIMEOUT_SECONDS=3`.
