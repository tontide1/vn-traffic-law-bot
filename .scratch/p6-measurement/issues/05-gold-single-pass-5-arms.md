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

- [x] Một lượt chạy cho cả A0–A3 + A3b, ghi rõ là lượt duy nhất, kèm ngày + `config_hash` + sha256
- [x] Bảng số gold đủ A0–A3 + A3b × 2 ngân sách × 2 giá trị X → Comments, cột equal-token ghi `k_arm`
- [x] Không có lần chạy thứ hai nào trên gold trong Comments/CI/script (kiểm bằng `git log` và `artifacts/`)
- [x] Giới hạn A2/A3 (chỉ đo truy hồi, không đo trả lời) đã ghi vào phần kết luận

**Blocked by:** 04

**Chạy trên:** Arch.

**Status:** done (05/11/2026 — lượt gold duy nhất, 10 lần chạy, mẫu số chung 95/130/118; bảng 1–4 và kết luận ở Comments)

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

### 05/11/2026 — Lượt gold DUY NHẤT: A0–A3 + A3b, b2, hai ngân sách, mẫu số chung 95/130/118

Máy Arch (Omarchy), GPU GTX 1660 SUPER (chỉ browser giữ ~1 GB; không workload tính toán khác). Retrieval-only: **không gọi
LLM, không tốn tiền**. Variant `b2`, Qdrant healthy, mọi arm dùng chung `provisions.jsonl`
(`sha256 ce1e0f433f75c470…d494`) và cùng mã Bản corpus `2026-10-08@bfc575b04422`.

**Một lượt duy nhất (ADR-0009):** 10 lần chạy = 5 arm × 2 ngân sách, mỗi tổ hợp **đúng một lần**, không có lần thứ hai,
không tune tham số sau khi thấy số. Tệp thô: `artifacts/p6-rq4/gold-<arm>-<n10|eq>.{json,log}` (gitignored).

**CỔNG mốc A0 — QUA, trùng từng bit** với `artifacts/p3-ablation/gold-100.json`: 5/5 metric `results.b2` bằng `==`
(`recall@5 0.6`, `recall@10 0.7`, `mrr 0.5362071846282374`, `ndcg@10 0.5487703768880687`, `max_recall 0.7`),
`questions_scored 95`, `configs.b2 = N=10 hash=da7cd78817744376`, `excluded_unretrievable` và `tiers` trùng,
**0 lệch / 475 giá trị** `per_question.b2` (95 câu × 5 khoá X=1,0). Tệp mốc chỉ có 5 khoá `@0,5` ít hơn (đo trước Bước 0);
ở A0 chúng bằng đúng khoá X=1,0. Không „sửa" mốc.

**Lệnh (mỗi arm một lượt; `DROP` = 5 cặp đăng ký trước):**

```bash
DROP="--drop-gold 55 151/2024/NĐ-CP:Điều18 --drop-gold 56 151/2024/NĐ-CP:Điều8 \
  --drop-gold 96 72/2024/TT-BCA:Điều5.Khoản3.Điểmb --drop-gold 97 151/2024/NĐ-CP:Điều12.Khoản3 \
  --drop-gold 98 151/2024/NĐ-CP:Điều25.Khoản1"
uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md \
  --artifacts <DIR> --collection <ARM> --variant b2 --k 5,10 $DROP \
  --out artifacts/p6-rq4/gold-<arm>-n10.json          # equal-token: --k <k_arm> → -eq.json
# <DIR>/<ARM>: docs/corpus/artifacts+traffic_law_chunks | artifacts/p6-a1+a1 | artifacts/p6-window/{A2,A3,A3b}+{a2,a3,a3b}
```

**Mẫu số: 95 câu / 130 gold tuple / 118 provision gold duy nhất ở CẢ 10 LƯỢT** (mọi ô của mọi bảng dưới đây).
`--drop-gold` làm đúng việc của nó: `excluded_unretrievable` thô vẫn khác nhau (A0 5 câu, A1 3, A2/A3/A3b 2) nhưng hiệu số
sau khi bỏ 5 cặp là **một** mẫu số. `dense: hạ cấp 0/95 câu, ứng viên {20: 95}` ở cả 10 lượt ⇒ dense chạy thật, không
lượt nào rơi về BM25. `config_hash`: `da7cd78817744376` (N=10), `7c2aadea4b3dd796` (A0 k=12), `5ac4e24efcea96d7` (A1 k=7),
`c70527e136a0be95` (A2/A3/A3b k=5).

#### Bảng 1 — N = 10, X = 1,0 (mẫu số 95/130/118)

| Arm | R@5 | ΔR@5 [CI 95%] | R@10 | ΔR@10 [CI 95%] | p | MRR | nDCG@10 |
|---|---:|---|---:|---|---:|---:|---:|
| A0 | 0,6000 | mốc | 0,7000 | mốc | — | 0,5362 | 0,5488 |
| A1 | 0,6351 | +0,0351 [−0,0298, +0,1053] | 0,7333 | +0,0333 [−0,0281, +0,0965] | 0,320 | 0,5221 | 0,5568 |
| A2 | 0,6754 | **+0,0754** [+0,0070, +0,1474] | 0,7509 | +0,0509 [−0,0316, +0,1298] | 0,252 | 0,5726 | 0,6080 |
| A3 | 0,7105 | **+0,1105** [+0,0368, +0,1842] | 0,7632 | +0,0632 [−0,0246, +0,1421] | 0,158 | 0,5842 | 0,6156 |
| A3b | 0,6491 | +0,0491 [−0,0211, +0,1158] | 0,7368 | +0,0368 [−0,0456, +0,1175] | 0,430 | 0,5576 | 0,5784 |

MRR: A3 +0,0480 [−0,0388, +0,1372]; nDCG@10: A3 +0,0668 [−0,0137, +0,1454] (cả hai CI chứa 0).

#### Bảng 2 — N = 10, X = 0,5 (cùng mẫu số)

| Arm | R@5 | ΔR@5 [CI 95%] | R@10 | ΔR@10 [CI 95%] | p | MRR | nDCG@10 |
|---|---:|---|---:|---|---:|---:|---:|
| A0 | 0,6000 | mốc | 0,7000 | mốc | — | 0,5362 | 0,5488 |
| A1 | 0,6351 | +0,0351 [−0,0298, +0,1053] | 0,7333 | +0,0333 [−0,0281, +0,0965] | 0,320 | 0,5221 | 0,5568 |
| A2 | 0,6789 | **+0,0789** [+0,0088, +0,1491] | 0,7649 | +0,0649 [−0,0140, +0,1404] | 0,118 | 0,5741 | 0,6144 |
| A3 | 0,7263 | **+0,1263** [+0,0509, +0,2053] | 0,7772 | +0,0772 [−0,0000, +0,1526] | 0,050 | 0,5948 | 0,6320 |
| A3b | 0,6754 | **+0,0754** [+0,0035, +0,1474] | 0,7614 | +0,0614 [−0,0193, +0,1386] | 0,120 | 0,5942 | 0,6162 |

nDCG@10 ở X = 0,5 (giá trị tuyệt đối, Δ so A0 kèm CI 95%): A2 0,6144 = +0,0656 [−0,0018, +0,1324] p = 0,056;
A3 0,6320 = **+0,0832** [+0,0051, +0,1613] p = 0,030; A3b 0,6162 = +0,0674 [−0,0047, +0,1407] p = 0,064. Ô của A3 từng
bị ghi lẫn Δ vào cột giá trị (QA bắt 05/11/2026), nay đã tách; CI của A2/A3b do SA tính lại bằng `paired_bootstrap`.

#### Bảng 3 — equal-token ~2.000, X = 1,0 (metric là **Recall@k_arm**, không phải Recall@10)

| Arm | k_arm | R@k_arm | ΔR@k_arm [CI 95%] | p | MRR | nDCG@10 |
|---|---:|---:|---|---:|---:|---:|
| A0 | 12 | 0,7246 | mốc | — | 0,5372 | 0,5488 |
| A1 | 7 | 0,7070 | −0,0175 [−0,0807, +0,0421] | 0,620 | 0,5183 | 0,5477 |
| A2 | 5 | 0,6754 | −0,0491 [−0,1228, +0,0211] | 0,154 | 0,5635 | 0,5815 |
| A3 | 5 | 0,7105 | −0,0140 [−0,0930, +0,0632] | 0,786 | 0,5777 | 0,5973 |
| A3b | 5 | 0,6491 | **−0,0754** [−0,1526, −0,0053] | 0,030 | 0,5475 | 0,5466 |

#### Bảng 4 — equal-token ~2.000, X = 0,5 (cùng k_arm)

| Arm | k_arm | R@k_arm | ΔR@k_arm [CI 95%] | p | MRR | nDCG@10 |
|---|---:|---:|---|---:|---:|---:|
| A0 | 12 | 0,7246 | mốc | — | 0,5372 | 0,5488 |
| A1 | 7 | 0,7070 | −0,0175 [−0,0807, +0,0421] | 0,620 | 0,5183 | 0,5477 |
| A2 | 5 | 0,6789 | −0,0456 [−0,1175, +0,0246] | 0,180 | 0,5635 | 0,5844 |
| A3 | 5 | 0,7263 | +0,0018 [−0,0737, +0,0719] | 0,930 | 0,5882 | 0,6138 |
| A3b | 5 | 0,6754 | −0,0491 [−0,1246, +0,0246] | 0,198 | 0,5826 | 0,5846 |

(ΔMRR/ΔnDCG của A2/A3 ở Bảng 3–4: A3 MRR +0,0406 [−0,0433, +0,1303], nDCG +0,0485 [−0,0312, +0,1309]; A2 MRR +0,0263,
nDCG +0,0327 — đều chứa 0.)

**Áp cổng ADR-0019 lên gold — CHỈ ĐỂ BÁO CÁO, không dùng để đổi quyết định** (quyết định đổi mặc định đã chốt trên dev,
ticket 04): điều kiện „cận dưới CI 95% của ΔRecall@10 > 0" **KHÔNG đạt** với A3 trên gold ở N = 10
(cận dưới **−0,0246**; trên dev là +0,1039) ⇒ nếu chỉ có gold thì A3 **không** qua cổng. Điều kiện `money_kept` vẫn đạt
(A3 607/607 = baseline, ticket 04). **Không chọn lại tham số, không chạy lại lượt hai.**

**Gold khác dev ở đâu (ghi rõ, không hoà giải bằng cách đổi số):**

- **Chiều thì giống, độ chắc thì khác.** Dev (255 câu): A3 ΔR@10 = +0,1549, cận dưới +0,1039 ⇒ có. Gold (95 câu):
  +0,0632, cận dưới −0,0246 ⇒ chưa kết luận được. 95 câu ⇒ CI rộng gấp ~2,4 lần; gold **không phủ định** kết quả dev,
  nó **không đủ lực** để xác nhận. Ở **Recall@5** thì gold xác nhận: A3 +0,1105 [+0,0368, +0,1842] và A2
  +0,0754 [+0,0070, +0,1474] ở X = 1,0; ở X = 0,5 thêm A3b +0,0754 [+0,0035, +0,1474].
- **A2 trên gold tốt hơn A0 ở R@5/R@10** (dev thì A2 ≈ hoặc dưới A0). A2 vẫn **không bao giờ là mặc định** (ADR-0012,
  ADR-0021: thiếu địa chỉ pháp lý) và `money_kept` của A2 giảm (603/607) ⇒ số này không mở lại cửa cho A2.
- **Equal-token: mọi arm ≈ A0, A3 hoà tuyệt đối ở X = 0,5** (+0,0018, p = 0,930) và nhúc nhích âm ở X = 1,0 (−0,0140,
  p = 0,786) ⇒ trên gold, ở cùng ~2.000 token, chunking thô **không** hơn cây provision, đúng như bảng dev. Lợi thế của A3
  chỉ xuất hiện ở ngân sách **N = 10 chunk** — nơi mỗi chunk của A3 mang 585 token so 164 token của A0.
- **A3b là arm duy nhất thua rõ ở equal-token** (−0,0754 [−0,1526, −0,0053] ở X = 1,0). Nhắc lại giới hạn của arm:
  A3b chỉ phủ tối đa **0,613** ở `236/2026/NĐ-CP:Điều6` nên **không thể trúng** gold đó ở X = 1,0 (trúng ở X = 0,5) —
  giới hạn của arm, không phải lỗi retriever; và A3b vẫn không phải arm thứ năm.

**Kết luận giới hạn phạm vi (ticket yêu cầu ghi):** đây là **truy hồi**, không phải trả lời. Nếu một arm thắng thì kết luận
là **„chunking thô không mất Recall"** — **không** phải „nên đổi sang chunking thô": sản phẩm vẫn cần địa chỉ provision để
trích dẫn và hiện nguyên văn trong panel (ADR-0012, ADR-0021).

**Chưa kiểm / còn nợ:** không có lần chạy gold thứ hai nào (kiểm bằng `artifacts/p6-rq4/gold-*.json` — 10 tệp, mỗi tổ hợp
arm×ngân sách một tệp; `.log` tương ứng); chưa đo `money_kept` riêng trên gold (điều kiện đó tính trên artifact, đã có ở
ticket 04); chưa phân tích theo tầng (`tiers` có trong JSON, cắt số theo tầng chưa làm).
