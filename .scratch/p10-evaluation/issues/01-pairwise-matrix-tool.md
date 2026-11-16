# 01: Công cụ so sánh mọi cặp + hiệu chỉnh Holm

**Status:** done
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU.

**What to build:** CLI đọc các tệp kết quả `eval_retrieval.py --out` (mỗi tệp một cấu hình), dựng ma trận **mọi cặp**, gọi đúng
`paired_bootstrap` sẵn có (seed 20261008, 1 000 mẫu), hiệu chỉnh Holm **riêng cho từng metric và từng ngân sách**, in bảng Markdown + JSON.
Nhãn `hơn`/`kém` chỉ khi p Holm < 0,05; CI95 báo **thô**. Từ chối chạy khi họ không đủ thành viên đăng ký, trừ khi có `--allow-subset`
(cờ này chỉ dùng cho fixture test, phải xuất hiện trong output). Abort khi hai tệp lệch mẫu số (`questions_scored`, `gold_tuples`, tập qid);
**thiếu khoá mẫu số** (`gold_tuples`/`unique_gold_provisions` chỉ có khi chạy `--drop-gold`) ⇒ abort kèm tên khoá + tệp, không coi là bằng nhau.

**Số học của họ (đăng ký trước):** ngân sách equal-token có **12 cấu hình ⇒ 66 cặp**; ngân sách `N = 10` chunk **11 cấu hình ⇒ 55 cặp**
(A8 không so ở ngân sách này, ADR-0033:131). Mỗi bảng in `family_size` + tên ngân sách.

**Tiêu chí:**

- [x] Fixture equal-token 12 cấu hình ⇒ `family_size == 66`; fixture `N=10` 11 cấu hình ⇒ `family_size == 55`.
- [x] p Holm ≥ p thô ở mọi cặp; nhãn chỉ xuất hiện khi p Holm < 0,05.
- [x] Thiếu cấu hình mà không có `--allow-subset` ⇒ lỗi rõ ràng, exit ≠ 0; có cờ ⇒ chạy và in `subset: true` + danh sách thiếu.
- [x] Lệch hoặc thiếu khoá mẫu số ⇒ abort kèm tên khoá + hai tệp.
- [x] Chạy được trên ≥2 tệp thật cùng mẫu số (`artifacts/p6-rq4/*-n10.json`); dán bảng vào Comments.
- [x] Test ở seam CLI (gọi `main([...])`, đọc stdout/JSON) như các test CLI của `eval_retrieval`.
- [x] **Commit trên nhánh `p10/eval-metrics` trước khi chạy trên dữ liệu thật**; ghi hash commit đó vào Comments.

> Phiên `task-p10-01` (nhánh `t/p10-01`, base `p10/integration`; worktree riêng).
> Commit công cụ + test: **`73bdb57`** — `feat(eval): ma trận so mọi cặp arm + hiệu chỉnh Holm (p10-01)`.
> `sha256(scripts/pairwise_matrix.py)` = `a5296954961681b64d45690444dadc0ea5605ccf964bc9115779b141bc0e3159` (in ra ở dòng
> `công cụ:` của mọi lượt chạy và trong JSON `tool.sha256`). Nhánh đích của phiên là `t/p10-01` (theo điều phối
> `task-p10-01`), không phải `p10/eval-metrics`; nội dung commit y như yêu cầu.

**Lệnh.** `uv run python scripts/pairwise_matrix.py --budget {n10|equal-token} NAME=PATH … [--allow-subset] [--out j.json]`.
`--budget` quyết định họ cấu hình đăng ký (n10 = 11 cấu hình/55 cặp, equal-token = 12/66) **và** khoá metric: equal-token
đọc `recall@<max(k)>` của từng tệp dưới tên `recall@k_arm` (tiền lệ `compare_arms --recall-at-k`), JSON ghi
`key_a`/`key_b` từng cặp.

**Bảng chạy thật (2 tệp, cùng mẫu số).** `artifacts/p6-rq4/a0-n10.json` + `a1-n10.json`, seed 20261008, 1 000 mẫu,
`family_size=1` mỗi họ (chạy tập con vì họ đủ 11 cấu hình là việc của ticket 08a):

| metric | cặp | Δ (a−b) | CI95 thô | p thô | p Holm | nhãn |
|---|---|---:|---|---:|---:|---|
| recall@10 | A0 − A1 | -0.0549 | [-0.0922, -0.0216] | 0.000 | 0.000 | kém |
| recall@5 | A0 − A1 | -0.0451 | [-0.0804, -0.0137] | 0.008 | 0.008 | kém |
| mrr | A0 − A1 | -0.0278 | [-0.0523, -0.0034] | 0.024 | 0.024 | kém |
| ndcg@10 | A0 − A1 | -0.0414 | [-0.0635, -0.0200] | 0.000 | 0.000 | kém |
| recall@10@0.5 | A0 − A1 | -0.0549 | [-0.0922, -0.0216] | 0.000 | 0.000 | kém |

**Bảng dev 8 arm thật (28 cặp/họ, `--budget n10 --allow-subset`, 6,3 s).** A0–A3b từ `artifacts/p6-rq4/*-n10.json`,
A4–A6 từ `artifacts/p6-strategy/*-n10.json` (thiếu A7/A9/A10 — chưa có artifact). Mẫu số chung **255 câu / 334 gold
tuple / 237 provision**; họ `recall@10`, `family_size=28`:

| cặp | Δ (a−b) | CI95 thô | p thô | p Holm | nhãn |
|---|---:|---|---:|---:|---|
| A0 − A1 | -0.0549 | [-0.0922, -0.0216] | 0.000 | 0.000 | kém |
| A0 − A2 | +0.0059 | [-0.0392, +0.0529] | 0.792 | 1.000 | không tách được ở n = 255 |
| A0 − A3 | -0.1549 | [-0.2118, -0.1039] | 0.000 | 0.000 | kém |
| A0 − A3b | -0.1392 | [-0.1882, -0.0941] | 0.000 | 0.000 | kém |
| A0 − A4 | +0.0059 | [-0.0392, +0.0490] | 0.792 | 1.000 | không tách được ở n = 255 |
| A0 − A5 | +0.0235 | [-0.0176, +0.0647] | 0.286 | 1.000 | không tách được ở n = 255 |
| A0 − A6 | +0.0235 | [-0.0196, +0.0706] | 0.358 | 1.000 | không tách được ở n = 255 |
| A1 − A2 | +0.0608 | [+0.0118, +0.1118] | 0.020 | 0.240 | không tách được ở n = 255 |
| A1 − A3 | -0.1000 | [-0.1451, -0.0549] | 0.000 | 0.000 | kém |
| A1 − A3b | -0.0843 | [-0.1216, -0.0451] | 0.000 | 0.000 | kém |
| A1 − A4 | +0.0608 | [+0.0137, +0.1078] | 0.008 | 0.104 | không tách được ở n = 255 |
| A1 − A5 | +0.0784 | [+0.0314, +0.1255] | 0.002 | 0.030 | hơn |
| A1 − A6 | +0.0784 | [+0.0314, +0.1255] | 0.002 | 0.030 | hơn |
| A2 − A3 | -0.1608 | [-0.2118, -0.1157] | 0.000 | 0.000 | kém |
| A2 − A3b | -0.1451 | [-0.1941, -0.1020] | 0.000 | 0.000 | kém |
| A2 − A4 | +0.0000 | [-0.0353, +0.0333] | 1.000 | 1.000 | không tách được ở n = 255 |
| A2 − A5 | +0.0176 | [-0.0157, +0.0510] | 0.340 | 1.000 | không tách được ở n = 255 |
| A2 − A6 | +0.0176 | [-0.0176, +0.0510] | 0.396 | 1.000 | không tách được ở n = 255 |
| A3 − A3b | +0.0157 | [-0.0235, +0.0569] | 0.454 | 1.000 | không tách được ở n = 255 |
| A3 − A4 | +0.1608 | [+0.1059, +0.2157] | 0.000 | 0.000 | hơn |
| A3 − A5 | +0.1784 | [+0.1255, +0.2373] | 0.000 | 0.000 | hơn |
| A3 − A6 | +0.1784 | [+0.1196, +0.2373] | 0.000 | 0.000 | hơn |
| A3b − A4 | +0.1451 | [+0.0961, +0.1941] | 0.000 | 0.000 | hơn |
| A3b − A5 | +0.1627 | [+0.1118, +0.2157] | 0.000 | 0.000 | hơn |
| A3b − A6 | +0.1627 | [+0.1157, +0.2118] | 0.000 | 0.000 | hơn |
| A4 − A5 | +0.0176 | [-0.0196, +0.0569] | 0.370 | 1.000 | không tách được ở n = 255 |
| A4 − A6 | +0.0176 | [-0.0196, +0.0569] | 0.384 | 1.000 | không tách được ở n = 255 |
| A5 − A6 | +0.0000 | [-0.0314, +0.0333] | 0.960 | 1.000 | không tách được ở n = 255 |

Trung bình `recall@10`: A0=0,4667 · A1=0,5216 · A2=0,4608 · A3=0,6216 · A3b=0,6059 · A4=0,4608 · A5=0,4431 · A6=0,4431
(khớp bảng B12 của ADR-0033 cho A0/A2/A4/A5/A6).

**Đã đo thêm (không phải lượt đăng ký, chỉ để thấy công cụ chạy được):**
- equal-token 8 arm: `k_arm` = 12/7/5/5/5/5/5/5 ⇒ họ `recall@5` bị **bỏ qua kèm lý do** (`A0 thiếu khoá 'recall@5'`,
  `A1 thiếu khoá 'recall@5'`) vì lượt chạy chỉ tính `recall@k` cho `k` trong `--k`; 4 họ còn lại chạy 28 cặp.
- Từ chối: thiếu cấu hình mà không có cờ ⇒ exit 1 kèm `C(11,2) = 55 cặp`; `A8` ở `--budget n10` ⇒ exit 1 (ADR-0033 B2);
  tệp không `--drop-gold` ⇒ exit 1 kèm `thiếu khoá mẫu số 'gold_tuples'` + đường dẫn; tệp nhiều biến thể ⇒ exit 1.

**Chưa làm (thuộc ticket 08a):** lượt đăng ký đủ 66/55 cặp cho 12 cấu hình, và ma trận A7/A9/A10 khi có artifact.

## Comments
