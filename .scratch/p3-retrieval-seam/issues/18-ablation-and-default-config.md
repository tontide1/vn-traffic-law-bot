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

**Độ trễ p50/p95 (ms, tổng `ms` các bước trong vết; gồm câu đầu có nạp model)** trên 255 câu:
`b0` 41/96 · `b1` 101/220 · `b2` 127/251 · `b2s1` 124/160 · `b2s1s2` 178/216(255) · `b2s3a` 124/130.
Rerank trên tầng mới: `b2r1` **12.799/26.069**, `b2r2` 11.782/19.921 — chậm hơn con số 8,9 s/câu của
ticket 12 (đo trên `devset-v1`; câu ghép/llm-ref dài hơn). **Chi phí: 0** — tầng truy hồi không gọi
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
