# Ghi chú đo: cổng hạ cấp của hàng RJ (ADR-0026) và lý do hạ cấp

Tài liệu này gom **một** mẩu để viết chương RQ2 (và mục phương pháp): cổng "hạ cấp < 1 %" của ADR-0026 đã
được đo lại kèm **lý do** hạ cấp. Trước 06/11/2026 cổng này **không hành động được** — biết tỷ lệ mà không
biết nguyên nhân. Kết luận cuối: lý do là **`timeout`** ở trần 2 s, và nâng trần lên 3 s cho **0/255**. Số ở đây **không** thay hàng chính thức của RQ2 (hàng rc=20 vẫn là lượt `rc20`); đây là một
lượt chẩn đoán **cùng hash**, cộng một thay đổi code additive.

Viết xong chương thì mục 7 (đoạn văn mẫu) là chỗ dễ bê nhất; phần còn lại là bằng chứng để đối chiếu.

---

## 1. Cổng đang xét

Nguyên văn `docs/adr/0026-jev-as-reranker-rq2-variant.md:32`:

> cổng ship là **p95 của bước `rerank` ≤ 2 s**, **và** tỷ lệ hạ cấp trên dev < 1 %

Hai vế độc lập: độ trễ và độ bền. ADR cũng yêu cầu (`:22-23`) mọi lượt đo có câu hạ cấp phải **báo số câu**,
"không được tính như số của RJ".

## 2. Trạng thái trước 06/11/2026 — biết tỷ lệ, không biết lý do

Năm lượt `b2rj` chạy ngày 06/11, cùng Bản corpus `2026-10-08@bfc575b04422`, cùng 255 câu tính điểm:

| tag | rc | `degraded` | `retries` | R@10 | `ms_p50` / `ms_p95` bước rerank | số phận |
|---|---:|---:|---:|---:|---|---|
| `rc10` | 10 | 0/255 | 0 | 0,4765 | 696,6 / 1 402,2 ms | hợp lệ |
| `rc20` | 20 | 0/255 | 0 | 0,5353 | 758,6 / 1 542,1 ms | **hàng chính thức** |
| `rc20b` | 20 | **7/255 = 2,7 %** | 0 | 0,5412 | 782,8 / 1 650,1 ms | **bị loại** theo cổng |
| `rc20c` | 20 | 2/255 = 0,78 % | 0 | 0,5471 | 758,1 / 1 555,8 ms | hợp lệ (cặp độ ổn định) |
| `rc35` | 35 | 1/255 = 0,39 % | 0 | 0,5373 | 848,8 / 1 732,6 ms | hợp lệ |

Nguồn: `artifacts/p6-rj/b2rj-{rc10,rc20,rc20b,rc20c,rc35}.json`, gốc `artifacts/` bị gitignore —
số đã chép vào `.scratch/p6-measurement/issues/07-rq2-rj-row.md` (mục "KẾT QUẢ hàng RJ").

**Lỗ hổng:** vết của một câu (`evidence.trace`) chỉ giữ **một** ô `degraded_reason` cho cả lượt
(`src/traffic_law_chatbot/retrieval/retriever.py:580`), và tệp `--out` của `scripts/eval_retrieval.py`
**không** chép ô đó ra. Hệ quả: `rc20b` bị loại mà **không có cách nào** biết vì sao. Lượt chẩn đoán riêng
(`artifacts/p6-rj/chan-doan.py`, 15 request, $0,0046) **không tái hiện** được lỗi nào, và `--out` cũng không
lưu độ trễ từng câu nên không thể truy ngược.

## 3. Vì sao lỗ hổng đó làm cổng vô dụng

Ba nguyên nhân hạ cấp của RJ dẫn tới **ba hướng sửa khác nhau**, không suy ra nhau được:

| lý do (`JevError.reason`) | cơ chế | sửa ở đâu |
|---|---|---|
| `timeout` | request chậm hơn `JEV_TIMEOUT_SECONDS` (lúc đo: mặc định **2 s**, `src/traffic_law_chatbot/answer/jev.py:341,556`, `.env` để trống) | nâng timeout / giảm số ứng viên mỗi request |
| `het_quota` | HTTP 429/529; **luôn** thử lại 2 lần (0,3 s · 0,9 s) trước khi hạ cấp (`src/traffic_law_chatbot/retrieval/rerank.py:60,189-199`) | giảm đồng thời (semaphore) / tăng retry |
| `loi` | schema, 4xx, JSON hỏng | sửa request/prompt |

Vì `het_quota` **luôn** thử lại trước khi hạ cấp, `retries = 0` tự nó **loại trừ** nhánh 429/529. Đó là lý do
một khoá `retries` sẵn có không đủ thay `degraded_reason`, nhưng cộng lại thì đọc được nguyên nhân.

## 4. Đã đổi gì (additive, không đổi số)

`scripts/eval_retrieval.py::_jev_summary` thêm khoá `degraded_reasons = {qid: lý do}` — **chỉ** những câu mà
bước `rerank` bị hạ cấp và có lý do:

```json
"jev": {"b2rj": {"mode": "batch", "noul_sha": "d8e253de", "cost_usd": 0.09514,
                 "retries": 0, "degraded": 1, "questions": 255,
                 "ms_p50": 773.7, "ms_p95": 1537.2,
                 "degraded_reasons": {"devset-v1:35": "rerank tắt (timeout): giữ thứ tự cũ"}}}
```

Bốn tính chất khiến thay đổi này **không** làm hỏng so sánh:

1. **Chỉ thêm khoá trong `jev`**, không sửa `results`/`per_question` ⇒ mọi ô số y hệt.
2. `jev` vốn chỉ có ở biến thể RJ ⇒ tệp `--out` của `b2`/`b2r1`/`b2r2` **không đổi một byte**.
3. **`config_hash` không đổi** (`6641849036d6118e` cho rc=20) vì khoá này chỉ nằm ở phần ghi kết quả.
4. Test hợp đồng `tests/test_eval_retrieval.py::test_jev_summary_cong_don_va_tra_none_khi_khong_phai_rj` đã
   cập nhật theo khoá mới (thêm một bằng chứng giả có `degraded_reason`).

## 5. Hai lượt chẩn đoán: `rc20d` (trần 2 s) và `rc20e` (trần 3 s)

Chạy `artifacts/p6-rj/one.sh 20 rc20d`, 23:20:28 → 23:25:21 ngày 06/11/2026 (4 ph 53 s), Arch, chỉ CPU.

| | `rc20` (chính thức) | `rc20c` | **`rc20d` (chẩn đoán)** |
|---|---:|---:|---:|
| Recall@5 | 0,5000 | 0,5078 | 0,5000 |
| Recall@10 | 0,5353 | 0,5471 | **0,5431** |
| MRR | 0,4569 | 0,4600 | 0,4547 |
| nDCG@10 | 0,4585 | 0,4649 | 0,4590 |
| hạ cấp bước rerank | 0/255 | 2/255 | **1/255 = 0,39 %** |
| lý do hạ cấp | — | không lưu | **`timeout`, câu `devset-v1:35`** |
| `retries` | 0 | 0 | **0** |
| `ms_p50` / `ms_p95` (bước rerank) | 758,6 / 1 542,1 ms | 758,1 / 1 555,8 ms | 773,7 / 1 537,2 ms |
| tiền | $0,09544 | $0,09450 | **$0,09514** |

**Lượt xác nhận sau khi nâng trần timeout lên 3 s** (`JEV_TIMEOUT_SECONDS=3` trong `.env`, 23:39:14 → 23:43:56,
cùng `config_hash` vì timeout là biến môi trường **không** vào hash):

| | `rc20` (2 s) | `rc20c` (2 s) | `rc20d` (2 s) | **`rc20e` (3 s)** |
|---|---:|---:|---:|---:|
| hạ cấp bước rerank | 0/255 | 2/255 | 1/255 | **0/255** |
| lý do hạ cấp | — | không lưu | `timeout` | **không có câu nào** |
| `ms_p50` / `ms_p95` (bước rerank) | 758,6 / 1 542,1 ms | 758,1 / 1 555,8 ms | 773,7 / 1 537,2 ms | 758,0 / 1 530,3 ms |
| Recall@5 / Recall@10 | 0,5000 / 0,5353 | 0,5078 / 0,5471 | 0,5000 / 0,5431 | 0,5039 / 0,5353 |
| MRR / nDCG@10 | 0,4569 / 0,4585 | 0,4600 / 0,4649 | 0,4547 / 0,4590 | 0,4626 / 0,4634 |
| tiền | $0,09544 | $0,09450 | $0,09514 | $0,09544 |

Đúng như kỳ vọng **ghi trước** khi chạy (đăng ký ở ticket 07): trần 3 s > p95 bước rerank (1 530 ms) ⇒ hạ cấp về **0/255**,
`degraded_reasons` rỗng. Đây là **xác nhận cơ chế**, không phải một điểm đo mới.

**Ba số R@10 của ba lượt cùng hash:** 0,5353 · 0,5471 · 0,5431 — biên độ 1,2 điểm, lượt chẩn đoán nằm gọn
trong phân bố đã biết ⇒ xác nhận lần nữa là độ ổn định giữa các lượt cùng hash là **có hạn**, không phải hằng số.

## 6. Đọc số: được nói gì, không được nói gì

**Được nói:**

- Nguyên nhân hạ cấp quan sát được là **`timeout`**, không phải 429/quota, không phải schema.
  *Căn cứ:* chuỗi lý do do chính code sinh (`retriever.py:579-580` lấy `JevError.reason`), không phải suy đoán;
  và `retries = 0` loại nhánh `het_quota` vì nhánh đó luôn thử lại trước khi hạ cấp.
- Cơ chế khớp với số độ trễ: `ms_p95` bước rerank của chính lượt này là **1 537 ms**, sát trần 2 s ⇒ đuôi độ
  trễ vượt trần ở một số câu là hợp lý về mặt định lượng.
- Cổng ADR-0026 **đạt**: 1/255 = 0,39 % < 1 % ở trần 2 s; và với trần 3 s thì **0/255**, p95 1 530 ms.
- Cơ chế **đã xác nhận** bằng lượt `rc20e`: nâng trần lên 3 s (cao hơn p95 1 530 ms) thì số câu hạ cấp về **0**. Nói cách
  khác, hạ cấp quan sát được ở trần 2 s **biến mất** khi trần vượt đuôi độ trễ — nhất quán với lý do `timeout` ghi ở `rc20d`.

**Không được nói (ghi rõ để không bị trích quá):**

- **Không** khẳng định `rc20b` (7/255) cùng cơ chế timeout — lượt đó chạy **trước** khi có khoá này nên
  không có lý do nào được lưu. Cùng họ cơ chế thì có thể **giả thuyết**, không phải kết luận. Lượt `rc20e` cũng **không**
  chứng minh điều đó: nó chỉ cho thấy trần 3 s đủ cho **lượt của nó**.
- **Không** nói "trần 3 s là an toàn": `rc35` từng có p95 **1 732 ms** ở trần 2 s; trần 3 s còn biên nhưng không phải vô hạn,
  và biến này **không** nằm trong `config_hash` nên hai lượt khác trần vẫn "cùng hash".
- **Không** biết câu `devset-v1:35` chậm bao nhiêu: `--out` vẫn không lưu độ trễ **từng câu** (mới có lý do).
- **1 câu** là cỡ mẫu nhỏ: tỷ lệ 0,39 % có khoảng bất định rộng (Wilson 95 % cho 1/255 ≈ 0,07 %–2,2 %), nên
  "đạt cổng" là đạt **trên mẫu này**, không phải bảo đảm tỷ lệ thật dưới 1 %.
- Biên an toàn **mỏng**: p95 1,5 s so trần 2 s ⇒ đổi máy, đổi mạng hay tăng rc đều có thể đẩy hạ cấp vượt 1 %
  (`rc35` đã có p95 1 732 ms).

## 7. Đoạn văn mẫu để bê vào chương

> Cổng vận hành của hàng RJ (ADR-0026) gồm hai vế: p95 của bước xếp lại ≤ 2 s và tỷ lệ hạ cấp trên dev
> < 1 %. Cả hai vế đều đạt trên lượt chính thức rc = 20: 0/255 câu hạ cấp và p95 1 542 ms. Tuy nhiên cổng
> này chỉ hành động được nếu biết **vì sao** một câu bị hạ cấp, mà bản đo đầu tiên không lưu lý do: một lượt
> lặp lại cùng cấu hình bị loại vì 7/255 câu hạ cấp (2,7 %) mà không có căn cứ nào để quy nguyên nhân. Vì vậy
> chúng tôi bổ sung khoá `degraded_reasons` (mã câu → lý do) vào phần ghi kết quả, chỉ cho những câu bị hạ
> cấp ở bước xếp lại, và chạy lại **một** lượt cùng `config_hash` để kiểm chứng cơ chế. Kết quả: 1/255 câu
> hạ cấp (0,39 %), lý do `timeout`, không có lần thử lại nào — loại trừ nhánh 429/529 vì nhánh đó luôn thử lại
> trước khi hạ cấp. Con số này khớp với đuôi độ trễ của chính lượt đo (p95 1 537 ms so trần 2 s). Ba lượt
> cùng `config_hash` cho Recall@10 lần lượt 0,5353 · 0,5471 · 0,5431, cho thấy biến thiên giữa các lượt cùng
> cấu hình là khoảng 1,2 điểm Recall@10 — cần ghi khi so các cấu hình khác nhau. Phát hiện này **không** đổi
> kết luận RQ2 (điểm gối rc = 20; xem ticket 07), và lượt chẩn đoán không được tính là một điểm đo mới.

Nếu chương cần chỗ trích: `docs/adr/0026-…md:32` (cổng), `scripts/eval_retrieval.py:178-214` (khoá mới),
`src/traffic_law_chatbot/retrieval/retriever.py:573-585` (sinh lý do), `…/rerank.py:60,189-199` (thử lại),
`.scratch/p6-measurement/issues/07-rq2-rj-row.md` (đăng ký + kết quả), commit `4d9b765`.

## 8. Tái lập

```bash
# 1) khoá degraded_reasons nằm trong code từ commit 4d9b765
git log --oneline -1 4d9b765

# 2) chạy lại đúng lượt (cần OPENROUTER_API_KEY trong .env; ~5 phút, ~$0,095)
bash artifacts/p6-rj/one.sh 20 rc20d2

# 3) đọc lý do
python3 -c "import json;d=json.load(open('artifacts/p6-rj/b2rj-rc20d2.json'));print(d['jev']['b2rj']['degraded'], d['jev']['b2rj']['degraded_reasons'])"
```

`one.sh` đã `set -a; . ./.env; set +a` và ghim `JEV_MODEL=typesafe/jev-1.14-20261014` — **không** dùng alias
`jev-latest`. `--baseline b2rj`, `--bootstrap 1000`, `--rerank-candidates` = tham số thứ nhất.

## 9. Chi phí và trần

Trần cứng đăng ký cho hàng RJ: **$0,65**. Đã tiêu: probe $0,02499 + 7 lượt $0,67625 = **$0,7012**.

Hai lượt chẩn đoán (`rc20d`, `rc20e`) được chủ dự án **duyệt vượt trần** riêng (06/11/2026), ghi ở ticket 07. Trần $0,65 áp cho
**lưới đo**, không áp cho chi phí kiểm chứng cơ chế; mọi lượt thêm sau đây lại phải xin.

## 10. Việc còn lại (nếu muốn chắc hơn)

1. ~~Nâng `JEV_TIMEOUT_SECONDS` lên 3 và đo lại~~ — **đã làm 06/11/2026**: trần 3 s cho **0/255** hạ cấp (lượt `rc20e`).
   **Đã chốt 07/11/2026**: mặc định là **3 s** trong code + `.env.example`, kèm addendum ADR-0026 (biến này **dùng chung** cho cổng
   quyết định Jev `src/traffic_law_chatbot/answer/jev.py:556` và bước xếp lại, nên nó đổi độ trễ đuôi của **mọi** lượt khi Jev bật).
   Số **RQ3 không phụ thuộc** trần này: lượt gold-100 chạy **không** Jev (`scripts/eval_answer.py:259-267` gọi `answer_turn`
   không truyền `jev_gate`; `answer/turn.py:233-235`) nên không gọi Jev lần nào. Điều **có** phụ thuộc: `timeout` không vào `config_hash` ⇒ chạy lại `rc20`/`rc20c`/`rc20d` với `.env` trống giờ ra 3 s;
   muốn tái lập số cũ phải truyền `JEV_TIMEOUT_SECONDS=2` tường minh.
2. **Lưu độ trễ từng câu** (`jev_ms` theo `qid`) vào `--out` nếu muốn phân tích đuôi độ trễ thay vì một con số
   p95 gộp — chưa làm vì chưa có câu hỏi nào cần.
3. Nếu chương RQ2 muốn nói về độ ổn định, dùng luôn cặp `rc20` / `rc20c` (mean overlap top-10 0,9204,
   exact order 3,9 %) đã có ở ticket 07, đừng suy từ ba con số R@10.
