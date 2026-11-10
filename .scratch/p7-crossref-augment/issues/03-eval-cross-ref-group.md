# 03: Cắt nhóm câu cross-reference trong eval + đo baseline nhóm đó

**What to build:** cờ `--group` cho `scripts/eval_retrieval.py` để báo metric theo **nhóm câu**, và một lượt đo baseline
trên dev hiện có để biết nhóm cross-reference đang ở đâu **trước** khi có arm A4 (ticket 04). Không có bước này thì số của
A4 không diễn giải được.

**Luật chia nhóm (theo paper §4.4, đúng thứ đo được ở đây):** một câu thuộc nhóm `ref` khi **provision gold** của nó có
≥1 quan hệ `tham_chieu` đi ra trong `relations.jsonl` (cả hai đầu còn `index`); còn lại là `plain`. Chia theo **gold**,
không theo chữ của câu hỏi — để nhóm không phụ thuộc cách diễn đạt và không cần LLM. Câu nhiều gold: thuộc `ref` nếu
**bất kỳ** gold nào có tham chiếu đi ra; báo kèm số câu có gold lẫn lộn.

**Chốt SA 04/11/2026 (spec §9.6):** luật gold-based ở trên là luật **chính**; chia theo provenance (`tier`) chỉ là **chẩn
đoán**. Đo sẵn trên 6 tệp dev: `ref` = **105/256 câu (41%)**, `plain` = 151; theo tầng: `L3/llm-ref` 39/39 vào `ref`, `L1`
7/39, `L2/colloquial` 0/36, `L4/compound` 16/40. Ticket phải in **bảng chéo `ref × tier`**: 39 câu llm-ref rơi hết vào `ref`,
nhưng đó là trùng hợp của luật chia, không phải bằng chứng hai cách chia tương đương.

**Giao diện:**

```
uv run python scripts/eval_retrieval.py --gold <6 tệp dev> --variant b2 --group              # in thêm bảng theo nhóm
uv run python scripts/eval_retrieval.py --gold … --variant b2,b2s1 --group --baseline b2    # bootstrap theo nhóm
```

**Arm của RQ1 là `b2s1`, KHÔNG phải `s1`** (`retriever.py:1404-1405`): `s1` = chỉ bước tra theo địa chỉ (R@10 0,3137),
`b2s1` = hybrid + S1 (R@10 0,7039, `artifacts/p3-ablation/bang.md`). `--baseline b2` chỉ in Δ khi `b2` có trong
`--variant` (harness không tự chạy baseline), nên lệnh mẫu là `--variant b2,b2s1`.

- `--group` không có ⇒ hành vi và đầu ra **y hệt hiện tại** (không đổi số đã công bố).
- Có `--group` ⇒ thêm mục "theo nhóm": `n`, `recall@5/@10`, `mrr`, `ndcg@10` cho `ref`/`plain`/`all`, cộng CI 95% và p
  của Δ theo từng nhóm khi có `--baseline`.
- Cảnh báo in ra khi `n` của một nhóm < 100: `"nhóm ref n=… ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)"`.
  Không được im lặng.
- `--baseline X` mà `X` không có trong `--variant` ⇒ **cảnh báo ra `stderr`** (exit vẫn 0, `stdout` không đổi):
  `cảnh báo: --baseline 'b2' không có trong --variant 'b0' ⇒ không in được Δ (thêm baseline vào --variant nếu cần Δ)`.
  Không dùng `SystemExit`: `--baseline` mặc định là `b0` nên lệnh một biến thể vẫn phải chạy được.

**Vị trí:** `retrieval/eval.py` là hàm thuần — nhận `groups: dict[qid, str] | None` trong `evaluate()` (hoặc tách hàm
`evaluate_by_group`) và trả thêm khoá có tiền tố nhóm; `scripts/eval_retrieval.py` dựng `groups` từ `relations.jsonl` +
gold. **Không** đọc `chunks.jsonl` để chia nhóm (nhóm là thuộc tính của câu hỏi, không của artifact) — nhờ vậy cùng một
cách chia dùng được cho mọi arm.

**Bất biến:** chạy `--group` trên `b2` + 6 tệp dev phải ra `recall@5/@10`, `mrr`, `ndcg@10` của nhóm `all` **trùng từng
chữ số** với lượt không `--group` (số đã ghim ở `artifacts/p6-pool/b2-pool20.json`, 255 câu). Lệch thì sửa cách chia
nhóm, không sửa số.

**Đọc trước:** spec P7 §4 D5, ADR-0019 (cỡ mẫu), ADR-0009, `retrieval/eval.py` (`evaluate`, `paired_bootstrap`),
`scripts/eval_retrieval.py`, `docs/gold/devset-v1-report.md` (tầng L3/llm-ref dựng từ chính cặp `tham_chieu`).

**Tiêu chí:**

- [x] `--group` không làm đổi bất kỳ dòng nào của đầu ra cũ khi không dùng cờ (so hai lần chạy, diff rỗng)
- [x] Bảng theo nhóm trên 6 tệp dev với `b2`: `n` của `ref` và `plain`, `recall@5/@10`, `mrr`, `ndcg@10` từng nhóm;
      dán số + `config_hash` vào Comments
- [x] Bất biến nhóm `all` khớp `b2-pool20.json` từng chữ số
- [x] Chạy riêng tầng `--tier L3/llm-ref` (39 câu, toàn câu dựng từ cặp tham chiếu) để thấy chênh lệch giữa "chia theo gold"
      và "chia theo provenance", cộng **bảng chéo `ref × tier`** trên cả 6 tệp; bảng chính trong báo cáo dùng luật gold-based
- [x] Cảnh báo power in ra đúng khi nhóm < 100 câu (test nhỏ với 2 câu)
- [x] Test: `evaluate` với `groups` cho tổng `all` bằng tổng không nhóm; một câu gold lẫn `ref`/`plain` rơi đúng vào `ref`
- [x] `ruff check` sạch

**Thứ tự (chốt SA 04/11/2026, spec §9.11):** chạy **sau** khi P6-04 chốt xong lưới RQ4 — cả hai sửa `scripts/eval_retrieval.py`
và `retrieval/eval.py`; chạy song song là hai harness lệch nhau đúng chỗ mẫu số. Ticket 02 không bị ràng buộc này.

**Chạy trên:** cần Arch cho lượt đo thật (dense + Qdrant); phần code + test viết được ở cả hai máy.

**Status:** done (code + 3 test + 4 lượt chạy xong 06/11/2026; đã commit `06fd8c3`, đóng 2 nợ ở `0689170`; QA độc lập 7/7
PASS. Nit 2–4 ở mục "Nợ kỹ thuật" là hạn chế đã biết, không chặn)

## Comments

### 06/11/2026 — `--group` + lượt baseline nhóm (K3-2)

**Máy:** Omarchy (Arch) · **ngày:** 06/11/2026 · **corpus:** `2026-10-08@bfc575b04422` · Qdrant local, không GPU, không gọi
API. **Chưa commit** (theo phân công); không sửa số/artifact đã công bố, không đọc `.env`.

**Tệp sửa:** `src/traffic_law_chatbot/retrieval/eval.py` (+31/−10: `evaluate(groups=...)`, `_mean`),
`scripts/eval_retrieval.py` (+117/−1: `--group`, `crossref_groups`, `_print_groups`, `POWER_MIN_N`),
`tests/test_eval_retrieval.py` (+100/−0: 3 test).

```bash
G6="docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,\
docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl"

uv run python scripts/eval_retrieval.py --gold "$G6" --variant b2 --k 5,10 --bootstrap 1000 \
  --baseline b2 --pool 20 --group --out /tmp/p7-b2-group.json              # (1) bảng theo nhóm
uv run python scripts/eval_retrieval.py --gold "$G6" --variant b2,b2s1 --k 5,10 --bootstrap 1000 \
  --baseline b2 --pool 20 --group --out /tmp/p7-b2s1-group.json            # (2) CI/p theo nhóm
uv run python scripts/eval_retrieval.py --gold "$G6" --variant b2 --tier L3/llm-ref --k 5,10 \
  --bootstrap 1000 --baseline b2 --pool 20 --group                          # (3) chia theo provenance
```

`config_hash`: `b2 → N=10 hash=da7cd78817744376`, `b2s1 → N=10 hash=29a849f0636ab4dd` (cả hai trùng lượt công bố).

#### A. Bảng theo nhóm (b2, 6 tệp dev, 255 câu tính điểm)

| nhóm | n | recall@5 | recall@10 | mrr | ndcg@10 |
|---|---:|---:|---:|---:|---:|
| `ref` | 104 | 0,4135 | 0,5240 | 0,4329 | 0,4330 |
| `plain` | 151 | 0,3444 | 0,4272 | 0,2337 | 0,2762 |
| `all` | 255 | 0,3725 | 0,4667 | 0,3149 | 0,3402 |

Câu có gold **lẫn** ref+plain: **46** (vẫn tính vào `ref` theo luật). `ref` đếm trên gold **đã nạp** = 105, nhưng
`devset-v1-llm-addr:4` (gold `151/2024/NĐ-CP:Điều25.Khoản1`, là nguồn `tham_chieu`) bị loại khỏi mẫu số vì gold không thể
trúng ⇒ trong bảng còn **104**; `plain` 151; tổng 255. Cả ba nhóm đều ≥ 100 ⇒ lượt này **không** in cảnh báo power
(đúng luật: chỉ in khi < 100).

#### B. Bất biến `all` (tiêu chí nghiệm thu mạnh nhất) — ĐẠT

So trực tiếp với `artifacts/p6-pool/b2-pool20.json` (`results.b2`), so **bit-for-bit** trên cả 4 metric:

| metric | lượt `--group` | `b2-pool20.json` | bằng |
|---|---:|---:|---|
| recall@5 | 0.37254901960784315 | 0.37254901960784315 | ✔ |
| recall@10 | 0.4666666666666667 | 0.4666666666666667 | ✔ |
| mrr | 0.31491907874260816 | 0.31491907874260816 | ✔ |
| ndcg@10 | 0.34016956893677147 | 0.34016956893677147 | ✔ |

`questions_scored` = 255, `configs.b2` y hệt, `--out` **không** có khoá `groups` (kiểm `'groups' in payload == False`).

> **Lệch cần SA biết:** lệnh giao việc ghi `b2-pool20.json` là recall@5 **0,4627** / recall@10 **0,5255**; hai số đó là của
> `b2r1-pool20.json` (`artifacts/p6-pool/run.log:44`). Tệp `b2-pool20.json` thực tế: recall@5 **0,3725**, recall@10
> **0,4667** — và đó là số lượt này tái lập đúng. Không sửa số nào.

#### C. CI 95% + p theo nhóm (b2s1 − b2, paired bootstrap 1000, seed mặc định)

`b2s1` = arm S1 của RQ1 (`bm25,dense,rrf,s1`), không phải `s1` trần (chỉ bước địa chỉ — xem lưu ý ở phần Giao diện).

| nhóm | metric | Δ (b2s1 − b2) | CI 95% | p |
|---|---|---:|---|---:|
| ref | recall@5 | +0,2596 | [+0,1875; +0,3365] | 0,000 |
| ref | recall@10 | +0,2212 | [+0,1538; +0,2981] | 0,000 |
| ref | mrr | +0,3064 | [+0,2238; +0,3866] | 0,000 |
| ref | ndcg@10 | +0,2665 | [+0,1971; +0,3383] | 0,000 |
| plain | recall@5 | +0,2682 | [+0,2020; +0,3377] | 0,000 |
| plain | recall@10 | +0,2483 | [+0,1821; +0,3146] | 0,000 |
| plain | mrr | +0,3317 | [+0,2637; +0,3997] | 0,000 |
| plain | ndcg@10 | +0,2898 | [+0,2294; +0,3543] | 0,000 |
| all | recall@5 | +0,2647 | [+0,2137; +0,3176] | 0,000 |
| all | recall@10 | +0,2373 | [+0,1882; +0,2863] | 0,000 |
| all | mrr | +0,3214 | [+0,2665; +0,3792] | 0,000 |
| all | ndcg@10 | +0,2803 | [+0,2300; +0,3309] | 0,000 |

Dòng `all` **trùng từng chữ số** với bảng Δ chính của `b2s1` đã công bố (`artifacts/p3-ablation/bang.md`, hàng S1:
Δ R@5 **+0,2647 [+0,2137,+0,3176] p=0,000**, Δ MRR **+0,3214 [+0,2665,+0,3792] p=0,000**) — đúng kỳ vọng vì `all` = toàn
bộ câu tính điểm. Điểm `b2s1` theo nhóm (r@5/r@10/mrr/ndcg): ref 0,6731/0,7452/0,7393/0,6995 · plain
0,6126/0,6755/0,5653/0,5660 · all 0,6373/0,7039/0,6363/0,6204. Điểm `all` khớp bit-for-bit `norerank-b2s1.json`
(0,6372549019607843 / 0,703921568627451 / 0,6362931839402427 / 0,6204404138574677).

Đọc nhanh: `b2s1` nâng **cả hai** nhóm gần như nhau (Δ R@5 +0,2596 ref vs +0,2682 plain; CI chồng lấn) ⇒ trên dev hiện
tại **chưa có bằng chứng** S1 nghiêng về nhóm cross-reference; chênh lệch theo nhóm nhỏ hơn CI nên không diễn giải được.

#### D. `--tier L3/llm-ref` vs chia theo gold (cùng 39 câu)

b2 trên 39 câu `L3/llm-ref`: recall@5 **0,6667** · recall@10 **0,7692** · mrr **0,7902** · ndcg@10 **0,7345**
(`câu không trúng gold nào: 0`). Cả 39 câu đều vào `ref` ⇒ nhóm `plain` rỗng nên không in; **35/39** câu trong tầng này có
gold lẫn ref+plain. Cảnh báo power in ra đúng nguyên văn:

```
nhóm ref n=39 ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)
nhóm all n=39 ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)
```

#### E. Bảng chéo `ref × tier` (b2, 255 câu tính điểm; ô `ref` in metric của câu `ref` trong tầng)

| tầng | n | ref | plain | ref r@5 | ref r@10 | ref mrr | ref ndcg@10 | plain r@5 | plain r@10 | plain mrr | plain ndcg@10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `L1` | 39 | 7 | 32 | 0,0000 | 0,2857 | 0,0302 | 0,0843 | 0,1250 | 0,2500 | 0,0774 | 0,1169 |
| `L1/llm-addr` | 6 | 0 | 6 | — | — | — | — | 0,5000 | 0,6667 | 0,4444 | 0,4979 |
| `L2` | 31 | 10 | 21 | 0,1000 | 0,2000 | 0,0611 | 0,0932 | 0,1429 | 0,1905 | 0,0563 | 0,0881 |
| `L2/colloquial` | 36 | 0 | 36 | — | — | — | — | 0,6111 | 0,6389 | 0,3755 | 0,4398 |
| `L2/llm` | 38 | 12 | 26 | 0,6667 | 0,6667 | 0,5694 | 0,5942 | 0,4615 | 0,6538 | 0,3765 | 0,4394 |
| `L2/llm-addr` | 7 | 3 | 4 | 0,6667 | 1,0000 | 0,7000 | 0,7630 | 1,0000 | 1,0000 | 0,7500 | 0,8155 |
| `L3` | 19 | 17 | 2 | 0,2941 | 0,4706 | 0,2120 | 0,2715 | 0,5000 | 0,5000 | 0,1000 | 0,1934 |
| `L3/llm-ref` | 39 | 39 | 0 | 0,6667 | 0,7692 | 0,7902 | 0,7345 | — | — | — | — |
| `L4/compound` | 40 | 16 | 24 | 0,0625 | 0,0938 | 0,0527 | 0,0518 | 0,1250 | 0,1458 | 0,1021 | 0,0927 |
| **tổng** | 255 | 104 | 151 | 0,4135 | 0,5240 | 0,4329 | 0,4330 | 0,3444 | 0,4272 | 0,2337 | 0,2762 |

Đọc: `L3/llm-ref` rơi **hết** vào `ref` (39/39) nhưng đó là hệ quả của luật chia, **không** phải hai cách chia tương
đương — `ref` theo gold còn 66 câu ở các tầng khác, và hai cực trong `ref` chênh nhau rất xa (ref ở `L2/llm`/`L3/llm-ref`
≈ 0,67–0,77 recall@10 so với `L1` 0,29 và `L4/compound` 0,09). Số đếm khớp đúng số SA tính độc lập: `ref` 105/256 (41 %),
`plain` 151, lẫn 46; theo tầng `L3/llm-ref` 39/39, `L1` 7/39, `L2/colloquial` 0/36, `L4/compound` 16/40, `L1/llm-addr` 1/7,
`L2/llm` 12/38, `L2/llm-addr` 3/7, `L3` 17/19, `L2` 10/31.

#### F. Bằng chứng "không cờ ⇒ y hệt"

Cùng một lệnh (`--variant b2 --k 5,10 --bootstrap 1000 --baseline b2 --pool 20 --out …`), chạy trên code **HEAD `e846241`**
(git worktree tạm, đã dọn) và trên code sau sửa:

- `diff` stdout (chuẩn hoá tên tệp `--out`): **rỗng**.
- `diff` tệp `--out` sau khi bỏ `latency_ms` (độ trễ là số đo thời gian): **rỗng**, tập khoá bằng nhau.

#### G. Test

`tests/test_eval_retrieval.py` thêm 3 test: `test_evaluate_groups_khong_doi_tong_all` (all = lượt không nhóm, n ref+plain =
all), `test_crossref_groups_cau_gold_lan_roi_vao_ref` (câu gold lẫn → `ref`; `target_id` rỗng không tính → `plain`; đếm
mixed), `test_in_canh_bao_khong_du_power_khi_nhom_duoi_100` (2 câu giả ⇒ cảnh báo nguyên văn).
`uv run ruff check src tests scripts` → All checks passed · `uv run pytest -q -m "not integration"` → **1057 passed, 5 deselected**.

#### H. KHÔNG làm

- Không commit, không sửa artifact/số đã công bố, không sửa `retriever.py`/`rerank.py`, không chạy gold-100, không sửa
  ticket khác.
- Không thêm khoá nào vào `--out` (nhóm chỉ in ra màn hình). Không cho `--group` tác động lên bảng chính hay mẫu số.
- Không tự đổi luật chia nhóm; không lọc `level`/`self-reference` khác luật đã chốt (`kind=tham_chieu`, hai đầu khác rỗng
  — mọi `tham_chieu` trong tệp đều `level=provision` nên luật không khác gì khi thêm điều kiện đó).
- Không thêm `--group` vào `scripts/rq4_by_tier.py` hay `compare_arms.py`.

## Nợ kỹ thuật sau QA độc lập (`06fd8c3`, 7/7 PASS)

Reviewer soát độc lập, phán **sẵn sàng commit**, và nêu 4 nit **không chặn** (#5 do SA nêu). Trạng thái từng mục:

1. ✅ **XONG** — **Δ hardcode 4 metric** (`_print_groups` **và** `_print_metrics`): đổi vòng lặp khoá Δ thành
   `(*[f"recall@{k}" for k in ks], "mrr", "ndcg@10")` ở cả hai chỗ (2 dòng). `--k 3,10` giờ có Δ `recall@3`; ở `k=5,10`
   đầu ra **không đổi một byte** (chứng minh: chạy cùng lệnh trên HEAD `e4ac302` và bản mới, `diff` stdout rỗng, cả khi
   có `--group`). Test: `test_in_delta_theo_ks_khong_hardcode_recall_5`.
2. **Câu không có nhãn rơi vào `plain`** (`by_group.setdefault(groups.get(qid, "plain"))`): hôm nay an toàn vì nhãn dựng từ đúng
   danh sách `questions`, nhưng nếu sau này chia nhóm từ nguồn khác thì sai im lặng.
3. **`mixed`/nhãn đếm trên gold ĐÃ NẠP**, trước `--drop-gold` và trước `excluded_unretrievable` ⇒ với bảng RQ4 (dùng `--drop-gold`),
   dòng "46 câu gold lẫn" và số ref là của **tập đã nạp**, không phải mẫu số của lượt. Không sai, nhưng phải nói khi trích.
4. **Cảnh báo power lặp theo từng biến thể** (3 arm × nhóm ⇒ 9 dòng), chỉ phiền mắt.
5. ✅ **XONG** — **`--baseline` không nằm trong `--variant` ⇒ Δ im lặng mất**: chốt dùng **cảnh báo ra `stderr`,
   không `SystemExit`** (giữ exit 0, **stdout y nguyên** để cổng "diff rỗng" của số đã công bố còn giá trị):
   `cảnh báo: --baseline 'b2' không có trong --variant 'b0' ⇒ không in được Δ (thêm baseline vào --variant nếu cần Δ)`.
   Ba lý do loại `SystemExit`: (i) `--baseline` mặc định là `b0` (`scripts/eval_retrieval.py:549`) ⇒ mọi lệnh **một** biến
   thể (`--variant b0`, `--variant b2` …) chết oan; (ii) `artifacts/p3-ablation/chay.sh:20` chạy từng arm
   `--variant "$v" --baseline b2` ⇒ chết ở arm `b0`, và các ticket cũ trích đúng kiểu lệnh đó; (iii) nó buộc phải sửa một
   test đã commit (`test_payload_out_chi_them_khoa_jev_khi_luot_chay_co_rj`) — blast radius quá lớn cho việc chỉ để
   "đừng im lặng". Lượt một biến thể vẫn hợp lệ khi nêu baseline của chính nó (`--variant b2rj --baseline b2rj` — harness
   bỏ qua Δ vì `name == baseline`). Test: `test_cli_canh_bao_baseline_ngoai_variant_ra_stderr`.
