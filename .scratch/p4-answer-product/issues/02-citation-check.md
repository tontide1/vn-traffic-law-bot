# 02: Kiểm tra trích dẫn tất định (ADR-0021) + bộ test owner

**What to build:** Hàm thuần trong `src/traffic_law_chatbot/answer/`: nhận câu trả lời (văn bản thường có `[n]`) và Bằng chứng, trả kết quả qua/trượt kèm danh sách lỗi **có vị trí** (dùng cho prompt sinh lại và tô vàng ở UI). Theo ADR-0021: tách câu; `[n]` ∈ 1..N; sáu loại con số pháp lý (đồng, điểm, tháng, ngày, km/h, nồng độ cồn miligam/100 mililít máu hoặc miligam/1 lít khí thở) phải có nguyên văn trong chunk mà **chính câu đó** trích; câu có số mà không trích là trượt; khoảng số bắt cả hai đầu; chỉ bỏ dấu phân cách hàng nghìn, không đổi dấu phẩy thập phân. Không có lớp kiểm loại xe (v1).

Đây là thứ quyết định RQ3: dùng skill `test-audit` trước khi viết test.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, ADR-0021, spec (Kiểm tra trích dẫn; Testing #1).

**Chạy trên:** Ubuntu (thuần Python, fixture nhẹ).

**Blocked by:** —

**Status:** done (14/10/2026, claude `wA:p6`; chờ kiến trúc sư `wA:p1` kiểm chứng độc lập)

- [x] Fixture chunk thật trích từ Bản corpus chốt (ví dụ Khoản 5 Điều 6 NĐ 168 có lời dẫn mang mức phạt; một provision km/h; một provision nồng độ cồn có "0,25") (**ĐÃ KIỂM:** `tests/fixtures/p4-citation/chunks.jsonl`, 7 chunk chép nguyên dòng từ `docs/corpus/artifacts/chunks.jsonl`, trường `corpus` = `2026-10-08@bfc575b04422`. Lấy từ artifact chứ không từ PG vì PG chỉ có bảng `documents/provisions/relations`, không có chunk (`db/migrations/001_corpus.sql`).)
- [x] Test: số đúng nguyên văn → qua; số sai → trượt có vị trí; `4.000.000` vs `4000000` → qua; "4 triệu" → trượt; `[n]` ngoài 1..N → trượt; số chỉ có ở chunk câu khác trích → trượt; câu có số không trích → trượt; khoảng số sai một đầu → trượt; đủ sáu loại (**ĐÃ KIỂM:** `tests/test_citation_check.py`, 20 ca qua + 10 ca trượt có vị trí + 1 ca vị trí trên câu trả lời nhiều dòng + 4 ca đơn vị viết tắt; thêm ca addendum: `02 điểm`/`2 điểm` qua, `05 km/h`/`5 km/h` qua, `0.25` bắt được và **trượt**.)
- [x] Tách câu đúng trên fixture thật có "NĐ-CP.", "Điều 6.", "đ)" (**ĐÃ KIỂM:** các ca `theo Điều 6. Khoản 5 [2]`, `168/2024/NĐ-CP. [2]`, `điểm đ) bị trừ 2 điểm [5]` trong `QUA`.)
- [x] Chạy trên ≥ 20 câu trả lời thật hoặc viết tay theo chunk thật, đọc output, ghi ví dụ vào Comments (**ĐÃ KIỂM:** 35 ca trong test + 10 ca smoke, ví dụ ở Comments.)
- [x] `ruff check` sạch (**ĐÃ KIỂM:** `uv run ruff check src/traffic_law_chatbot/answer/citation_check.py tests/test_citation_check.py` → `All checks passed!`)

## Comments

### Cài đặt (14/10/2026, claude `wA:p6`)

`src/traffic_law_chatbot/answer/citation_check.py`, thuần stdlib:

- `check_citations(answer, chunks) -> CheckResult` (`passed`, `errors`); `chunks` là `Evidence.chunks` (chỉ dùng `.text`), thứ tự = số `[n]`.
- `CitationError(kind, sentence, start, end, text)`: `start`/`end` là vị trí trong **toàn câu trả lời** (để prompt sinh lại và UI tô vàng). `kind`: `trich_dan_ngoai_bang_chung`, `con_so_khong_trich_dan`, `con_so_khong_khop`.
- **Hàm công khai dùng chung cho ticket 06** (metric con số đúng RQ3): `normalize_number(raw)` và `extract_legal_numbers(text) -> list[LegalNumber(value, unit, start, end, raw)]`. Ticket 06 so `(value, unit)` của câu trả lời với `extract_legal_numbers(text gold provision + lời dẫn cha)`; không viết lại.
- So theo cặp (giá trị đã chuẩn hoá, đơn vị); chuẩn hoá = bỏ dấu phân cách hàng nghìn + bỏ số 0 đứng đầu phần nguyên (addendum ADR-0021, `9afe719`).

### Hành vi đã chốt trong code (các điểm ADR-0021 không nói)

1. **`0.25` (thập phân kiểu Anh)**: bắt được và **trượt** (giá trị `0.25` ≠ `0,25`), không lọt kiểm. Lý do: trích dẫn sai nặng hơn cảnh báo thừa.
2. **"4 triệu" / "4 triệu đồng" / "6 tỷ"**: bắt thành tiền, giá trị giữ chữ (`4 triệu`) nên luôn trượt.
3. **Ngày tháng** (`ngày 01 tháng 01 năm 2025`, `tháng 7 năm 2025`, `11/09/2025`) bị che trước khi bắt, không tính là "tháng"/"ngày".
4. **"điểm" theo sau là ký hiệu Điểm** (`khoản 5 điểm a`) không phải điểm trừ.
5. **Khoảng số**: số trần + `đến`/`tới`/`-`/`–` (+ `dưới`/`trên`/`không quá`) + số có đơn vị → số trần nhận đơn vị đó. Khoảng "từ 4 đến 6 triệu đồng" → đầu dưới thành `4` đồng → trượt.
6. **`[n]` ngoài 1..N**: lỗi `trich_dan_ngoai_bang_chung`; nếu câu không còn trích dẫn hợp lệ nào thì con số trong câu thêm lỗi `con_so_khong_trich_dan`.
7. **Tách câu**: mỗi dòng là ranh giới (nên `**Chi tiết:**` tính là một câu rỗng số); trong dòng tách tại `.`/`!`/`?` + khoảng trắng, dấu `[n]` ngay sau dấu chấm thuộc câu trước; **không** tách sau `Điều/Khoản/Điểm/Chương/Mục <x>.` và sau token có `/` (số hiệu, ngày). Không tách là phương án nới (gộp hai câu → hợp trích dẫn), nên viết tắt không gây trượt oan; cái giá là một câu thật kết thúc bằng số hiệu bị gộp với câu sau.
8. **Đơn vị viết tắt** (**vá 14/10/2026, pi `wA:p3`**): `km/giờ`, `km/g`, `mg/100 ml máu`, `mg/100ml máu`, `mg/1 lít khí thở`, `mg/l khí thở`, `mg/lít khí thở` được **bắt** và ánh xạ về tên chuẩn của đơn vị (`km/h`, `miligam/100 mililít máu`, `miligam/1 lít khí thở`), nên số kèm đơn vị viết tắt vẫn bị kiểm và vẫn phải khớp giá trị của chunk trích. Trước khi vá, đơn vị không nhận ra làm con số **vô hình** với phép kiểm (không bắt ⇒ không kiểm ⇒ lọt): ca `0,3 mg/l khí thở [3]` (chunk có `0,25`) **qua** oan. Bằng chứng đỏ-trước-xanh-sau: `git stash` tệp nguồn rồi chạy lại → **5 ca đỏ** (`0,3 mg/l khí thở` + 4 ca `test_don_vi_viet_tat_anh_xa_ve_ten_chuan`), sau khi vá **35 passed**. Vẫn chưa bắt `mg`/`km` trơ (không kèm mẫu máu/khí thở/giờ) — ngoài sáu loại của ADR-0021.

### Kiểm đột biến (test có đỏ khi logic hỏng)

Sửa tạm rồi hoàn nguyên: bỏ chuẩn hoá số 0 → 5 ca đỏ; khớp với mọi chunk thay vì chunk câu trích → 2 ca đỏ; bỏ kế thừa đơn vị khoảng số → 1 ca đỏ.

### Ví dụ output (chunk fixture: [1] Đ6.K3.a, [2] Đ6.K5.a, [3] Đ6.K6, [4] Đ6.K15, [5] Đ6.K16, [6] Đ32.K8.a, [7] 41/VBHN Đ7.K2)

| Câu trả lời | passed | errors |
|---|---|---|
| `Lái ô tô chạy quá tốc độ từ 5 km/h đến dưới 10 km/h bị phạt từ 800.000 đồng đến 1.000.000 đồng [1].` | True | — |
| `Vượt xe sai quy định bị phạt từ 4.000.000 đồng đến 7.000.000 đồng [2].` | False | `con_so_khong_khop` "7.000.000 đồng" |
| `Mức phạt là 4 triệu đến 6 triệu đồng [2].` | False | `con_so_khong_khop` "4 triệu", "6 triệu đồng" |
| `Bị trừ 2 điểm [5]. Ngoài ra bị tước giấy phép từ 10 tháng đến 12 tháng [1].` | False | `con_so_khong_khop` "10 tháng", "12 tháng" (đúng ở [4], câu trích [1]) |
| `Nồng độ cồn chưa vượt 0,25 miligam/1 lít khí thở bị phạt từ 6.000.000 đồng đến 8.000.000 đồng [9].` | False | `trich_dan_ngoai_bang_chung` "[9]" + 3 × `con_so_khong_trich_dan` |
| `Cấp biển số trúng đấu giá không quá 7 ngày làm việc.` | False | `con_so_khong_trich_dan` "7 ngày" |
| `Tổ chức bị phạt từ 8.000.000 đến 12.000.000 đồng [6].` | True | — |
| `Tổ chức bị phạt từ 9.000.000 đến 12.000.000 đồng [6].` | False | `con_so_khong_khop` "9.000.000" |

Số bắt được trên chunk (đã chuẩn hoá): [1] `800000/1000000 đồng, 5/10 km/h`; [3] `6000000/8000000 đồng, 20/35 km/h, 50 miligam/100 mililít máu, 0,25 miligam/1 lít khí thở`; [5] `2/4/6/10 điểm`; [7] `7/30/2 ngày` (ngày `11/09/2025` ở tiêu đề bị che).

### Lệnh đã chạy

- `uv run pytest -q tests/test_citation_check.py` → `35 passed` (trước khi vá đơn vị viết tắt: `30 passed, 5 failed`).
- `uv run ruff check src/traffic_law_chatbot/answer/citation_check.py tests/test_citation_check.py` → `All checks passed!`

