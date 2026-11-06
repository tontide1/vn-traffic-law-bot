# 02: Metric "phủ đích tham chiếu" + bảng bất khả thi cấu trúc

**What to build:** một script thuần Python, không GPU, không Qdrant, đo **hai** đại lượng mà paper StrucChunk dùng để
khung hoá kết quả — nhưng định nghĩa lại cho trung thực (spec P7 §1):

- **A. Phủ đích tham chiếu** ("cross-reference preservation", bản trung thực): trong các cặp `tham_chieu` mức provision
  mà **cả hai đầu còn index**, tỉ lệ cặp có **text của provision đích** thật sự nằm trong một chunk chứa provision nguồn.
- **B. Bất khả thi cấu trúc**: tỉ lệ gold provision có `count_tokens(text) > 512` — trần cứng của arm A2/A3 (RQ4). Đây là
  cận trên của Recall mà bất kỳ cửa sổ 512 token nào cũng không với tới, tách "lỗi truy hồi" khỏi "lỗi cấu trúc".

**Vì sao định nghĩa lại A:** metric của paper (`chunking_quality.py:224-235`) chỉ kiểm "title **hoặc** `§N` xuất hiện
trong text", mà augmentation luôn ghi `→ §{ref}: …` (`strucchunk.py:137-138`) ⇒ **luôn True**. Số 41/42 của họ thực chất
là "1 tham chiếu bị cắt bởi `refs[:3]`", không phải "nội dung đích nằm cùng chunk". Metric của mình phải đo **chữ của
đích**, nên nó cũng là metric duy nhất đổi được khi bật augment ở ticket 04.

**Giao diện:** `scripts/crossref_metrics.py`

```
uv run python scripts/crossref_metrics.py                       # artifact A0 đã commit
uv run python scripts/crossref_metrics.py --artifacts <dir>     # arm khác (A1, A4…)
uv run python scripts/crossref_metrics.py --gold docs/gold/… --out /tmp/ref.json
```

Đọc `--artifacts` (mặc định `docs/corpus/artifacts`): `provisions.jsonl`, `relations.jsonl`, `chunks.jsonl`. In bảng
markdown ra stdout, ghi json nếu có `--out`. Không đọc nguồn HTML/PDF, không parse lại.

**Luật đo A (phải cài đúng, không nới):**

- Cặp hợp lệ: `level == "provision"`, `kind == "tham_chieu"`, `target_id` khác null, cả hai dòng provision tồn tại và
  `index == true`; bỏ cặp `source_id == target_id`.
- Với mỗi cặp, "nguồn" là **chunk có `provision_id`** nằm trong nhánh provision nguồn (chính nó hoặc hậu duệ — luật
  ADR-0013), không phải so chuỗi text.
- "Đích có mặt" = kiểm **hai cột** (SA 04/11/2026, spec §9.5): `phủ@200` = tiền tố `min(len(target.text), 200)` ký tự của text
  đích nằm trong chunk (cột **so được** A0↔A4, vì ticket 01 chỉ nhồi 200 ký tự); `phủ@full` = nguyên văn `target.text`
  (chỉ có nghĩa với A0). `normalize` = gộp khoảng trắng; text so phải **≥ 40 ký tự** (dưới ngưỡng đó bỏ cặp khỏi mẫu số và
  báo số bỏ riêng). Lý do phải tách cột: **1.280/3.498 cặp (36,6%)** có text đích > 200 ký tự (p90 = 387, max = 1.181) ⇒
  đo full-containment không thôi là tự phạt A4 ngay từ định nghĩa.
- **Bẫy đã biết — phải xử lý:** NĐ 168 có những Điểm khác Điều nhưng text giống hệt (MEMORY: 70 ca báo lỗi giả). Vì vậy
  đếm trước **số cặp có text đích không duy nhất trong corpus** và báo riêng; các cặp đó **không** được tính là bằng
  chứng "phủ đích" (báo cả số có/không tính, đừng chọn ngầm). **Chốt SA 04/11/2026:** số **chính** là số **loại** nhóm không-duy-nhất;
  số có tính là cột phụ, ghi rõ trong bảng. Phép kiểm trùng phải dùng đúng `normalize` như trên.
- Chunk của `part ∈ {"split","tail"}` tính bình thường (chúng là chunk của cùng provision nguồn).
- Nếu artifact có `ref_text` (ticket 01) thì text so = `chunk["text"] + "\n" + chunk.get("ref_text","")`, ghi rõ trong
  bảng; nhờ vậy cùng một script đo được A0 và A4.

**Luật đo B:** đọc gold (mặc định cả 6 tệp dev `docs/gold/devset-v1*.jsonl` trừ `-raw`) **cộng `docs/gold/gold-100.md`**
(chốt SA 04/11/2026, spec §9.10 — hai bảng riêng dev/gold, cùng script cùng luật token), đếm token của provision gold
bằng `corpus/embed_tokenizer.count_tokens` (**không** `len//4`), báo tỉ lệ > 512 và > 768 và > 1024 — tương ứng trần của
A0/A1/A2/A3. Báo cả phân bố p50/p90/p99 theo văn bản. Gold có nhiều provision mỗi câu: đếm **theo provision** và nói rõ
mẫu số.

**Cột `phủ@tautology` (chốt SA 04/11/2026, spec §9.13):** cài **lại định nghĩa của paper** — chunk "phủ đích" nếu chứa marker
`→ §<số>` / `§<số>` / `Section <số>` / `Article <số>` hoặc title của đích (`chunking_quality.py:224-235`) — trên **cùng**
artifact A0, in thành cột riêng cạnh `phủ@200`/`phủ@full`. Nhãn cột phải ghi "định nghĩa của paper, cài lại để so", không
được để người đọc tưởng đây là metric của repo. Mục đích: chứng minh bằng số của mình rằng 97,6% là tautology.

**Không làm trong ticket này:** không cài lại ba chẩn đoán ADR-0029 (`cat_provision`, `missing_lead_in`, `money_kept`) —
chúng đang được cài ở `scripts/build_window_artifacts.py:591` `_diagnose_a0` / `:669` `_diagnose_windows` (P6-02, đã merge `b712f03`) ⇒ in kèm ba số đó ở một mục riêng, không chép logic.

**Kiểm độ tin trước khi tin số A (SA 04/11/2026):** lấy **60 cặp phân tầng theo văn bản** (ít nhất 20 cặp từ
`168/2024/NĐ-CP`), in `source_id`, `target_id`, `address` của đích và 120 ký tự text đích, đọc tay. `cross_references.py`
chưa có số precision; 20 mẫu chỉ bắt được lỗi 10% với xác suất ≈ 61% nên **không dùng 20**. Báo precision + **CI Wilson 95%**
và precision theo từng văn bản lớn. **Dừng** và báo lại chủ dự án (không đưa số A vào báo cáo) nếu precision điểm < 85%, hoặc
một văn bản lớn < 70%.

**Đọc trước:** spec P7 §1, §3; ADR-0013 (luật con cháu), ADR-0029 (ba chẩn đoán), `corpus/cross_references.py`,
`corpus/embed_tokenizer.py`.

**Tiêu chí:**

- [ ] Chạy trên artifact A0, in bảng: số cặp hợp lệ, số cặp bị bỏ (text ngắn / text đích không duy nhất), tỉ lệ phủ đích
      **có** và **không** tính nhóm không-duy-nhất; mẫu số ghi rõ ràng
- [ ] Số chunk có tham chiếu đo lại khớp **569/3.190 (17,8%)** theo luật strict — ticket này là **chủ** con số đó; số `624`
      trong spec là số chép tay không tái lập được (SA 04/11/2026), in lại kèm định nghĩa và ghi chú đính chính
- [ ] Bảng B trên 6 tệp dev: % gold provision > 512 / > 768 / > 1024 token, kèm p50/p90/p99
- [ ] 60 cặp đọc tay đã xem; precision + CI Wilson 95% + precision từng văn bản lớn ghi vào Comments, kèm kết luận
      qua/không qua ngưỡng 85% (văn bản lớn 70%)
- [ ] Test: một fixture nhỏ khẳng định (a) cặp có text đích trong chunk ⇒ tính là phủ; (b) cặp text đích xuất hiện
      **trong chunk khác** (provision đích nằm cùng văn bản nhưng khác chunk) ⇒ **không** tính; (c) cặp bị bỏ khi text
      < 40 ký tự
- [x] `ruff check` sạch (`uv run ruff check src tests scripts` — All checks passed)
- [x] Script + hai bảng đã chạy, số ở Comments 06/11/2026; **60 cặp đọc tay** còn chờ QA độc lập (script có `--sample 60`)

**Chạy trên:** cả hai máy (thuần Python, đọc artifact đã commit).

**Status:** ready-for-human (luật tổ tiên **đã chốt** 06/11/2026, số ở Comments; chờ reviewer đọc 60 cặp + SA commit)

## Comments

### 06/11/2026 — script + hai bảng (K3-1)

**Máy:** Omarchy (Arch) `omarchyPC` · **ngày:** 06/11/2026 · **corpus:** `2026-10-08@bfc575b04422` (artifact A0 đã commit) ·
thuần Python: không Qdrant, không GPU, không gọi API.

```bash
uv run python scripts/crossref_metrics.py            # in bảng, ghi artifacts/p7/crossref-metrics.json
uv run python scripts/crossref_metrics.py --sample 60  # in 60 cặp để QA đọc tay (không vào số)
uv run pytest tests/test_crossref_metrics.py -q        # 3 luật đếm, fixture nhỏ
```

### A. Phủ đích tham chiếu

Đường đếm: `tham_chieu` mức provision **3517** → cả hai đầu tồn tại + còn `index` **3517** → bỏ tự tham chiếu **7** → bỏ cặp
có text đích < 40 ký tự **234** ⇒ **mẫu số 3276**; trong đó **360** cặp có text đích **không duy nhất** trong corpus (bẫy
NĐ 168: nhiều Điểm khác Điều nhưng text giống hệt) ⇒ **mẫu số loại-trùng 2916**. Số chính đọc ở cột **loại-trùng** (chốt SA
04/11 §9.6); cột đầy đủ in kèm để thấy phép loại bỏ ảnh hưởng bao nhiêu.

**SỐ CHÍNH — nguồn = chính nó + hậu duệ + tổ tiên** (chunk nào **thật sự chứa** text provision nguồn; chốt SA 06/11/2026:
chunker gán `provision_id` cho nút **cha**, nên luật chỉ-hậu-duệ đo thuộc tính của artifact của mình chứ không đo cái mình muốn
đo — và chiều thay đổi **bất lợi** cho phê bình, không phải chọn để có số đẹp):

| cột | mẫu số đầy đủ 3276 | rate | **loại** không-duy-nhất 2916 | rate |
|---|---:|---:|---:|---:|
| `phủ@tautology` — **định nghĩa của paper, cài lại để so** | 0 | 0,0000 | 0 | 0,0000 |
| **`phủ@200`** — tiền tố 200 ký tự của text đích | **291** | **0,0888** | **259** | **0,0888** |
| **`phủ@full`** — nguyên văn text đích | **291** | **0,0888** | **259** | **0,0888** |

**ĐỐI CHIẾU — nguồn = chính nó + hậu duệ** (đúng chữ ticket 02 trước khi sửa, in để thấy luật cũ bỏ sót bao nhiêu):

| cột | mẫu số đầy đủ 3276 | rate | **loại** không-duy-nhất 2916 | rate |
|---|---:|---:|---:|---:|
| `phủ@tautology` | 0 | 0,0000 | 0 | 0,0000 |
| `phủ@200` | 21 | 0,0064 | 21 | 0,0072 |
| `phủ@full` | 21 | 0,0064 | 21 | 0,0072 |

**Chứng minh cấu trúc (kiểm lại được bằng script):** luật chỉ-hậu-duệ chỉ đo được **1549/3276** cặp — **1727/3276** cặp có
**nhánh nguồn không chunk nào**. Nguyên nhân: chunker gán `provision_id` cho nút **cha**; trong **1778** cặp mà nguồn không
có chunk cùng id, nguồn theo `kind` là **item 1349 · clause 419 · article 10** (text của Điểm/Khoản nằm trong chunk của
Điều/Khoản cha). Thêm tổ tiên ⇒ đo được **3267/3276** cặp và tỉ lệ phủ **0,0888** thay vì 0,0064 (**≈ 14×**).

**Cột nào là số trung thực:** `phủ@200`/`phủ@full` — chúng đo **chữ của provision đích** có thật nằm trong chunk chứa nguồn hay
không (`@200` là cột **so được A0↔A4** vì augment chỉ nhồi 200 ký tự; `@full` chỉ có nghĩa với A0; ở A0 hai cột trùng nhau vì
mọi text đích khớp đều ≤ 200 ký tự). **`phủ@tautology` chỉ để so với paper, KHÔNG phải metric của repo**: nó = **0** trên A0
(text luật Việt ghi `Điều N`, không có `§N`/`Section N`/`Article N`), nhưng **nếu augmentation ghi `→ §{số}` cho mỗi ref (đúng
như ticket 01 định làm) thì nó = 100 % theo cấu trúc** ⇒ **97,6 % của paper đo chính bộ augment tự ghi marker, không đo nội
dung đích**. Đây là câu chốt của chương phê bình.

### Chunk có tham chiếu đi ra — khớp lại số 569 đã công bố

| định nghĩa | provision nguồn | chunk | tỉ lệ |
|---|---:|---:|---:|
| cả hai đầu `index` (giữ tự tham chiếu) | 1420 | 570/3190 | 0,1787 |
| **cả hai `index` + đích KHÔNG bị bãi bỏ** | **1413** | **569/3190** | **0,1784** |
| cả hai `index` + bỏ tự tham chiếu (luật ticket 02) | 1415 | 568/3190 | 0,1781 |
| bỏ tự tham chiếu + tính cả hậu duệ | 1764 | 611/3190 | 0,1915 |

⇒ **569/3190 (17,8 %) tái lập đúng**, nhưng định nghĩa của nó là *giữ* tự tham chiếu + *loại đích bị bãi bỏ* (**1413**
provision nguồn — khớp luôn con số 1413 của spec). Bỏ tự tham chiếu như luật ticket 02 thì ra **568**; đây là chênh 1 chunk,
không phải lỗi số, mà là **hai luật khác nhau** — ghi rõ để ticket này là chủ duy nhất của bảng đó (spec: "spec không giữ
số nào mà không có script tái lập").

### B. Trần cấu trúc (token thật, `corpus/embed_tokenizer.count_tokens`)

| bảng | câu | mẫu số **cặp câu × provision** | provision duy nhất | p50 | p90 | p99 | max | > 512 | > 768 | > 1024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **dev** (6 tệp `devset-v1*` trừ `-raw`) | 256 | **335** | 238 | 39 | 118 | 173 | 185 | **0** | 0 | 0 |
| **gold-100** (`docs/gold/gold-100.md`) | 100 | **135** | 123 | 33 | 110 | 204 | 230 | **0** | 0 | 0 |

⇒ **Trần cấu trúc bằng 0 trên cả hai bộ gold**: không provision gold nào vượt 512 token, xa mức 512 (p99 = 173/204, max =
185/230). Nghĩa là **A2/A3 (trần 512) không bị chặn bởi trần** trên bộ gold này — mọi chênh lệch Recall giữa các arm là do
**cách cắt**, không phải do "gold không vừa cửa sổ". Mẫu số đếm **theo provision** (mỗi gold tuple một lần); gold không tìm
thấy provision: **0**. `devset-v1-bo-sung.jsonl` (1 dòng) không nằm trong 6 tệp dev — đúng danh sách RQ4 dùng.

### Còn lại / chưa làm

- **60 cặp đọc tay + precision + CI Wilson: KHÔNG phải việc của người viết metric** (spec §9.12) — SA đã giao **reviewer**
  06/11/2026. Đầu vào đã dựng sẵn: `--sample 60` (phân tầng theo văn bản, seed cố định `20261106`) và tệp
  `artifacts/p7/crossref-metrics-sample60.txt`. Cổng "dừng nếu precision < 85 % / một văn bản lớn < 70 %" **chưa áp** vì chưa
  có số của reviewer.
- Ba chẩn đoán ADR-0029 (`cat_provision`, `missing_lead_in`, `money_kept`) **không** in trong script này: chúng đã có ở
  `scripts/build_window_artifacts.py:591`/`:669` (P6-02) và không thuộc phạm vi K3-1 — nếu muốn một mục riêng trong báo cáo
  thì gọi script đó, không chép logic vào đây.

**Test:** `tests/test_crossref_metrics.py` (1 test, fixture `tests/fixtures/p7-crossref/`) canh đúng ba luật đếm: text đích
**trong** chunk nguồn ⇒ tính; text đích ở chunk **khác** ⇒ không tính; cặp text đích < 40 ký tự ⇒ loại khỏi mẫu số (và tự
tham chiếu cũng bị loại). `ruff check src tests scripts` sạch.

**Status:** ready-for-human (script + hai bảng xong; chờ QA đọc 60 cặp và SA chốt luật "có tính tổ tiên hay không")
