# 18: Đo ablation theo ADR-0019 và chốt cấu hình mặc định

**What to build:** Chạy bảng ablation RQ1/RQ2 trên **dev set** ở **cùng N chunk** cho mọi biến thể, rồi chốt cấu hình mặc định của sản phẩm theo quy tắc đã đăng ký (ADR-0019). Gồm:

1. **Đăng ký trước:** quy tắc bật (ADR-0019, ba điều kiện), lưới tune S2 (m ∈ {1, 2, 3} × e ∈ {2, 3, 5}) và tầng câu hỏi mà mỗi bước nhắm tới (S1: câu nêu địa chỉ; S2: L3; S3b: 0-hit) **đã nằm trong ADR-0019 và spec**. Mốc đăng ký trước là **commit chứa ADR-0018, ADR-0019 và spec** (kiến trúc sư commit bằng pathspec, HANDOFF §8, không agent nào commit); commit này phải có **trước** khi chạy bất kỳ phép đo hybrid nào của ticket 12, 15, 16, vì ADR-0019 đòi đăng ký trước khi có số hybrid của các bước. Ticket này chỉ bổ sung danh sách Biến thể có tên (tên, bước, tham số, trần các bước, N, hạn mức Câu hỏi con) thành một tài liệu riêng, **không được định hình bởi số đo từ ticket 12, 15, 16**; agent soạn rồi **dừng** để kiến trúc sư commit trước khi chạy đo.
2. **Đo:** bảng B0, B1, B2, R1 (R2 khi có trọng số, chưa có thì ghi "chưa đo"), S1, S2, S3a, S3b theo từng tầng dev set, mỗi hàng kèm khoảng tin cậy 95% của hiệu so với bước liền trước (paired bootstrap), độ trễ p50/p95 và chi phí; hàng R1 lấy số đo của ticket 12.
3. **Tune** lưới nhỏ trên dev set (không dùng gold, ADR-0009), chọn **một** cấu hình cho mỗi bước.
4. **Chốt mặc định:** bước nào qua quy tắc thì bật; kết quả âm vẫn nằm trong bảng và được báo cáo; S2 đóng băng thành kết quả âm của RQ1 nếu ở hybrid không tăng có ý nghĩa ở L3; S3a bật theo test tất định của ticket 14 (ADR-0019).

**Không chạy gold chính thức** (gold còn nháp chờ chủ dự án duyệt): ghi cấu hình đã chọn để chạy gold **một lần** sau khi duyệt.

**Đọc trước:** [spec](../spec.md) (toàn bộ; đặc biệt Ngân sách bằng chứng, S2, S3b, Further Notes), ADR-0009, ADR-0018, ADR-0019, PLAN.md (bảng ablation, thứ tự cắt), HANDOFF §4 và §8.

**Chạy trên:** Arch (dense, rerank, đo hybrid). Tài liệu đăng ký viết được ở bất cứ máy nào.

**Blocked by:** 05 (Tầng dev set câu ghép), 06 (Tầng dev set LLM), 09 (Dense và RRF), 12 (Rerank), 13 (Tra theo địa chỉ mức chunk), 14 (Hiệu lực S3a), 15 (Mở rộng tham chiếu S2), 16 (Chuẩn hoá truy vấn), 17 (Câu hỏi con). Nếu 15 hoặc 16 bị cắt theo thứ tự cắt của PLAN thì bỏ khỏi danh sách này và ghi hàng tương ứng là "chưa đo".

**Status:** done (15/10/2026 — pha B đo trên Arch, `main` = `010514c`; **chờ kiến trúc sư kiểm chứng độc lập**)

- [x] Hash commit mốc đăng ký trước (chứa ADR-0018, ADR-0019 và spec) và hash commit của danh sách Biến thể có tên được ghi trong `## Comments`; cả hai **có trước** lần chạy đo đầu tiên của ticket này, và quy tắc, lưới, tầng nhắm tới không đổi sau khi thấy số.
- [x] Bảng ablation trên dev set ở cùng N cho mọi hàng khả dụng, **theo tầng** (L1, L2, L3, llm, llm-addr, câu ghép, đời thường/0-hit), mỗi hàng có mã Bản corpus, tên Biến thể, mã băm cấu hình, khoảng tin cậy 95%, độ trễ p50/p95 và chi phí.
- [x] Hàng R1 dùng số đo của ticket 12 (đơn vị mới, text chunk, pool đúng; không đo lại khi cấu hình và Bản corpus không đổi), chỉ bổ sung các tầng mới của ticket 05 và 06 bằng cùng cấu hình; so với kết quả "làm hại" cũ.
- [x] Mỗi bước có kết luận theo đúng ba điều kiện ADR-0019, kèm số liệu: bật hoặc tắt; kết quả âm được giữ trong bảng.
- [x] Cấu hình mặc định của sản phẩm là Biến thể gồm đúng các bước đã qua quy tắc; test kiểm cấu hình mặc định không bật bước nào chưa qua (đăng ký liệt kê các bước đã qua).
- [x] Giới hạn ghi rõ trong báo cáo: S3b không lọc theo nhãn cấu trúc; cỡ mẫu từng tầng (S1 13 câu gold nháp, 0-hit, tầng mới của ticket 05 và 06) và việc không nới quy tắc; S2 đo ở dense lần đầu; gold chưa chạy.
- [x] Cấu hình đã chọn và lệnh chạy gold một lần được ghi để dùng khi chủ dự án duyệt gold.
- [x] Mọi bảng tái lập được từ Bản corpus, cấu hình và bộ câu hỏi; lệnh chạy ghi trong `## Comments`.

## Comments

- **14/10/2026 — cấu hình mặc định đã được chủ dự án chốt: xem ADR-0020** (`docs/adr/0020-default-config-and-gpu-profile.md`). Mặc định sản phẩm là `b2s1s3a` (hybrid + S1 + S3a, không rerank); rerank R1 là tuỳ chọn của profile `gpu` (`r1s3a`). Vì vậy ticket 18 **chỉ còn xác nhận số + bảng ablation**, không còn phải chốt mặc định; S1 vẫn phải qua quy tắc ADR-0019 trên tầng câu nêu địa chỉ, nếu không thì quyết định mặc định được mở lại.

### 15/10/2026 — pha B: bảng ablation + lưới tune S2 (Arch)

**Điều kiện đo:** Arch, GTX 1660 SUPER, Qdrant `traffic_law_chunks` (3.190 điểm), Bản corpus
`2026-10-08@bfc575b04422`, máy rảnh (load ~1,9 = chính lượt đo). Chạy trên `main` = `010514c`
cộng harness mở rộng `--out` (`per_question` + `tiers` + `latency_ms`) và hai cờ lưới S2
(`--s2-seeds`, `--cap-s2`). **Không chạy gold** (ADR-0009).

**Mốc đăng ký trước:** commit `05424f477323d7f7df897739246351d5be0f91bb` (ADR-0018 + ADR-0019 +
spec); tài liệu danh sách Biến thể có tên: `d465f6d` (hash ghi ở `d95e877`).

**Dev set** — hợp **6 tệp rời nhau** = **256 dòng**, đã kiểm không câu nào trùng text giữa các tệp:
`devset-v1` 89 + `colloquial` 36 + `compound` 40 + `llm` 38 + `llm-addr` 14 + `llm-ref` 39.
1 câu bị loại khỏi mẫu số (gold không thể trúng, ADR-0013 addendum): `devset-v1-llm-addr:4` →
`151/2024/NĐ-CP:Điều25.Khoản1` ⇒ **255 câu tính điểm**.
“127 câu hợp nhất” của ticket 12 = `devset-v1` + `devset-v1-llm`; **tầng mới của ticket 05/06**
= 129 câu (`colloquial` + `compound` + `llm-addr` + `llm-ref`, 128 tính điểm).

**Lệnh chạy** (tái lập): `bash artifacts/p3-ablation/chay.sh` → JSON thô ở
`artifacts/p3-ablation/*.json` (19 tệp); dựng bảng: `uv run python artifacts/p3-ablation/phan-tich.py`.
Kiểm chéo tự động: điểm lưới **(m=2, e=3)** trùng khít lượt bảng chính trên 58 câu chung, cùng mã băm
`7875509fad7bf40b`.

#### Kết luận từng bước theo ADR-0019 (điều kiện 1 ở tầng nhắm tới, điều kiện 2 toàn dev set)

| Bước | Biến thể | Tầng nhắm tới (n) | ΔR@5 [CI95] p | ΔMRR [CI95] p | Kết luận |
|---|---|---|---|---|---|
| S1 | `b2s1` | `L1`+`L1/llm-addr` (45) | +0,7778 [+0,6667;+0,8889] p=.000 | +0,8175 [+0,7176;+0,9131] p=.000 | **QUA** (đk2: +0,2647 / +0,3214) ⇒ bật |
| S2 | `b2s1s2` (m=2,e=3) | lớp `L3` (58) | +0,0517 [−0,0086;+0,1207] p=.148 | **−0,2367** [−0,3273;−0,1482] p=.000 | **KHÔNG qua** ⇒ tắt, đóng băng thành **kết quả âm RQ1** |
| S3b | `b2s3b` | `L2/colloquial` (36) | +0,0000 [−0,1111;+0,1111] p=1,000 | +0,0856 [−0,0264;+0,1963] p=.110 | **KHÔNG qua** ⇒ tắt |
| R1 | `b2r1` | tầng mới (128) | +0,0625 [+0,0156;+0,1133] p=.008 | +0,0938 [+0,0426;+0,1445] p=.000 | **QUA** chất lượng; vẫn **không** là mặc định vì độ trễ (ADR-0020) |
| R2 | `b2r2` | tầng mới (128) | +0,0156 [−0,0469;+0,0742] p=.648 | +0,0356 [−0,0198;+0,0916] p=.248 | **KHÔNG qua** ⇒ tắt |
| S3a | `b2s3a` | — | — | — | **Bật** theo test tất định (ticket P3-14), không xét Recall |

Hàng R1 cho dev hợp nhất vẫn dùng số ticket 12 (127 câu: R@5 **+.1181** [+.0551,+.1811] p=.000;
MRR +.0736 p=.004); bảng trên là **phần bổ sung tầng mới**, đúng theo mục 5 của tài liệu đăng ký trước.

**Lưới tune S2 (9 điểm, lớp L3, 58 câu)** — không điểm nào qua: ΔR@5 tốt nhất +0,0517 (m=2 e=3
và m=3 e=3) đều có CI95 chứa 0 (p=.148); **MRR âm có ý nghĩa ở cả 9 điểm** (−0,155 đến −0,330,
p=.000). S2 là bước **thay chỗ** ứng viên điểm thấp nên đẩy chunk đúng xuống hạng — đúng dự liệu
“nếu ở hybrid không tăng có ý nghĩa ở L3 thì S2 đóng băng thành kết quả âm” (mục 6). Cấu hình S2
giữ nguyên mặc định đã đăng ký (m=2, e=3) và **tắt trong sản phẩm**.

**Mặc định sản phẩm (ADR-0020) được xác nhận, không phải mở lại:** S1 **qua** quy tắc trên tầng
câu nêu địa chỉ (bảng trên), S3a bật theo test tất định, và `b2s1s3a` không chứa bước nào chưa qua
(`tests/test_retriever.py::test_cau_hinh_mac_dinh_chi_bat_buoc_da_dang_ky` — 4 test nhóm này xanh).

**Độ trễ p50/p95 (ms, tổng `ms` các bước trong vết; gồm câu đầu có nạp model)** trên 255 câu — tính lại 08/11/2026 bằng
phân vị nội suy tuyến tính trên `latency_ms` của từng lượt:
`b0` 41/95 · `b1` 101/220 · `b2` 127/250 · `b2s1` 133/313 · `b2s1s2` 153/370 · `b2s3a` 135/261.
Rerank trên tầng mới (**128 câu**, không phải 255): `b2r1` **12.823/25.734**, `b2r2` 12.229/23.560 — chậm hơn con số
8,9 s/câu của ticket 12 (đo trên `devset-v1`; câu ghép/llm-ref dài hơn). **Chi phí: 0** — tầng truy hồi không gọi
LLM, chỉ model cục bộ + GPU.

**Giới hạn:** (1) S1 đo trên 45 câu, R1/R2 trên 128 câu, S3b trên 36 câu — cỡ mẫu nhỏ, quy tắc
ADR-0019 **không được nới** cho vừa số; (2) S2 đo ở dense lần đầu và cả 9 điểm đều âm ở MRR; (3) S3b
không lọc theo nhãn cấu trúc (ADR-0004 addendum) và bảng chuẩn hoá đã duyệt 10 dòng + 1 dòng `loại`;
(4) câu đầu mỗi biến thể mang độ trễ nạp model, đã gộp vào p95; (5) **gold chưa chạy** — số dưới đây
là số **dev set**, không phải số báo cáo.

**Lệnh chạy gold một lần** (ghi để dùng sau, KHÔNG chạy ở đây):

```bash
uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md \
  --variant b0,b1,b2,b2r1,b2r2,b2s1,b2s1s2,b2s3a,b2s3b --k 5,10 --bootstrap 1000 \
  --baseline b2 --r2-weights artifacts/reranker/checkpoint-4500 \
  --out artifacts/p3-ablation/gold-100.json
```

**Mã băm cấu hình** (N=10, Bản corpus `2026-10-08@bfc575b04422`): `b0` `7f12a6c67f66e665` · `b1`
`47ea41d06b3e06ea` · `b2` `da7cd78817744376` · `b2s1` `29a849f0636ab4dd` · `b2s1s2` `7875509fad7bf40b` ·
`b2s3a` `18d65e19fb86a606` · `b2s3b` `eaa9b7577329616f` · `b2r1` `8ce2df7b5d3ed317` · `b2r2`
`7416d353915ee480` (bảng đầy đủ: `artifacts/p3-ablation/bang.md`, mục cuối).

## Comments — 01/11/2026: gold truy hồi ĐÃ CHẠY (RQ1/RQ2)

Chạy đúng lệnh đăng ký ở trên, **thêm một hàng** `b2s1s3a` — hàng này chưa từng có ở dev lẫn trong lệnh
đăng ký, mà nó chính là cấu hình đang ship và là cấu hình đã sinh Bằng chứng cho lượt gold của RQ3, nên
thiếu nó thì bảng RQ1 không nối được với RQ3. Hàng bổ sung được khai báo **trước** khi chạy, không tune
trên gold. Bản corpus `2026-10-08@bfc575b04422`, `--r2-weights artifacts/reranker/checkpoint-4500`,
`--bootstrap 1000`, k=5,10, `--baseline b2`. Gold-100: **95 câu tính điểm** (5 gold bị loại vì không
chunk nào cùng nhánh — ADR-0013 addendum 12/10). Chi phí **0** (không gọi LLM); 44 phút, trong đó hai
hàng rerank chiếm 43 phút (p50 10,3–10,5 s/câu). Raw (local, `/artifacts/` không commit):
`artifacts/p3-ablation/gold-100.json`; bảng dev (20 tệp, có hàng mới): `artifacts/p3-ablation/bang.md`.

| hàng | biến thể | R@5 | R@10 | MRR | nDCG@10 | câu 0-hit | p50/p95 ms | ΔR@5 so `b2` (CI95, p) | ΔMRR so `b2` (p) |
|---|---|---|---|---|---|---|---|---|---|
| B0 | `b0` | 0.4544 | 0.5614 | 0.3806 | 0.3978 | 35/95 | 27/36 | −0.1456 [−0.2246,−0.0702] p=0.000 | −0.1556 p=0.000 |
| B1 | `b1` | 0.6298 | 0.7000 | 0.5338 | 0.5464 | 21/95 | 86/90 | **+0.0298 [−0.0386,+0.0965] p=0.370** | −0.0024 p=0.902 |
| B2 | `b2` | 0.6000 | 0.7000 | 0.5362 | 0.5488 | 21/95 | 116/127 | — | — |
| R1 | `b2r1` | 0.6000 | 0.7158 | 0.5616 | 0.5737 | 21/95 | 10 538/12 300 | **−0.0000 [−0.0667,+0.0667] p=0.952** | +0.0254 p=0.432 |
| R2 | `b2r2` | 0.5789 | 0.6825 | 0.4506 | 0.4871 | 23/95 | 10 291/12 049 | −0.0211 [−0.1000,+0.0561] p=0.596 | −0.0856 p=0.044 |
| S1 | `b2s1` | 0.7158 | 0.8053 | 0.6587 | 0.6674 | 11/95 | 115/138 | +0.1158 [+0.0526,+0.1895] p=0.000 | +0.1225 p=0.000 |
| S2 | `b2s1s2` | 0.6298 | 0.8140 | 0.3814 | 0.4762 | 9/95 | 129/189 | +0.0298 [−0.0632,+0.1298] p=0.512 | −0.1548 p=0.000 |
| S3a | `b2s3a` | 0.5456 | 0.6947 | 0.3155 | 0.3925 | 20/95 | 126/136 | −0.0544 [−0.1211,+0.0088] p=0.096 | −0.2207 p=0.000 |
| S3b | `b2s3b` | 0.6211 | 0.7105 | 0.5924 | 0.5863 | 20/95 | 116/127 | +0.0211 [+0.0000,+0.0474] p=0.124 | +0.0562 p=0.000 |
| S1+S3a | `b2s1s3a` | 0.6509 | 0.8000 | 0.3797 | 0.4669 | 10/95 | 128/150 | +0.0509 [−0.0421,+0.1456] p=0.296 | −0.1565 p=0.004 |

Tầng mà mỗi bước nhắm tới (điều kiện 1 của ADR-0019) — gold, cùng luật trúng:

| tầng | n | biến thể | R@5 | R@10 | MRR | so bước liền trước (CI95, p) |
|---|---|---|---|---|---|---|
| `S1/*` (câu nêu địa chỉ) | 12 | `b2s1` | **1.0000** | **1.0000** | **1.0000** | R@5 +0.8333 [+0.5833,+1.0000] p=0.000 · MRR +0.8866 [+0.7014,+1.0000] p=0.000 |
| `L3/*` | 30 | `b2s1` → `b2s1s2` | 0.4000 → 0.3611 | 0.5500 → 0.5778 | 0.4845 → 0.2845 | R@5 −0.0389 [−0.1222,+0.0444] p=0.402 · MRR −0.2000 [−0.3300,−0.0778] **p=0.002** |
| `L3/*` | 30 | `b2s1s3a` (cấu hình đang ship) | 0.2611 | **0.5333** | 0.3103 | trần truy hồi của tầng L3: R@10 0.5333 vs cite R đo được 0.483 (`.scratch/p4-answer-product/gold-100/RESULTS.md` §7.3) · `b2` 0.5500, `b2r1` 0.5667 trên cùng tầng |
| `L2/*` | 18 | `b2` → `b2s3b` | 0.8889 → 0.8889 | 0.8889 → 0.8889 | 0.7500 → 0.7778 | R@5 +0.0000 p=1.000 · MRR +0.0278 [0.0000,+0.0833] p=0.729 |

### Bốn điều gold nói khác dev

1. **R1 không tái lập.** Dev (tầng mới 128 câu): R@5 +0.0625 p=0.008, MRR +0.0938 p=0.000 ⇒ qua ADR-0019.
   Gold: R@5 −0.0000 [−0.0667,+0.0667], R@10 +0.0158, MRR +0.0254 — **cả ba CI chứa 0**; tầng `L3/*`
   +0.0333 p=0.605. R1 vẫn không phải mặc định (ADR-0020, lý do độ trễ) nên không quyết định nào đổi,
   nhưng câu chữ RQ2 phải là "tăng trên dev, **không tái lập trên gold ở n=95**", không phải "rerank tăng X".
2. **Dense một mình ≈ hybrid.** `b1` − `b2` = +0.0298 p=0.370 (dev: −0.1098 p=0.000). Trên gold, RRF
   không thêm gì khi một nhánh đã chiếm ưu thế; `b0` BM25 vẫn kém rõ rệt (p=0.000).
3. **S1 tái lập rất mạnh và đúng tầng nó nhắm**: 12 câu nêu địa chỉ, R@5 **+83,3 điểm**, MRR **+0.887**,
   p=0.000. Điều kiện 1 và 2 của ADR-0019 qua trên gold (dev đã qua trước đó).
4. **S3a ăn lại phần lớn thứ hạng mà S1 vừa giành.** Trên cùng 12 câu địa chỉ, `b2s1s3a` − `b2s1`:
   R@5 +0.0000 nhưng **MRR −0.4750 [−0.6639,−0.2750] p=0.000**. Trên toàn bộ: R@5 −0.0649
   [−0.1263,−0.0088] p=0.027, R@10 −0.0053 p=0.737, MRR −0.2790 [−0.3554,−0.2074] p=0.000 — cùng dấu
   và cùng độ lớn với dev (−0.0627 / −0.1978). Hai lần đo độc lập ⇒ đây là kết quả đo, không phải ghi chú.

### Cách đọc

ADR-0019 xét cổng ship trên **dev**; gold chỉ để báo cáo ⇒ **không verdict nào đổi** (S2, S3b vẫn tắt; S1
vẫn bật; S3a vẫn bật theo test tất định vì đúng đắn). Cái phải sửa là **câu chữ trong báo cáo**: mọi câu
"tăng X điểm" của RQ1/RQ2 nay phải kèm số gold, và câu nào gold không tái lập thì ghi rõ là không tái lập.
Cỡ mẫu gold 95 câu (30 câu L3, 12 câu địa chỉ) ⇒ "không tái lập" là mô tả đúng; "rerank vô dụng" là kết
luận quá tay.

### 07/11/2026 — Đăng ký trước: đo lại S3b sau dòng "nón bảo hiểm" (chưa chạy)

Chủ dự án chốt nội dung mục này 07/11/2026. **Chưa chạy**: không số nào của lượt đo lại đã được nhìn trước khi ghi mục này.

**Lý do.** `docs/corpus/query_normalization.toml:97-104` có dòng mới `nón bảo hiểm → mũ bảo hiểm` (`status = "đã duyệt"`,
chủ dự án duyệt 06/11/2026) ⇒ mọi số `b2s3b` đo **trước** 06/11/2026 **không** có hiệu lực dòng này. Số dòng đã duyệt
10 → **11** (`load_query_normalization` chỉ trả dòng `đã duyệt`: `retriever.py:760-778`).

**Đo.** Hàng `b2s3b` trên **dev 255 câu** và **gold 95 câu**, `--baseline b2` để có Δ, cùng Bản corpus
`2026-10-08@bfc575b04422`; đúng hai lệnh của bảng RQ1 ở trên:

- dev: `uv run python scripts/eval_retrieval.py --gold "$G6" --variant b2,b2s3b --k 5,10 --bootstrap 1000 --baseline b2
  --out artifacts/p3-ablation/norerank-b2s3b-lai.json` (`G6` = 6 tệp như mục A của `chay.sh`; lệnh cũ **không** có
  `--r2-weights` nên lượt này cũng không).
- gold: lệnh "Lệnh chạy gold một lần" ở trên, **thu** còn `--variant b2,b2s3b` + `--r2-weights artifacts/reranker/checkpoint-4500`
  (`--bootstrap 1000 --baseline b2`), `--out artifacts/p3-ablation/gold-b2s3b-lai.json`.
- Đưa **cả `b2`** vào `--variant`: `eval_retrieval.py:617-623` cảnh báo "không in được Δ" khi baseline không nằm trong lượt
  chạy ⇒ để hai hàng trong **cùng một lượt**, cùng điều kiện máy, Δ mới so được ngay.

**Mã băm KHÔNG đổi — đây là chỗ dễ đọc sai.** `config_hash` chỉ băm **field của `VariantConfig`**
(`retriever.py:203-211`), mà bảng chuẩn hoá vào bước qua **đường dẫn** `s3b_table` (`""` = bảng thật,
`retriever.py:188-190`; đọc ở `retriever.py:829`); **nội dung tệp không vào băm**. Kiểm bằng máy hôm nay:
`b2` → `da7cd78817744376`, `b2s3b` → `eaa9b7577329616f`, **y hệt** hai mã ghi ở mục "Mã băm cấu hình" phía trên, dù dòng mới
đã có hiệu lực. ⇒ Phải ghi provenance bằng hai dấu khác, không bằng hash:
`sha256(docs/corpus/query_normalization.toml)` lúc đăng ký = `c00f4728d043554ef6fc2ffbe1efe9fe429fbab68bcd9d137dd3fbd6fee19edc`
và `steps.s3b.approved_rows` trong `--out` (lượt cũ 10 → lượt này **11**).

**Số cũ để so, ghi nguyên để không trộn lượt** (đo trước 06/11/2026, **không** có hiệu lực dòng "nón bảo hiểm"):

| hàng | bộ câu | R@5 | R@10 | MRR | nDCG@10 | nguồn |
|---|---|---|---|---|---|---|
| `b2s3b` | dev 255 | 0,3745 | 0,4667 | 0,3297 | 0,3511 | `artifacts/p3-ablation/bang.md:22` |
| `b2s3b` | gold 95 | 0,6211 | 0,7105 | 0,5924 | 0,5863 | bảng RQ1 ở trên |

Tầng bị ảnh hưởng trực tiếp: `L2/colloquial` 36 câu (R@5 0,6111, `bang.md:90`) — câu "nón bảo hiểm" trong dev thuộc tầng này;
và `L2/*` trên gold (R@5 0,8889, bảng tầng của mục gold). Hai tầng này báo **riêng** trong kết quả.

**Tiêu chí xong.** Bảng hàng `b2s3b` mới (dev + gold) + Δ so `b2` có CI 95 % và p; nêu rõ chênh so số cũ là do bảng chuẩn hoá
(kèm hai dấu provenance ở trên), **không** trộn hai lượt trong một bảng. Không đổi mục tiêu/ngưỡng sau khi thấy số; kết quả
âm vẫn là kết quả (S3b vẫn tắt trong mặc định `b2s1s3a`, ADR-0020) — lượt này **không** mở lại quyết định mặc định.

**Điều kiện chạy.** Qdrant `healthz` 200 **và** `dense candidates > 0` (không hạ cấp im lặng; hạ cấp thì bỏ lượt, chạy lại);
worktree `uv sync --all-extras`; máy rảnh, **không** chạy song song job GPU khác. Chi phí **$0** (không gọi LLM, chỉ model
cục bộ + GPU).

### 07/11/2026 — Kết quả: `b2s3b` sau dòng "nón bảo hiểm"

Chạy đúng hai lệnh đã đăng ký ở mục trên (`18-…:161`), Arch 07/11/2026, Qdrant `healthz` 200, Bản corpus
`2026-10-08@bfc575b04422`, `--k 5,10 --bootstrap 1000 --baseline b2`; dev 256 dòng/255 câu tính điểm (`G6`), gold 100/95.
`dense: hạ cấp 0/255` (dev) và `0/95` (gold) — không hạ cấp im lặng. Chi phí **$0**. Thời gian: dev 1 ph 38 s, gold 38 s.
`--out`: `artifacts/p3-ablation/norerank-b2s3b-lai.json`, `artifacts/p3-ablation/gold-b2s3b-lai.json` (gitignored).

**Kết quả — giống hệt số cũ, và đây là điều phải đọc đúng.**

| hàng | bộ câu | R@5 | R@10 | MRR | nDCG@10 | p50/p95 ms |
|---|---|---:|---:|---:|---:|---|
| `b2` | dev 255 | 0,3725 | 0,4667 | 0,3149 | 0,3402 | — |
| `b2s3b` | dev 255 | **0,3745** | **0,4667** | **0,3297** | **0,3511** | 135 / 263 |
| `b2` | gold 95 | 0,6000 | 0,7000 | 0,5362 | 0,5488 | — |
| `b2s3b` | gold 95 | **0,6211** | **0,7105** | **0,5924** | **0,5863** | 117 / 131 |

Δ so `b2` trong **cùng lượt chạy** (paired bootstrap, 1000 lần):

| bộ câu | ΔR@5 [CI95] p | ΔR@10 [CI95] p | ΔMRR [CI95] p | ΔnDCG@10 [CI95] p |
|---|---|---|---|---|
| dev 255 | +0,0020 [−0,0137; +0,0196] p=0,930 | +0,0000 [−0,0157; +0,0157] p=1,000 | +0,0148 [−0,0009; +0,0316] p=0,060 | +0,0110 [−0,0024; +0,0250] p=0,102 |
| gold 95 | **+0,0211 [+0,0000; +0,0474] p=0,124** | +0,0105 [−0,0105; +0,0368] p=0,516 | **+0,0562 [+0,0209; +0,0933] p=0,000** | **+0,0375 [+0,0146; +0,0620] p=0,000** |

**Vì sao trùng khít số cũ: dòng mới không chạm câu nào của hai bộ này.** Kiểm bằng máy:

```
$ grep -ril "nón bảo hiểm" docs/gold/
(không có kết quả)
$ grep -ric "nón" docs/gold/*.jsonl docs/gold/gold-100.md | grep -v ":0"
(không có kết quả)
```

⇒ 256 dòng dev và 100 dòng gold **không câu nào** chứa `nón bảo hiểm`, nên bảng chuẩn hoá thêm một dòng *không đổi chuỗi
truy vấn của bất kỳ câu nào*, và phép đo lại là **xác nhận no-op**: số **phải** giống lượt cũ, không phải "dòng mới vô dụng".
Câu dev dùng từ "mũ bảo hiểm" (gold `168/2024/NĐ-CP:Điều7.Khoản2.Điểmh`) vẫn ở hạng 6 như ghi chú 16/10 — dòng chuẩn hoá chỉ
có tác dụng khi người dùng gõ **"nón"**.

**Hai chỗ đăng ký lệch thực tế (ghi thẳng, không lặng lẽ bỏ).**

1. **`steps.s3b.approved_rows` không có trong `--out`.** Đăng ký đòi ghi khoá này từ tệp kết quả, nhưng harness chỉ ghi
   `results`/`per_question`/`tiers`/`latency_ms` — **không** có `steps`/trace. Thay bằng chứng trực tiếp, chạy cùng ngày:
   `len(load_query_normalization())` = **11** (10 cũ + dòng `nón bảo hiểm → mũ bảo hiểm`), và một lượt `search` thật với
   `b2s3b` trên câu *"Không đội nón bảo hiểm khi đi xe máy thì bị phạt bao nhiêu tiền?"* cho
   `trace.steps.s3b.approved_rows = 11`, `applied = [{surface: "nón bảo hiểm", legal: "mũ bảo hiểm"}, {surface: "xe máy",
   legal: "xe mô tô, xe gắn máy"}]` ⇒ dòng mới **có hiệu lực** ở bước S3b.
2. **`sha256` tệp bảng chuẩn hoá khớp giá trị đã đăng ký:**
   `c00f4728d043554ef6fc2ffbe1efe9fe429fbab68bcd9d137dd3fbd6fee19edc docs/corpus/query_normalization.toml` (y hệt).
   `config_hash` **vẫn** `eaa9b7577329616f` (`b2` = `da7cd78817744376`) — đúng như đã đăng ký và đã giải thích: băm chỉ gồm
   field của `VariantConfig`, nội dung bảng chuẩn hoá **không** vào băm.

**Tầng `L2/colloquial` (36 câu, tầng bị ảnh hưởng trực tiếp) — báo riêng:**

| biến thể | R@5 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|
| `b2` | 0,6111 | 0,6389 | 0,3755 | 0,4398 |
| `b2s3b` | **0,6111** | 0,6111 | **0,4611** | **0,4976** |

Δ trên tầng: R@5 **+0,0000**, MRR **+0,0856** (n=36, không tính CI riêng cho tầng ở lượt này). Y hệt `bang.md:90`.

**So với số cũ (không trộn lượt):** dev 255 câu `b2s3b` cũ 0,3745 / 0,4667 / 0,3297 / 0,3511 (`bang.md:22`); gold 95 câu cũ
0,6211 / 0,7105 / 0,5924 / 0,5863 — **trùng từng chữ số thập phân**. Vì bảng chuẩn hoá không chạm câu nào của hai bộ (mục
trên), đây là hai lượt **cùng đầu vào**; nếu chênh thì mới là bất thường của harness, không phải "tác dụng của dòng mới".

**Kết luận cho chương RQ1:** số S3b **giữ nguyên**; không có số mới để thay bảng RQ1 (bảng chính `18-…:105-135` **không** sửa).
Muốn thấy tác dụng của dòng "nón bảo hiểm" thì phải **thêm câu có chữ "nón bảo hiểm" vào dev set** — việc của chủ dự án, lượt
này **không** tự thêm câu nào.

## Đính chính 08/11/2026 — kiểm chứng độc lập (agent khác + SA đối chiếu)

Bốn phép kiểm: (1) đăng ký trước đứng trước phép đo — **ĐẠT**; (2) số trong bảng khớp JSON thô — **ĐẠT** sau khi sửa 4 ô độ
trễ; (3) cấu hình mặc định chỉ bật bước đã qua ADR-0019 — **ĐẠT**; (4) chạy lại `b2` trên dev khớp bit-for-bit
(`0,3725 / 0,4667 / 0,3149 / 0,3402`) — **ĐẠT**.

1. **Hàng R2 (cả dev lẫn gold) chạy `rerank_pool = 20`, không phải 10 như đăng ký trước.** Mã băm ghi trong ticket
   (`b2r2 = 7416d353915ee480`) giải ra `rerank_pool=20`; cấu hình đăng ký (pool 10) là `7e697e1db00d72ea`. Nguyên nhân:
   `scripts/eval_retrieval.py` ghi đè `rerank_pool` của Biến thể bằng `--rerank-candidates` (mặc định **20**) cho mọi biến
   thể có bước rerank, còn `chay.sh` và lệnh gold đều không truyền cờ ⇒ `rerank_pool=10` trong `VARIANTS["b2r2"]` bị vô
   hiệu. **Đã sửa code 08/11/2026** (`rerank_overrides`: cờ chỉ ghi đè khi được truyền; có test canh). Muốn tái lập số R2
   cũ phải truyền `--rerank-candidates 20`.
   **Không đổi kết luận**: R2 vẫn không qua bước liền trước — R1 (pool 20) R@5 **0,4627** so R2 pool 10 **0,4196** và
   pool 20 **0,4118**. Số đúng đăng ký đã có sẵn, không phải đo lại: `artifacts/p6-curve/b2r2-rc10.json` (P6-10) =
   R@5 0,4196 · R@10 0,4804 · MRR 0,3673.
2. **Bốn ô độ trễ ở mục "Độ trễ p50/p95 … trên 255 câu" trước đây không phải số của 255 câu.** `b2s1` 124/160 và
   `b2s3a` 124/130 là dòng **tầng L1 (39 câu)** của `bang.md`; `b2s1s2` 178/216 trộn hai tầng; `b2r2` 11.782/19.921 không
   có nguồn. Đã thay bằng số tính lại (mục Độ trễ ở trên). Không đổi quyết định nào (đk3 của ADR-0019 chỉ cần "đã ghi",
   chiều lớn của độ trễ rerank không đảo).
3. **Hash `b2r1`/`b2r2` trong ticket** là hash của lượt chạy **có** `r2_weights` do harness bơm
   (`--r2-weights artifacts/reranker/checkpoint-4500`), không phải hash thuần của `VARIANTS` (`8975fe7f…` / `7e697e1d…`).
   Bảy biến thể còn lại khớp code hiện tại từng chữ.
4. **Chưa kiểm / cần làm khi viết chương:** p và CI ở vài ô bảng tầng gold lệch nhẹ so với `paired_bootstrap` của repo
   (ví dụ L3 ΔR@5 p 0,402 của ticket so 0,396 tính lại; S1 ΔMRR cận dưới 0,7014 so 0,7083) ⇒ **tính lại bằng
   `paired_bootstrap` trước khi trích**, đừng chép từ ticket. Toàn bộ p/CI ở bảng chính gold (harness in trực tiếp) thì khớp.
5. **Giới hạn provenance:** `artifacts/` bị gitignore (`.gitignore:22`) nên các tệp `.json` thô **không nằm trong lịch sử
   git**; chứng minh "số sinh sau mốc đăng ký" dựa vào mốc commit của tài liệu (14/10) + `config_hash` + phép chạy lại,
   không dựa vào git của artifact.
