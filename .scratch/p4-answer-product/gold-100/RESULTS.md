# Gold 100 — lượt chạy CHÍNH THỨC (31/10/2026)

Lượt chạy gold **một lần** theo ADR-0009, sau khi đóng băng prompt (ADR-0022) và mức thinking (`low`,
addendum 31/10). Nguyên liệu thô: `/tmp/gold-100.json` (272 KB, `--out`), log `/tmp/gold-100.log`.

## 1. Điều kiện chạy (đọc từ dòng định danh của chính lượt chạy)

| | |
|---|---|
| gold | `docs/gold/gold-100.md` — 100 câu (chính thức, đã duyệt 14/10) |
| Bản corpus | `2026-10-08@bfc575b04422` |
| biến thể | `b2s1s3a` (bm25 → dense → rrf → s1 → s3a), mã băm cấu hình `0f505b39d692ef31` |
| model | `deepseek/deepseek-v4.1-flash-1017`, provider **DeepInfra** (`provider.order` + `allow_fallbacks=false`) |
| thinking | `analyzer=low`, `generator=low` |
| prompt | analyzer `00cfdcda8b4f87dd…`, generator `69714aa66205bad7…` (khớp ADR-0022) |
| chế độ | `g0` (không kiểm) và `g1` (kiểm trích dẫn + cổng lớp 3, ADR-0021) |
| truy hồi | **thật**, 99 lần / 100 câu (1 câu analyzer xếp `ngoai_pham_vi` nên dừng trước truy hồi) |
| sạch | `degraded=0`, fallback analyzer `0`, `finish_reason="length"` **0**, `cost_unknown=0` |
| thời gian | 20:31:25 → 21:15 (≈ 44 phút), Omarchy |
| chi phí | g0 + g1 = **$0,1336**; cả phiên (kể cả lượt hỏng và 2 probe) $0,3977 − $0,2633 = **$0,1344** |

## 2. Bảng chính

| chế độ | số đúng | ngoài chunk trích | cite P | cite R | từ chối | bỏ cuộc | sinh lại | lớp 3→Từ chối | p50 | p95 | $/câu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| g0 | **0,610** (159 số) | 0,025 | 0,515 | 0,708 | 0,020 | 1/100 | 0 | 0 | 11,3 s | 27,2 s | 0,00086 |
| g1 | **0,583** (156 số) | **0,000** | 0,486 | 0,665 | 0,020 | 1/100 | 0,020 | 0 | 11,7 s | 27,1 s | 0,00048 |

Nhóm `SỐ` (11/100 câu chứa tier `SỐ`, 150+ con số):

| chế độ | số đúng | ngoài chunk trích | từ chối | bỏ cuộc |
|---|---|---|---|---|
| g0 | 0,684 | 0,079 | 0,000 | 0/11 |
| g1 | **0,710** | **0,000** | 0,091 (1/11) | 0/11 |

Paired bootstrap G1−G0 (số đúng, **32 câu** ghép cặp, 1000 mẫu): **+0,0229 [−0,0044; +0,0618], p=0,132**.

## 3. Đọc số

- **Điều G1 hứa thì G1 làm được, mức tuyệt đối:** con số không có trong chunk được trích giảm
  **0,025 → 0,000** (và 0,079 → 0,000 ở nhóm SỐ). Đây là hiệu ứng tất định của `check_citations` + sinh lại.
- **Độ đúng con số: không đủ bằng chứng G1 hơn G0.** Tổng số đúng 0,610 → 0,583 (−2,7 điểm) nhưng
  paired chỉ trên 32 câu có số ở cả hai chế độ cho +2,3 điểm với CI chứa 0 (p=0,132). Theo ADR-0009
  (CI ±7–10 điểm ở N=100), cả hai chiều đều **không kết luận được**; nhóm SỐ (68,4 → 71,0) cũng vậy.
- **Mẫu số nhỏ là điểm yếu thật của phép đo này:** chỉ 35/100 câu có con số hợp pháp, 32 câu ghép cặp
  ⇒ power rất thấp. Muốn tuyên bố về độ đúng con số phải tăng số câu có `SỐ` trong gold (không được sửa
  gold), hoặc báo cáo như mô tả định tính.
- `cite P` giảm nhẹ (0,515 → 0,486) và `cite R` giảm (0,708 → 0,665): G1 trích ít hơn nhưng chính xác
  hơn về mặt "không bịa số". Đừng đọc P/R của G0 là "tốt hơn": P chỉ tính trên câu **có** trích dẫn, và
  G0 không bị kiểm nên trích nhiều hơn.

## 4. Ba câu bất thường phải nêu (kiểm từng hàng, không chỉ đọc bảng)

- **qid 85 — bỏ cuộc ở cả hai chế độ** (câu cố định `Kết luận: không tìm thấy căn cứ`). Đây là ca mà cột
  `bỏ cuộc` thêm hôm nay bắt được; trước đó nó vô hình (không vào `từ chối`, bị loại khỏi `cite P`).
- **qid 30 và 52 — analyzer đổi ý định giữa hai lượt** (30: `ngoai_pham_vi` ở g0 nhưng `hoi_luat` ở g1;
  52 ngược lại). Nhiệt độ model là 1.0 và đây là **hai lần gọi khác nhau**, nên 2 trong 4 lượt Từ chối của
  bảng là do analyzer dao động, không do thiếu bằng chứng. Bảng in riêng dòng "câu có `y_dinh_dung` khác
  nhau giữa G0 và G1: 2/100".
- **qid 16 và 87 — sinh lại 1 lần** (2 %): cả hai qua được sau lần hai, không câu nào bị hạ thành Từ chối
  (`lớp 3→Từ chối = 0`).

## 5. Phát hiện về giá: `$/câu` của G1 là giá "ấm", không dùng để dự toán

G1 rẻ hơn G0 ở **97/100 câu** dù tốn **nhiều token hơn** (completion trung bình 1117 so với 1034). Nguyên
nhân là **bộ đệm prompt phía provider**: câu hỏi chạy g0 trước (nguội), g1 chạy lại đúng khối Bằng chứng đó
(ấm). Kiểm trực tiếp bằng 2 lần gọi cùng prompt (DeepInfra, cùng model):

| lần | prompt_tokens | cached | cost |
|---|---|---|---|
| 1 | 5 904 | 1 792 | $0,000516 |
| 2 | 5 904 | **5 888** | **$0,000209** |

⇒ **dự toán dùng `$0,00086/câu` (g0, lạnh)**; `$0,00048/câu` là giá khi mọi thứ đã ấm, và con số
`$0,00058/câu` ghi trong `effort-levels/RESULTS.md` (đo trên `g1`) cũng thuộc loại ấm. Không đổi ngân sách
ngày: `DAILY_BUDGET_USD` vẫn là chốt chặn.

## 6. Việc tiếp

- Báo cáo RQ3 dùng bảng §2 nguyên trạng, ghi rõ CI và mẫu số 32 câu ghép cặp.
- Gold đã tiêu (ADR-0009): **không chạy lại** cho bất kỳ biến thể nào, kể cả Jev (ticket 14/15 phải dùng dev).
- Nếu muốn kết luận về độ đúng con số: cần gold/dev **lớn hơn có nhiều câu SỐ**, không phải chạy lại gold này.
