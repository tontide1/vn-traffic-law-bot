# 08a: Hai ma trận RQ4 + bảng chẩn đoán biên (AFK)

**Status:** done
**Blocked by:** 01, 03, 04, 05, 06
**Chạy trên:** Arch (chỉ đọc artifact + chạy công cụ; không dựng lại arm).

**What to build:** chạy `pairwise_matrix` trên **hai** ngân sách của lưới 12 cấu hình, rồi xuất: (a) ma trận equal-token **66 cặp**, (b) ma
trận `N = 10` chunk **55 cặp** (A8 vắng theo ADR-0033), (c) bảng chẩn đoán biên 12 hàng (cắt giữa provision, mất lời dẫn Khoản,
`money_kept` so mốc A0 **607/607**), (d) ghi chú tái dùng số: A0–A6 lấy từ `artifacts/p6-rq4` + `artifacts/p6-strategy` (B12), chỉ arm mới
phải chạy.

**Tiêu chí:**

- [x] Ma trận equal-token: đủ 66 cặp, mỗi cặp Δ + CI thô + p thô + p Holm + nhãn.
- [x] Ma trận `N=10`: đủ 55 cặp, in `family_size=55`; không dùng `--allow-subset` cho lượt thật.
- [x] Bảng chẩn đoán biên 12 hàng, `money_kept` so mốc A0; nêu rõ 214/2.863 của ADR-0016 là tham chiếu, không phải mốc.
- [x] Mọi cặp trong nhiễu ghi đúng `không tách được ở n = 255`; không tuyên bố "A bằng B".
- [x] Bảng + lệnh + hash công cụ ghi vào Comments.

## Comments

### 16/11/2026 — phiên `task-p10-08a` (nhánh `t/p10-08a`, base `p10/integration`): hai ma trận + bảng chẩn đoán 12 hàng

**Status: done.** Số đầy đủ + luật đọc ở **`docs/research/rq4-ma-tran.md`** (tệp tổng hợp đã commit); artifact JSON/stdout ở
`artifacts/p10-08a/{n10,equal-token}.{json,log}` (gitignored). Ticket này **không** chạy lại lượt đo nào, **không** tốn API.

**Lệnh (hai lượt thật, không `--allow-subset`; 11,8 s và 11,2 s, thuần CPU):**

```bash
uv run python scripts/pairwise_matrix.py --budget n10 \
  A0=artifacts/p6-rq4/a0-n10.json A1=artifacts/p6-rq4/a1-n10.json A2=artifacts/p6-rq4/a2-n10.json \
  A3=artifacts/p6-rq4/a3-n10.json A3b=artifacts/p6-rq4/a3b-n10.json \
  A4=artifacts/p6-strategy/A4-n10.json A5=artifacts/p6-strategy/A5-n10.json A6=artifacts/p6-strategy/A6-n10.json \
  A7=artifacts/p10-strategy/A7/A7-n10.json A9=artifacts/p10-strategy/A9/A9-n10.json \
  A10=artifacts/p10-strategy/A10/A10-n10.json --out artifacts/p10-08a/n10.json

uv run python scripts/pairwise_matrix.py --budget equal-token \
  A0=artifacts/p6-rq4/a0-eq.json A1=artifacts/p6-rq4/a1-eq.json A2=artifacts/p6-rq4/a2-eq.json \
  A3=artifacts/p6-rq4/a3-eq.json A3b=artifacts/p6-rq4/a3b-eq.json \
  A4=artifacts/p6-strategy/A4-eq.json A5=artifacts/p6-strategy/A5-eq.json A6=artifacts/p6-strategy/A6-eq.json \
  A7=artifacts/p10-strategy/A7/A7-eq.json A8=artifacts/p10-strategy/A8-eq.json \
  A9=artifacts/p10-strategy/A9/A9-eq.json A10=artifacts/p10-strategy/A10/A10-eq.json \
  --out artifacts/p10-08a/equal-token.json
```

`sha256(scripts/pairwise_matrix.py)` = **`a5296954961681b64d45690444dadc0ea5605ccf964bc9115779b141bc0e3159`** — trùng hash đã ghi ở
ticket `01`, tức công cụ không bị sửa sau khi có số. Seed 20261008, 1 000 mẫu; `subset: false`, `missing: []` ở cả hai lượt.
Mẫu số in ra ở cả 12 tệp: **255 câu / 334 gold tuple / 237 provision**, `drop_gold` = `151/2024/NĐ-CP:Điều25.Khoản1` (ADR-0033 B1).

**Kiểm đủ cấu hình trước khi chạy:** 12/12 có tệp equal-token, 11/11 có tệp `N = 10` (A8 vắng theo B2). Không thiếu tệp nào ⇒ không
phải chạy lại arm nào.

**Hai ma trận — `family_size` và số cặp theo nhãn:**

| ngân sách | họ metric | family_size | hơn | kém | không tách được ở n = 255 |
|---|---|---:|---:|---:|---:|
| `N = 10` | `recall@10` | **55** | 11 | 7 | 37 |
| `N = 10` | `recall@5` | **55** | 12 | 3 | 40 |
| `N = 10` | `mrr` | **55** | 13 | 5 | 37 |
| `N = 10` | `ndcg@10` | **55** | 16 | 5 | 34 |
| `N = 10` | `recall@10@0.5` | **55** | 12 | 7 | 36 |
| equal-token | `recall@k_arm` | **66** | 18 | 15 | 33 |
| equal-token | `mrr` | **66** | 12 | 5 | 49 |
| equal-token | `ndcg@10` | **66** | 16 | 4 | 46 |
| equal-token | `recall@k_arm@0.5` | **66** | 19 | 15 | 32 |

**Ai hơn ai (chỉ p Holm < 0,05; Δ/CI/p từng cặp ở `docs/research/rq4-ma-tran.md` §2–§3):**

`N = 10` / `recall@10` — trung bình: A3 0,6216 · A3b 0,6059 · A9 0,5275 · A1 0,5216 · A0 0,4667 · A7 0,4647 · A2 0,4608 ·
A4 0,4608 · A5 0,4431 · A6 0,4431 · A10 0,4275.

| arm | hơn | kém |
|---|---|---|
| A3 | A0, A1, A2, A4, A5, A6, A7, A10 | — |
| A3b | A0, A1, A2, A4, A5, A6, A7, A10 | — |
| A1 | A0, A10 | A3, A3b |
| A0 | — | A1, A3, A3b |
| A2 · A4 · A5 · A6 · A7 | — | A3, A3b |
| A9 | — | — |
| A10 | — | A1, A3, A3b |

equal-token / `recall@k_arm` — trung bình: A8 0,5647 · A0 0,4980 · A3 0,4941 · A1 0,4745 · A9 0,4647 · A10 0,4588 · A3b 0,4549 ·
A7 0,3922 · A6 0,3706 · A4 0,3686 · A2 0,3510 · A5 0,3490.

| arm | hơn | kém |
|---|---|---|
| A8 | A1, A2, A3b, A4, A5, A6, A7, A9, A10 | — |
| A0 · A1 · A3 | A2, A4, A5, A6, A7 | — (A1 kém A8) |
| A9 | A2, A4, A5, A6 | A8 |
| A10 | A2, A5 | A8 |
| A3b | A2, A4, A5 | A8 |
| A2 · A4 · A5 · A6 · A7 | — | A0, A1, A3, A3b, A8, A9, A10 (từng hàng khác nhau) |

**Bảng chẩn đoán biên 12 hàng** (ba phép đếm ADR-0029 §4, đếm trên artifact chunk; mốc `money_kept` A0 = **607/607** theo B6;
214/2.863 của ADR-0016 chỉ là tham chiếu, **không** phải mốc):

| arm | chunk | cắt giữa provision | mất lời dẫn Khoản | `money_kept` |
|---|---:|---:|---:|---:|
| A0 | 3.190 | 0,34 % | 0,00 % | 607/607 |
| A1 | 1.676 | 0,24 % | 0,00 % | 607/607 |
| A2 | 1.051 | 99,43 % | 57,75 % | 603/607 |
| A3 | 1.051 | 99,43 % | 0,00 % | 607/607 |
| A3b | 1.290 | 99,69 % | 0,00 % | 607/607 |
| A4 | 943 | 99,68 % | 58,11 % | 568/607 |
| A5 | 1.068 | 20,79 % | 51,78 % | 547/607 |
| A6 | 1.156 | 99,39 % | 59,43 % | 351/607 |
| A7 | 1.721 | 93,26 % | 37,94 % | 368/607 |
| A8 | 7.129 | 2,48 % | 0,00 % | 607/607 |
| A9 | 3.190 | 0,34 % | 0,00 % | 607/607 |
| A10 | 3.190 | 0,34 % | 0,00 % | 607/607 |

Chín hàng đầu trùng `report.json` của arm; A1/A9/A10 tính bằng **`scripts/chunk_diagnostics.py`** (mới) — script nạp
`scripts/build_window_artifacts.py` và gọi đúng `_diagnose_a0`/`_diagnose_windows`/`_diagnose_leaves`, **không** cài phép đếm mới.
Phép kiểm: chạy lại trên 9 arm đã có hàng trong report ra **đúng từng số**; A1 = 0,002387 / 0,000000 / 607 trên 1.676 chunk (P6-03
chưa từng đo hai cột đầu, P6-04 ghi nợ). A9 cùng 3.190 `chunk_id`/`provision_id`/`part` với A0, text A0 nằm trong text A9 ở
3.190/3.190 chunk; A10 có `sha256(chunks.jsonl)` = `612e86a1…bab4a06` = `docs/corpus/artifacts/chunks.jsonl` (đúng bộ chunk A0).

**Đọc số (bắt buộc):**

- Mọi cặp ngoài ngưỡng ghi đúng `không tách được ở n = 255`; **không** chỗ nào trong tệp/hai ma trận tuyên bố "A bằng B".
  Hiệu chỉnh bội 55–66 phép so làm p thô 0,002–0,022 thành p Holm 0,074–0,572 (ví dụ A0 − A10 ở `recall@10`: p thô 0,022 → Holm
  0,572 ⇒ trong nhiễu, dù trung bình lệch 3,9 điểm).
- A9 **không** hơn ai có ý nghĩa ở `N = 10` (`recall@10` 0,5275 so A0 0,4667 nhưng p Holm 0,074) — kết quả âm một phần, báo nguyên.
- A8 chỉ có ở equal-token, xếp hạng theo **parent** với `k = 25` parent (B2/B3) ⇒ hàng A8 **không** cùng đơn vị với 11 hàng còn lại,
  và Δ của nó trộn hai hiệu ứng (cắt + đơn vị xếp hạng). Cấm trích "A8 hơn A0".
- Họ `recall@5` ở **equal-token chưa đo**: `eval_retrieval.py` chỉ tính `recall@k` cho `k` trong `--k` của lượt chạy, sáu cấu hình có
  `k_arm ≠ 5` (A0/A10 12, A1/A9 7, A7 6, A8 25) nên tệp của chúng không có khoá đó ⇒ công cụ **bỏ qua họ kèm lý do**. Đây không phải
  "trong nhiễu" và không phải "bằng nhau". Muốn có phải chạy lại sáu lượt truy hồi với `--k 5 <k_arm>` — lượt đo mới, chưa làm.
  Vì vậy ma trận equal-token có **4 họ × 66 cặp**, không phải 5.

**Tệp:**

- `docs/research/rq4-ma-tran.md` — **mới**, tệp tổng hợp: lệnh, hash công cụ, trung bình mọi metric, 55 + 66 cặp của metric chính
  (Δ + CI95 thô + p thô + p Holm + nhãn), các cặp có phán quyết ở họ phụ, bảng chẩn đoán 12 hàng, ghi chú tái dùng số (B12).
- `scripts/chunk_diagnostics.py` — **mới**, CLI một artifact → ba chẩn đoán biên (dùng lại hàm đã đăng ký).
- `tests/test_chunk_diagnostics.py` — **mới**, 2 test: A0 trên artifact đã commit ra đúng số P6-02 (`607/607`, `0,003448`, `0`);
  kiểu chunk lạ ⇒ abort, không in số. Mutation (trừ 1 vào `money_kept`; đổi sang `_diagnose_windows`) làm test đỏ, hoàn nguyên xanh.
- `artifacts/p10-08a/{n10,equal-token}.{json,log}`, `artifacts/p10-08a/chunk-diagnostics.log` — gitignored, đủ 539 hàng + stdout.

**Còn nợ:** họ `recall@5` ở equal-token (mục trên); ma trận A8 ở ngân sách "10 parent" (`A8-parent10.json`) nằm ngoài hai ngân sách
đăng ký nên chưa vào họ Holm; cột độ trễ/tiền thuộc bảng quyết định `08b`.
