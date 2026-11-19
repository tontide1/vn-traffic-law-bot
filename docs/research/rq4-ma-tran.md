# Ma trận RQ4 — 12 cấu hình × hai ngân sách (P10-08a)

Số của lượt so **mọi cặp** giữa 12 cấu hình chunking của ADR-0033 (A0–A10 + biến thể A3b), hiệu chỉnh Holm riêng từng metric và từng ngân sách (ADR-0033 B5). Tệp này là **bản tổng hợp đã commit**; ma trận đầy đủ (**605 hàng: 5 họ × 55 cặp + 5 họ × 66 cặp**, kèm CI95 từng cặp) nằm ở `artifacts/p10-08a/{n10,equal-token-5fam}.json` (gitignored) và stdout ở `*.log` cùng thư mục; `equal-token.json` là bản **4 họ** trước khi đo bổ sung `recall@5`, giữ để đối chiếu. Bảng quyết định sáu cột là việc của ticket `08b`; tệp này chỉ ghi số + luật đọc.

## 0. Lệnh, công cụ, mẫu số

```bash
# N = 10 chunk (11 cấu hình ⇒ C(11,2) = 55 cặp; A8 vắng — ADR-0033 B2)
uv run python scripts/pairwise_matrix.py --budget n10 \
  A0=artifacts/p6-rq4/a0-n10.json A1=artifacts/p6-rq4/a1-n10.json \
  A2=artifacts/p6-rq4/a2-n10.json A3=artifacts/p6-rq4/a3-n10.json \
  A3b=artifacts/p6-rq4/a3b-n10.json A4=artifacts/p6-strategy/A4-n10.json \
  A5=artifacts/p6-strategy/A5-n10.json A6=artifacts/p6-strategy/A6-n10.json \
  A7=artifacts/p10-strategy/A7/A7-n10.json A9=artifacts/p10-strategy/A9/A9-n10.json \
  A10=artifacts/p10-strategy/A10/A10-n10.json --out artifacts/p10-08a/n10.json

# equal-token ~2.000 (12 cấu hình ⇒ C(12,2) = 66 cặp)
# A0/A1/A7/A8/A9/A10 đọc tệp đo bổ sung `eq-r5-*` (`--k 5,<k_arm>`): tệp gốc không có
# khoá `recall@5` nên họ đó từng bị bỏ qua (p10-fix F2). Các khoá cũ trong tệp mới
# **không đổi giá trị** — chỉ thêm `recall@5`.
uv run python scripts/pairwise_matrix.py --budget equal-token \
  A0=artifacts/p10-08a/eq-r5-A0.json A1=artifacts/p10-08a/eq-r5-A1.json \
  A2=artifacts/p6-rq4/a2-eq.json A3=artifacts/p6-rq4/a3-eq.json \
  A3b=artifacts/p6-rq4/a3b-eq.json A4=artifacts/p6-strategy/A4-eq.json \
  A5=artifacts/p6-strategy/A5-eq.json A6=artifacts/p6-strategy/A6-eq.json \
  A7=artifacts/p10-08a/eq-r5-A7.json A8=artifacts/p10-08a/eq-r5-A8.json \
  A9=artifacts/p10-08a/eq-r5-A9.json A10=artifacts/p10-08a/eq-r5-A10.json \
  --out artifacts/p10-08a/equal-token-5fam.json
```

`sha256(scripts/pairwise_matrix.py)` = `a5296954961681b64d45690444dadc0ea5605ccf964bc9115779b141bc0e3159` (in ở dòng `công cụ:` và trong `tool.sha256` của JSON) — trùng hash đã ghi ở ticket `01`, tức công cụ không bị sửa sau khi có số. Seed 20261008, 1 000 mẫu bootstrap, resample **câu**; `--allow-subset` **không** dùng cho hai lượt này (`subset: false`, `missing: []`).

Mẫu số chung của **cả 12** cấu hình, đọc từ chính tệp `--out` (ADR-0033 B1): **255 câu / 334 gold tuple / 237 provision gold duy nhất**, `drop_gold` = `151/2024/NĐ-CP:Điều25.Khoản1`. Công cụ abort nếu lệch.

## 1. Trung bình mỗi metric, mỗi ngân sách

### 1.1 `N = 10` chunk (11 cấu hình)

| arm | k | recall@10 | recall@5 | mrr | ndcg@10 | recall@10@0.5 |
|---|---:|---:|---:|---:|---:|---:|
| A0 | [5, 10] | 0,4667 | 0,3725 | 0,3149 | 0,3402 | 0,4667 |
| A1 | [5, 10] | 0,5216 | 0,4176 | 0,3427 | 0,3816 | 0,5216 |
| A2 | [5, 10] | 0,4608 | 0,3529 | 0,2820 | 0,3218 | 0,4667 |
| A3 | [5, 10] | 0,6216 | 0,4882 | 0,3773 | 0,4286 | 0,6314 |
| A3b | [5, 10] | 0,6059 | 0,4569 | 0,3641 | 0,4136 | 0,6255 |
| A4 | [5, 10] | 0,4608 | 0,3667 | 0,2800 | 0,3207 | 0,4686 |
| A5 | [5, 10] | 0,4431 | 0,3529 | 0,3122 | 0,3395 | 0,4510 |
| A6 | [5, 10] | 0,4431 | 0,3725 | 0,2836 | 0,3222 | 0,4510 |
| A7 | [5, 10] | 0,4647 | 0,3588 | 0,3120 | 0,3417 | 0,4686 |
| A9 | [5, 10] | 0,5275 | 0,4196 | 0,3557 | 0,3813 | 0,5275 |
| A10 | [5, 10] | 0,4275 | 0,3137 | 0,2501 | 0,2848 | 0,4275 |

### 1.2 equal-token ~2.000 (12 cấu hình)

| arm | k | recall@k_arm | recall@5 | mrr | ndcg@10 | recall@k_arm@0.5 |
|---|---:|---:|---:|---:|---:|---:|
| A0 | [5, 12] | 0,4980 | 0,3725 | 0,3178 | 0,3403 | 0,4980 |
| A1 | [5, 7] | 0,4745 | 0,4176 | 0,3371 | 0,3668 | 0,4745 |
| A2 | [5] | 0,3510 | 0,3510 | 0,2657 | 0,2845 | 0,3549 |
| A3 | [5] | 0,4941 | 0,4941 | 0,3591 | 0,3852 | 0,5059 |
| A3b | [5] | 0,4549 | 0,4549 | 0,3416 | 0,3618 | 0,4667 |
| A4 | [5] | 0,3686 | 0,3686 | 0,2675 | 0,2902 | 0,3804 |
| A5 | [5] | 0,3490 | 0,3490 | 0,2986 | 0,3061 | 0,3490 |
| A6 | [5] | 0,3706 | 0,3706 | 0,2726 | 0,2975 | 0,3765 |
| A7 | [5, 6] | 0,3922 | 0,3549 | 0,3026 | 0,3175 | 0,3941 |
| A8 | [5, 25] | 0,5647 | 0,3510 | 0,3095 | 0,3210 | 0,5647 |
| A9 | [5, 7] | 0,4647 | 0,4235 | 0,3478 | 0,3614 | 0,4647 |
| A10 | [5, 12] | 0,4588 | 0,3137 | 0,2543 | 0,2869 | 0,4588 |

`k_arm` của equal-token: A0=[12], A1=[7], A2=[5], A3=[5], A3b=[5], A4=[5], A5=[5], A6=[5], A7=[6], A8=[25], A9=[7], A10=[12] (khoá thật: recall@12, recall@25, recall@5, recall@6, recall@7). Sáu cấu hình `k_arm ≠ 5` được **đo bổ sung** bằng `--k 5,<k_arm>` (p10-fix F2) nên tệp của chúng có cả `recall@5`; các khoá cũ trong tệp mới trùng **từng giá trị** với tệp đã công bố (0 ô lệch), nên họ `recall@5` là **cùng một lượt truy hồi** chứ không phải lần đo khác cấu hình.

Lưu ý đọc `recall@5` của A8: nó là 5 **parent** đầu, không phải 5 chunk — cùng cảnh báo với hàng A8 ở cột `recall@k_arm`.

`A8` ở equal-token xếp hạng theo **parent** với `k = 25` parent (ADR-0033 B2/B3), nên hàng A8 của bảng 1.2 không cùng đơn vị với 11 hàng còn lại — đọc số phải kèm câu đó, không được trích như "A8 hơn A0".

## 2. Ma trận `N = 10` chunk — `recall@10`, đủ 55 cặp

Chép nguyên văn stdout của công cụ (dấu thập phân là dấu chấm, đúng như `pairwise_matrix.py` in ra). `family_size=55`.

| cặp | Δ (a−b) | CI95 thô | p thô | p Holm | nhãn |
|---|---:|---|---:|---:|---|
| A0 − A1 | -0.0549 | [-0.0922, -0.0216] | 0.000 | 0.000 | kém |
| A0 − A2 | +0.0059 | [-0.0392, +0.0529] | 0.792 | 1.000 | không tách được ở n = 255 |
| A0 − A3 | -0.1549 | [-0.2118, -0.1039] | 0.000 | 0.000 | kém |
| A0 − A3b | -0.1392 | [-0.1882, -0.0941] | 0.000 | 0.000 | kém |
| A0 − A4 | +0.0059 | [-0.0392, +0.0490] | 0.792 | 1.000 | không tách được ở n = 255 |
| A0 − A5 | +0.0235 | [-0.0176, +0.0647] | 0.286 | 1.000 | không tách được ở n = 255 |
| A0 − A6 | +0.0235 | [-0.0196, +0.0706] | 0.358 | 1.000 | không tách được ở n = 255 |
| A0 − A7 | +0.0020 | [-0.0451, +0.0471] | 0.978 | 1.000 | không tách được ở n = 255 |
| A0 − A9 | -0.0608 | [-0.1020, -0.0216] | 0.002 | 0.074 | không tách được ở n = 255 |
| A0 − A10 | +0.0392 | [+0.0059, +0.0725] | 0.022 | 0.572 | không tách được ở n = 255 |
| A1 − A2 | +0.0608 | [+0.0118, +0.1118] | 0.020 | 0.540 | không tách được ở n = 255 |
| A1 − A3 | -0.1000 | [-0.1451, -0.0549] | 0.000 | 0.000 | kém |
| A1 − A3b | -0.0843 | [-0.1216, -0.0451] | 0.000 | 0.000 | kém |
| A1 − A4 | +0.0608 | [+0.0137, +0.1078] | 0.008 | 0.232 | không tách được ở n = 255 |
| A1 − A5 | +0.0784 | [+0.0314, +0.1255] | 0.002 | 0.074 | không tách được ở n = 255 |
| A1 − A6 | +0.0784 | [+0.0314, +0.1255] | 0.002 | 0.074 | không tách được ở n = 255 |
| A1 − A7 | +0.0569 | [+0.0118, +0.1020] | 0.016 | 0.448 | không tách được ở n = 255 |
| A1 − A9 | -0.0059 | [-0.0510, +0.0471] | 0.856 | 1.000 | không tách được ở n = 255 |
| A1 − A10 | +0.0941 | [+0.0569, +0.1333] | 0.000 | 0.000 | hơn |
| A2 − A3 | -0.1608 | [-0.2118, -0.1157] | 0.000 | 0.000 | kém |
| A2 − A3b | -0.1451 | [-0.1941, -0.1020] | 0.000 | 0.000 | kém |
| A2 − A4 | +0.0000 | [-0.0353, +0.0333] | 1.000 | 1.000 | không tách được ở n = 255 |
| A2 − A5 | +0.0176 | [-0.0157, +0.0510] | 0.340 | 1.000 | không tách được ở n = 255 |
| A2 − A6 | +0.0176 | [-0.0176, +0.0510] | 0.396 | 1.000 | không tách được ở n = 255 |
| A2 − A7 | -0.0039 | [-0.0373, +0.0255] | 0.752 | 1.000 | không tách được ở n = 255 |
| A2 − A9 | -0.0667 | [-0.1275, -0.0059] | 0.022 | 0.572 | không tách được ở n = 255 |
| A2 − A10 | +0.0333 | [-0.0216, +0.0882] | 0.260 | 1.000 | không tách được ở n = 255 |
| A3 − A3b | +0.0157 | [-0.0235, +0.0569] | 0.454 | 1.000 | không tách được ở n = 255 |
| A3 − A4 | +0.1608 | [+0.1059, +0.2157] | 0.000 | 0.000 | hơn |
| A3 − A5 | +0.1784 | [+0.1255, +0.2373] | 0.000 | 0.000 | hơn |
| A3 − A6 | +0.1784 | [+0.1196, +0.2373] | 0.000 | 0.000 | hơn |
| A3 − A7 | +0.1569 | [+0.1020, +0.2118] | 0.000 | 0.000 | hơn |
| A3 − A9 | +0.0941 | [+0.0392, +0.1490] | 0.002 | 0.074 | không tách được ở n = 255 |
| A3 − A10 | +0.1941 | [+0.1431, +0.2490] | 0.000 | 0.000 | hơn |
| A3b − A4 | +0.1451 | [+0.0961, +0.1941] | 0.000 | 0.000 | hơn |
| A3b − A5 | +0.1627 | [+0.1118, +0.2157] | 0.000 | 0.000 | hơn |
| A3b − A6 | +0.1627 | [+0.1157, +0.2118] | 0.000 | 0.000 | hơn |
| A3b − A7 | +0.1412 | [+0.0980, +0.1882] | 0.000 | 0.000 | hơn |
| A3b − A9 | +0.0784 | [+0.0333, +0.1294] | 0.004 | 0.124 | không tách được ở n = 255 |
| A3b − A10 | +0.1784 | [+0.1275, +0.2275] | 0.000 | 0.000 | hơn |
| A4 − A5 | +0.0176 | [-0.0196, +0.0569] | 0.370 | 1.000 | không tách được ở n = 255 |
| A4 − A6 | +0.0176 | [-0.0196, +0.0569] | 0.384 | 1.000 | không tách được ở n = 255 |
| A4 − A7 | -0.0039 | [-0.0373, +0.0294] | 0.822 | 1.000 | không tách được ở n = 255 |
| A4 − A9 | -0.0667 | [-0.1196, -0.0098] | 0.022 | 0.572 | không tách được ở n = 255 |
| A4 − A10 | +0.0333 | [-0.0157, +0.0824] | 0.214 | 1.000 | không tách được ở n = 255 |
| A5 − A6 | +0.0000 | [-0.0314, +0.0333] | 0.960 | 1.000 | không tách được ở n = 255 |
| A5 − A7 | -0.0216 | [-0.0569, +0.0078] | 0.198 | 1.000 | không tách được ở n = 255 |
| A5 − A9 | -0.0843 | [-0.1373, -0.0314] | 0.002 | 0.074 | không tách được ở n = 255 |
| A5 − A10 | +0.0157 | [-0.0314, +0.0647] | 0.568 | 1.000 | không tách được ở n = 255 |
| A6 − A7 | -0.0216 | [-0.0529, +0.0078] | 0.148 | 1.000 | không tách được ở n = 255 |
| A6 − A9 | -0.0843 | [-0.1392, -0.0275] | 0.004 | 0.124 | không tách được ở n = 255 |
| A6 − A10 | +0.0157 | [-0.0294, +0.0627] | 0.536 | 1.000 | không tách được ở n = 255 |
| A7 − A9 | -0.0627 | [-0.1176, -0.0039] | 0.032 | 0.736 | không tách được ở n = 255 |
| A7 − A10 | +0.0373 | [-0.0098, +0.0863] | 0.128 | 1.000 | không tách được ở n = 255 |
| A9 − A10 | +0.1000 | [+0.0510, +0.1471] | 0.002 | 0.074 | không tách được ở n = 255 |

## 3. Ma trận equal-token — `recall@k_arm`, đủ 66 cặp

`recall@k_arm` = `recall@<max(k)>` của **từng** tệp (A0/A10 `k=12`, A1/A9 `k=7`, A2/A3/A3b/A4/A5/A6 `k=5`, A7 `k=6`, A8 `k=25` parent); JSON ghi `key_a`/`key_b` từng cặp. `family_size=66`.

| cặp | Δ (a−b) | CI95 thô | p thô | p Holm | nhãn |
|---|---:|---|---:|---:|---|
| A0 − A1 | +0.0235 | [-0.0098, +0.0549] | 0.192 | 1.000 | không tách được ở n = 255 |
| A0 − A2 | +0.1471 | [+0.1000, +0.1980] | 0.000 | 0.000 | hơn |
| A0 − A3 | +0.0039 | [-0.0471, +0.0549] | 0.906 | 1.000 | không tách được ở n = 255 |
| A0 − A3b | +0.0431 | [-0.0020, +0.0980] | 0.074 | 1.000 | không tách được ở n = 255 |
| A0 − A4 | +0.1294 | [+0.0784, +0.1784] | 0.000 | 0.000 | hơn |
| A0 − A5 | +0.1490 | [+0.1039, +0.2020] | 0.000 | 0.000 | hơn |
| A0 − A6 | +0.1275 | [+0.0824, +0.1765] | 0.000 | 0.000 | hơn |
| A0 − A7 | +0.1059 | [+0.0608, +0.1490] | 0.000 | 0.000 | hơn |
| A0 − A8 | -0.0667 | [-0.1078, -0.0275] | 0.002 | 0.066 | không tách được ở n = 255 |
| A0 − A9 | +0.0333 | [-0.0176, +0.0843] | 0.184 | 1.000 | không tách được ở n = 255 |
| A0 − A10 | +0.0392 | [+0.0098, +0.0706] | 0.012 | 0.312 | không tách được ở n = 255 |
| A1 − A2 | +0.1235 | [+0.0804, +0.1745] | 0.000 | 0.000 | hơn |
| A1 − A3 | -0.0196 | [-0.0647, +0.0275] | 0.408 | 1.000 | không tách được ở n = 255 |
| A1 − A3b | +0.0196 | [-0.0275, +0.0725] | 0.418 | 1.000 | không tách được ở n = 255 |
| A1 − A4 | +0.1059 | [+0.0588, +0.1549] | 0.000 | 0.000 | hơn |
| A1 − A5 | +0.1255 | [+0.0784, +0.1745] | 0.000 | 0.000 | hơn |
| A1 − A6 | +0.1039 | [+0.0588, +0.1549] | 0.000 | 0.000 | hơn |
| A1 − A7 | +0.0824 | [+0.0353, +0.1314] | 0.000 | 0.000 | hơn |
| A1 − A8 | -0.0902 | [-0.1333, -0.0451] | 0.000 | 0.000 | kém |
| A1 − A9 | +0.0098 | [-0.0373, +0.0608] | 0.696 | 1.000 | không tách được ở n = 255 |
| A1 − A10 | +0.0157 | [-0.0216, +0.0510] | 0.420 | 1.000 | không tách được ở n = 255 |
| A2 − A3 | -0.1431 | [-0.1882, -0.1039] | 0.000 | 0.000 | kém |
| A2 − A3b | -0.1039 | [-0.1529, -0.0588] | 0.000 | 0.000 | kém |
| A2 − A4 | -0.0176 | [-0.0490, +0.0137] | 0.276 | 1.000 | không tách được ở n = 255 |
| A2 − A5 | +0.0020 | [-0.0333, +0.0373] | 0.956 | 1.000 | không tách được ở n = 255 |
| A2 − A6 | -0.0196 | [-0.0569, +0.0157] | 0.288 | 1.000 | không tách được ở n = 255 |
| A2 − A7 | -0.0412 | [-0.0784, -0.0078] | 0.016 | 0.400 | không tách được ở n = 255 |
| A2 − A8 | -0.2137 | [-0.2667, -0.1608] | 0.000 | 0.000 | kém |
| A2 − A9 | -0.1137 | [-0.1686, -0.0627] | 0.000 | 0.000 | kém |
| A2 − A10 | -0.1078 | [-0.1627, -0.0569] | 0.000 | 0.000 | kém |
| A3 − A3b | +0.0392 | [-0.0039, +0.0882] | 0.090 | 1.000 | không tách được ở n = 255 |
| A3 − A4 | +0.1255 | [+0.0784, +0.1765] | 0.000 | 0.000 | hơn |
| A3 − A5 | +0.1451 | [+0.0980, +0.1980] | 0.000 | 0.000 | hơn |
| A3 − A6 | +0.1235 | [+0.0784, +0.1706] | 0.000 | 0.000 | hơn |
| A3 − A7 | +0.1020 | [+0.0510, +0.1510] | 0.000 | 0.000 | hơn |
| A3 − A8 | -0.0706 | [-0.1275, -0.0176] | 0.008 | 0.216 | không tách được ở n = 255 |
| A3 − A9 | +0.0294 | [-0.0294, +0.0843] | 0.314 | 1.000 | không tách được ở n = 255 |
| A3 − A10 | +0.0353 | [-0.0176, +0.0863] | 0.200 | 1.000 | không tách được ở n = 255 |
| A3b − A4 | +0.0863 | [+0.0333, +0.1373] | 0.000 | 0.000 | hơn |
| A3b − A5 | +0.1059 | [+0.0588, +0.1588] | 0.000 | 0.000 | hơn |
| A3b − A6 | +0.0843 | [+0.0373, +0.1373] | 0.002 | 0.066 | không tách được ở n = 255 |
| A3b − A7 | +0.0627 | [+0.0157, +0.1157] | 0.016 | 0.400 | không tách được ở n = 255 |
| A3b − A8 | -0.1098 | [-0.1627, -0.0588] | 0.000 | 0.000 | kém |
| A3b − A9 | -0.0098 | [-0.0627, +0.0431] | 0.696 | 1.000 | không tách được ở n = 255 |
| A3b − A10 | -0.0039 | [-0.0588, +0.0431] | 0.848 | 1.000 | không tách được ở n = 255 |
| A4 − A5 | +0.0196 | [-0.0196, +0.0608] | 0.366 | 1.000 | không tách được ở n = 255 |
| A4 − A6 | -0.0020 | [-0.0373, +0.0373] | 0.930 | 1.000 | không tách được ở n = 255 |
| A4 − A7 | -0.0235 | [-0.0569, +0.0078] | 0.168 | 1.000 | không tách được ở n = 255 |
| A4 − A8 | -0.1961 | [-0.2490, -0.1431] | 0.000 | 0.000 | kém |
| A4 − A9 | -0.0961 | [-0.1549, -0.0412] | 0.000 | 0.000 | kém |
| A4 − A10 | -0.0902 | [-0.1412, -0.0412] | 0.002 | 0.066 | không tách được ở n = 255 |
| A5 − A6 | -0.0216 | [-0.0529, +0.0059] | 0.168 | 1.000 | không tách được ở n = 255 |
| A5 − A7 | -0.0431 | [-0.0765, -0.0078] | 0.016 | 0.400 | không tách được ở n = 255 |
| A5 − A8 | -0.2157 | [-0.2706, -0.1627] | 0.000 | 0.000 | kém |
| A5 − A9 | -0.1157 | [-0.1706, -0.0627] | 0.000 | 0.000 | kém |
| A5 − A10 | -0.1098 | [-0.1608, -0.0588] | 0.000 | 0.000 | kém |
| A6 − A7 | -0.0216 | [-0.0510, +0.0039] | 0.114 | 1.000 | không tách được ở n = 255 |
| A6 − A8 | -0.1941 | [-0.2471, -0.1431] | 0.000 | 0.000 | kém |
| A6 − A9 | -0.0941 | [-0.1510, -0.0412] | 0.000 | 0.000 | kém |
| A6 − A10 | -0.0882 | [-0.1412, -0.0373] | 0.002 | 0.066 | không tách được ở n = 255 |
| A7 − A8 | -0.1725 | [-0.2255, -0.1216] | 0.000 | 0.000 | kém |
| A7 − A9 | -0.0725 | [-0.1235, -0.0216] | 0.006 | 0.168 | không tách được ở n = 255 |
| A7 − A10 | -0.0667 | [-0.1137, -0.0216] | 0.004 | 0.116 | không tách được ở n = 255 |
| A8 − A9 | +0.1000 | [+0.0451, +0.1529] | 0.000 | 0.000 | hơn |
| A8 − A10 | +0.1059 | [+0.0608, +0.1529] | 0.000 | 0.000 | hơn |
| A9 − A10 | +0.0059 | [-0.0490, +0.0569] | 0.886 | 1.000 | không tách được ở n = 255 |

## 4. Các họ metric còn lại — số cặp theo nhãn và các cặp có phán quyết

Luật đọc số (ADR-0033 B5): nhãn `hơn`/`kém` **chỉ** khi p sau Holm < 0,05; CI95 báo **thô** (Holm hiệu chỉnh p, không hiệu chỉnh khoảng tin cậy — cấm gọi CI là "CI sau hiệu chỉnh"); cặp còn lại mang nhãn `không tách được ở n = 255`. Bảng dưới chỉ in các cặp **có** phán quyết; CI95 thô của chúng và toàn bộ cặp trong nhiễu ở `artifacts/p10-08a/*.json`.

| ngân sách | họ metric | family_size | hơn | kém | không tách được ở n = 255 |
|---|---|---:|---:|---:|---:|
| n10 | recall@10 | 55 | 11 | 7 | 37 |
| n10 | recall@5 | 55 | 12 | 3 | 40 |
| n10 | mrr | 55 | 13 | 5 | 37 |
| n10 | ndcg@10 | 55 | 16 | 5 | 34 |
| n10 | recall@10@0.5 | 55 | 12 | 7 | 36 |
| equal-token | recall@k_arm | 66 | 18 | 15 | 33 |
| equal-token | recall@5 | 66 | 13 | 4 | 49 |
| equal-token | mrr | 66 | 12 | 5 | 49 |
| equal-token | ndcg@10 | 66 | 16 | 4 | 46 |
| equal-token | recall@k_arm@0.5 | 66 | 19 | 15 | 32 |

### 4.1 `N = 10` — các cặp có phán quyết ở bốn họ phụ

**recall@5**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A3 | kém | -0.1157 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.0647 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.1039 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1353 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.1039 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.1216 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.1353 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.1157 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.1294 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.1745 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0902 | 0.000 | 0.000 |
| A3b − A5 | hơn | +0.1039 | 0.000 | 0.000 |
| A3b − A7 | hơn | +0.0980 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.1431 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.1059 | 0.000 | 0.000 |

**mrr**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A3 | kém | -0.0624 | 0.000 | 0.000 |
| A0 − A10 | hơn | +0.0648 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.0607 | 0.000 | 0.000 |
| A1 − A4 | hơn | +0.0628 | 0.000 | 0.000 |
| A1 − A6 | hơn | +0.0591 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.0927 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.0953 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.0821 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.0973 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.0651 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.0937 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.1272 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0841 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.0805 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.1140 | 0.000 | 0.000 |
| A4 − A9 | kém | -0.0758 | 0.000 | 0.000 |
| A6 − A9 | kém | -0.0721 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.1057 | 0.000 | 0.000 |

**ndcg@10**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A1 | kém | -0.0414 | 0.000 | 0.000 |
| A0 − A3 | kém | -0.0885 | 0.000 | 0.000 |
| A0 − A3b | kém | -0.0734 | 0.000 | 0.000 |
| A0 − A10 | hơn | +0.0553 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.0598 | 0.000 | 0.000 |
| A1 − A4 | hơn | +0.0609 | 0.000 | 0.000 |
| A1 − A6 | hơn | +0.0594 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.0968 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1068 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.0917 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.1080 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.0891 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.1065 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.0869 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.1438 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0929 | 0.000 | 0.000 |
| A3b − A5 | hơn | +0.0741 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.0914 | 0.000 | 0.000 |
| A3b − A7 | hơn | +0.0719 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.1287 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.0965 | 0.000 | 0.000 |

**recall@10@0.5**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A1 | kém | -0.0549 | 0.000 | 0.000 |
| A0 − A3 | kém | -0.1647 | 0.000 | 0.000 |
| A0 − A3b | kém | -0.1588 | 0.000 | 0.000 |
| A1 − A3 | kém | -0.1098 | 0.000 | 0.000 |
| A1 − A3b | kém | -0.1039 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.0941 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1647 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.1588 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.1627 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.1804 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.1804 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.1627 | 0.000 | 0.000 |
| A3 − A9 | hơn | +0.1039 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.2039 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.1569 | 0.000 | 0.000 |
| A3b − A5 | hơn | +0.1745 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.1745 | 0.000 | 0.000 |
| A3b − A7 | hơn | +0.1569 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.1980 | 0.000 | 0.000 |

### 4.2 equal-token — các cặp có phán quyết ở bốn họ phụ

**recall@5** (đo bổ sung, p10-fix F2 — cùng lượt truy hồi, chỉ khác `--k` có thêm 5)

Hàng **A8** ở họ này đếm **parent** (ADR-0033 B2), không so đơn vị với 11 hàng còn lại: `recall@5` của A8 là 5
parent đầu, không phải 5 chunk — hai cặp `A3 − A8` / `A3b − A8` dưới đây đọc kèm câu đó.

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A3 | kém | -0.1216 | 0.000 | 0.000 |
| A1 − A3 | kém | -0.0765 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.1039 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1431 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.1039 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.1255 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.1451 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.1235 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.1392 | 0.000 | 0.000 |
| A3 − A8 | hơn | +0.1431 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.1804 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0863 | 0.000 | 0.000 |
| A3b − A5 | hơn | +0.1059 | 0.000 | 0.000 |
| A3b − A7 | hơn | +0.1000 | 0.000 | 0.000 |
| A3b − A8 | hơn | +0.1039 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.1412 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.1098 | 0.000 | 0.000 |

**mrr**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A10 | hơn | +0.0635 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.0714 | 0.000 | 0.000 |
| A1 − A4 | hơn | +0.0696 | 0.000 | 0.000 |
| A1 − A6 | hơn | +0.0645 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.0828 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.0934 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.0759 | 0.000 | 0.000 |
| A2 − A9 | kém | -0.0821 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.0916 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.0865 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.1048 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0741 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.0690 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.0873 | 0.000 | 0.000 |
| A4 − A9 | kém | -0.0804 | 0.000 | 0.000 |
| A6 − A9 | kém | -0.0752 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.0935 | 0.000 | 0.000 |

**ndcg@10**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A10 | hơn | +0.0534 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.0823 | 0.000 | 0.000 |
| A1 − A4 | hơn | +0.0767 | 0.000 | 0.000 |
| A1 − A5 | hơn | +0.0608 | 0.000 | 0.000 |
| A1 − A6 | hơn | +0.0694 | 0.000 | 0.000 |
| A1 − A10 | hơn | +0.0800 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1006 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.0773 | 0.000 | 0.000 |
| A2 − A9 | kém | -0.0769 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.0950 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.0791 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.0877 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.0676 | 0.000 | 0.000 |
| A3 − A8 | hơn | +0.0641 | 0.000 | 0.000 |
| A3 − A10 | hơn | +0.0983 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0716 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.0643 | 0.000 | 0.000 |
| A3b − A10 | hơn | +0.0749 | 0.000 | 0.000 |
| A4 − A9 | kém | -0.0713 | 0.000 | 0.000 |
| A9 − A10 | hơn | +0.0745 | 0.000 | 0.000 |

**recall@k_arm@0.5**

| cặp | nhãn | Δ (a−b) | p thô | p Holm |
|---|---|---:|---:|---:|
| A0 − A2 | hơn | +0.1431 | 0.000 | 0.000 |
| A0 − A4 | hơn | +0.1176 | 0.000 | 0.000 |
| A0 − A5 | hơn | +0.1490 | 0.000 | 0.000 |
| A0 − A6 | hơn | +0.1216 | 0.000 | 0.000 |
| A0 − A7 | hơn | +0.1039 | 0.000 | 0.000 |
| A1 − A2 | hơn | +0.1196 | 0.000 | 0.000 |
| A1 − A4 | hơn | +0.0941 | 0.000 | 0.000 |
| A1 − A5 | hơn | +0.1255 | 0.000 | 0.000 |
| A1 − A6 | hơn | +0.0980 | 0.000 | 0.000 |
| A1 − A7 | hơn | +0.0804 | 0.000 | 0.000 |
| A1 − A8 | kém | -0.0902 | 0.000 | 0.000 |
| A2 − A3 | kém | -0.1510 | 0.000 | 0.000 |
| A2 − A3b | kém | -0.1118 | 0.000 | 0.000 |
| A2 − A8 | kém | -0.2098 | 0.000 | 0.000 |
| A2 − A9 | kém | -0.1098 | 0.000 | 0.000 |
| A2 − A10 | kém | -0.1039 | 0.000 | 0.000 |
| A3 − A4 | hơn | +0.1255 | 0.000 | 0.000 |
| A3 − A5 | hơn | +0.1569 | 0.000 | 0.000 |
| A3 − A6 | hơn | +0.1294 | 0.000 | 0.000 |
| A3 − A7 | hơn | +0.1118 | 0.000 | 0.000 |
| A3b − A4 | hơn | +0.0863 | 0.000 | 0.000 |
| A3b − A5 | hơn | +0.1176 | 0.000 | 0.000 |
| A3b − A6 | hơn | +0.0902 | 0.000 | 0.000 |
| A3b − A8 | kém | -0.0980 | 0.000 | 0.000 |
| A4 − A8 | kém | -0.1843 | 0.000 | 0.000 |
| A4 − A9 | kém | -0.0843 | 0.000 | 0.000 |
| A5 − A8 | kém | -0.2157 | 0.000 | 0.000 |
| A5 − A9 | kém | -0.1157 | 0.000 | 0.000 |
| A5 − A10 | kém | -0.1098 | 0.000 | 0.000 |
| A6 − A8 | kém | -0.1882 | 0.000 | 0.000 |
| A6 − A9 | kém | -0.0882 | 0.000 | 0.000 |
| A7 − A8 | kém | -0.1706 | 0.000 | 0.000 |
| A8 − A9 | hơn | +0.1000 | 0.000 | 0.000 |
| A8 − A10 | hơn | +0.1059 | 0.000 | 0.000 |

### 4.3 Họ `recall@5` ở equal-token — **đã đo** (p10-fix F2)

Trước khi sửa, họ này **bị bỏ qua kèm lý do** (stdout `A0 thiếu khoá 'recall@5', A1 …, A7 …, A8 …, A9 …, A10 …`): `eval_retrieval.py` chỉ tính `recall@k` cho `k` trong `--k` của lượt chạy, và sáu cấu hình có `k_arm ≠ 5` nên tệp của chúng không có khoá đó. Đã chạy bổ sung **sáu lượt truy hồi** với `--k 5,<k_arm>` (thuần máy, **$0** API) trên đúng artifact + collection đã có, `--drop-gold` như cũ, ghi ra **tệp mới** `artifacts/p10-08a/eq-r5-*.json` (không ghi đè tệp đã công bố). Ma trận equal-token vì vậy có **5 họ × 66 cặp = 330 hàng**, không còn 4 họ.

Ba phép kiểm chứng minh lượt đo bổ sung **không đổi phép so**: (1) `questions_scored`/`gold_tuples`/`unique_gold_provisions` = 255/334/237 ở cả 12 tệp; (2) mọi khoá **cũ** trong 6 tệp mới trùng **từng giá trị** với tệp đã công bố (0 ô lệch, so bằng `per_question`); (3) bốn họ còn lại của ma trận ra **y nguyên** từng cặp (diff/CI/p/p Holm/nhãn) so với bản 4 họ. Hệ quả: `p Holm` của bốn họ cũ **không** đổi (Holm hiệu chỉnh trong từng họ, không gộp giữa các họ).

## 5. Bảng chẩn đoán biên 12 hàng

Ba phép đếm của ADR-0029 §4 / ADR-0033 §4 (`cat_provision`, `missing_lead_in`, `money_kept`), đếm trên **artifact chunk** của từng cấu hình, không phải trên lượt truy hồi. Mốc so là `money_kept` của **A0 = 607/607** (ADR-0033 B6); con số **214/2.863 của ADR-0016 chỉ là tham chiếu** (mẫu số là *chunk* trong một phép mô phỏng 25 tệp HTML), không phải mốc, không được trừ hay chia với cột `money_kept`.

| arm | chunk | cắt giữa provision | mất lời dẫn Khoản | `money_kept` | tỷ lệ | nguồn số |
|---|---:|---:|---:|---:|---:|---|
| A0 | 3.190 | 0,34 % | 0,00 % | 607/607 | 1,0000 | `artifacts/p6-window/report.json` · tính lại khớp |
| A1 | 1.676 | 0,24 % | 0,00 % | 607/607 | 1,0000 | **tính lại** (report P6-01 không có hàng này) |
| A2 | 1.051 | 99,43 % | 57,75 % | 603/607 | 0,9934 | `artifacts/p6-window/report.json` · tính lại khớp |
| A3 | 1.051 | 99,43 % | 0,00 % | 607/607 | 1,0000 | `artifacts/p6-window/report.json` · tính lại khớp |
| A3b | 1.290 | 99,69 % | 0,00 % | 607/607 | 1,0000 | `artifacts/p6-window/report.json` · tính lại khớp |
| A4 | 943 | 99,68 % | 58,11 % | 568/607 | 0,9357 | `artifacts/p6-strategy/report.json` · tính lại khớp |
| A5 | 1.068 | 20,79 % | 51,78 % | 547/607 | 0,9012 | `artifacts/p6-strategy/report.json` · tính lại khớp |
| A6 | 1.156 | 99,39 % | 59,43 % | 351/607 | 0,5783 | `artifacts/p6-strategy/report.json` · tính lại khớp |
| A7 | 1.721 | 93,26 % | 37,94 % | 368/607 | 0,6063 | `artifacts/p10-strategy/A7/report.json` · tính lại khớp |
| A8 | 7.129 | 2,48 % | 0,00 % | 607/607 | 1,0000 | `artifacts/p10-strategy/report.json` · tính lại khớp |
| A9 | 3.190 | 0,34 % | 0,00 % | 607/607 | 1,0000 | **tính lại**; chunk cùng bộ với A0 (xem §5.1) |
| A10 | 3.190 | 0,34 % | 0,00 % | 607/607 | 1,0000 | **tính lại**; `chunks.jsonl` byte-identical A0 (xem §5.1) |

### 5.1 Arm không có hàng chẩn đoán trong `report.json`: tính lại bằng đúng hàm đã đăng ký

```bash
uv run python scripts/chunk_diagnostics.py --artifacts docs/corpus/artifacts --arm A0
uv run python scripts/chunk_diagnostics.py --artifacts artifacts/p6-a1 --arm A1
uv run python scripts/chunk_diagnostics.py --artifacts artifacts/p10-strategy/A9 --arm A9
uv run python scripts/chunk_diagnostics.py --artifacts artifacts/p10-strategy/A10 --arm A10
```

`scripts/chunk_diagnostics.py` **không** cài phép đếm mới: nó nạp `scripts/build_window_artifacts.py` và gọi đúng `_diagnose_a0` / `_diagnose_windows` / `_diagnose_leaves` đã sinh ra `report.json`. Phép kiểm của công cụ: chạy lại trên **9 arm đã có hàng trong `report.json`** (A0, A2, A3, A3b, A4, A5, A6, A7, A8) ra **đúng từng số** của report — kể cả A0, tức `607/607` + `0,003448` trùng số đã công bố ở P6-02.

- **A1**: `cat_provision` = 0,002387 (4/1.676 chunk `part="split"`), `missing_lead_in` = 0, `money_kept` 607/607. Lượt dựng A1 (`P6-03`) chỉ báo thống kê token, không có ba chẩn đoán biên; `P6-04` ghi nợ đúng hai cột đầu của A1 — nay đã có số.
- **A9**: `chunks.jsonl` có **cùng** 3.190 `chunk_id` theo cùng thứ tự, cùng `provision_id`, cùng `part` với A0; chỉ `text` khác (bồi cảnh đứng trước, text A0 nằm trong text A9 ở **3.190/3.190** chunk). Vì ba phép đếm chỉ đọc ranh giới + sự có mặt của text, A9 thừa hưởng đúng số của A0 — và số tính lại trên `chunks.jsonl` của A9 ra đúng như vậy.
- **A10**: `sha256(artifacts/p10-strategy/A10/chunks.jsonl)` = `612e86a1…bab4a06` = `sha256(docs/corpus/artifacts/chunks.jsonl)`, tức **đúng bộ chunk A0** (A10 chỉ đổi cách tạo vector, ADR-0033 B8). Ba phép đếm vì vậy bằng A0 từng số.
- **A8** báo thêm Parent-Child Coverage: `parent_coverage` = 1,0, `root_coverage` = 1,0, 3.600 parent, lá/parent trung vị 1 / p90 4 / max 19 (`artifacts/p10-strategy/report.json`).
- **A7** báo thêm ngưỡng đã dùng: Q90 = 0,892296 trên 9.795 câu; 35 câu phải chia đôi thành 76 mảnh, 25/41 ranh giới chia đôi rơi **giữa từ** (0,6098 — hệ quả đã đăng ký của `_halve`, ADR-0033 B4).

## 6. Ghi chú tái dùng số (ADR-0033 B12) và những câu bắt buộc đọc kèm

- **A0–A6 lấy lại từ lượt đã chạy**, không chạy lại: `artifacts/p6-rq4/{a0,a1,a2,a3,a3b}-{n10,eq}.json` (P6-04/P6-05) và `artifacts/p6-strategy/{A4,A5,A6}-{n10,eq}.json` (B12); bốn cấu hình mới (A7, A8, A9, A10) có tệp riêng trong `artifacts/p10-strategy/`. Ticket `08a` **không** chạy lại lượt đo nào và không tốn API. Lượt đo **bổ sung** duy nhất là sáu lượt truy hồi `--k 5,<k_arm>` của p10-fix F2 (thuần máy, $0) — chúng chỉ thêm khoá `recall@5`, không đổi giá trị khoá cũ nào (§4.3).
- **A8 không có ngân sách `N = 10` chunk** (ADR-0033 B2: xếp hạng theo parent, không cùng đơn vị) ⇒ họ 55 cặp, không phải 66. Đừng so hàng A8 của bảng 1.2 với 11 hàng còn lại.
- **Δ của A8 trộn hai hiệu ứng** (ranh giới cắt + đơn vị xếp hạng, ADR-0033 B3) — mọi câu về A8 phải nêu.
- **Cặp trong nhiễu**: nhãn `không tách được ở n = 255`, **không** được viết thành "A bằng B". Số cặp trong nhiễu theo họ ở bảng §4 (37/55 và 40/55 ở `N = 10`; 33/66 … 49/66 ở equal-token) — hiệu chỉnh bội 55–66 phép so là mạnh, nên đây là kết quả, không phải lỗi (ADR-0033 §Considered Options).
- **Đối chiếu với số đã công bố**: trung bình `recall@10` của A0 0,4667 · A2 0,4608 · A4 0,4608 · A5 0,4431 · A6 0,4431 trùng bảng B12 của ADR-0033; cặp A0 − A1 ra đúng Δ −0,0549 [−0,0922, −0,0216] như bảng chạy thật ở ticket `01` (cùng seed ⇒ cùng số).
- **A10 là kết quả âm so mốc A0** và cách đọc phải đúng: trung bình `recall@10` của A10 0,4275 so A0 0,4667, nhưng **cặp A0 − A10 nằm trong nhiễu** (Δ +0,0392, CI thô [+0,0059, +0,0725], p thô 0,022 ⇒ p Holm **0,572**) nên chỉ được ghi `không tách được ở n = 255` — đây là ví dụ rõ nhất của việc hiệu chỉnh bội 55 phép so. Ở `mrr` thì A0 **hơn** A10 có ý nghĩa (Δ +0,0648, p Holm 0,000). Báo cáo nguyên, không diễn giải lại (ADR-0019).

## 6b. Bảng quyết định RQ4 — chốt 19/11/2026 (vé `p10/08b`)

Sáu cột theo ADR-0032 mục 2; cột `phán quyết` chỉ dùng ba giá trị đã đăng ký. **Chất lượng** = trung bình `recall` của họ chính
(`recall@10` ở `N = 10`, `recall@k_arm` ở equal-token), **Δ = arm − A0** và **p sau Holm** của cặp với mốc `A0` (§2, §3 — họ 11
cấu hình ở `N = 10`, 12 ở equal-token). **Độ trễ** = p50/p95 của `latency_ms` **từng câu** trong lượt đo, cùng hàm `pct` ở §0
(gồm nạp model ở câu đầu ⇒ p95 là **cận trên**). **Tiền** = **$0** ở mọi arm: truy hồi offline, nhúng cục bộ, không gọi API lúc
chạy; A9 có chi phí **một lần** khi dựng artifact (LLM viết context), không phải chi phí truy vấn. Mẫu số chung: **255 câu /
334 gold tuple / 237 provision gold duy nhất** (§0).

### `N = 10` chunk — ngân sách của sản phẩm (ADR-0029)

| lựa chọn | đổi cái gì | chất lượng (mean · Δ so A0 · p Holm) | độ trễ p50/p95 | tiền | phán quyết |
|---|---|---|---|---|---|
| **A0** structure-based = **mốc** | cắt: cây provision `(512, 768, 1024)` | 0,4667 · mốc | 131 / 265 ms | $0 | **chọn** — mặc định đang ship |
| **A1** như A0, trần mở | cắt: `(1024, 768, 1024)` | 0,5216 · **+0,0549** · p=0,000 | 110 / 221 ms | $0 | **chọn** — hơn mốc |
| **A2** sliding window | cắt: 512, chồng 50, **không header** | 0,4608 · −0,0059 · p=1,000 | 99 / 201 ms | $0 | **không chọn** — hoà về chất lượng nhưng bị cổng cứng ADR-0029 loại: mất **57,75 %** lời dẫn Khoản |
| **A3** sliding + header | cắt + nội dung: như A2, header **ngoài** trần | **0,6216** · **+0,1549** · p=0,000 | 99 / 192 ms | $0 | **chọn** — hơn mốc mạnh nhất; ứng viên mặc định P11 |
| **A3b** như A3, header trong trần | cắt + nội dung: header tính trong 512 | 0,6059 · **+0,1392** · p=0,000 | 103 / 207 ms | $0 | **chọn** — hơn mốc; không tách được với A3 (p=1,000) |
| **A4** fixed-size | cắt: 512, chồng **0**, không header | 0,4608 · −0,0059 · p=1,000 | 100 / 196 ms | $0 | **không chọn** — hoà; mất 58,11 % lời dẫn Khoản, `money_kept` 568/607 |
| **A5** recursive char | cắt: đệ quy `\n\n` → `' '`, gom 512 | 0,4431 · −0,0235 · p=1,000 | 103 / 207 ms | $0 | **không chọn** — hoà; `money_kept` 547/607, mất 51,78 % lời dẫn Khoản |
| **A6** sentence-based | cắt theo câu (regex + guard) | 0,4431 · −0,0235 · p=1,000 | 102 / 200 ms | $0 | **không chọn** — hoà; `money_kept` **351/607** (0,5783) |
| **A7** semantic | cắt + embedding câu: cắt tại `1−cos ≥ Q90` | 0,4647 · −0,0020 · p=1,000 | 108 / 205 ms | $0 | **không chọn** — hoà; `money_kept` 368/607 + chi phí nhúng từng câu |
| **A9** contextual | **nội dung**: LLM viết 1–2 câu ngữ cảnh/đoạn | 0,5275 · +0,0608 · **p=0,074** | 127 / 253 ms | $0 (một lần khi dựng) | **hoà — quyết định bởi trục khác**: **không tách được ở n = 255** |
| **A10** late chunking | **cách tạo vector**: nhúng cả Điều, vector chunk = mean-pool | 0,4275 · −0,0392 · **p=0,572** | 124 / 245 ms | $0 | **hoà — quyết định bởi trục khác**: kết quả âm, Δ trộn hai hiệu ứng (mean-pool + text không header) |

**A8 không có hàng ở bảng này**: đơn vị xếp hạng là **parent** nên `k` đếm parent, không so được với 11 cấu hình ở ngân sách
10 **chunk** (ADR-0033 B2). Số của A8 nằm ở bảng dưới.

### equal-token ~2.000 — 12 cấu hình (`recall@k_arm`)

| lựa chọn | đổi cái gì | chất lượng (mean · Δ so A0 · p Holm) | độ trễ p50/p95 | tiền | phán quyết |
|---|---|---|---|---|---|
| **A0** = **mốc** | cắt | 0,4980 · mốc | 125 / 244 ms | $0 | **chọn** — mốc |
| **A1** | cắt | 0,4745 · −0,0235 · p=1,000 | 108 / 211 ms | $0 | **hoà — quyết định bởi trục khác** |
| **A2** | cắt, không header | 0,3510 · **−0,1471** · p=0,000 | 99 / 199 ms | $0 | **không chọn** — kém mốc |
| **A3** | cắt + header | 0,4941 · −0,0039 · p=1,000 | 99 / 194 ms | $0 | **hoà — quyết định bởi trục khác**: ưu thế ở `N = 10` **không** còn ở equal-token |
| **A3b** | cắt + header trong trần | 0,4549 · −0,0431 · p=1,000 | 104 / 202 ms | $0 | **hoà — quyết định bởi trục khác** |
| **A4** | fixed 512, chồng 0 | 0,3686 · **−0,1294** · p=0,000 | 98 / 193 ms | $0 | **không chọn** — kém mốc |
| **A5** | recursive char | 0,3490 · **−0,1490** · p=0,000 | 99 / 192 ms | $0 | **không chọn** — kém mốc |
| **A6** | sentence | 0,3706 · **−0,1275** · p=0,000 | 104 / 200 ms | $0 | **không chọn** — kém mốc |
| **A7** | semantic | 0,3922 · **−0,1059** · p=0,000 | 103 / 205 ms | $0 | **không chọn** — kém mốc |
| **A8** parent-child | **đơn vị xếp hạng**: con = lá, xếp hạng theo parent (k=25, depth 40) | 0,5647 · +0,0667 · **p=0,066** | 174 / 343 ms | $0 | **hoà — quyết định bởi trục khác**: không tách được với A0 **và** với A3 (p=0,216); hơn A1–A7, A9, A10 (p=0,000) nhưng khác đơn vị |
| **A9** | contextual | 0,4647 · −0,0333 · p=1,000 | 129 / 252 ms | $0 (một lần) | **hoà — quyết định bởi trục khác** |
| **A10** | late chunking | 0,4588 · −0,0392 · p=0,312 | 123 / 243 ms | $0 | **hoà — quyết định bởi trục khác** |

### Kết luận (đã duyệt 19/11/2026)

1. **Không đổi mặc định chunking trong P10.** `A3`/`A3b` hơn `A0` ở `N = 10` (p Holm 0,000) nhưng ADR-0029 đăng ký trước cổng
   đổi mặc định cần thêm gold-100 + kiểm phủ trích dẫn ⇒ mở ở P11, không làm trước freeze.
2. **Ưu thế của `A3` là ngân sách token, không phải xếp hạng**: ở equal-token Δ = −0,0039 (p Holm 1,000).
3. **Header Điều/Khoản là thứ cứu trích dẫn**: `A3` cắt giữa provision **99,43 %** nhưng `money_kept` 607/607 và mất lời dẫn
   Khoản **0,00 %**; `A2` (cùng cách cắt, không header) mất **57,75 %**.
4. **`A9` không tách được ở n = 255** (p Holm 0,074, Δ +0,0608) — không gọi là "tốt hơn", dù trung bình đứng thứ ba.
5. **`A10` là kết quả âm có giá trị** (Δ −0,0392, p Holm 0,572): đã kiểm late chunking thật (20/20 token-level); Δ trộn hai hiệu
   ứng nên chỉ trình bày như một kết quả âm, không tuyên bố "kém".
6. **`A8` tách riêng**: khác đơn vị (parent), và ở equal-token không tách được với cả `A0` (p=0,066) và `A3` (p=0,216).


## 6c. `R@1` và `R@3` — bổ sung 19/11/2026 (hai họ Holm mới)

Thêm theo yêu cầu của chủ dự án (đo đủ `K = 1, 3, 5, 10`) và đăng ký ở **ADR-0033 Addendum 19/11/2026** (4 họ mới ⇒ 14 họ,
`sha256(scripts/pairwise_matrix.py)` = `c67a9ecd7191…`). Metric **không đổi định nghĩa**: `recall@k` vẫn là **coverage toàn
bộ gold**, X = 1,0.

**Phép kiểm tái lập (bắt buộc, đã đạt).** Lượt chạy lại ghi tệp **mới** `artifacts/p10-k13/*.json`, không ghi đè số đã công
bố: **12/12 cấu hình × 2 ngân sách khớp tuyệt đối** `recall@5`/`recall@10` (hoặc `recall@k_arm`) với tệp cũ — dòng nào lệch là
dừng, không dùng số mới.

**Trần của `R@1` (đọc kèm mọi bảng).** Dev 255 câu tính điểm = **176 câu 1 gold + 79 câu 2 gold** ⇒ câu 2 gold có
`R@1 ≤ 0,5` ⇒ **trần trung bình `R@1` = 0,8451**. `A0` đạt 0,1941 = **23 % trần**; đọc số tuyệt đối mà không kèm trần là sai.

| cấu hình | `R@1` | `R@3` |
|---|---:|---:|
| A0 (mốc) | 0,1941 | 0,3059 |
| A1 | 0,2176 | 0,3392 |
| A2 | 0,1686 | 0,2902 |
| A3 | 0,2157 | **0,3941** |
| A3b | 0,2196 | 0,3686 |
| A4 | 0,1667 | 0,2941 |
| A5 | 0,2059 | 0,3078 |
| A6 | 0,1725 | 0,2961 |
| A7 | 0,2020 | 0,3078 |
| A8 | 0,1843 | 0,2863 |
| A9 | 0,2137 | 0,3373 |
| A10 | 0,1353 | 0,2529 |

**`R@1`** (mốc A0 = 0,1941):

| cấu hình | Δ so A0 | CI 95% thô | p thô | p Holm | nhãn |
|---|---:|---|---:|---:|---|
| A1 | +0,0235 | [−0,0059; +0,0510] | 0,138 | 1,000 | không tách được ở n = 255 |
| A2 | −0,0255 | [−0,0706; +0,0176] | 0,276 | 1,000 | không tách được ở n = 255 |
| A3 | +0,0216 | [−0,0216; +0,0706] | 0,390 | 1,000 | không tách được ở n = 255 |
| A3b | +0,0255 | [−0,0216; +0,0686] | 0,302 | 1,000 | không tách được ở n = 255 |
| A4 | −0,0275 | [−0,0765; +0,0196] | 0,252 | 1,000 | không tách được ở n = 255 |
| A5 | +0,0118 | [−0,0294; +0,0588] | 0,684 | 1,000 | không tách được ở n = 255 |
| A6 | −0,0216 | [−0,0686; +0,0235] | 0,384 | 1,000 | không tách được ở n = 255 |
| A7 | +0,0078 | [−0,0294; +0,0510] | 0,734 | 1,000 | không tách được ở n = 255 |
| A9 | +0,0196 | [−0,0098; +0,0510] | 0,218 | 1,000 | không tách được ở n = 255 |
| A10 | −0,0588 | [−0,0961; −0,0176] | 0,004 | 0,200 | không tách được ở n = 255 |

**`R@3`** (mốc A0 = 0,3059):

| cấu hình | Δ so A0 | CI 95% thô | p thô | p Holm | nhãn |
|---|---:|---|---:|---:|---|
| A1 | +0,0333 | [+0,0020; +0,0667] | 0,048 | 1,000 | không tách được ở n = 255 |
| A2 | −0,0157 | [−0,0608; +0,0255] | 0,484 | 1,000 | không tách được ở n = 255 |
| **A3** | **+0,0882** | [+0,0412; +0,1373] | 0,000 | **0,000** | **hơn A0** |
| A3b | +0,0627 | [+0,0196; +0,1098] | 0,008 | 0,336 | không tách được ở n = 255 |
| A4 | −0,0118 | [−0,0529; +0,0294] | 0,584 | 1,000 | không tách được ở n = 255 |
| A5 | +0,0020 | [−0,0412; +0,0431] | 0,978 | 1,000 | không tách được ở n = 255 |
| A6 | −0,0098 | [−0,0510; +0,0294] | 0,676 | 1,000 | không tách được ở n = 255 |
| A7 | +0,0020 | [−0,0392; +0,0451] | 0,976 | 1,000 | không tách được ở n = 255 |
| A9 | +0,0314 | [−0,0098; +0,0725] | 0,138 | 1,000 | không tách được ở n = 255 |
| A10 | −0,0529 | [−0,0961; −0,0098] | 0,020 | 0,760 | không tách được ở n = 255 |

**Kết luận (đọc đúng, không suy diễn thêm).**

1. **Ưu thế của `A3` không nằm ở hạng 1.** `A3` **hơn `A0` ở `R@3`** (+0,0882, p Holm 0,000) nhưng **không tách được ở `R@1`**
   (+0,0216, p Holm 1,000) ⇒ lợi ích của header nằm ở hạng **2–3** trở đi, không cứu được hit đầu tiên.
2. **Không cấu hình nào tách được khỏi `A0` ở `R@1`** (mọi p Holm = 1,000) ⇒ ở n = 255 **không có bằng chứng** arm nào cải
   thiện hit đầu tiên; đây là "chưa kết luận được", không phải "bằng nhau".
3. **`A10` không được gọi là "kém"**: p thô nhỏ ở cả hai (`R@1` 0,004 · `R@3` 0,020) nhưng **sau Holm 0,200 / 0,760** ⇒ giữ nhãn
   `không tách được ở n = 255`.
4. **Hai ngân sách cho cùng số** ở `R@1`/`R@3` (mọi arm trùng khít): hai metric này chỉ đọc **đầu danh sách** của cùng một lần
   truy hồi, nên không phụ thuộc ngân sách. Họ vẫn tách theo ngân sách cho nhất quán đăng ký, nhưng **không** dùng để nói về
   ngân sách token.
5. Tệp số: `artifacts/p10-k13/<arm>-{n10,eq}.json` + ma trận `pairwise-{n10,eq}.json`; script chạy
   `~/.herdr-orch/vn-traffic-law-bot/task-k12/chay-k13.sh` (gitignored, ngoài repo).


## 6d. `R@20` ở ngân sách chẩn đoán N=20 (19/11/2026)

**Đây không phải ngân sách đăng ký.** Không mở họ Holm, không có `p` Holm, không câu nào được gọi `hơn`/`kém`, và **không**
đổi mặc định sản phẩm (`BUDGET = 10`, `retriever.py:74`; ADR-0029 gate chỉ đọc `R@10` cùng `k`). Toàn bộ mục này là **số
chẩn đoán**: "nếu ngân sách là 20 chunk thì bức tranh ra sao".

**Chạy:** 12 lượt `--variant b2 --k 1,3,5,10,20 --depth 20` (A8: `--depth 80 --rank-by parent`), dev 255 câu, **$0 API**
(embedding local, không Jev), dense hạ cấp **0/255** ở cả 12 arm, tổng **519 s** (11 arm chunk) + **67 s** (A8). Tệp
`artifacts/p10-k20/<arm>-p20.json` (không nằm trong git — `/artifacts/` bị ignore; số dưới đây là bản ghi chính thức).
`config_hash`: 11 arm chunk `d0db41ac6163d296`, A8 `592e8bc8daf86e67` — khác 12/12 so bản N=10.

| arm | `R@1` | `R@3` | `R@5` | `R@10` | `R@20` | giây |
|---|---:|---:|---:|---:|---:|---:|
| A0 | 0,1941 | 0,3059 | 0,3725 | 0,4667 | 0,5490 | 55 |
| A1 | 0,2176 | 0,3392 | 0,4176 | 0,5196 | 0,5941 | 47 |
| A2 | 0,1686 | 0,2902 | 0,3529 | 0,4588 | 0,5588 | 45 |
| **A3** | 0,2157 | **0,3941** | **0,4882** | **0,6078** | **0,7549** | 44 |
| A3b | 0,2196 | 0,3686 | 0,4569 | 0,6020 | 0,7196 | 46 |
| A4 | 0,1667 | 0,2941 | 0,3667 | 0,4608 | 0,5529 | 44 |
| A5 | 0,2059 | 0,3078 | 0,3529 | 0,4471 | 0,5392 | 43 |
| A6 | 0,1725 | 0,2961 | 0,3725 | 0,4392 | 0,5235 | 45 |
| A7 | 0,2020 | 0,3078 | 0,3588 | 0,4647 | 0,5333 | 46 |
| A8 | 0,1804 | 0,2745 | 0,3373 | 0,4098 | 0,5275 | 67 |
| A9 | 0,2137 | 0,3373 | 0,4196 | 0,5353 | 0,6608 | 53 |
| A10 | 0,1353 | 0,2529 | 0,3137 | 0,4353 | 0,5255 | 51 |

**Luật đọc (bắt buộc).**

1. **Không so `R@20` với `R@10` của bảng N=10 như "cải thiện".** `--depth 20` đổi `budget` (`eval_retrieval.py:729,:837`)
   ⇒ `part_quota = ceil(budget / số phần)` đổi **5 → 10** (`retriever.py:287-294`), mà `_step_rrf` fuse RRF **riêng từng
   phần** rồi gộp bằng `_merge_by_quota` (`:472`, `:296-323`): ở câu **2 phần**, top-10 là `p0[:5]+p1[:5]` (N=10) so với
   `p0[:10]` (N=20) ⇒ **khác cấu hình**, không phải "nhiều ô hơn".
2. **Đầu danh sách không đổi.** Ở **11 arm chunk**, `R@1 · R@3 · R@5` khớp tuyệt đối bản N=10 (0 câu lệch), `R@10` chỉ lệch
   ở **câu compound**, mỗi câu **±0,5 gold** (bảng dưới). Nghĩa là ngân sách sâu hơn **không** cải thiện hit đầu, nó chỉ mở
   thêm hạng 6–20.
3. **`MRR` không so được giữa hai ngân sách** — danh sách dài 20 nên gold ở hạng 11–20 bắt đầu được tính (A0: 22 câu lệch,
   chỉ 7 là compound → phần lớn là do **độ dài danh sách**, không phải `part_quota`).
4. **A8 không cùng đơn vị** (parent, không phải chunk) và **không tái lập được ở mức câu** khi đổi ngân sách parent — xem mục
   "A8" dưới. Cột A8 trong bảng chỉ là thông tin, **không** xếp hạng cùng 11 arm kia.

### Phép kiểm tái lập ở mức câu (`R@1..R@10` so bản N=10)

11 arm chunk: mọi lệch đều thuộc **40 câu `L4/compound`**, `|ΔR@10| = 0,5`, không lệch ở `k = 1, 3, 5`.

| arm | #câu lệch `R@10` | trong đó compound | ΣΔ`R@10` | ΣΔ/255 |
|---|---:|---:|---:|---:|
| A0 | 4 | 4 | +0,0000 | 0,0000000 |
| A1 | 5 | 5 | −0,5000 | −0,0019608 |
| A2 | 7 | 7 | −0,5000 | −0,0019608 |
| A3 | 15 | 15 | −3,5000 | −0,0137255 |
| A3b | 16 | 16 | −1,0000 | −0,0039216 |
| A4 | 6 | 6 | +0,0000 | 0,0000000 |
| A5 | 4 | 4 | +1,0000 | +0,0039216 |
| A6 | 2 | 2 | −1,0000 | −0,0039216 |
| A7 | 8 | 8 | +0,0000 | 0,0000000 |
| A9 | 12 | 12 | +2,0000 | +0,0078431 |
| A10 | 6 | 6 | +2,0000 | +0,0078431 |

`A0` tổng bằng 0 **không** phải "không đổi": 4 câu lệch **triệt tiêu** (+1,0/−1,0) — đúng cái bẫy đã làm hỏng AC3b lần đầu. `nDCG@10` của A0 cũng đổi (0,340170 → 0,340331).

### A8: ngân sách parent 20 **không** là mở rộng của 10

- `depth = max(budget, pool)` (`retriever.py:333` bm25, `:403` dense) ⇒ 20 parent buộc `--depth 80`, bản N=10 dùng 40 ⇒
  **bể ứng viên gấp đôi**, RRF fuse trên tập khác ⇒ mọi hạng đổi; thêm `group_by_parent` (`eval.py:268-276`) hợp con của
  nhiều parent hơn ⇒ tập provision mức parent đổi **ở mọi k**.
- **Bằng chứng tách nguyên nhân (owner tự chạy):** A8 với `--depth 40 --rank-by parent --k 1,3,5,10,20` tái lập **tuyệt đối**
  bản đã công bố — `hash 261986345de288a6`, `R@1..R@10 = 0,184314 / 0,286275 / 0,350980 / 0,435294` — và cho
  `R@20 = 0,537255`. Vậy harness đúng; khác biệt ở `--depth 80` là **cấu trúc**, không phải lỗi.
- Hệ quả đọc số: **A8 ở 20 parent tệ hơn 10 parent ở `R@20`** (0,527451 so 0,537255) dù bể lớn hơn ⇒ với A8, "sâu hơn"
  **không** đồng nghĩa "tốt hơn". Không dùng cột A8 để xếp hạng.
- `R@20` của A8 **phụ thuộc `part_quota`**: ở 40 câu compound, ghim `quota = 5` thay vì mặc định 40 làm trung bình `R@20`
  **0,1625 → 0,1125** (8/40 câu lệch: 6 câu −0,5; 2 câu +0,5) ⇒ số A8 ở bảng là số của **cấu hình mặc định**, không bền.
  Với A1 (chunk) thì `R@20` **bền**: 0/40 câu lệch (tập top-20 lệch 7/40 đúng 1 phần tử vì lọc trùng không tính vào hạn mức,
  `retriever.py:313-320`, nhưng không đổi `recall`).

### Quan sát (mô tả, không phán quyết)

- Khoảng cách giữa các arm **nở ra theo k**: `A3` hơn `A0` +0,0216 ở `R@1` nhưng **+0,2059** ở `R@20` ⇒ khác biệt của A3
  nằm ở "gold có trong top-20", đúng như §6c nói ở `R@1`/`R@3`.
- Thứ tự `R@20` (11 arm chunk, A8 tách riêng vì khác đơn vị): `A3` 0,7549 > `A3b` 0,7196 > `A9` 0,6608 > `A1` 0,5941 >
  `A2` 0,5588 > `A4` 0,5529 > `A0` 0,5490 > `A5` 0,5392 > `A7` 0,5333 > `A10` 0,5255 > `A6` 0,5235; A8 (parent) 0,5275.
- Muốn **tuyên bố** ở ngân sách 20 thì phải mở đường đăng ký thật: thêm ngân sách thứ ba vào `REGISTERED` của
  `scripts/pairwise_matrix.py` + ADR addendum **trước** lượt đọc. Hiện chưa làm, nên mọi so sánh ở đây là mô tả.


## 6e. `hit@k` — "có ít nhất 1 gold trong top-k" (K12-4, 19/11/2026)

**Định nghĩa.** `hit@k` = **1,0 nếu có ≥ 1 gold provision trúng trong `k` mục hạng đầu**, ngược 0,0; trung bình trên 255 câu
= **tỉ lệ câu có ít nhất một trích dẫn đúng** trong top-k. Cùng luật trúng của `recall@k` (`hits_of`, `min_coverage`, A8 đếm
**parent**), khác đúng một chỗ: `recall@k` là **coverage toàn bộ** gold nên câu 2 gold chỉ trúng 1 gold có `recall@10 = 0,5`
nhưng `hit@10 = 1,0`. **`recall@k` không đổi** — đây là metric thêm, không phải định nghĩa lại.

**Đăng ký.** Họ Holm mới cho `hit@10` (N=10) và `hit@k_arm` (equal-token): ADR-0033 addendum 19/11/2026, 7 → **9 họ**/ngân
sách, `sha256(scripts/pairwise_matrix.py)` = `97d707b3…` (ADR-0032 A11.5). Equal-token dùng `hit@k_arm` chứ **không**
`hit@10` vì `k_arm` có arm = 5/6/7/12/25 nên `hit@10` không tồn tại trong tệp (`--k 1,3,<k_arm>`).

**Ba bất biến đã kiểm trên 24/24 tệp (0 vi phạm):**

1. `hit@{k} = 1,0` ⟺ `recall@{k} > 0` — hai metric chỉ được khác nhau ở câu nhiều gold.
2. `hit@{k} ≥ recall@{k}` từng câu.
3. `hit@1` = tỉ lệ câu có `mrr == 1,0` (kiểm trên A0, A3, `rjs3a`) — nên con số `0,3176` của `rjs3a` **không** phải "tỉ lệ
   tìm đúng đầu tiên của `recall@1`" mà đúng là `hit@1`.

### RQ4, ngân sách N=10 (255 câu, `b2`)

| arm | `hit@1` | `hit@3` | `hit@5` | `hit@10` | `recall@10` |
|---|---:|---:|---:|---:|---:|
| A0 | 0,2314 | 0,3529 | 0,4235 | 0,5176 | 0,4667 |
| A1 | 0,2471 | 0,3804 | 0,4627 | 0,5765 | 0,5216 |
| A2 | 0,1922 | 0,3294 | 0,3882 | 0,5059 | 0,4608 |
| **A3** | 0,2471 | **0,4471** | **0,5451** | **0,6824** | 0,6216 |
| A3b | 0,2549 | 0,4118 | 0,5098 | 0,6667 | 0,6059 |
| A4 | 0,1961 | 0,3294 | 0,3961 | 0,4980 | 0,4608 |
| A5 | 0,2392 | 0,3490 | 0,3961 | 0,4784 | 0,4431 |
| A6 | 0,1922 | 0,3294 | 0,4118 | 0,4902 | 0,4431 |
| A7 | 0,2353 | 0,3451 | 0,3961 | 0,5020 | 0,4647 |
| A8 | 0,2235 | 0,3255 | 0,3961 | 0,4863 | 0,4353 |
| A9 | 0,2588 | 0,3882 | 0,4745 | 0,5961 | 0,5275 |
| A10 | 0,1608 | 0,2902 | 0,3608 | 0,4745 | 0,4275 |

**`hit@10` so mốc A0 (p Holm, họ 55 cặp):** `A3` **+0,1647 hơn A0** (p = 0,000) · `A3b` **+0,1490 hơn** (0,000) ·
`A9` +0,0784 (p thô 0,004 → **Holm 0,124**, không tách được) · `A1` +0,0588 (0,004 → **0,124**) · `A10` −0,0431 (p thô
0,024 → **0,552**) · còn lại (A2, A4, A5, A6, A7) p Holm = 1,000.

### Equal-token (`hit@k_arm`, họ 66 cặp)

`A0` = 0,5490. **Kém A0 ở p Holm 0,000:** A2 −0,1647 · A5 −0,1608 · A4 −0,1490 · A6 −0,1412 · A7 −0,1176. Không tách
được: `A8` +0,0667 (Holm 0,174) · `A3` 0,0000 (1,000) · `A9`/`A1` −0,0235 (1,000) · `A10` −0,0392 (0,378) · `A3b` −0,0471
(1,000). Họ `recall@5` **vắng** ở equal-token (6/12 arm có `k_arm` không chứa 5) ⇒ ma trận equal-token in **8/9 họ** kèm lý
do — hành vi có sẵn, không phải họ mới bị bỏ.

### RQ1, cấu hình đang ship (dev 255, Jev rerank, 1 lượt $0,286)

| biến thể | `hit@1` | `hit@3` | `hit@5` | `hit@10` |
|---|---:|---:|---:|---:|
| `rj` (không S3a) | 0,6157 | 0,7451 | 0,7882 | 0,8118 |
| `rjs3b` | 0,6196 | 0,7412 | 0,7961 | 0,8157 |
| **`rjs3a` (đang ship)** | **0,3176** | **0,5686** | **0,7255** | **0,8157** |

Đọc: `rjs3a` **bằng** `rjs3b` ở `hit@10` (0,8157) nhưng **kém 0,30** ở `hit@1` — S3a không làm mất trích dẫn khỏi top-10,
nó **đẩy gold xuống hạng**, đúng như kết luận MRR ở §2.1 của `bang-quyet-dinh-rq.md`.

### Hai phát hiện phải đọc kèm

1. **Jev không tất định giữa hai lượt gọi y hệt** (F4) — **không phải phát hiện mới**: đã ghi ở §2.1(b) của
   `bang-quyet-dinh-rq.md`, ghi chú RQ2 và `p6-07` §5 (`mean_overlap` 0,9204, trật tự khít 3,9 % số câu, ADR-0026). K12-4
   thêm **kiểm soát cùng input**: owner chạy lại 2 lượt cùng env, cùng 3 câu `rj` → **2/3 câu `top10` giống nhau**, 1 câu
   lệch từ **hạng 6**, hai lượt cùng `cost 0,00189672`, `retries 0`, `degraded 0`, `noul_sha d8e253de`. Vì vậy **AC4 của K12-4 không thể "khớp tuyệt đối bản cũ"**: lượt này cho `rj` `recall@5`
   0,7039 (cũ 0,7020), `rjs3b` 0,7118 (cũ 0,7118), `rjs3a` 0,6471 (cũ 0,6314) dù `config_hash` y nguyên. Hệ quả: mọi số
   có Jev (RQ1–RQ3) mang **nhiễu giữa lượt**; chênh lệch nhỏ hơn nhiễu này **không** được gọi là khác biệt, và không lượt
   chạy lại nào được dùng làm "phép kiểm tái lập" cho số Jev. Nợ P11: ghim bằng nhiều lượt + CI, hoặc cache điểm Jev theo
   `(qid, chunk_id)`.
2. **`hit@k` không thay `recall@k` và không được trộn hai metric trong một câu kết luận.** `hit@k` là "có ≥ 1", nên nó
   **luôn ≥ recall@k**; báo cáo nào có `hit@k < recall@k` là sai số học.

## 7. Chưa làm / còn nợ

- ~~Họ `recall@5` ở equal-token~~ — **đã đo** ở p10-fix F2 (§4.3).
- Ma trận A8 ở ngân sách "10 parent" (`artifacts/p10-strategy/A8-parent10.json`): nằm ngoài hai ngân sách đăng ký của họ Holm, chưa vào ma trận này.
- Độ trễ / tiền của từng cấu hình (cột của bảng quyết định `08b`) không thuộc ticket này.

