# Nháp ba bảng quyết định RQ1/RQ2/RQ3 + cặp hậu định `b2rj` vs `b2r1`

**Trạng thái: ĐÃ CHỐT 19/11/2026** — chủ dự án ký `.scratch/APPROVAL-2026-11-16.md` (khối "Chữ ký") nên cột
`phán quyết` đã điền theo ba giá trị đăng ký ở ADR-0032 mục 2. Mọi cặp RQ1–RQ3 **không** thuộc họ Holm nào đã đăng ký ⇒ mang
nhãn `so sánh hậu định` + p **thô** (A11.1), không phải phán quyết đăng ký trước. Tệp này chỉ **trỏ** tới bảng số đã công bố, trừ một phép tính
mới ở §1 (cặp hậu định `b2rj` vs `b2r1`) và vài ô độ trễ tính lại từ artifact (ghi rõ từng ô).

Khung và luật đọc số: `docs/adr/0032-evaluation-framing-rq-as-sections.md` (6 cột cố định, ba giá trị phán quyết, Δ trong
nhiễu ⇒ xét độ trễ → tiền → rủi ro vận hành → năng lực riêng). Bảng RQ4 **không** nằm ở đây (ticket `08a`/`08b`).

**Về việc chép số:** ADR-0032 mục 2 muốn bảng quyết định **trỏ** tới bảng số, không chép lại. Tệp này là **bản nháp** và ticket
`09a` yêu cầu mỗi ô ghi kèm nguồn (tệp + ticket) để `09b` điền phán quyết mà không phải mở lại sáu tệp, nên mỗi ô in số **kèm
con trỏ**; §6 là bảng con trỏ đầy đủ. Khi viết chương, ô chất lượng thay bằng con trỏ tới bảng số (và tới registry
`docs/research/metrics.md` cho phần 12 nhóm) — tệp này **không** thay registry và không phải nguồn số.

## 0. Định nghĩa độ trễ dùng trong từng bảng (ADR-0032 A7)

| bảng | định nghĩa độ trễ | nguồn khoá |
|---|---|---|
| RQ1 | p50/p95 **cả lượt truy hồi** trên dev 255 câu = tổng `ms` các bước trong vết (`latency_ms`), gồm câu đầu nạp model | `artifacts/p3-ablation/norerank-<cfg>.json` |
| RQ2 | p50/p95 **cả lượt** (mặc định của A7) **+ p50/p95 bước xếp lại** (`jev.<biến thể>.ms_p50/ms_p95`) vì đó là chi phí API thật | `artifacts/p6-rj/*.json`, `artifacts/p6-curve/*.json`, `artifacts/p6-pool/b2-pool20.json` |
| RQ3 | p50/p95 **cả lượt trả lời** (truy hồi + analyzer + generator + kiểm trích dẫn) trên gold-100 | `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.3 |

Phân vị tính bằng `pct` nội suy tuyến tính, đúng hàm của `artifacts/p6-curve/phan-tich.py` (dùng chung cho lưới pool và lưới
curve). **Không** trộn p50 cả lượt với p50 một bước trong cùng một cột: hàng nào thiếu khoá bước thì ô bước ghi
`không đo được` + lý do (ADR-0032 mục 3), không suy từ cột khác.

Ba ô độ trễ **tính lại** trong tệp này (cùng hàm trên, không chạy lại lượt đo nào): p95 cả lượt của `b2rj` rc10/rc20
(1 659,7 / 1 794,9 ms) — p6-07 chỉ in p50 cả lượt và p95 **của bước**; và p50/p95 dev 255 cho 8 hàng RQ1 (§7 có snippet).
Đối chiếu tính đúng của hàm: các ô đã công bố đều khớp lại (`b2rj` rc10 841,4 · rc20 904,3 · rc35 1 000,7 ms p50 cả lượt;
rc35 p95 cả lượt 2 035,9 ms; `b2r1` rc20 11 001 · `b2r2` rc20 10 984 ms; `b2` pool20 125,1/247,7 ms).

## 1. Cặp hậu định `b2rj` vs `b2r1` (rc = 20, dev 255 câu)

**Nhãn: so sánh hậu định — KHÔNG phải phép so đăng ký trước.** Cặp này được tính sau khi đã thấy kết quả của cả hai hàng,
nên không cặp nào trong tệp này được dùng làm "phép so chính đăng ký trước"; luật đọc số của ADR-0032 mục 3 áp nguyên, và
p ở đây **chưa** hiệu chỉnh bội cho một họ nào đã đăng ký.

Lệnh (tái lập, không tốn API; chiều cặp phải là `a = b2rj`, xem ghi chú dưới bảng):

```bash
uv run python scripts/compare_arms.py \
  b2rj=artifacts/p6-rj/b2rj-rc20.json \
  b2r1=artifacts/p6-curve/b2r1-rc20.json \
  --baseline b2r1 --metric recall@5 --metric recall@10 --metric mrr --metric ndcg@10 --samples 1000
```

| metric | `b2rj` rc20 | `b2r1` rc20 | Δ (`b2rj − b2r1`) | CI 95 % thô | p |
|---|---:|---:|---|---:|---:|
| Recall@5 | 0,5000 | 0,4627 | **+0,0373** | [+0,0059; +0,0725] | 0,022 |
| Recall@10 | 0,5353 | 0,5255 | **+0,0098** | [−0,0118; +0,0333] | **0,420** |
| MRR | 0,4569 | 0,3987 | **+0,0582** | [+0,0212; +0,0979] | 0,000 |
| nDCG@10 | 0,4585 | 0,4133 | **+0,0452** | [+0,0181; +0,0760] | 0,000 |

Mẫu số: `questions_scored` 255 ở cả hai tệp, cùng Bản corpus `2026-10-08@bfc575b04422`, `config_hash` `6641849036d6118e`
(`b2rj`) / `8ce2df7b5d3ed317` (`b2r1`); `scripts/compare_arms.py` thoát mã 0 (cổng mẫu số + tập câu PASS).

**Đối chiếu với số đã công bố.** Từng ô của bảng trên **trùng khít** dòng "RJ vs R1 (rc=20)" ở
`.scratch/p6-measurement/issues/07-rq2-rj-row.md` §"Kết luận RQ2 (bằng số)" (R@5 +0,0373 [+0,0059;+0,0725] p=0,022 ·
MRR +0,0582 [+0,0212;+0,0979] p=0,000 · nDCG@10 +0,0452 [+0,0181;+0,0760] p=0,000 · R@10 trong nhiễu p=0,420). Hai điều
phải ghi vì chúng sửa cách đọc tài liệu, **không** sửa số:

1. **Cặp `b2rj` vs `b2r1` không phải "chưa từng chạy"** — nó đã được tính trong kết luận RQ2 của `p6-07` (đoạn (b)), chỉ
   chưa được dán nhãn "hậu định" ở đó. ADR-0032 addendum 16/11/2026 sửa đúng nửa này cho cặp `b2rj` vs `b2r2` (A1) nhưng
   câu ở mục 7 vẫn đọc như thể cặp R1 cũng chưa chạy. Lượt này **không sinh số mới**: nó tái lập đúng từng số và thêm nhãn.
2. **Chiều của cặp quyết định biên CI.** `eval.paired_bootstrap` lấy `lo = draws[int(0,025 × 999)] = draws[24]` và
   `hi = draws[974]`, hai chỉ số **không đối xứng** ⇒ đảo `a`/`b` không chỉ đổi dấu CI mà lệch ở chữ số thứ ba–tư (MRR
   `[+0,0212; +0,0979]` so `[−0,0982; −0,0213]`; R@10 của cặp `b2rj` vs `b2` là `[+0,0314; +0,1078]` so `[+0,0314;
   +0,1098]`). Mọi bảng trích cặp phải ghi rõ chiều; tệp này cố định `a = b2rj` để khớp số đã công bố.

**Đọc số (chưa phán quyết).**

- Δ Recall@10 **trong nhiễu** (p = 0,420, CI chứa 0) ⇒ **không** được tuyên bố "Jev hơn về chất lượng" ở cặp này. Đúng chữ
  phải là "chất lượng không phân biệt được ở n = 255", không phải "hai cấu hình bằng nhau".
- R@5/MRR/nDCG@10 ra ngoài nhiễu theo hướng Jev, nhưng đây là **hậu định**. Nếu coi bốn metric của cặp là một họ hiệu chỉnh
  (họ này **chưa đăng ký**), Holm cho p = 0,044 · 0,420 · 0,000 · 0,000 — R@5 vẫn < 0,05 nhưng sát ngưỡng. Con số Holm này là
  **phép tính mới**, chỉ để 09b quyết định, không phải một đăng ký trước.

**Độ trễ và tiền của đúng hai hàng này** (định nghĩa: §0): `b2rj` p50/p95 cả lượt **904,3 / 1 794,9 ms**, p50/p95 bước xếp
lại **758,6 / 1 542,1 ms**, `degraded` 0/255, `retries` 0, **$0,374/1.000 câu** (đo thật: `cost_usd` 0,09543517 ÷ 255 câu ×
1 000). `b2r1` p50/p95 cả lượt **11 000,6 / 21 324,2 ms**, bước xếp lại **không đo được** (tệp `--out` của `b2r1` không có
khoá `jev`; p50 cả lượt là **cận trên** của bước vì reranker cục bộ chiếm ~99 % p50 — `b2` cùng lưới 125 ms), **$0**.
Tỉ số p50 **12,2×**, p95 **11,9×**.

## 2. Bảng quyết định RQ1 — tra theo cấu trúc và các bước S1/S2/S3a/S3b

Bộ câu: **gold-95** (gold-100 trừ 5 câu không chunk nào cùng nhánh, ADR-0013 addendum) — mốc Δ là `b2`, đúng cột
"ΔR@5 so `b2` (CI95, p)" của bảng chủ. Cổng ship của ADR-0019 xét trên **dev 255**; chỗ gold nói khác dev ghi ở ghi chú dưới
bảng. Nguồn bảng chủ: `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` §"Comments — 01/11/2026"
(bảng gold) và §"07/11/2026 — Kết quả: `b2s3b`" (hàng S3b).

| lựa chọn | đổi cái gì | chất lượng (Δ + CI95 + p) | độ trễ p50/p95 (cả lượt) | tiền ($/1.000 câu) | phán quyết |
|---|---|---|---|---|---|
| `b0` BM25 thuần | bỏ dense; đơn vị xếp hạng = BM25 | R@5 **−0,1456** [−0,2246; −0,0702] p=0,000 · MRR −0,1556 (p=0,000; bảng chủ không in CI) | 41,0 / 95,3 ms | 0 | **không chọn** — *so sánh hậu định* |
| `b1` dense thuần | bỏ BM25 + RRF, chỉ vector | R@5 +0,0298 [−0,0386; +0,0965] p=0,370 · MRR −0,0024 p=0,902 | 101,4 / 220,4 ms | 0 | **hoà — quyết định bởi trục khác** — *hậu định*: giữ `b2` (BM25 giữ số hiệu/ngày) dù dev nói kém |
| `b2` hybrid = **mốc** | BM25 + dense + RRF(k=60), N=10 (ADR-0018) | mốc | 126,9 / 250,1 ms | 0 | **chọn** — mốc |
| `b2s1` S1 tra địa chỉ | ép `hoi_luat` + ghim provision khi câu có địa chỉ pháp lý | R@5 **+0,1158** [+0,0526; +0,1895] p=0,000 · MRR +0,1225 p=0,000 | 133,4 / 313,4 ms | 0 | **chọn** — *so sánh hậu định* |
| `b2s1s2` S2 mở rộng tham chiếu | thêm S2 (m=2, e=3) sau S1 | R@5 +0,0298 [−0,0632; +0,1298] p=0,512 · MRR **−0,1548** p=0,000 | 153,4 / 370,2 ms | 0 | **không chọn** — *so sánh hậu định* (MRR kém, p=0,000) |
| `b2s3a` S3a ghi chú hiệu lực | chèn cờ hết hiệu lực / sửa đổi vào Bằng chứng | R@5 −0,0544 [−0,1211; +0,0088] p=0,096 · MRR **−0,2207** p=0,000 | 135,4 / 261,3 ms | 0 | **không chọn** — *so sánh hậu định* (MRR kém, p=0,000) |
| `b2s3b` S3b chuẩn hoá truy vấn | bảng từ điển 11 dòng đã duyệt (thêm "nón bảo hiểm → mũ bảo hiểm") | R@5 +0,0211 [+0,0000; +0,0474] p=0,124 · MRR **+0,0562** [+0,0209; +0,0933] p=0,000 | 135,3 / 263,5 ms | 0 | **chọn** — *so sánh hậu định* (MRR hơn, p=0,000) |
| `b2s1s3a` = cấu hình đang ship | `b2` + S1 + S3a (ADR-0020) | R@5 +0,0509 [−0,0421; +0,1456] p=0,296 · MRR **−0,1565** p=0,004 | 150,5 / 342,0 ms | 0 | **giữ** (chủ dự án chốt 19/11/2026) — *hậu định*: bỏ S3a (`rj`) được **MRR +0,2302** (p=0,000) / nDCG@10 +0,1610 / R@5 +0,0706 nhưng **R@10 không đổi** (p=0,522); đổi lại mất Ghi chú hiệu lực ở **52 % câu** dev ⇒ S3a giữ vì **đúng đắn** (ADR-0020 addendum 01/11), mất thứ hạng là giá đã biết (§2.1) |

Ghi chú bảng RQ1:

- **Độ trễ là số tính lại** từ `artifacts/p3-ablation/norerank-<cfg>.json` (dev 255, hàm `pct` ở §0) vì bảng chủ in đủ cho
  một số hàng nhưng có hai nguồn lệch nhau 1–2 ms (`artifacts/p3-ablation/bang.md` so đoạn "Độ trễ p50/p95 … tính lại
  08/11/2026"); số dưới đây khớp đoạn tính lại 08/11/2026 ở cả 6 hàng nó bao, và **không** trộn lượt. Hàng `b2s3b` lấy từ
  `norerank-b2s3b-lai.json` (lượt hợp lệ sau dòng "nón bảo hiểm"), không lấy `norerank-b2s3b.json` cũ.
- **Gold nói khác dev ở ba chỗ** (đọc trước khi điền phán quyết): (a) `b2r1` tăng trên dev (tầng mới 128 câu: R@5 +0,0625
  p=0,008) nhưng **không tái lập** trên gold (R@5 −0,0000 p=0,952); (b) `b1` so `b2` trên gold trong nhiễu (+0,0298 p=0,370)
  trong khi dev là −0,1098 p=0,000; (c) S3a ăn lại phần lớn thứ hạng S1 vừa giành (cùng 12 câu địa chỉ: MRR −0,4750
  [−0,6639; −0,2750] p=0,000) — nguồn: `18-…` §"Bốn điều gold nói khác dev".
- **Cỡ mẫu**: gold 95 câu (30 câu L3, 12 câu địa chỉ) ⇒ "không tái lập" là mô tả đúng; "vô dụng" là kết luận quá tay.
- Chi phí **0** ở cả 8 hàng: BM25 + dense + reranker cục bộ, không gọi LLM.

### §2.1 — kết quả lượt đo lại 19/11/2026 (phương án (b), $0,190708)

Lượt đo: `scripts/eval_retrieval.py --variant rj,rjs3b --k 5,10 --bootstrap 1000 --baseline rj --rerank-candidates 20` trên
**dev 255 câu**, biến thể `b2` với Jev rc20 → `artifacts/p6-jev-default/s3a-quyet-dinh-dev.json` (log cùng tên). Hai biến thể
mới/chỉ dùng để đo: `rj` = `b2` + Jev + S1 (**không** S3a, hash `8dd7d48034967167`) và `rjs3b` = `rj` + S3b (hash
`53e829c233ffa106`, thêm vào `VARIANTS` ngày 19/11). Chi phí thật **$0,190708** (Jev `$0,095435` + `$0,095273`, p50
1 005 / 972 ms, `degraded` 0, `retries` 0). **Đính chính bản duyệt:** §2.1 ghi "$0, retrieval-only" là **sai** — `rj` gọi Jev.

| so sánh | R@5 | R@10 | MRR | nDCG@10 |
|---|---|---|---|---|
| `rj` (không S3a) — **mốc** | **0,7020** | **0,7373** | **0,6865** | **0,6692** |
| `rjs3b` = `rj` + S3b | 0,7118 (+0,0098 **p=0,100**) | 0,7431 (+0,0059 p=0,560) | 0,6829 (−0,0036 p=0,718) | 0,6669 (−0,0023 p=0,790) |
| `rjs3a` = cấu hình đang ship (có S3a, đo 08/11) | 0,6314 (**−0,0706** p=0,000) | 0,7314 (−0,0059 **p=0,522**) | 0,4562 (**−0,2302** p=0,000, CI thô [−0,2688; −0,1911]) | 0,5082 (**−0,1610** p=0,000) |

Đọc số: (a) mọi cặp ở đây là **so sánh hậu định**, không thuộc họ Holm nào đã đăng ký ⇒ p **thô**, không phải phán quyết đăng
ký trước; (b) `rjs3a` đo **08/11**, `rj`/`rjs3b` đo **19/11** ⇒ khác lượt chạy, mà Jev **không tất định** (hai lượt cùng
`config_hash` chỉ trùng tập top-10 **0,9204** và trùng khít thứ tự **3,9 %** số câu — ADR-0026), nên CI bootstrap (phủ mẫu câu)
**không** phủ nhiễu gọi API. Kiểm soát bổ sung **19/11/2026** (K12-4): hai lượt **cùng env, cùng 3 câu, cùng `cost`
0,00189672 và cùng `noul_sha d8e253de`** vẫn cho `top10` khác nhau ở **1/3 câu, lệch từ hạng 6** ⇒ nhiễu nằm ở **dịch vụ**,
không do khác ngày/corpus; lượt 19/11 chạy lại cho `rj` R@5 **0,7039** và `rjs3a` **0,6471** (bảng trên: 0,7020 / 0,6314) dù
`config_hash` y nguyên ⇒ **không lượt chạy lại nào được dùng làm "phép kiểm tái lập"** cho số có Jev; (c) đối chứng độc lập, không cùng lượt: ablation gold-95 đã đăng ký cho `b2s3a` là MRR **−0,2207**
(p=0,000) — **cùng chiều và cùng độ lớn** với −0,2302 ở đây, và `b2s1s3a` dev (không Jev, đo 08/11) có MRR **0,4385** so `rj`
0,6865 ⇒ thủ phạm là **S3a**, không phải Jev.

**Quyết định 19/11/2026: giữ `rjs3a`.** Bỏ S3a (`rj`) được **+0,23 MRR / +0,16 nDCG@10 / +0,07 R@5** nhưng R@10 **không đổi**
(p=0,522) — S3a không làm mất gold khỏi top-10, chỉ đẩy gold xuống thấp, tức cái mất khi bỏ nằm ở **thứ tự trong danh sách 10
mục** mà generator nhận trọn. Đổi lại, bỏ S3a mất `ghi_chu` (cờ hiệu lực/sửa đổi) ở **132/255 câu dev** và mất hẳn tín hiệu cho
provision bãi bỏ tra bằng địa chỉ (S1) — lý do đúng đắn của ADR-0020 addendum 01/11 — trong khi **chưa có eval nào** so chất
lượng sinh có/không `ghi_chu`. Phân rã từng câu: `rj` tốt hơn ở **108** câu, hoà **144**, `rjs3a` tốt hơn **3**; ở 38 câu mà gold
chính là điều khoản bị sửa/bãi bỏ, `rj` vẫn **+0,3132** ⇒ phần *promote* của S3a không mua được thứ hạng ngay cả ở ca nó nhắm
tới. Vì vậy hướng còn lại **không phải bỏ S3a** mà là **tách** promote khỏi ghi chú — việc của P11, chưa mở vé; muốn đổi mặc
định thì vẫn bị **ADR-0009** chặn (gold chạy một lần) và cần addendum + gold-100 + red-team. `S3b` trên nền `rj` **không tách
được** ở n = 255.

## 3. Bảng quyết định RQ2 — xếp lại thứ tự (không xếp lại / R1 / R2 / RJ)

Bộ câu: **dev 255**, cùng Bản corpus; mốc Δ của bảng là **`b2rj` rc20** nên mọi ô chất lượng đều viết rõ cặp. Cặp `b2rj` vs
`b2` và `b2rj` vs `b2r2` là số đã công bố (`.scratch/p6-measurement/issues/07-rq2-rj-row.md` §"Kết luận RQ2 (a)" và
§"bổ sung của SA"), cặp `b2rj` vs `b2r1` là phép tính mới ở §1, đường cong `rc10`/`rc35` là `p6-07` §"KẾT QUẢ" mục 2.

| lựa chọn | đổi cái gì | chất lượng (Δ + CI95 + p) | độ trễ p50/p95 cả lượt · bước xếp lại | tiền ($/1.000 câu) | phán quyết |
|---|---|---|---|---|---|
| `b2` không xếp lại | hybrid + RRF, lấy thẳng top-10 | `b2rj − b2`: R@10 **+0,0686** [+0,0314; +0,1078] p=0,002 · MRR +0,1420 [+0,0934; +0,1937] p=0,000 · R@5 +0,1275 [+0,0824; +0,1725] p=0,000 · nDCG@10 +0,1184 [+0,0783; +0,1612] p=0,000 | 125,1 / 247,7 ms · không có bước | 0 | **không chọn** — *so sánh hậu định* |
| `b2r1` R1 (AITeamVN gốc) | reranker cục bộ chấm 20 ứng viên/câu (GPU) | `b2rj − b2r1`: R@10 +0,0098 [−0,0118; +0,0333] **p=0,420 (nhiễu)** · R@5 +0,0373 p=0,022 · MRR +0,0582 [+0,0212; +0,0979] p=0,000 · nDCG@10 +0,0452 p=0,000 — **hậu định** (§1) | 11 000,6 / 21 324,2 ms · **không đo được** (tệp không có khoá `jev`; cả lượt là cận trên vì rerank ≈99 % p50) | 0 | **hoà — quyết định bởi trục khác** — *hậu định*: R@10 p=0,420 ⇒ độ trễ 12× → tiền → không cần GPU |
| `b2r2` R2 (`checkpoint-4500`) | reranker cục bộ, trọng số khác | `b2rj − b2r2`: R@10 **+0,0471** [+0,0176; +0,0765] p=0,002 · R@5 +0,0882 [+0,0471; +0,1275] p=0,000 · MRR +0,1041 [+0,0638; +0,1503] p=0,000 · nDCG@10 +0,0890 [+0,0582; +0,1229] p=0,000 — **hậu định** | 10 984,0 / 21 318,7 ms · **không đo được** (cùng lý do) | 0 | **không chọn** — *so sánh hậu định* (R@10 p=0,002, và chậm + cần GPU) |
| `b2rj` rc10 (Jev, 10 ứng viên) | Jev chấm 10 ứng viên/câu, 1 request batch | `rc10 − rc20`: R@10 **−0,0588** [−0,0941; −0,0235] p=0,002 · R@5 −0,0529 p=0,002 · MRR −0,0380 p=0,018 · nDCG@10 −0,0405 p=0,006 | 841,4 / 1 659,7 ms · **696,6 / 1 402,2 ms** | **0,19** | **không chọn** (rc10 kém rc20, p=0,002) |
| `b2rj` rc20 (Jev) = **mốc** | Jev chấm 20 ứng viên/câu, 1 request batch | mốc | 904,3 / 1 794,9 ms · **758,6 / 1 542,1 ms** | **0,37** | **chọn** — mốc |
| `b2rj` rc35 (Jev, rerank hết ứng viên) | Jev chấm 35 ứng viên/câu | `rc35 − rc20`: R@10 +0,0020 [−0,0137; +0,0176] p=0,908 · R@5 −0,0137 p=0,254 · MRR +0,0053 p=0,478 · nDCG@10 +0,0036 p=0,612 — **trong nhiễu** | 1 000,7 / 2 035,9 ms · **848,8 / 1 732,6 ms** | **0,61** | **hoà — quyết định bởi trục khác** — *hậu định*: trong nhiễu; tiền 0,61 so 0,37 $/1.000 câu |

Ghi chú bảng RQ2:

- Định nghĩa độ trễ: xem §0 — cột này in **cả hai** định nghĩa vì A7 buộc RQ2 báo thêm p50 bước xếp lại. Cổng p95 của
  ADR-0026 (≤ 2 s) áp cho **bước xếp lại**, không phải cả lượt: cả 3 hàng RJ PASS (1 402,2 / 1 542,1 / 1 732,6 ms), dù p95
  cả lượt của `rc35` là 2 035,9 ms > 2 000.
- `$/1.000 câu` của hàng RJ là **số đo của chính lượt chạy** (`cost_usd ÷ 255 × 1 000`), không phải ngoại suy probe:
  0,04859161 / 0,09543517 / 0,15456693 $ cho rc10/rc20/rc35.
- **Ba biên CI ở hai metric của hàng `b2r2` lệch nhẹ so bản công bố**: `p6-07` in MRR `[+0,0638; +0,1507]` và nDCG@10
  `[+0,0587; +0,1242]`; chạy lại đúng lệnh + seed ra `[+0,0638; +0,1503]` và `[+0,0582; +0,1229]` (Δ và p **trùng**). Tệp này in số chạy
  lại, theo luật "tính lại bằng `paired_bootstrap` trước khi trích, đừng chép từ ticket" ở
  `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` §"Đính chính 08/11/2026" mục 4. Cặp `b2rj` vs `b2r1`
  (§1) và cặp `b2rj` vs `b2` **không** có loại lệch này.
- **Rủi ro vận hành, không phải số chất lượng**: Jev là API đóng ⇒ hai lượt **cùng** `config_hash` chỉ trùng tập top-10
  `mean_overlap` 0,9204 và trùng khít thứ tự **3,9 %** số câu (`p6-07` §5); kiểm soát 19/11/2026 (K12-4) xác nhận nhiễu xảy
  ra cả khi **input và env y hệt** (1/3 câu `top10` lệch, từ hạng 6) ⇒ mọi Δ chất lượng trong bảng này là **một lượt**, các
  cặp có p sát ngưỡng (ví dụ `b2rj − b2r1` R@10 p = 0,420) càng phải đọc là "không tách được", và **không** lấy lượt chạy lại
  làm phép kiểm tái lập. Hàng R1/R2 không có hạn chế này nhưng cần GPU
  (GTX 1660 SUPER) và checkpoint cục bộ.
- Đường cong trên trục `--rerank-candidates` của R1/R2 (10/20/50) ở `.scratch/p6-measurement/issues/10-…` Bảng 1; cả hai
  cấu hình đều cho "điểm gối là 20" ở Recall@10, `b2r2` còn **mất** 3,33 điểm khi lên 50.

## 4. Bảng quyết định RQ3 — kiểm tra trích dẫn tất định

Bộ câu: **gold-100** (100/100 câu; metric chất lượng tính trên 28 câu mà nhánh gold có ≥ 1 con số — ADR-0021 addendum
02/11/2026). Nguồn: `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.2 (chất lượng), §9.3 (vận hành/độ trễ/tiền),
§10 (trích dẫn sai mức câu hỏi); bản chương: `docs/research/chuong-rq3.md` §4.

| lựa chọn | đổi cái gì | chất lượng (Δ + CI95 + p) | độ trễ p50/p95 (cả lượt) | tiền ($/1.000 câu) | phán quyết |
|---|---|---|---|---|---|
| `G1` bật Kiểm tra trích dẫn | cổng đầu ra tất định: mọi con số phải có nguyên văn trong chunk được trích, câu trả lời phải có ≥ 1 `[n]` hợp lệ; trượt thì sinh lại 1 lần rồi Từ chối (ADR-0021, ADR-0025 lớp 3) | tỷ lệ số đúng macro (28 câu) 0,637 → 0,663 = **+2,6 điểm** [−0,7; +7,2] **p=0,169 (nhiễu)** · đúng hết số 0,429 → 0,536 = +10,7 [0,0; +25,0] **p=0,085 (nhiễu)** · con số ngoài chunk được trích 4/159 → **0/156** (tất định) · trích dẫn sai mức câu hỏi 5 % [2,2; 11,2]: G0 3,7 % so G1 6,5 %, Δ nhiễu | 11,3 / 27,2 s → **11,7 / 27,1 s** (sinh lại 2/100 câu, lớp 3→Từ chối 0) | 0,86 → **0,48** (giá **ấm**, không dự toán) | **chọn** — quyết định bởi trục **tất định + tiền**, không bởi chất lượng trong nhiễu |
| `Citation Accuracy` mức **câu trả lời** | đo độ đúng trích dẫn trên toàn văn câu trả lời | **không đo được** — row gold 31/10 không lưu text câu trả lời (ADR-0032 mục 5); `cite P/R` mức **câu hỏi** là cái đã đo | không đo được (cùng lý do) | không đo được | **không đo được** — giữ nhãn + lý do (ADR-0032 mục 3), không suy từ ô khác |

Ghi chú bảng RQ3:

- Metric chính **đổi tập đo** ngày 02/11/2026 (28 câu theo gold, không theo output) — bảng micro cũ `Σđúng/Σsố sinh` cho
  −2,7 điểm là **artefact của mẫu số**, không dùng làm kết luận (`RESULTS.md` §9.1).
- **Không** dùng cột "tổng −2,7 điểm" và **không** gộp `Citation Precision/Recall` mức câu hỏi với `Citation Accuracy` mức
  câu trả lời (ADR-0032 mục 5).
- Power ở N = 100 rất thấp (13 % cho metric chính) ⇒ muốn có kết luận về độ đúng con số phải mở gold lên ~300 câu
  (`RESULTS.md` §9.5: power 66 % / 98,5 %). Đây là **hạn chế của phép đo**, không phải lỗi của G1.
- `$/1.000 câu` = `$/câu × 1 000` từ §9.3 (ô `$/câu`); giá G1 là giá **ấm**, phải đọc kèm nhãn đó.

## 4b. Kết luận ba phần RQ (chốt 19/11/2026)

**RQ1 — bộ truy hồi.** `b0` (BM25 thuần) kém `b2` ở R@5 (−0,1456, p=0,000) ⇒ loại. `b1` (dense thuần) **không tách được** ở
n = 95 (R@5 p=0,370) nên quyết định dựa trên trục khác: giữ `b2` vì BM25 giữ được số hiệu/ngày mà dense làm mất. `S1` hơn
(+0,1158, p=0,000) ⇒ bật; `S2` kém ở MRR (−0,1548, p=0,000) ⇒ không bật; `S3b` hơn ở MRR (+0,0562, p=0,000) ⇒ **chọn nhưng
chưa bật trong `rjs3a`**, và đó là một phần của lượt đo lại ở §2.1 phương án (b). `S3a` kém MRR so `b2` (−0,1565, p=0,004)
nhưng **vẫn giữ trong cấu hình ship** vì lý do đúng đắn (cờ hết hiệu lực/sửa đổi) — đây là quyết định bởi trục khác, không
phải bởi chất lượng xếp hạng. Mọi cặp trên là **so sánh hậu định** (p thô), chỉ đọc theo A11.1. Lượt đo lại 19/11 (§2.1) xác nhận giá của `S3a`: bỏ nó
(`rj`) được **MRR +0,2302** (p=0,000) và **R@10 không đổi** (−0,0059, p=0,522) ⇒ `S3a` không mất gold khỏi top-10, chỉ đẩy
gold xuống thấp; đổi mặc định vẫn là việc của chủ dự án và bị ADR-0009 chặn trong P10.

**RQ2 — bước xếp lại.** Chọn **Jev `rc20`**. Không tuyên bố Jev hơn R1 về chất lượng: cặp `b2rj` vs `b2r1` có ΔR@10 +0,0098
với **p=0,420** (nhiễu); quyết định đứng trên độ trễ (p50 904,3 so 11 000,6 ms = 12,2×), tiền (Jev thua: 0,37 so 0 $/1.000 câu)
và rủi ro vận hành (không cần GPU + checkpoint, thêm lớp tín hiệu injection thứ tư). `rc10` kém `rc20` (R@10 −0,0588, p=0,002)
nên **không hạ**; `rc35` trong nhiễu (p=0,908) mà tiền 0,61 so 0,37 ⇒ **không tăng**. `b2r2` kém Jev ở R@10 (+0,0471, p=0,002,
hậu định) và vẫn ~11 s/câu ⇒ không chọn.

**RQ3 — kiểm tra trích dẫn.** Bật `G1`. Hai ô chất lượng đều **trong nhiễu** (số đúng macro +2,6 điểm, p=0,169; "đúng hết số"
p=0,085) nên không dùng để kết luận; quyết định đứng trên **trục tất định** (con số ngoài chunk được trích 4/159 → **0/156**)
và **tiền** (0,86 → 0,48 $/1.000 câu, giá ấm). `Citation Accuracy` ở mức **câu trả lời** giữ nhãn `không đo được` (row gold
31/10 không lưu text câu trả lời); power ở N = 100 chỉ 13 % cho metric chính ⇒ hạn chế của phép đo, không phải lỗi của `G1`.

## 5. Chuỗi trả lời mẫu "vì sao em dùng Jev mà không dùng reranker"

Bốn tầng, **theo đúng thứ tự ưu tiên của ADR-0032 mục 3** (độ trễ → tiền → rủi ro vận hành → năng lực riêng). Tầng tiền
**không được bỏ**: ở tầng đó Jev **thua**.

**Bối cảnh một câu.** Chất lượng xếp hạng của Jev và R1 **không phân biệt được** ở cặp `b2rj` vs `b2r1`: Δ Recall@10
+0,0098 [−0,0118; +0,0333] **p = 0,420** trên 255 câu ⇒ mọi lập luận chọn Jev phải đứng trên các trục khác, không được
viết "Jev chính xác hơn".

1. **Độ trễ — 12,2×.** p50 cả lượt **904,3 ms** (`b2rj` rc20) so **11 000,6 ms** (`b2r1` rc20); p95 1 794,9 so 21 324,2 ms.
   Riêng bước xếp lại của Jev: p50 **758,6 ms** / p95 **1 542,1 ms**, một request `batch` cho cả pool 20, `degraded` 0/255,
   `retries` 0. R1 phải chấm 20 ứng viên **từng câu** trên GPU cục bộ ⇒ ~11 s/câu. (Nguồn: §1 và `.scratch/p6-measurement/issues/07-…`
   §"KẾT QUẢ" mục 1.)
2. **Tiền — Jev thua, và đây là giá phải trả để có tầng 1.** Jev **$0,374/1.000 câu** (số đo thật) so **$0** của `b2r1`/`b2r2`
   (chỉ BM25 + dense + reranker cục bộ, không gọi LLM). Quy ra từng câu: **0,00037 $/câu** = **0,037 %** trần
   `DAILY_BUDGET_USD=1,0` của profile demo (ADR-0008 phần Hạn mức demo; Jev cộng chung trần này — ADR-0024), tức phục vụ 1 000
   câu/ngày tốn **37 %** trần ngày. So với chính chi phí sinh câu trả lời (gold-100 G0: 0,86 $/1.000 câu) thì Jev **thêm ~43 %**.
   Đường rẻ hơn đã đo: `rc10` chỉ **0,19 $/1.000 câu** nhưng **mất 5,88 điểm Recall@10** (p = 0,002) ⇒ không phải cửa tiết kiệm
   hợp lý. (Phép chia và phép so với trần ngày là **tính mới** trong tệp này; hai số gốc là số công bố.)
3. **Không cần GPU rerank.** Cấu hình đang ship (`b2s1s3a`) **không** chạy rerank cục bộ (ADR-0020/0030); chọn R1/R2 nghĩa là
   thêm một bước cần GTX 1660 SUPER + `artifacts/reranker/checkpoint-4500` chạy trên máy chủ, chiếm VRAM cạnh Qdrant, và buộc
   phải giữ checkpoint trong ảnh triển khai. Jev là lời gọi API: **không** chiếm VRAM, không cần checkpoint
   cục bộ. Đổi lại là **phụ thuộc provider** (TypeSafe qua OpenRouter) và **API đóng**: hai lượt cùng `config_hash` chỉ trùng
   tập top-10 **0,9204**, trùng khít thứ tự **3,9 %** số câu — độ tái lập từng bit không có (ADR-0026, `p6-07` §5).
4. **Lớp chống injection thứ tư.** Jev cho **Q4 Noul** — xác suất injection của câu hỏi; `CONTEXT.md` gọi đây là **lớp 4**
   ("tín hiệu injection của Cổng quyết định") trong **sáu** lớp của ADR-0025: 1 trần độ dài câu hỏi · 2 chỉ dẫn trong prompt ·
   3 cổng đầu ra tất định · **4 tín hiệu injection của Cổng quyết định** · 5 render an toàn ở frontend · 6 bộ red-team. Nói cho
   đúng: Jev **không phải** máy dò injection — JevOut lật được 61–73 % quyết định đúng của các decision model, và khi Jev tắt
   thì các lớp 1–3 + 5 vẫn đủ. Vì vậy đây là **thêm một lớp tín hiệu**, không phải lý do duy nhất; nhưng nó là năng lực mà
   R1/R2 **không có** ở bất kỳ giá nào.

**Câu chốt (dùng khi bị hỏi thẳng).** "Ở 255 câu dev, Recall@10 của Jev hơn R1 0,98 điểm với p = 0,42 — trong nhiễu, nên em
không claim chất lượng. Em chọn Jev vì **cùng một lời gọi** cho p50 904 ms thay vì 11 001 ms (12,2×), không cần GPU reranker,
và có thêm lớp tín hiệu injection thứ tư; giá là **0,37 $/1.000 câu** so 0 $ của R1 — tức 37 % trần ngày của profile demo nếu
chạy 1 000 câu/ngày. Nếu hội đồng muốn ưu tiên tiền, cửa rẻ nhất là tắt Jev và giữ `b2s1s3a`, không phải `rc10`."

## 6. Con trỏ nguồn — ô nào là số cũ, ô nào là phép tính mới

| nội dung | loại | nguồn |
|---|---|---|
| Δ/CI/p cặp `b2rj` vs `b2r1` | **phép tính mới** (tái lập đúng từng số đã in ở `p6-07`) | §1, lệnh ở §7 |
| Δ/CI/p `b2rj` vs `b2r2`, `b2rj` vs `b2` | số cũ (`p6-07`), chạy lại: Δ và p trùng; 3 biên CI của `b2r2` lệch ≤ 0,0013 (xem ghi chú bảng) | `.scratch/p6-measurement/issues/07-rq2-rj-row.md` §"bổ sung của SA", §"Kết luận RQ2 (bằng số)" |
| Δ `rc10`/`rc35` so `rc20` | số cũ | `.scratch/p6-measurement/issues/07-…` §"KẾT QUẢ" mục 2 |
| p50/p95 **cả lượt** `b2rj` rc10/rc20/rc35, `b2r1`, `b2r2`, `b2` | số cũ, riêng p95 cả lượt rc10/rc20 là **tính lại** | §0, `artifacts/p6-rj/*.json`, `artifacts/p6-curve/*.json`, `artifacts/p6-pool/b2-pool20.json` |
| p50/p95 **bước xếp lại** rc10/rc20/rc35 | số cũ | khoá `jev.<biến thể>` trong tệp `--out` của `p6-rj` |
| p50/p95 8 hàng RQ1 | **tính lại** (cùng hàm `pct`) | `artifacts/p3-ablation/norerank-*.json`; đối chiếu đoạn tính lại 08/11/2026 ở `18-…` |
| Δ/CI/p 8 hàng RQ1 (gold-95) | số cũ | `.scratch/p3-retrieval-seam/issues/18-…` §"Comments — 01/11/2026", §"07/11/2026 — Kết quả" |
| RQ3 chất lượng/vận hành/tiền | số cũ | `.scratch/p4-answer-product/gold-100/RESULTS.md` §9.2, §9.3, §10 |
| Holm 4 metric của cặp §1 | **phép tính mới**, họ chưa đăng ký | §1 |
| 0,00037 $/câu, % trần ngày, +43 % so chi phí sinh | **phép tính mới** từ hai số công bố | §5 tầng 2 |

## 7. Lệnh tái lập

```bash
# 1) cặp hậu định b2rj vs b2r1 (a = b2rj để khớp số đã công bố) — §1
uv run python scripts/compare_arms.py \
  b2rj=artifacts/p6-rj/b2rj-rc20.json \
  b2r1=artifacts/p6-curve/b2r1-rc20.json \
  --baseline b2r1 --metric recall@5 --metric recall@10 --metric mrr --metric ndcg@10 --samples 1000

# 1b) hai cặp còn lại của bảng RQ2 (đổi --baseline thành b2 / b2r2, giữ b2rj là arm đầu)
#     uv run python scripts/compare_arms.py b2rj=artifacts/p6-rj/b2rj-rc20.json \
#       b2=artifacts/p6-pool/b2-pool20.json --baseline b2 --metric recall@5 ...

# 2) p50/p95 (hàm pct của artifacts/p6-curve/phan-tich.py) — §0, bảng RQ1 và RQ2
uv run python - <<'PY'
import json
def pct(v, q):
    v = sorted(v); pos = q * (len(v) - 1); lo = int(pos); hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)
for tag, path, cfg in [
    ("b2rj rc10", "artifacts/p6-rj/b2rj-rc10.json", "b2rj"),
    ("b2rj rc20", "artifacts/p6-rj/b2rj-rc20.json", "b2rj"),
    ("b2rj rc35", "artifacts/p6-rj/b2rj-rc35.json", "b2rj"),
    ("b2r1 rc20", "artifacts/p6-curve/b2r1-rc20.json", "b2r1"),
    ("b2r2 rc20", "artifacts/p6-curve/b2r2-rc20.json", "b2r2"),
    ("b2 pool20", "artifacts/p6-pool/b2-pool20.json", "b2"),
    ("b0", "artifacts/p3-ablation/norerank-b0.json", "b0"),
    ("b1", "artifacts/p3-ablation/norerank-b1.json", "b1"),
    ("b2", "artifacts/p3-ablation/norerank-b2.json", "b2"),
    ("b2s1", "artifacts/p3-ablation/norerank-b2s1.json", "b2s1"),
    ("b2s1s2", "artifacts/p3-ablation/norerank-b2s1s2.json", "b2s1s2"),
    ("b2s3a", "artifacts/p3-ablation/norerank-b2s3a.json", "b2s3a"),
    ("b2s1s3a", "artifacts/p3-ablation/norerank-b2s1s3a.json", "b2s1s3a"),
    ("b2s3b", "artifacts/p3-ablation/norerank-b2s3b-lai.json", "b2s3b"),
]:
    d = json.load(open(path)); lat = d["latency_ms"][cfg]
    v = [lat[q] for q in sorted(d["per_question"][cfg])]
    print(f"{tag:10s} n={len(v)} p50={pct(v, .5):8.1f} p95={pct(v, .95):9.1f}")
PY
```

`artifacts/` bị gitignore nên các tệp `.json` trên chỉ có ở máy đã chạy lưới; số đã công bố trong ticket là bản bền duy nhất.
