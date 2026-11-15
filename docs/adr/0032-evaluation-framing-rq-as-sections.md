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

- Δ chất lượng **ngoài nhiễu** (CI95 không chứa 0 **sau hiệu chỉnh bội**) ⇒ phán quyết theo chất lượng.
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
