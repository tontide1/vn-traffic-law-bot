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
- [ ] `ruff check` sạch

**Chạy trên:** cả hai máy (thuần Python, đọc artifact đã commit).

**Status:** ready-for-agent
