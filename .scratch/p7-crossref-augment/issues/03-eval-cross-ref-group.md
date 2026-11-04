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
uv run python scripts/eval_retrieval.py --gold <6 tệp dev> --variant b2 --group            # in thêm bảng theo nhóm
uv run python scripts/eval_retrieval.py --gold … --variant b2,s1 --group --baseline b2    # bootstrap theo nhóm
```

- `--group` không có ⇒ hành vi và đầu ra **y hệt hiện tại** (không đổi số đã công bố).
- Có `--group` ⇒ thêm mục "theo nhóm": `n`, `recall@5/@10`, `mrr`, `ndcg@10` cho `ref`/`plain`/`all`, cộng CI 95% và p
  của Δ theo từng nhóm khi có `--baseline`.
- Cảnh báo in ra khi `n` của một nhóm < 100: `"nhóm ref n=… ⇒ không đủ power (ADR-0019 cần ~800 câu cho +3 điểm)"`.
  Không được im lặng.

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

- [ ] `--group` không làm đổi bất kỳ dòng nào của đầu ra cũ khi không dùng cờ (so hai lần chạy, diff rỗng)
- [ ] Bảng theo nhóm trên 6 tệp dev với `b2`: `n` của `ref` và `plain`, `recall@5/@10`, `mrr`, `ndcg@10` từng nhóm;
      dán số + `config_hash` vào Comments
- [ ] Bất biến nhóm `all` khớp `b2-pool20.json` từng chữ số
- [ ] Chạy riêng tầng `--tier L3/llm-ref` (39 câu, toàn câu dựng từ cặp tham chiếu) để thấy chênh lệch giữa "chia theo gold"
      và "chia theo provenance", cộng **bảng chéo `ref × tier`** trên cả 6 tệp; bảng chính trong báo cáo dùng luật gold-based
- [ ] Cảnh báo power in ra đúng khi nhóm < 100 câu (test nhỏ với 2 câu)
- [ ] Test: `evaluate` với `groups` cho tổng `all` bằng tổng không nhóm; một câu gold lẫn `ref`/`plain` rơi đúng vào `ref`
- [ ] `ruff check` sạch

**Thứ tự (chốt SA 04/11/2026, spec §9.11):** chạy **sau** khi P6-04 chốt xong lưới RQ4 — cả hai sửa `scripts/eval_retrieval.py`
và `retrieval/eval.py`; chạy song song là hai harness lệch nhau đúng chỗ mẫu số. Ticket 02 không bị ràng buộc này.

**Chạy trên:** cần Arch cho lượt đo thật (dense + Qdrant); phần code + test viết được ở cả hai máy.

**Status:** ready-for-agent
