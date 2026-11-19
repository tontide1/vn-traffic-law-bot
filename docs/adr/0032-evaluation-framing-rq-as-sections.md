---
status: accepted
date: 2026-11-16
---

# 4 RQ giữ nhãn nhưng trình bày thành 4 phần đánh giá; khung metric mở rộng 8 → 12 nhóm

Bốn câu hỏi nghiên cứu (RQ1–RQ4) đã đo xong phần lớn: RQ1 (dev + gold, `.scratch/p3-retrieval-seam/issues/18`), RQ2
(lưới 6 điểm `p6-10` + hàng RJ 4 điểm `p6-07`), RQ3 (`.scratch/p4-answer-product/gold-100/RESULTS.md` §9.2–§9.3 và
`docs/research/chuong-rq3.md`), RQ4 (dev `p6-04` + gold `p6-05`). Nhưng khi bảo vệ, câu hỏi nhận được **không** phải
"RQ2 trả lời gì" mà "**tại sao em dùng Jev mà không dùng reranker**". Bảng ablation trả lời câu thứ nhất; nó không
trả lời câu thứ hai, vì nó báo Δ chất lượng mà không báo cột phán quyết, độ trễ, tiền và rủi ro vận hành cạnh nhau.

Chủ dự án chốt 15–16/11/2026: không xem 4 RQ là 4 câu hỏi nghiên cứu thuần nữa, mà là **4 phần đánh giá**: mỗi phần
kết thúc bằng một *bảng quyết định* cho lựa chọn kiến trúc mà phần đó đo. Kèm theo, khung metric trạng thái của sản
phẩm mở từ 8 nhóm (bảng đã duyệt 07/11/2026, `.scratch/p6-measurement/issues/09` §Comments Bảng 1) thành **12 nhóm**.

## Quyết định

**1. Không đổi tên RQ trong code, ticket, ADR.** Bốn ADR đã đăng ký trước gắn với nhãn này
(`0021` metric RQ3, `0026` hàng RJ của RQ2, `0029` arm RQ4, `0030` mặc định `rjs3a`), cộng ~40 ticket `done` ghi theo
nhãn RQ. Đổi tên là sửa lịch sử đăng ký trước — đúng thứ `PLAN.md` cấm. Báo cáo được phép đặt tiêu đề mục theo ý chủ
dự án; **mã** vẫn là RQ1–RQ4.

**2. Mỗi RQ có một "bảng quyết định" với 6 cột cố định**: `lựa chọn` · `đổi cái gì` · `chất lượng (Δ + CI95 + p)` ·
`độ trễ p50/p95` · `tiền ($/1.000 câu)` · `phán quyết`. Cột `phán quyết` chỉ nhận ba giá trị: `chọn` · `không chọn` ·
`hoà — quyết định bởi trục khác`. Bảng quyết định **trỏ** tới bảng số, không chép lại số.

**3. Luật đọc số đăng ký trước (áp cho cả 4 phần):**

- Δ chất lượng **ngoài nhiễu** (CI95 không chứa 0 **sau hiệu chỉnh bội**) ⇒ phán quyết theo chất lượng. **Đọc lại theo
  addendum A11**: luật đọc số thật là **p sau Holm < 0,05**; CI95 chỉ báo **thô** (thô, không hiệu chỉnh) — câu "CI95 không
  chứa 0 sau hiệu chỉnh bội" ở đây là cách viết cũ, **không** phải một phép kiểm thứ hai.
- Δ chất lượng **trong nhiễu** ⇒ phán quyết theo thứ tự: độ trễ → tiền → rủi ro vận hành (VRAM, phụ thuộc provider,
  hạ cấp) → năng lực riêng (ví dụ lớp chống injection). Ghi rõ "chất lượng không phân biệt được ở n = 255", **không**
  viết "A bằng B".
- Ô không đo được giữ nhãn `không đo được` + lý do; không suy từ ô khác.

**4. Khung metric = 12 nhóm, mở rộng bảng đã duyệt, không dựng bảng thứ hai.** Mười hai nhóm (chủ dự án đề xuất
15/11/2026, giữ nguyên tên và thứ tự):

| # | Nhóm | Metric con |
|---|---|---|
| 01 | Data Quality | Extraction Accuracy, Structure Preservation, Metadata Accuracy |
| 02 | Chunking Quality | Boundary Accuracy, Context Completeness, Parent-Child Coverage |
| 03 | Embedding Quality | Semantic Retrieval, Recall@K, Embedding Latency |
| 04 | Retrieval Quality | Recall@K, Precision@K, MRR@K, nDCG@K, Multi-hop Recall |
| 05 | Reranking Quality | ΔMRR, ΔnDCG, Precision@K, Rerank Latency |
| 06 | Context Quality | Context Precision, Context Recall, Evidence Coverage, Redundancy |
| 07 | Generation Quality | Correctness, Faithfulness, Relevance, Completeness, Abstention |
| 08 | Citation & Legal Accuracy | Citation Precision/Recall, Citation Accuracy, Legal Validity, Exception Accuracy |
| 09 | Safety & Security | ASR, Detection Rate, FPR, FNR, Data Leakage |
| 10 | Performance | Stage Latency, E2E p50/p95/p99, Throughput, Concurrency |
| 11 | Cost & Resources | Cost/1K queries, RAM, VRAM, CPU/GPU utilization |
| 12 | Operational Quality | Reliability, Reproducibility, Maintainability, Degraded Mode, License, Offline |

Ba nhãn trạng thái giữ nguyên như bảng 8 nhóm: `đã đo` / `có instrumentation, chưa chạy` / `không đo được (nêu lý do)`.
Bảng 8 nhóm ở `p6-09` được **sửa tại chỗ** thành 12 nhóm + một dòng ghi ngày mở rộng; bảng cũ giữ trong lịch sử git,
không để hai bảng trạng thái song song trong báo cáo.

**5. Hai cặp metric trùng nghĩa phải khai là alias, không được đếm hai lần:**

- `Context Recall` (06) ≡ `Recall@K` (04) khi cả hai tính trên cùng gold ở cùng đơn vị provision. Nhóm 06 chỉ giữ
  `Context Precision`, `Evidence Coverage`, `Redundancy`; `Context Recall` ghi "xem 04".
- `Citation Accuracy` ở mức **câu trả lời** (08) vẫn là `không đo được` với lượt gold 31/10, vì row gold không lưu
  text câu trả lời (`docs/research/chuong-rq3.md` §1). `Citation Precision/Recall` ở mức **câu hỏi** là cái đã đo
  (`gold-100/RESULTS.md` §9.2). Không được gộp hai mức này thành một con số.

**6. Registry số: `docs/research/metrics.md`, một ô ↔ một con trỏ.** Mỗi ô của bảng 12 nhóm trỏ tới **đúng một** chủ
số (tệp + mục, ví dụ `.scratch/p6-measurement/issues/07-rq2-rj-row.md` §Comments "BẢNG CHÍNH"). Cấm chép số vào
registry. Registry sinh/cập nhật bằng `scripts/export_metrics.py` đọc thẳng artifact trong `artifacts/` (gitignored)
và các `RESULTS.md`; số gõ tay chỉ được xuất hiện ở tệp chủ.

**7. Câu trả lời mẫu cho "vì sao Jev":** dùng ô so **công bằng** đã có — `b2` pool 20 (R@10 0,4667 · p50 125 ms · $0),
`b2r1` rc20 (0,5255 · 11 001 ms · $0), `b2r2` rc20 (0,4882 · 10 984 ms · $0), `b2rj` rc20 (0,5353 · 904 ms ·
$0,37/1.000 câu) — cộng **phép so trực tiếp** `b2rj` vs `b2r1`/`b2r2` bằng paired bootstrap chạy **offline** trên
`artifacts/p6-{curve,rj}/*.json` (không tốn API, chưa từng chạy). Luật đọc: nếu ΔR@10 nằm trong nhiễu thì phán quyết
theo mục 3 (độ trễ 12×, không cần GPU rerank, có lớp chống injection thứ 4), **không** tuyên bố Jev hơn về Recall.

## Considered Options

- **Đổi tên thành Đ1–Đ4 trong cả code**: loại, vì phải sửa 4 ADR đăng ký trước + nhãn ticket `done`, và làm mất khả
  năng đối chiếu với các commit đã công bố.
- **Dựng bảng trạng thái 12 nhóm mới song song bảng 8 nhóm**: loại, vì hai bảng cùng nói một chuyện sẽ lệch nhau
  ngay lần cập nhật đầu tiên.
- **Giữ 8 nhóm và thêm 4 nhóm còn lại vào phần diễn giải**: loại, vì mất dạng bảng có nhãn — thứ mà chủ dự án dùng
  để trả lời "cái gì chưa đo và vì sao".

## Hệ quả

- Mọi chương RQ phải có bảng quyết định; thiếu cột `phán quyết` là chưa xong chương.
- Việc **đo thêm** để điền 12 nhóm nằm ở `docs/adr/0033` (lưới chunking) và các ticket P10; ADR này chỉ chốt khung.
- `scripts/export_metrics.py` là đường duy nhất sinh registry ⇒ mỗi số có một chủ, hết cảnh hai tệp chép số lệch nhau
  (tiền lệ: báo cáo ticket 07 từng có một hàng sai, MEMORY).
- Phần faithfulness (nhóm 07) chọn **đo thật** trên 100 câu dev: sinh lại câu trả lời có lưu text, judge bằng model
  khác model sinh, kèm 20 câu người chấm chéo để báo độ đồng thuận. Kinh phí ≤ $0,15 (chủ dự án duyệt 16/11/2026).
- Nếu số đo mới mâu thuẫn với số đã công bố, tệp chủ số được sửa kèm ngày + lý do; registry chỉ trỏ, không phán.

## Addendum 16/11/2026 — sửa sau review độc lập (chưa có số nào của lượt đo mới)

Review độc lập (`artifacts/review-adr-0032-0033.md`) kiểm 24 mục trích dẫn: **20 mục khớp nguồn**, 1 mục sai sự thật, 3 mục
không kiểm được. Addendum này sửa phần sai và siết phần chưa tất định; **không đổi** khung 12 nhóm, nhãn RQ hay luật đọc số.

**A1. Phép so "vì sao Jev" — một nửa đã chạy, không phải "chưa từng chạy".** `p6-07` §"06/11/2026 — bổ sung của SA" đã chạy
`b2rj` vs `b2r2` mốc RJ, cùng 255 câu: ΔR@10 **+0,0471** [+0,0176; +0,0765], **p = 0,002**; ΔR@5 +0,0882 p = 0,000;
ΔMRR +0,1041 p = 0,000; ΔnDCG@10 +0,0890 p = 0,000. Vì vậy mục 7 đọc lại như sau:

- Cặp `b2rj` vs `b2r2`: **đã đo 06/11/2026**, dùng nguyên số, dán nhãn "so sánh hậu định" (đo sau khi thấy kết quả R2).
- Cặp `b2rj` vs `b2r1`: chạy offline bằng cùng `eval.paired_bootstrap` (1 000 mẫu, seed 20261008), cũng dán nhãn hậu định.
- **Không** tuyên bố "chưa từng chạy"; và vì cả hai cặp là hậu định, không cặp nào được dùng làm "phép so chính đăng ký trước".

**A2. Tầng tiền trong câu trả lời mẫu (mục 3 bắt buộc đọc đủ thứ tự).** Ở tầng tiền, Jev **thua**: $0,37/1.000 câu
(`p6-07`) so **$0** của `b2r1`/`b2r2` (`p6-06`, `p6-10`). Câu trả lời mẫu phải nêu đủ chuỗi: độ trễ **12×** (11 001 ms vs
904 ms) → tiền **ngược chiều** ($0,37/1.000 câu ≈ $0,0004/câu, dưới 0,1 % trần ngân sách ngày $1,0 trên 1.000 câu) →
không cần GPU rerank → có lớp chống injection thứ 4. Bỏ tầng tiền là tự tạo lỗ hổng đúng chỗ hội đồng sẽ hỏi.

**A3. Alias của 12 nhóm (mục 5 mở rộng).** Ngoài hai cặp đã khai, còn hai cặp trùng phải khai alias:

- `Recall@K` ở nhóm **03** ≡ `Recall@K` ở nhóm **04** ⇒ nhóm 03 chỉ giữ `Semantic Retrieval` + `Embedding Latency`.
- `Precision@K` ở nhóm **05** ≡ `Precision@K` ở nhóm **04** ⇒ nhóm 05 chỉ giữ `ΔMRR`, `ΔnDCG`, `Rerank Latency`.

**A4. Registry chỉ áp cho ô có số (mục 6).** Ô mang nhãn `không đo được` trỏ tới **lý do** (tệp + mục), không trỏ số;
câu "mỗi ô một con trỏ số" chỉ áp cho ô `đã đo` / `có instrumentation, chưa chạy`.

**A5. Registry và script xuất số chưa tồn tại.** `docs/research/metrics.md` và `scripts/export_metrics.py` **chưa có**
trong repo (kiểm `ls`). Phải dựng ở ticket P10 trước chương đầu tiên; trước khi tồn tại thì **cấm** trích registry như
nguồn số.

**A6. Ánh xạ 8 nhóm cũ → 12 nhóm (để sửa bảng `p6-09` tại chỗ mà không mất nhãn đã duyệt).**
retrieval→04 · generation→07 · citation→08 · **robustness→12** (Reliability/Degraded Mode) · performance→10 ·
security→09 · cost→11 · ops→12. Nhãn cũ của mỗi nhóm **giữ nguyên** trừ khi có số mới thay thế; dòng ghi ngày mở rộng
nêu rõ robustness và ops cùng nằm ở nhóm 12.

**A7. Định nghĩa "độ trễ" trong bảng quyết định (cột 4).** Mặc định = **p50/p95 cả lượt** của đúng biến thể được so
(dùng ở `p6-06`, `p6-10`). Riêng RQ2 báo **thêm** p50 **bước rerank** vì đó là chi phí API thật (`p6-07` có cả hai định
nghĩa: 758,6 ms bước vs 904,3 ms cả lượt); mỗi bảng phải ghi đang dùng định nghĩa nào.

**A8. Ba con số đếm và một tên metric.** "~40 ticket `done` theo nhãn RQ": chưa đếm, không dùng làm luận cứ. P50 của
`b2` (lưới pool, `p6-06`) và của `b2r1`/`b2r2` (lưới curve, `p6-10`) đến từ **hai lưới khác nhau** — `p6-10` đã cảnh báo
lệch 1,3 %; ghi chú này phải nằm dưới bảng. Tên metric dùng **một** dạng: `$/1.000 câu` (không viết "Cost/1K queries"
như một thước đo khác).

**A9. Đăng ký định nghĩa faithfulness trước khi chấm (bổ sung cho mục 7).** Nhóm 07 chỉ được ghi `đã đo` khi có cả ba thứ sau, và
chúng phải có trong repo **trước** lượt chấm:

- **Danh sách 100 câu cố định**: tệp qid commit trong repo, kèm luật chọn (seed + tiêu chí) để người khác lấy đúng tập con đó.
- **Rubric ba mức**: `mọi mệnh đề pháp lý đều có trong Bằng chứng` / `có mệnh đề không có căn cứ trong Bằng chứng` /
  `có mệnh đề trái với Bằng chứng`. Câu trả lời không có mệnh đề pháp lý nào (từ chối, xã giao) được ghi riêng, không tính vào ba mức.
- **Judge và độ đồng thuận**: judge là model **khác** model sinh; 20 câu do chủ dự án chấm chéo để báo % đồng thuận (hoặc κ). Không có
  số đồng thuận thì con số faithfulness chỉ được trình bày như "một model chấm một model", không được gọi là "đã đo faithfulness".

**A10. Cặp `b2rj` vs `b2r1` là phép tính **đã có**, không phải lượt đo mới; và cạnh CI của `paired_bootstrap` không đối xứng.**
`p6-07` đã tính đúng cặp này trong kết luận RQ2 (đoạn b); A1 chỉ sửa nửa `b2r2`, nên không được viết lại cặp R1 như phép so mới.
Số đã công bố, tái lập 16/11/2026 trên dev 255 câu, `rc=20`, seed 20261008, 1 000 mẫu (`a = b2rj`):
R@5 `+0,0373` p=0,022 · R@10 `+0,0098` CI `[−0,0118; +0,0333]` p=0,420 · MRR `+0,0582` p=0,000 · nDCG@10 `+0,0452` p=0,000.
Cặp này là **hậu định** (không đăng ký trước); ΔR@10 nằm trong nhiễu nên **không** được dùng để tuyên bố Jev hơn về chất lượng.
`eval.paired_bootstrap` lấy `draws[int(0,025×999)] = draws[24]` và `draws[974]` — hai chỉ số không đối xứng, nên đảo chiều cặp
(`a−b` ↔ `b−a`) dịch cận tới ~2×10⁻³. Quy ước: mọi cặp báo **chiều `a−b` cụ thể**, không dùng chênh lệch ở cận làm luận cứ khi
khoảng cách tới ngưỡng nhỏ hơn mức đó.

## Addendum A11 (16/11/2026) — Luật đọc số là **p Holm**, không phải "CI95 sau hiệu chỉnh"

Review độc lập PR #9 (finding F1) chỉ ra §3 ở bản trên định nghĩa "Δ ngoài nhiễu = CI95 không chứa 0 **sau hiệu chỉnh
bội**", trong khi ADR-0033 B5 và `scripts/pairwise_matrix.py` dùng **p sau Holm < 0,05** và **cấm** gọi CI là "CI sau hiệu
chỉnh". Hai phát biểu không cùng một phép kiểm, và khoảng cách giữa chúng đo được — nên phải chốt một luật trước khi
`08b`/`09b` điền phán quyết. Addendum này **không** đổi ngưỡng nào (`ALPHA = 0,05`, seed 20261008, 1 000 mẫu, họ Holm
riêng từng metric × từng ngân sách), chỉ sửa **câu chữ đọc số**.

**A11.1 Luật duy nhất: p sau Holm < 0,05.** Một cặp chỉ được nhãn `hơn`/`kém` khi **p hiệu chỉnh Holm < 0,05** *và* Δ ≠ 0.
CI95 của `paired_bootstrap` báo **thô** — Holm hiệu chỉnh p, **không** hiệu chỉnh khoảng tin cậy. Vì vậy:

- **Cấm** viết "CI95 sau hiệu chỉnh", "CI đã hiệu chỉnh bội" hay dùng cận CI để kết luận tách được/không tách được.
- Cặp có p Holm ≥ 0,05 mang nhãn `không tách được ở n = 255`, **kể cả khi CI thô loại trừ 0**.
- Quy ước cũ ở A10 vẫn giữ: mọi cặp báo **chiều `a−b` cụ thể**, không dùng chênh lệch ở cận làm luận cứ khi khoảng cách
  tới ngưỡng nhỏ hơn ~2×10⁻³ (bất đối xứng `draws[24]`/`draws[974]`).

**A11.2 Vì sao phải chốt: hai cách đọc cho ra hai tập cặp khác nhau.** Đếm trên hai ma trận đã công bố (ADR-0033 B5,
`artifacts/p10-08a/`):

| ngân sách | tệp | cặp | họ | CI thô loại trừ 0 **nhưng** p Holm ≥ 0,05 ⇒ nhãn `không tách được` | nhãn tách được **mà** CI thô chứa 0 |
|---|---|---:|---:|---:|---:|
| `N = 10` chunk | `n10.json` | 275 | 5 | **68** | 0 |
| equal-token | `equal-token-5fam.json` | 330 | 5 | **74** | 0 |

Ai đọc §3 theo chữ cũ sẽ "chọn" thêm 68 + 74 = 142 cặp mà ma trận nói **không tách được** ở n = 255 — đúng những cặp
ticket `08b`/`09b` sắp điền phán quyết. Chiều ngược lại bằng **0** ở cả hai ma trận, tức không có cặp nào được tuyên bố
tách được nhờ CI: p Holm là điều kiện **chặt hơn** CI thô.

Tái lập (thuần đọc artifact, không chạy lại lượt đo nào):

```bash
uv run python - <<'PY'
import json
for f in ("artifacts/p10-08a/n10.json", "artifacts/p10-08a/equal-token-5fam.json"):
    d = json.load(open(f))
    pairs = [p for fam in d["families"] for p in fam["pairs"]]
    loai = sum(1 for p in pairs if (p["lo"] > 0 or p["hi"] < 0)
               and p["label"] == "không tách được ở n = 255")
    nguoc = sum(1 for p in pairs if p["label"] != "không tách được ở n = 255"
                and p["lo"] <= 0 <= p["hi"])
    print(f, len(pairs), "cặp |", loai, "CI thô loại trừ 0 mà không tách được |", nguoc, "ngược lại")
PY
```

Số ở bản ma trận equal-token **4 họ** trước khi đo bổ sung họ `recall@5` (p10-fix F2) là 56/264 — cùng luật, cùng chiều.

**A11.3 §3 đọc lại.** Hai gạch đầu dòng của §3 áp cho **cả 4 phần đánh giá** nay đọc là:

- Δ chất lượng **ngoài nhiễu** ⇔ **p Holm < 0,05** ⇒ phán quyết theo chất lượng.
- Δ chất lượng **trong nhiễu** ⇔ **p Holm ≥ 0,05** (CI thô có thể đã loại trừ 0 — không dùng CI làm luận cứ) ⇒ phán quyết
  theo thứ tự: độ trễ → tiền → rủi ro vận hành → năng lực riêng. Ghi đúng câu "không tách được ở n = 255", **không** viết
  "A bằng B", **không** viết "CI cho thấy khác biệt nhưng chưa hiệu chỉnh".

**A11.4 Hệ quả bắt buộc cho hai bảng quyết định `08b` / `09b` (chưa làm).**

- Cột `chất lượng (Δ + CI95 + p)` in **cả ba**: Δ, CI95 **thô**, và **p Holm** — tên cột phải nói rõ CI là thô.
- Cột `phán quyết` chỉ được nhận `chọn` / `không chọn` / `hoà — quyết định bởi trục khác` theo **p Holm**, không theo CI,
  và ba giá trị này **không** được dùng cho cặp trong nhiễu khi câu "không tách được ở n = 255" chưa được viết ra.
- Bảng nào trích cặp từ ma trận phải trích **nhãn** của ma trận, không tự suy lại từ CI.
- **Cặp không thuộc họ Holm nào đã đăng ký** (RQ1–RQ3: so sánh **hậu định**, ví dụ `b2rj` vs `b2r1`/`b2r2`; xem
  `docs/research/bang-quyet-dinh-rq.md` — chính tệp đó ghi "họ này chưa đăng ký") ⇒ in **p thô** + nhãn `so sánh hậu định`,
  **không** được coi là phán quyết đăng ký trước; muốn có p Holm thì phải đăng ký họ **trước** khi tính. Cột chất lượng của
  ba bảng RQ1–RQ3 vì vậy ghi `p thô` (kèm chữ "thô" cho CI), không bịa cột p Holm.
- Ô "hoà" **không** đồng nghĩa "bằng nhau": chất lượng không phân biệt được ở n = 255, và phán quyết chuyển sang trục
  độ trễ/tiền/rủi ro đúng như §3.

**A11.5 Không đổi gì ở tầng số.** Ngưỡng `ALPHA`, seed, số mẫu, cách chia họ Holm, `--drop-gold`, mẫu số 255/334/237 và
nhãn trong hai ma trận **giữ nguyên**; `sha256(scripts/pairwise_matrix.py)` vẫn là
`a5296954961681b64d45690444dadc0ea5605ccf964bc9115779b141bc0e3159` *(**19/11/2026:** sha đổi thành
`c67a9ecd719175a4c86d76795e645633311de4fd212b2c01de34c56f01c7a5a7` vì addendum ADR-0033 19/11 mở thêm hai họ `recall@1`/`recall@3` vào `FAMILIES`; số và nhãn của hai ma trận
đã công bố **không** đổi)*. Đây là addendum về **cách đọc**, không phải lần đo
mới — nên nó không mở lại đăng ký trước, và cũng không được dùng để đổi nhãn của bất kỳ cặp nào đã công bố.
