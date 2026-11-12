# deck-html — báo cáo 06/11/2026

Bộ slide báo cáo cho chủ dự án (không phải dev): 4 câu hỏi nghiên cứu, phần đã đo, hạn chế, và những quyết
định agent đã tự làm. **24 slide, một tệp duy nhất**, không cần build. Đặc tả hình thức: `slide/DESIGN.md`.

## Mở

```bash
xdg-open slide/deck-html/index.html    # hoặc mở bằng file:// trực tiếp trong browser
```

- Điều hướng: `←` `→` · `Space` · `PageUp/PageDown` · `Home`/`End` · bấm mép trái/phải màn hình.
- `p` để in. URL có `#12` để mở thẳng slide 12.
- Deck tự co theo cửa sổ, giữ đúng 16:9. Màn hình hẹp (điện thoại dọc) sẽ hiện một dòng nhắc: nên xoay ngang
  hoặc in PDF.

**Cần mạng ở lần mở đầu** (Tailwind Play CDN + Google Fonts). Offline thì chữ và bố cục cơ bản vẫn còn nhưng
mất phần tiện ích Tailwind — đây là lựa chọn đã được brief cho phép ("Play CDN được").

## Xuất PDF

```bash
# cách 1: trong browser, bấm p → Save as PDF, chọn Landscape + margin None
# cách 2: headless chromium
chromium --headless --no-pdf-header-footer --print-to-pdf=/tmp/deck.pdf \
  "file://$PWD/slide/deck-html/index.html"
```

`@page` đặt `size: 1280px 720px; margin: 0` và mỗi slide `break-after: page` ⇒ **1 slide/trang, đúng 16:9, không
trang trắng**. Đã kiểm: 24 trang, page size 960 × 540 pt (= 1280 × 720 px @ 96 dpi).

## Danh sách slide

| # | Slide | Nội dung |
|---:|---|---|
| 1 | Bìa | tên, ngày 06/11/2026, HEAD `957fbb7`, tổng tiền đã tiêu |
| 2 | Dự án là gì | truy hồi provision → trả lời có trích dẫn; Recall@10/MRR/p50/hạ cấp |
| 3 | Bốn câu hỏi | RQ1–RQ4 bằng lời thường, mỗi câu kèm "quyết định gì" |
| 4 | Cách đọc | **ký hiệu** (`b2`, `b2r1`/R1, `b2r2`/R2, `b2rj`/RJ, `A0–A3b`, `S1…S3b`, `rc`, `k`) + **chỉ số** (Recall, MRR, nDCG, Δ/CI/p, p50/p95, $/1.000 câu, `degraded`) — mỗi cái một dòng "đo gì, để làm gì" |
| 5–8 | RQ1 / RQ2 / RQ3 / RQ4 | cùng khuôn: câu hỏi → tác dụng → số → kết luận |
| 9 | Bảng tổng | 4 RQ × trạng thái, "xong = có số + bảng" |
| 10 | Ngày 06/11 | timeline 7 mốc + commit + tiền |
| 11 | Kết quả RQ2 | không rerank / R1 / RJ trên 255 câu |
| 12 | Kết quả RQ2 | đường cong `--rerank-candidates`, điểm gối 20 |
| 13 | Kết quả RQ4 | N=10 so equal-token, dev so gold |
| 14 | Kết quả RQ4 | trần 512 token + cắt số theo tầng |
| 15 | Kết quả RQ1 | S1 mua gì, S3a trả giá gì |
| 16 | Kết quả RQ3 | 0,025 → 0,000 và cái cổng không làm được |
| 17 | Kết quả phủ tham chiếu | phê bình metric 97,6 % của paper StrucChunk bằng số |
| 18–19 | Hạn chế | 4 + 4 hạn chế, mỗi cái ghi rõ nó làm yếu kết luận nào |
| 20–22 | Agent tự quyết | 13 mục: cách đo · phạm vi · quy trình, kèm bằng chứng từng mục |
| 23 | Đã hỏi & được duyệt | 6 mục để thấy ranh giới |
| 24 | Tiếp theo | việc còn lại + **3 câu chờ quyết đã có đáp án** (ghi cả kết quả lượt đo lại) |

## Bản đồ bằng chứng

Mỗi con số trên slide, truy về đúng chỗ. Đường dẫn tắt: `H` = `HANDOFF.md`, `T07` =
`.scratch/p6-measurement/issues/07-rq2-rj-row.md`, `T10` = `.../10-rerank-candidates-curve.md`, `T05` =
`.../05-gold-single-pass-5-arms.md`, `T04` = `.../04-dev-ablation-5-arms.md`, `T02` =
`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md`, `Q3` = `docs/reports/chuong-rq3.md`,
`RES` = `.scratch/p4-answer-product/gold-100/RESULTS.md`, `P02` =
`.scratch/p7-crossref-augment/issues/02-crossref-metrics-and-structural-ceiling.md`.

### Slide 1–3 (bìa, dự án, bốn RQ)

| Nội dung | Nguồn |
|---|---|
| HEAD `957fbb7`, ngày 06/11/2026 | `git log -1` (commit "docs(p6): kết quả hàng RJ — RQ2 đóng") |
| 255 câu dev / 95 câu gold (mẫu số) | `T02:41-45` (256 dòng − 1 câu gold không thể trúng), `T05:91-93` (gold 95/130/118) |
| Phát biểu 4 RQ | `PLAN.md:9-12` |
| Định nghĩa provision (Điều › Khoản › Điểm) | `CONTEXT.md`; `docs/adr/0016-*.md` |
| Hai bước truy hồi → sinh trả lời | `PLAN.md:6-8` |

### Slide 4 (cách đọc — ký hiệu và chỉ số)

| Nội dung | Nguồn |
|---|---|
| `b0`/`b1`/`b2` = BM25 · dense · hybrid RRF | `src/traffic_law_chatbot/retrieval/retriever.py:1397-1399` |
| `b2r1` = R1 (`AITeamVN/Vietnamese_Reranker`), `b2r2` = R2 (fine-tune `checkpoint-4500`) | `retriever.py:1406-1411`, `rerank.py:28-29` |
| `b2rj` = RJ (Jev qua OpenRouter) | `retriever.py:1423-1426`, `docs/adr/0024-*.md` addendum 01/11/2026 |
| `rc` = rerank-candidates; `k`/`N`; `k_arm` khi so cùng token | `scripts/eval_retrieval.py` (`--rerank-candidates`), `T04:20-22` |
| `A0–A3b` = 5 kiểu cắt (A0 cây provision 512 · A1 cây 1024 · A2 cửa sổ 512/50 không header · A3 + header ngoài trần · A3b header trong trần) | `docs/adr/0029-*.md:20-36` |
| `S1` tra theo địa chỉ · `S2` mở rộng tham chiếu · `S3a` ghi chú hiệu lực · `S3b` chuẩn hoá truy vấn | `docs/p3-ablation-registration.md:56-62` |
| Định nghĩa Recall / MRR / nDCG@10 | định nghĩa chuẩn IR; công thức cài đặt ở `src/traffic_law_chatbot/eval.py` |
| `paired bootstrap 1.000`, Δ + CI 95 % + p | `eval.py` (`paired_bootstrap`); ngưỡng đọc `p < 0,05` ghi ở `T10` §3 |
| `p50`/`p95` cả lượt (không phải riêng bước rerank) | `T07:247-251` — hai định nghĩa, cột phải ghi rõ |
| `$/1.000 câu` · `degraded` < 1 % | `T07:226-235`; cổng hạ cấp `docs/adr/0026-*.md` |
| Tầng `L1`/`L2`/`L3`/`compound` | `T05:127-160` (bảng theo tầng), nhãn tầng trong `devset` |

### Slide 5 (RQ1)

| Số | Nguồn |
|---|---|
| dev: `b2` R@10 0,4667 · `b2s1` 0,7039 · `b2s1s3a` 0,7020 | `artifacts/p3-ablation/bang.md:15,18,21` |
| gold: 0,7000 / 0,8053 / 0,8000, MRR 0,5362 / 0,6587 / 0,3797 | `T02:120-127` |
| 45 câu nêu địa chỉ (dev) +0,7778 R@5, p=0,000 | `T02:59` |
| 12 câu nêu địa chỉ (gold) R@5 1,0000, MRR +0,8866 | `T02:133` |

### Slide 6–7 (RQ2, RQ3)

| Số | Nguồn |
|---|---|
| RJ so không rerank: R@10 +0,0686 [+0,0314;+0,1078] p=0,002; MRR +0,1420 | `T07:307-311` |
| RJ so R1: MRR +0,0582, nDCG +0,0452, R@5 +0,0373, R@10 +0,0098 (nhiễu) | `T07:312-315` |
| 759 ms (bước rerank) so 11 147 ms; $0,37/1.000 câu | `T07:226-235, 316-317` |
| RQ3: 0,025 → 0,000 (4/159 → 0/156) | `Q3:106-107`; `RES §2` |
| 2/100 câu sinh lại, 0 câu hạ "từ chối" | `Q3:106-107, 194` |
| +2,6 điểm, CI [−0,7;+7,2], p=0,169 | `Q3:141-147`; `RES §9` |

### Slide 8 (RQ4)

| Số | Nguồn |
|---|---|
| dev N=10: A0 0,4667 → A3 0,6216, Δ +0,1549 [+0,1039;+0,2118] p=0,000 | `T04:260-266` |
| gold N=10: 0,7000 → 0,7632, Δ +0,0632 [−0,0246;+0,1421] p=0,158 | `T05:91-96` |
| gold R@5 +0,1105 [+0,0368;+0,1842] | `T05:91-96` |
| equal-token: dev −0,0039 p=0,906; gold +0,0018 p=0,930 | `T04:270-276`; `T05:111-118` |
| 585 token so 164 token mỗi mảnh | `T05:145-149` |

### Slide 9–10 (bảng tổng, timeline)

| Nội dung | Nguồn |
|---|---|
| Trạng thái 4 RQ + "còn gì" | `TODO.md:9-15` |
| "Xong RQ" = có số + bảng | `H:123-127`; commit `f6d3b7c` |
| Commit + giờ từng mốc 06/11 | `git log --date=format:'%d/%m %H:%M'` (544e5b8, f6d3b7c, bb0d912, 5c95afb, 9951460, a735b80, 957fbb7) |
| Lưới K1: 6 lượt, 5 h 33, $0 | `H:208-214`; `T10:243-261` |
| P6-07: 4 lượt + 1 lượt bị loại | `T07:222-235`; `H:306-317` |
| $0,511 = probe $0,02499 + 5 lượt $0,48568; trần $0,65 | `T07:293`; `H:309` |

### Slide 11–12 (kết quả RQ2)

| Số | Nguồn |
|---|---|
| RJ rc20: R@10 0,5353 · MRR 0,4569 · $0,37 · p50 bước 759 ms · p95 1 542 ms · degraded 0 | `T07:226-235`; thô: `artifacts/p6-rj/b2rj-rc20.json` |
| R1 rc20: R@10 0,5255 · MRR 0,3987 · p50 11 001 ms | `T10:287`; thô: `artifacts/p6-curve/b2r1-rc20.json` |
| không rerank: R@10 0,4667 · MRR 0,3149 · p50 127 ms | `artifacts/p3-ablation/bang.md:15` |
| rc10: −0,0490 p=0,004 · rc50: +0,0039 p=0,772 | `T10:286-288` |
| b2r2 rc50: −0,0333 p=0,046 | `T10:291` |
| +0,000926 R@10 / 100 ms; −0,000401 | `T10:286,291`; `T10:320-330` |
| RJ so R2 (hậu định, không đăng ký trước): R@10 +0,0471 p=0,002 · MRR +0,1041 · R@5 +0,0882 · nDCG +0,0890 | `T07:309-321` |
| rc=50 ≈ 35 ứng viên ⇒ "trần là pool" | `H:214-218`; `T07:250-256` |
| p95 21 s → 37 s | `T10:287-291` |

### Slide 13–14 (kết quả RQ4, trần + tầng)

| Số | Nguồn |
|---|---|
| Bảng N=10 và equal-token (dev/gold) | như slide 8 |
| 607/607 → 603/607 (`money_kept` của A2) | `T04:280-286` |
| Trần 512: dev p99 173 / max 185 / >512 = 0 (335 cặp) | `artifacts/p7/crossref-metrics.json` → `B_tran_cau_truc[0]`; `artifacts/p7/crossref-metrics.txt:35-45` |
| Trần 512: gold p99 204 / max 230 / >512 = 0 (135 cặp) | `...json` → `B_tran_cau_truc[1]`; `...txt:77-85` |
| Theo tầng N=10: L1 +0,3590 p=0,000 · L4/compound +0,2750 p=0,000 | `T05:178-198`; `artifacts/p6-rq4-theo-tang/ket-qua.txt` |
| Theo tầng eq: L1 +0,1282 p=0,118 · L4 +0,1125 p=0,034 · L3/llm-ref −0,1154 p=0,044 · L2/colloquial −0,1389 p=0,070 | `artifacts/p6-rq4-theo-tang/ket-qua.txt` (khối `eq`) |
| "chunking thô không mất Recall" ≠ "nên đổi" | `T05:126-140` |
| Phạm vi "0 provision > 512 token": 335 cặp dev + 135 cặp gold, **không** phải toàn kho | `artifacts/p7/crossref-metrics.txt:35-45, 77-85` |
| `569/3 190 chunk` = tỷ lệ **chunk** có tham chiếu đi ra; mẫu số 3 190 = số chunk của A0 | `wc -l docs/corpus/artifacts/chunks.jsonl` = 3190; `P02:73, 141-144` (`cột "chunk"`, hàng "cả hai `index` + đích KHÔNG bị bãi bỏ \| 1413 \| 569/3190 \| 0,1784`) |

### Slide 15–16 (kết quả RQ1, RQ3)

| Số | Nguồn |
|---|---|
| S3a: gold MRR −0,2790 [−0,3554;−0,2074] p=0,000; R@5 −0,0649 p=0,027 | `T02:143-152` |
| S3a: dev MRR −0,1978 p=0,000 | `artifacts/p3-ablation/bang.md:21` |
| S2 MRR −0,2367 (tầng L3); S3b +0,0000 R@5 | `T02:60-61` |
| Tầng L3 gold: `b2s1s3a` R@10 0,5333, cite R 0,483 | `T02:135`; `RES:115` |
| RQ3: trích dẫn sai 5 % [2,2;11,2]; G0 3,7 % / G1 6,5 % | `Q3:164-190` |
| Câu đúng hết số 0,429 → 0,536 (+10,7 điểm, p=0,085) | `Q3:149-160` |
| 13/14 câu "sai hết số" là câu gold không có số | `Q3:270-293` |

### Slide 17 (phủ tham chiếu)

| Số | Nguồn |
|---|---|
| `phủ@tautology` = 0/3276 | `P02:112-116`; `artifacts/p7/crossref-metrics.json` (`A_phu_dich_tham_chieu`) |
| 97,6 % của paper là tautology | `P02:133-135` |
| `phủ@200`/`@full` 291/3276 = 8,9 % (mẫu số loại-trùng 2916 → 259 = 8,9 %) | `P02:104-116` |
| Chỉ nguồn + hậu duệ: 21/3276 = 0,64 % | `P02:126-129` |
| 1778/3276 cặp nguồn không có chunk cùng id (item 1349 · clause 419 · article 10) | `P02:126-129` |
| 569/3190 = 17,8 % (định nghĩa thứ ba) | `P02:139-147` |

### Slide 18–19 (hạn chế)

| Nội dung | Nguồn |
|---|---|
| Gold 95 câu: CI rộng ~2,4 lần, cận dưới −0,0246 | `T05:126-140` |
| Dev 255 câu là bộ tổng hợp, 6 tệp agent tự soạn | `T02:41-45` |
| Jev: `mean_overlap` 0,9204 nhưng `exact_order` 3,9 % (10/255) | `T07:262` |
| 2 câu `rc20c` và 7 câu `rc20b` hạ cấp, không có `degraded_reason`; loại trừ 429/529 vì `retries = 0` | `T07:270-277`; `H:331-333` |
| 551 ms/ứng viên là cận trên | `H:180-182` |
| TTFT gắn nhãn "không đo được" (chưa stream token) | `.scratch/p6-measurement/issues/08-ttft-not-measurable.md:1-27`; `PLAN.md:38` |
| Nhãn trích dẫn do `deepseek-v4.1-flash` gán, 1 người chấm | `Q3:209-212` |
| 3 so sánh ngoài cổng đăng ký trước | `T07:185` (cổng (d) chỉ đăng ký Δ trong cùng cấu hình) so với `T07:307-317` |
| Dev set tổng hợp 6 tệp | `T02:41-45` |

### Slide 20–22 (agent tự quyết)

| # | Quyết định | Bằng chứng |
|---:|---|---|
| 1 | Định nghĩa cổng mốc `rc=20` (trùng bit trên khoá chung + khoá `@0.5` phải bằng X=1,0) | `H:194-206` |
| 2 | Mốc Δ = `b2rj` rc=20; không dùng `b2r1`/`b2r2` làm mốc | `T07:78-80` |
| 3 | Chặn trần tiền theo số lượt tối đa (5) | `T07:150-160`; commit `a735b80` |
| 5 | Nâng trần $0,60 → $0,65 | `H:289` → `H:296`; `T07:153` |
| 6 | Bỏ hàng `rj` (bản có S1) | `H:297-301`; `T07:82-86` |
| 7 | Không thêm `degraded_reason` vào `--out` | `T07:270-277`; `H:331-333` |
| 8 | Thêm khoá `jev` + `top10` vào `--out` | commit `a735b80` (`scripts/eval_retrieval.py`) |
| 9 | Lượt hỏng chạy lại bằng tag mới `rc20c` | `T07:169` |
| 10 | Nâng trần probe từ < $0,005 (kế hoạch ticket 15) lên $0,05 | `H:256` (SA sửa 06/11: "chủ dự án duyệt việc probe; trần $0,05 là SA tự nâng"); `T15:66,102` |
| 11 | Cấm sửa `src/` khi lưới 6 lượt đang chạy | `H:190-192` |
| 12 | Sửa ticket + thêm `exact_order` ngay trước lượt chạy | `a735b80` (12:36:54) so lượt đầu 12:37:34 (`T07:256`); `exact_order` định nghĩa ở `T07:135-138` |
| 13 | Tự tính 3 so sánh ngoài đăng ký trước | `T07:307-317` + `T07:309-321` (so với R2, SA bổ sung 06/11) — cả ba là hậu định |
| 14 | dev tự chọn `per_chunk` mặc định trước khi có probe (sau đổi `batch`); `retries` = số lần thử lại | `H:245-247`; hash `per_chunk` ở commit `9951460`; `src/traffic_law_chatbot/retrieval/rerank.py:57-59` |
| — | Phát biểu "rc=10 thì Recall bất biến" đã sửa thành "chỉ bất biến với tập, và chỉ với câu một phần" | `T07:274-280` |

### Slide 23–24 (đã duyệt, tiếp theo)

| Nội dung | Nguồn |
|---|---|
| Probe trước khi chốt mode, trần $0,05, thực chi $0,02499 | `H:237-249, 256, 269`; `T15:66,102` |
| Mode `batch` sau probe | `H:267-272`; `a735b80` |
| Đổi lưới P6-07 sang `--rerank-candidates` {10,20,35} | `H:275-289`; `T07:56-70` |
| Ngân sách $0,67, số dư > $2,5 | `TODO.md:55`; `H:296` |
| "Xong RQ" = có số + bảng; tạo `TODO.md`, sửa `PLAN.md` | `H:123-127`; commit `f6d3b7c`; `TODO.md:1-15` |
| Giữ đủ 6 điểm lưới, không cắt rc=50 | `H:146-152` |
| Việc tiếp (K3-1, K3-2, K3-3) | `TODO.md:60-80` |
| Câu 1 đã trả lời: `JEV_MODEL=` **đã set** `typesafe/jev-1.14-20261014` (vẫn phải `set -a; . ./.env`) | `.env` (tên khoá, không đọc giá trị khác); `H:85`; `src/traffic_law_chatbot/answer/jev.py:324` |
| Câu 2 đã trả lời: đo lại lấy `degraded_reason` — 1/255 = 0,39 %, lý do **timeout** (`rc20d`, $0,09514); nâng trần 3 s ⇒ **0/255** (`rc20e`, $0,09544), cùng hash `6641849036d6118e` | `T07` mục "lượt rc20d"; `artifacts/p6-rj/b2rj-rc20d.json` (khoá `jev.b2rj.degraded_reasons`); bản gom cho chương: `docs/reports/ghi-chu-ha-cap-rj.md` |
| Câu 3 đã trả lời: dòng S3b "nón bảo hiểm" **đã duyệt** (11 provision chứa "mũ bảo hiểm", 0 chứa "nón bảo hiểm") | `docs/corpus/query_normalization.toml` dòng `surface = "nón bảo hiểm"`; `PLAN.md:61` |

## Những gì đã bỏ khỏi bộ slide vì không kiểm được

Đã đối chiếu từng mục trong danh sách bàn giao với repo; các mục sau **không tìm thấy bằng chứng** nên đã bỏ,
không suy diễn:

1. "dev tự đề xuất không đổi điều kiện override `--r2-weights` để giữ 5 hash đã công bố" — repo chỉ có ghi chú
   *không truyền* cờ này khi chạy RJ (`T07:67`), không có đề xuất nào về điều kiện override.
2. "dev chọn 6 câu nghi hạ cấp + 4 câu đối chứng" — không có tệp/log nào ghi 6 + 4 câu; `T07:277-279` chỉ nói
   đã chạy **một** chẩn đoán nhỏ và output không được lưu.
3. Con số "1 485 ms" bị bỏ khỏi Comments — không xuất hiện ở bất kỳ tệp nào trong repo (grep toàn `.scratch/`,
   `docs/`, `HANDOFF.md`).
4. ~~"Chọn trần probe $0,05"~~ — **đã giải quyết 06/11/2026**: SA sửa `H:256` thành "chủ dự án duyệt *việc
   probe*; *trần $0,05 là SA tự nâng*" ⇒ mục này nay là quyết định **số 9** ở slide 21, và slide 23 vẫn giữ "probe
   đã được duyệt" (đúng cả hai vế).

## Chỗ số liệu lệch giữa các nguồn

- **Trần tiền P6-07**: `H:289` ghi "Trần cứng $0,60" (lúc lập kế hoạch), `H:296` và `T07:153` ghi $0,65. Không mâu
  thuẫn — đó là hai thời điểm; slide 20 ghi cả hai.
- **Số so sánh RJ**: brief nêu 3 so sánh (RJ vs không rerank / vs R1 / vs R2). Đến 06/11 repo chỉ có 2; SA đã
  tính lại và bổ sung so-với-R2 vào `T07:309-321`, trong đó ghi rõ bản trình bày trước đó **sai** (Δ lấy bằng trừ
  số tổng hợp, p lấy nhầm của phép so R2-vs-R1). Deck dùng số đã sửa: R@10 **p = 0,002** (không phải 0,010) và
  giữ nhãn "không đăng ký trước" ở cả slide 11 và mục 12 của slide 22.
- **Δp50**: hàng RJ dùng p50 **bước rerank** (759 ms), hai hàng `b2r1`/`b2r2` của lưới K1 dùng p50 **cả lượt**
  (11 001 / 19 283 ms). Đã ghi nhãn cột trong slide 11–12; không trộn hai thước đo (`T07:247-251`).
- **Mẫu số p50 K1**: 255 câu; `p95` cả lượt. Riêng `rc20c` có p95 cả lượt 2 035,9 ms > 2 000 ms nhưng cổng
  ADR-0026 áp cho **bước rerank** (`T07:281-285`).
- **Số commit chưa push**: trước đây `TODO.md:101` và `H:136` ghi 19 trong khi `git log origin/main..main` = 25;
  SA đã sửa cả hai thành **25** (06/11/2026) ⇒ hết lệch. Deck không nêu con số.
- **Trần probe $0,05**: đã hết lệch — `H:256` nay ghi "chủ dự án duyệt việc probe; trần $0,05 là SA tự nâng"
  (trước đó chỉ ghi "chủ dự án duyệt"). Deck phản ánh cả hai vế: mục 9 ở slide 21 + mục 1 ở slide 23.

## Ghi chú kỹ thuật

- Một tệp, không build: Tailwind Play CDN + `<style>` nội tuyến cho token/khổ slide/print.
- `h1/h2/h3` phải khai báo bằng `.slide h2` vì preflight của Tailwind đặt heading về `font-size: inherit` (đã
  từng làm tiêu đề bằng cỡ thân bài trong lúc dựng).
- Stage 1280 × 720 định vị tuyệt đối + `scale()` tính trong JS (không dùng grid centering: ở 1024 × 768 nó lệch
  128 px sang phải).
- Chỉnh chữ: `--paper/--ink/--son` + `.lead/.note/.tbl` ở đầu khối `<style>`.
