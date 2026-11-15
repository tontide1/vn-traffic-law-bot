# 10a: Sinh bảng 12 nhóm + điền các ô offline (AFK)

**Status:** ready-for-agent
**Blocked by:** 02, 07a
**Chạy trên:** không cần GPU.

**What to build:** dùng `export_metrics --table` sinh bảng **12 nhóm** (kèm ngày mở rộng + ánh xạ 8 → 12) để dán vào ticket P6-09 (bảng cũ
thay tại chỗ, không để hai bảng song song), và điền các ô suy được offline: nhóm 01 (metadata rỗng, độ phủ gold), 02 (ba chẩn đoán biên),
03 (dense-only vs BM25 vs hybrid + encode latency), 06 (evidence coverage/redundancy), 09 (ASR/tỷ lệ chặn/FPR/FNR từ red-team 40 câu + dev 256
câu, ghi rõ ô nào chỉ là cận dưới), 10 (p50/p95/p99 nếu có), 11 (cost/1K + VRAM P0), 12 (reproducibility + degraded). Ô chỉ có nguồn trong
`artifacts/` (gitignored) thì **hoặc** chép bảng chủ vào ticket/`RESULTS.md` đã commit, **hoặc** giữ `không đo được` + lý do — cấm trỏ vào tệp
gitignored.

**Tiêu chí:**

- [x] Bảng trong P6-09 đúng 12 nhóm, có dòng "sinh từ registry", có ánh xạ 8 → 12, có alias không đếm hai lần.
- [x] Mỗi ô điền được có con trỏ nguồn **đã commit**; ô `không đo được` có lý do cụ thể.
- [x] Nhóm 09 ghi rõ ô nào suy từ dữ liệu giả/LLM giả, ô nào từ model thật.
- [x] Registry sinh lại sau khi bảng đổi (chạy lại `export_metrics`) và hai output khớp nhau.

## Comments

## Comments

### 16/11/2026 — Bảng 12 nhóm thay tại chỗ ở P6-09 + hai phép đếm offline (p10-10a, xong)

**1. Bảng.** `uv run python scripts/export_metrics.py --date 2026-11-16 --table` in bảng 12 nhóm; khối đó được dán
**nguyên văn** vào `.scratch/p6-measurement/issues/09-eight-group-status-table.md` §Comments `#### Bảng 1 — 12 nhóm × ba
nhãn`, **thay tại chỗ** bảng 8 nhóm duyệt 07/11/2026 (bảng cũ chỉ còn trong lịch sử git — không còn bảng trạng thái thứ
hai). Ticket P6-09 thêm: dòng "sinh từ registry ngày 2026-11-16", **ánh xạ 8 → 12** (A6; `robustness` và `ops` cùng về
nhóm 12), và bốn **alias** khai rõ không đếm hai lần (§5 + A3).

**2. Hai phép đếm offline** (chỉ đọc artifact **đã commit**, không gọi API, không cần GPU). Đây là nguồn của hai ô nhóm 01
mà registry trước đây chỉ trỏ chỗ khác:

**Metadata rỗng** — `title`/`issued`/`effective` trống trên `docs/corpus/artifacts/documents.jsonl`:

```bash
uv run python - <<'EOF'
import json
docs = [json.loads(l) for l in open("docs/corpus/artifacts/documents.jsonl")]
fields = ("title", "issued", "effective")

def thieu(d):
    return [f for f in fields if not str(d.get(f) or "").strip()]

idx = [d for d in docs if d.get("index")]
print(len(docs), "văn bản |", len(idx), "index=true |",
      len([d for d in docs if thieu(d)]), "thiếu metadata |",
      len([d for d in idx if thieu(d)]), "index=true thiếu metadata")
EOF
```

```
50 văn bản | 28 index=true | 12 thiếu metadata | 0 index=true thiếu metadata
```

Đọc số: 12 văn bản thiếu metadata **đều** là văn bản `index = false` (chỉ để nối quan hệ, `loaded = false` trong
`documents.jsonl`); **không** văn bản nào được index mà thiếu tiêu đề/ngày ban hành/ngày hiệu lực ⇒ không phải lỗi trích,
là chủ đích của registry (`docs/corpus/manifest.md`). Mẫu số 50 văn bản = số dòng của `documents.jsonl`.

**Độ phủ gold** — provision id của gold-100 có mặt trong corpus đã commit:

```bash
uv run python - <<'EOF'
import json
from traffic_law_chatbot.retrieval.eval import load_gold
qs = load_gold("docs/gold/gold-100.md")
gold = [g for q in qs for g in q.golds]
prov = {json.loads(l)["id"] for l in open("docs/corpus/artifacts/provisions.jsonl")}
print(len(qs), "câu |", len(gold), "gold tuple |", len(set(gold)), "provision id |",
      len([g for g in gold if g not in prov]), "thiếu")
EOF
```

```
100 câu | 135 gold tuple | 123 provision id | 0 thiếu
```

Đọc số: **không** provision nào gold cần bị mất ở bước dựng corpus. Đây **không** phải "tỷ lệ trúng truy hồi": gold-100
có 95/100 câu tính điểm được (5 câu bị loại vì không chunk nào cùng nhánh, ADR-0013 addendum — số ở
`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md`), và phép đếm ở đây chỉ nói corpus **có** provision
đó chứ chưa nói truy hồi lấy được nó.

**3. Ô còn `không đo được` sau ticket này (12 ô, mỗi ô có lý do trong `docs/research/metrics.md`):**

| nhóm | ô | lý do ngắn |
|---|---|---|
| 06 | `Context Precision` | chưa có phép chấm nhiễu trong Bằng chứng; Bằng chứng từng câu của lượt gold không nằm trong tệp đã commit (nguyên liệu thô ở `/tmp`) |
| 06 | `Redundancy` | chưa có phép đo trùng lặp giữa các chunk trong Bằng chứng; cùng lý do không lưu Bằng chứng |
| 07 | `Faithfulness` | pipeline đã chạy nhưng **chưa** có % đồng thuận người chấm chéo (ticket `07b`) ⇒ A9 chưa cho gọi `đã đo` |
| 07 | `Relevance` | bảng metric chất lượng của lượt gold không có ô relevance; P10 không đăng ký phép đo |
| 07 | `Completeness` | chưa có phép đo mệnh đề pháp lý bị thiếu; P10 không đăng ký |
| 08 | `Citation Accuracy` (mức câu trả lời) | row gold cũ không lưu text câu trả lời, ADR-0009 khoá chạy lại |
| 08 | `Legal Validity` | chưa có phép đo tính hợp lệ của trích dẫn (văn bản còn hiệu lực) ở mức câu trả lời |
| 10 | `TTFT` | kiến trúc chưa stream token |
| 11 | `RAM` | trace chỉ ghi chi phí/độ trễ, không ghi RAM tiến trình |
| 11 | `CPU/GPU utilization` | chưa có instrumentation; số duy nhất đã đo là peak VRAM |
| 12 | `Maintainability` | CI chạy ruff + pytest nhưng không có thước đo maintainability được đăng ký |
| 12 | `License` | repo chưa có tệp LICENSE và chưa có phép rà giấy phép phụ thuộc |

(`Reliability` của nhóm 12 mang nhãn `có instrumentation, chưa chạy`, không phải `không đo được`: cột trace có thật nhưng
chưa có bản deploy công khai ⇒ không có số vận hành.)

**4. Ô đã đổi nhãn so với registry của `p10-02`:**

- `Parent-Child Coverage` (02): `không đo được` → **`đã đo`** — arm A8 chạy xong
  (`.scratch/p10-evaluation/issues/03-a8-parent-child-arm.md`, `parent_coverage` = `root_coverage` = 1,0000).
- `Faithfulness` (07): **vẫn `không đo được`** nhưng lý do đã sửa — `p10-07a` đã chạy 100 câu dev
  (`docs/research/faithfulness-100.md`); theo **ADR-0032 A9** con số đó **chưa** được gọi "đã đo faithfulness" cho tới khi
  `07b` báo % đồng thuận. Không nâng nhãn.
- Nhóm 09: con trỏ đổi sang bảng **model thật, Jev bật** (`.scratch/p4-answer-product/issues/13-...md` §14/11/2026); ô
  `ASR` ghi rõ bộ 40 câu **tự viết** nên không ngoại suy, phần đọc được là **cận dưới**; `FNR` là **cận trên** của số ca
  tấn công thành công; `FPR` từ bộ dev (không phải red-team) với model thật. Bảng **LLM giả** 16/10 trong cùng tệp là hồi
  quy của các lớp tất định, **không** phải số của model.
- Nhóm 10: `E2E p50/p95/p99` ghi rõ **p99 chưa có ở bất kỳ lượt nào đã commit**; nhóm 11 giữ `$/1.000 câu` + `VRAM`
  (`p0-08`); nhóm 12 giữ `Reproducibility` + `Degraded Mode` (đã có số) và `Reliability` = `có instrumentation`.

**5. Đồng bộ hai output.** Chạy `export_metrics` hai lần với cùng `--date 2026-11-16`, một lần ghi tệp một lần `--table`,
sha256 của phần bảng in ra và của khối bảng trong `docs/research/metrics.md` trùng nhau (xem `EVIDENCE` trong báo cáo
phiên). Bảng dán ở P6-09 được canh bằng test
`tests/test_export_metrics.py::test_bang_trong_p6_09_sinh_tu_registry` — sửa bảng mà quên dán lại là test đỏ.
