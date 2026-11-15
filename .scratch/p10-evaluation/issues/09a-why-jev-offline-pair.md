# 09a: Cặp hậu định `b2rj` vs `b2r1` + nháp ba bảng quyết định (AFK)

**Status:** done (16/11/2026 — cặp hậu định `b2rj` vs `b2r1` chạy xong, tái lập đúng từng số đã in ở `p6-07`; ba bảng nháp + chuỗi
"vì sao Jev" ở `docs/research/bang-quyet-dinh-rq.md`; cột phán quyết để `(chờ duyệt)` cho ticket `09b`)
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU (đọc JSON đã có: `artifacts/p6-curve/`, `artifacts/p6-rj/`).

**What to build:** chạy `paired_bootstrap` trực tiếp trên hai tệp rc=20 (`b2rj` và `b2r1`) — không cần công cụ ma trận; dán nhãn "so sánh hậu
định". Rồi nháp ba bảng quyết định sáu cột cho RQ1/RQ2/RQ3 bằng số **đã công bố** (gold-100, p6-04/06/07/10), ghi rõ ô nào là số cũ và ô nào
là phép tính mới, và nêu đủ chuỗi trả lời mẫu "vì sao Jev": độ trễ (12×) → tiền (Jev $0,37/1.000 câu so $0) → không cần GPU rerank → lớp chống
injection thứ 4.

**Tiêu chí:**

- [x] Cặp `b2rj` vs `b2r1` rc=20: ΔR@5/R@10/MRR/nDCG + CI + p, dán nhãn hậu định; nêu rõ đây không phải phép so đăng ký trước.
- [x] Ba bảng nháp đủ sáu cột; cột phán quyết để trống hoặc `(chờ duyệt)`.
- [x] Câu trả lời mẫu "vì sao Jev" đủ bốn tầng, không bỏ tầng tiền; nêu cả ca chất lượng trong nhiễu so R1.
- [x] Ghi rõ định nghĩa độ trễ dùng trong từng bảng (p50 cả lượt; RQ2 báo thêm p50 bước rerank).

## Comments

### 16/11/2026 — chạy xong (offline, không tốn API)

Bàn giao: **`docs/research/bang-quyet-dinh-rq.md`** — §0 định nghĩa độ trễ theo từng bảng (ADR-0032 A7), §1 cặp hậu định, §2–§4 ba
bảng quyết định sáu cột, §5 chuỗi "vì sao Jev" bốn tầng, §6 con trỏ nguồn (ô nào số cũ, ô nào phép tính mới), §7 lệnh tái lập.

**Cặp `b2rj` vs `b2r1` (rc = 20, dev 255 câu, `eval.paired_bootstrap` 1 000 mẫu, seed 20261008, `a = b2rj`):**

| metric | `b2rj` | `b2r1` | Δ | CI 95 % thô | p |
|---|---:|---:|---|---:|---:|
| Recall@5 | 0,5000 | 0,4627 | +0,0373 | [+0,0059; +0,0725] | 0,022 |
| Recall@10 | 0,5353 | 0,5255 | +0,0098 | [−0,0118; +0,0333] | 0,420 |
| MRR | 0,4569 | 0,3987 | +0,0582 | [+0,0212; +0,0979] | 0,000 |
| nDCG@10 | 0,4585 | 0,4133 | +0,0452 | [+0,0181; +0,0760] | 0,000 |

**Nhãn: so sánh hậu định — không phải phép so đăng ký trước.** ΔR@10 **trong nhiễu** ⇒ không tuyên bố Jev hơn về chất lượng.
Lệnh: `uv run python scripts/compare_arms.py b2rj=<p6-rj/b2rj-rc20.json> b2r1=<p6-curve/b2r1-rc20.json> --baseline b2r1
--metric recall@5 --metric recall@10 --metric mrr --metric ndcg@10 --samples 1000` (một lệnh, không cần GPU; thoát mã 0 = cổng mẫu
số).

Ba điều phát hiện khi làm, đã ghi trong tệp bàn giao:

1. **Cặp này không phải "chưa từng chạy":** từng ô trùng khít dòng "RJ vs R1 (rc=20)" ở `p6-07`
   §"Kết luận RQ2 (bằng số)". Lượt này không sinh số mới — nó tái lập đúng số và thêm nhãn hậu định. ADR-0032 A1 mới sửa nửa
   `b2r2`; câu ở mục 7 vẫn đọc như thể cặp R1 cũng chưa chạy ⇒ **đề nghị chủ dự án** thêm một dòng addendum (A10) nếu muốn
   ADR khớp (agent không tự sửa ADR đã accepted).
2. **Chiều cặp quyết định biên CI:** `lo = draws[int(0,025×999)] = draws[24]`, `hi = draws[974]` — hai chỉ số không đối xứng
   ⇒ đảo `a`/`b` lệch tới ~2×10⁻³ ở biên (R@10 của cặp `b2rj` vs `b2` là [+0,0314; +0,1078] so [+0,0314; +0,1098]). Mọi bảng
   trích cặp phải ghi chiều.
3. **Ba biên CI hàng `b2r2` trong `p6-07` lệch nhẹ** so lần chạy lại (MRR `+0,1507` so `+0,1503`; nDCG@10 `[+0,0587; +0,1242]`
   so `[+0,0582; +0,1229]`; Δ và p trùng). Đúng loại lệch đã đăng ký ở `p3-retrieval-seam/issues/18` §"Đính chính 08/11/2026"
   mục 4 ⇒ tệp bàn giao in số chạy lại.

**Tầng tiền của chuỗi "vì sao Jev" phải nói đúng phép chia:** 0,09543517 $ ÷ 255 câu = **0,00037 $/câu** = 0,037 % trần
`DAILY_BUDGET_USD=1,0` (profile demo) **cho mỗi câu**, tức phục vụ 1 000 câu/ngày tốn **37 %** trần ngày; so chi phí sinh câu trả
lời (gold-100 G0 0,86 $/1.000 câu) thì Jev thêm **~43 %**. Cách viết "dưới 0,1 % trần ngày" ở ADR-0032 A2 chỉ đúng theo nghĩa
mỗi câu, không đúng cho một ngày 1 000 câu — đã ghi rõ trong tệp để không bị bắt lỗi ở phần bảo vệ.

**Chưa làm (ngoài phạm vi):** điền cột phán quyết (ticket `09b`, HITL); bảng RQ4 (ticket `08a`/`08b`).
