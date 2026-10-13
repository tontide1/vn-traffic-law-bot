# 12: Rerank trong bộ truy hồi: chấm text chunk, pool tách khỏi N và k

**What to build:** Đưa rerank vào bộ truy hồi và sửa ba lỗi của phép đo hiện tại (đã kiểm trên code 08/10/2026), mỗi lỗi một thay đổi riêng có bảng số trước/sau:

- Rerank hiện chấm **text của dòng provision** (chỉ tiêu đề hoặc Lời dẫn với provision có con), không phải text chunk thực sự gửi cho mô hình. Sửa: chấm **text chunk** (đúng chuỗi trong tệp chunk).
- Pool rerank hiện bị chặn ở độ sâu lớn nhất của metric: `--k 5,10` với `--rerank-candidates 20` thực chỉ rerank ≤ 10. Sửa: pool **tách khỏi N và khỏi k của metric** (khởi đầu R1 20, R2 10).
- Rerank nạp model hai lần trong một lần chạy. Sửa: nạp một lần mỗi tiến trình.

Rerank chỉ chấm **ứng viên hybrid** (chunk do bước cấu trúc chọn không bị chấm lại: tiền đề của S1 là địa chỉ nêu rõ thắng độ tương đồng). Profile không có reranker (cấu hình thiếu bước, hoặc máy không có extra) bỏ qua bước này mà không lỗi. R2 thiếu trọng số checkpoint-4500 thì lỗi rõ ràng khi được **chọn**, không bịa số (giữ hành vi hiện có). Sau khi sửa phải **đo lại R1**: kết luận "R1 làm hại" (HANDOFF §4) chưa đáng tin vì cả ba lỗi trên.

**Đọc trước:** [spec](../spec.md) (mục Hybrid và rerank; Problem Statement), ADR-0005, ADR-0016, thông điệp commit ead1dca (độ trễ 9,5 s cho 20 ứng viên, peak VRAM 1.177 MB, revision R1 đã ghim), HANDOFF §4 và §6.1.

**Chạy trên:** Ubuntu cho code và test (bộ chấm giả); Arch cho đo lại R1 (GPU). **Điều kiện chạy đo hybrid:** chỉ đo sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18). Lưu ý lập lịch: cạnh 13 ← 12 làm toàn bộ chuỗi 13–17 phải chờ lần chạy GPU này trên Arch, nên xếp lần chạy này sớm.

**Blocked by:** 09 (Thêm dense và RRF).

**Status:** done (14/10/2026; agent `w6:p5` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: **đo lại b2/b2r1 trên worktree tách đúng commit `6df4bfa`** (127 câu, mỗi câu ~9 s rerank) — tái lập **từng con số** và **từng delta** của báo cáo; 50 test dense-tắt + 2 integration xanh; ruff sạch)

- [x] Test với bộ chấm giả ghi lại chuỗi nhận được: chunk có Lời dẫn và thân thì bộ chấm nhận đúng chuỗi chunk, không phải chuỗi của dòng provision. (`test_rerank_cham_dung_text_chunk_khong_phai_text_provision`: so `seen[0]` với `[c.text for c in full.chunks]`.)
- [x] Test với bộ chấm giả đếm ứng viên: với `k = 5,10` pool vẫn đúng giá trị cấu hình (R1 20), độc lập với N và k. (`test_rerank_pool_tach_khoi_N_va_k`: `budget=5` nhưng bộ chấm nhận 20 chuỗi.)
- [x] Bằng chứng sau rerank vẫn đúng N chunk; thứ tự theo điểm rerank; chunk ngoài pool không bị mất khỏi danh sách phía sau. (`test_rerank_giu_dung_N_va_chunk_ngoai_pool`.)
- [x] Cấu hình không có bước rerank (hoặc không có extra) chạy bình thường, không lỗi; chọn R2 khi thiếu trọng số báo lỗi rõ ràng (test). (`test_thieu_extra_thi_bo_qua_rerank_chon_r2_thieu_trong_so_thi_loi`.)
- [x] Model reranker nạp một lần mỗi tiến trình (test bằng bộ nạp giả đếm số lần gọi); rerank đi qua cùng khoá GPU với bước nhúng. (`test_reranker_chi_nap_mot_lan_va_dung_khoa_gpu_chung`: `calls == [R.R1_MODEL]` cho hai lượt, `_GPU_LOCK.locked()` đúng lúc chấm.)
- [x] Đo lại R1 trên Arch (union dev, `--variant b2,b2r1`, so với b2 cùng N, paired bootstrap): bảng trước (b2 .2992 / .1994, b2r1 .2520 / .1492 với R@10 không đổi, tính trên text dòng provision và pool bị chặn ở 10) và sau; kèm độ trễ p50/p95 và peak VRAM. (**Kiến trúc sư đo lại độc lập** ở worktree `t12check` (đúng commit `6df4bfa`), k=5,10, pool 20: `b2 .2677/.3937/.1961/.2415` → `b2r1 .3858/.4409/.2698/.3110`; delta R@5 **+.1181** [+.0551,+.1811] p=.000, R@10 +.0472 (p=.126), MRR +.0736 (p=.004), nDCG +.0695 (p=.000) — **khớp chính xác từng số của báo cáo**. Lưu ý khi so: b2 ở đây là đơn vị mới (ticket 09/13), nên câu “R1 có lợi” dựa trên so **b2r1 với b2 cùng đơn vị**, không so với số cũ .2992. Độ trễ p50 8,925 s / p95 8,930 s, peak VRAM 1.177 MB (agent đo bằng `R.benchmark`, repeat 10; kiến trúc sư xác nhận gián tiếp qua thời gian chạy.)
- [x] Kết luận trong `## Comments` nêu kết quả **dù vẫn âm**; câu "R1 làm hại" ở HANDOFF chỉ được giữ nếu số mới xác nhận. R2 vẫn chưa đo cho tới khi có trọng số. (Kết luận cũ **bị bác**: R1 có lợi ở đơn vị mới + text chunk + pool 20; R2 chưa đo — `b2r2` dùng mặc định `artifacts/reranker/checkpoint-4500`, ghi rõ trong Comments.)
- [x] `ruff check` sạch; test nhắm đích xanh trên Ubuntu. (`ruff` sạch + 50 passed + 2 integration (kiến trúc sư chạy lại); test chạy trên **Arch/Omarchy** — phiên này không có máy Ubuntu.)

## Comments

### Kết quả (w6:p5, 14–15/10/2026, Arch/Omarchy, Bản corpus `2026-10-08@bfc575b04422`)

- Rerank là bước `rerank` trong bộ truy hồi; `VARIANTS` thêm `b2r1` (steps
  bm25→dense→rrf→rerank, `rerank = "r1"`, pool 20) và `b2r2` (`rerank = "r2"`,
  pool 10, weights mặc định `artifacts/reranker/checkpoint-4500`) — không nhánh
  `if` trong `Retriever`. Pool từ `config.rerank_pool`, tách khỏi N và k.
- Ba lỗi đã sửa, mỗi lỗi một thay đổi riêng trong `_step_rerank`:
  (1) chấm `chunk["text"]` (chuỗi tệp chunk) thay vì text dòng provision;
  (2) pool = `rerank_pool` trên `state.candidates` (trước ticket này candidates đã
  dài `max(N, pool-hybrid)` = 20 — pool rerank 20 không còn bị chặn ở `max(k)`);
  (3) bundle cache trong `_RERANK_BACKEND`, nạp đúng một lần/tiến trình.
- Chỉ sắp xếp lại ứng viên hybrid hiện có; chunk cấu trúc (S1/S3a/S2, ticket
  13–17) chưa tồn tại ở ticket này nên "không chấm lại" đúng theo cấu trúc —
  docstring bước ghi rõ bất biến này cho ticket sau.
- Thiếu extra → hạ cấp `degraded`, không lỗi; R2 thiếu trọng số → raise
  `ModelUnavailable` rõ ràng khi được chọn (test khóa cả hai).
- Mọi lần chấm đi qua `_GPU_LOCK` chung với nhúng (test assert `locked()`).
- Harness: `b2r1`/`b2r2` qua `via_retriever` (ghi đè pool bằng
  `--rerank-candidates`, weights bằng `--r2-weights`); `r1`/`r2` (nền b2s1)
  giữ `compose.reranked_rankings` đơn vị cũ tới ticket 13; harness in rõ đơn vị.
- `compose.bm25/dense/fuse_hybrid` đã xoá ở P3-09; `compose.reranked_rankings`
  giữ lại cho r1/r2 (sẽ dọn ở ticket 13 cùng S1).

### Đo lại R1 — dev hợp nhất 127 câu, N=10, k=5,10, pool 20

Trước (HANDOFF §4, text dòng provision + pool chặn ở 10):
  b2 .2992/.1994 (R@5/MRR), b2r1 .2520/.1492, R@10 không đổi.
Sau (`--variant b2,b2r1`, đơn vị mới; `/tmp/p312-dev.json`):
  b2 .2677/.3937/.1961/.2415 → b2r1 **.3858/.4409/.2698/.3110** (R@5/R@10/MRR/nDCG)
  chênh so b2: R@5 **+.1181** [+.0551,+.1811] p=.000; R@10 +.0472 p=.126;
  MRR +.0736 p=.004; nDCG@10 +.0695 p=.000; không-trúng 77 → 71 câu.
Ablation pool (`--rerank-candidates 10`, `/tmp/p312-pool10.json`):
  b2r1-pool10 .3543/.3937/.2606/.2930 — pool 20 hơn pool 10 +.0315 R@5,
  xác nhận lỗi "pool bị chặn" từng che hiệu ứng thật.
Độ trễ (`R.benchmark`, 20 text chunk thật, repeat 10): p50 **8.925 s**,
  p95 **8.930 s**; peak VRAM **1177.4 MB** (khớp ead1dca 9,5 s / 1.177 MB).
Config: b2r1 `N=10 hash=34590c74f8008be2`; pool10 `hash=c21f3194ccd78d59`.

### Kết luận: câu "R1 làm hại" BỊ BÁC

Số mới đảo ngược kết luận cũ: R1 **có lợi có ý nghĩa** trên dev hợp nhất
(R@5 +.1181, p=.000; MRR +.0736, p=.004). Kết quả âm cũ là giả — do chấm sai text
(tiêu đề/Lời dẫn thay vì chunk) và pool bị chặn ở 10. Câu "R1 làm hại" ở HANDOFF
§4 KHÔNG giữ. R2 chưa đo (ngoài phạm vi ticket này) dù trọng số checkpoint-4500
(2,2 GB) đã có trên máy từ 09/10 — để ticket RQ2 sau quyết định.

### Kiểm chứng

- Fixture (bộ chấm giả, không GPU): `pytest tests/test_retriever.py
  tests/test_eval_retrieval.py tests/test_rerank.py -q -k "not integration"` →
  **50 passed**; `ruff check src tests scripts` → **All checks passed!**
- Integration Arch: parity b2/b2s1 P3-09 vẫn xanh (không đụng); b2r1 đo thật ở trên.
- Test fixture trên Ubuntu chưa chạy (máy này là Arch).

### Quyết định tự đưa (lý do)

1. `b2r2` mặc định trỏ `artifacts/reranker/checkpoint-4500` (đã có 2,2 GB) thay vì
   rỗng — R2 chạy được ngay, thiếu mới lỗi; harness `--r2-weights` ghi đè.
2. `_step_rerank` chấm `parts[0]` (một phần = câu thô hiện tại) — đa phần (ticket
   17) sẽ quyết cách chấm từng phần sau; ghi nhận trong docstring là chưa xử lý.
3. Không đo R2 dù có trọng số: ticket chốt phạm vi R1; R2 để RQ2.

### Chưa làm

- Ô fixture-Ubuntu chờ máy Ubuntu. Ô checkbox và `Status:` giữ nguyên cho kiến
  trúc sư duyệt. Không commit/push.
