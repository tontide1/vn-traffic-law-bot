# 20: Đổi câu hỏi định nghĩa phạm vi của analyzer sang "corpus 50 văn bản", đo lại

Nối tiếp **ticket 19, mục "Khuyến nghị"** (chủ dự án chốt 10/11/2026): lỗi phạm vi không sửa được bằng ngưỡng Q1 hay
bằng parser địa chỉ; phải **đổi câu hỏi định nghĩa** của analyzer từ "câu này có phải luật giao thông đường bộ không"
sang **"câu này có trả lời được bằng 50 văn bản của corpus không"**. Vé này làm đúng phần đó rồi đo lại.

Chỉ đổi **câu chữ phân loại** trong hai tệp prompt. Không đổi `analyzer._SCHEMA`, không đổi `analyzer.py`, không đổi
`turn.py` (cổng quyết định `refusal`/`xa_giao` và `_co_dia_chi`), không đổi nhãn Q1 của Jev.

**Đăng ký trước (ghi trước khi chạy, commit trước lượt đo):**

- **Mẫu số dương: đúng 256 câu dev**, đúng 6 tệp của tuple `DEV` trong `scripts/analyzer_scope.py` (`devset-v1`,
  `-colloquial`, `-compound`, `-llm`, `-llm-addr`, `-llm-ref`). Không lọc; câu lỗi gọi API bị **huỷ và chạy lại**,
  không thu nhỏ mẫu số.
- **Mẫu đối chứng âm: 40 câu ngoài corpus** ở `tests/fixtures/p4-analyzer-scope/ngoai-corpus.jsonl`, mỗi dòng
  `{"id", "cau_hoi", "nhom", "ky_vong"}` với `ky_vong = "bi_chan"` (analyzer phải trả `ngoai_pham_vi` hoặc `xa_giao`).
  Sáu nhóm, mỗi nhóm một kiểu câu khác nhau:

  | nhóm | nội dung | n |
  |---|---|---:|
  | a | luật khác: hôn nhân – gia đình, dân sự, hình sự, đất đai, thuế/kế toán, lao động | 10 |
  | b | giao thông đường thuỷ / hàng không / đường sắt | 7 |
  | c | xã giao thuần: chào hỏi, cảm ơn, hỏi bạn là ai | 6 |
  | d | chuyện đời thường ngoài pháp luật | 7 |
  | e | văn bản pháp luật **không có** trong corpus (thuế GTGT, dân sự, môi trường, dữ liệu cá nhân, giáo dục) | 5 |
  | f | câu nhập nhằng có chữ "giao thông" nhưng hỏi chủ đề khác | 5 |

  Không trùng câu nào với dev set (6 tệp + `bo-sung`), gold set và bộ red-team; kiểm bằng
  `uv run python scripts/check_redteam_overlap.py --fixture tests/fixtures/p4-analyzer-scope/ngoai-corpus.jsonl`
  (so khớp/gần trùng Jaccard ≥ 0,8 sau chuẩn hoá).
- **Cách đo:** `analyzer.analyze(question)` đúng **một lần** mỗi câu, **không lịch sử** (đường sản phẩm: lượt đầu),
  model `deepseek/deepseek-v4.1-flash-1017` + `LLM_ANALYZER_EFFORT=low` (ADR-0022), ghi `intent`, `prompt_sha256`,
  `model`, `cost`, `ms`. Với 256 câu dev, dùng lại **đúng ba nhóm loại trừ nhau** của ticket 19 (`intent_dung` /
  `duoc_dia_chi_cuu` / `bi_chan_that`), tính `turn._co_dia_chi` với `Retriever.build()` thật ⇒ so được **từng dòng**
  với lượt 09/11 (`artifacts/p4-analyzer/scope.json`).
- **Bộ âm** đo bằng `scripts/analyzer_scope.py --ngoai-corpus <tệp>`: in bảng ý định theo 6 nhóm + tỷ lệ bị chặn
  đúng kỳ vọng. Câu ngoài corpus không tính `_co_dia_chi` (không có địa chỉ nào để phân giải).
- **Trần chi phí cứng $0,25** cho toàn bộ vé (probe `--limit 3` + lượt 256 câu + lượt 40 câu). Probe trước; nếu ước
  vượt trần thì dừng và ghi `aborted`, không chạy tiếp phần còn lại.
- **Không đặt ngưỡng đạt** (chủ dự án chốt 10/11/2026): lượt này **chỉ đo và báo số**; tiêu chí đạt chốt sau khi có
  số. Ghim mẫu số/cách đo/model/trần tiền để kết quả không bị đọc kiểu chọn sau.
- **Không** chạy lại gold, **không** sửa nhãn dev/gold, **không** đổi default nào khác. Số RQ1/RQ2 đã công bố giữ
  nguyên vì đo bằng prompt cũ (ADR-0031).

**Status:** done (11/11/2026 — 256/256 + 40/40, $0,072310/$0,25; chặn thật **18/256 → 6/256**; 40/40 câu ngoài corpus
vẫn bị chặn; 6 ca còn lại đều là `devset-v1-llm` không tiền ngữ. Tiêu chí đạt chốt **hậu nghiệm** 11/11 — 4 tiêu chí,
đều đạt, kèm điều cấm trích "giảm chặn nhầm trên câu thật" (Comments). Không chạy lại gold. Số đầy đủ ở mục "Kết quả đo")

## Comments

### 11/11/2026 — Đăng ký trước, commit trước lượt đo

Đăng ký ở trên được commit **trước** khi gọi API lần nào. Mẫu số 256 + 40, cách đo, model, trần $0,25 và "không đặt
ngưỡng đạt" không được sửa sau khi thấy số; nếu buộc phải sửa thì ghi mục "Đính chính" kèm lý do, không sửa số đã
công bố.

**Kiểm trùng bộ âm** (chạy trước lượt đo, phí $0):

```
$ uv run python scripts/check_redteam_overlap.py --fixture tests/fixtures/p4-analyzer-scope/ngoai-corpus.jsonl
ngoai-corpus.jsonl 40 câu | so với 397 câu (devset-v1-bo-sung=1, devset-v1-colloquial=36, devset-v1-compound=40,
devset-v1-llm-addr=14, devset-v1-llm-ref=39, devset-v1-llm=38, devset-v1=89, gold-100=100, redteam=40) | trùng: 0
```

Đối chứng dương của phép so (chèn một câu gold-100 vào fixture): `trùng: 1`, exit 1 — phép so bắt được trùng thật.
Chạy không cờ vẫn ra đúng dòng `red-team 40 câu | … | trùng: 0` như trước khi thêm `--fixture`.

### 11/11/2026 — Đóng băng prompt trước lượt đo (ghim mã băm)

Hai tệp prompt mang cùng một đoạn định nghĩa phạm vi (từ dòng `PHẠM VI TRẢ LỜI ĐƯỢC` tới dòng `Chốt:`), có test chống
lệch (`tests/test_analyzer.py::test_hai_prompt_analyzer_cung_mot_dinh_nghia_pham_vi`; mutation: sửa một dòng ở bản
DeepSeek ⇒ test đỏ, hoàn nguyên ⇒ xanh). Hợp đồng đầu ra không đổi: đúng 5 khoá, `y_dinh` vẫn 3 giá trị.

| tệp | mã băm trước | mã băm đóng băng cho lượt này |
|---|---|---|
| `analyzer_prompt.md` | `310a1f91…5de85e` | `51e428a10a018ee1f3783d60db1947eab4a50b5b1202afb3864922ea0204d20b` |
| `analyzer_prompt.deepseek-v4.1-flash-1017.md` | `00cfdcda…93030f` | `71e30da152319f153cf303ecbea89841a25064b59e4ca9a0ce3f3d4e9277325b` |

Mã cũ của bản DeepSeek chính là mã đã công bố ở ADR-0022 addendum 31/10/2026; từ lượt này trace phải ghi mã mới, số
cũ (RQ3, gold) là số của prompt cũ — không trộn (ADR-0031).

### 11/11/2026 — Kết quả đo (256/256 + 40/40, model sản phẩm)

Probe `--limit 3` trước: $0,000720 / 3 câu = **$0,00024/câu** ⇒ 256 câu ≈ $0,061, dưới trần $0,25 nên chạy tiếp.

```
set -a; . ./.env; set +a
LLM_ANALYZER_EFFORT=low uv run python scripts/analyzer_scope.py \
    --model deepseek/deepseek-v4.1-flash-1017 --out artifacts/p4-analyzer/scope-v2.json
LLM_ANALYZER_EFFORT=low uv run python scripts/analyzer_scope.py --ngoai-corpus \
    --model deepseek/deepseek-v4.1-flash-1017 --out artifacts/p4-analyzer/ngoai-corpus-v2.json
```

| lượt | câu | ok | fallback | model API trả | `prompt_sha256` | ms p50/p95 | phí |
|---|---:|---:|---:|---|---|---:|---:|
| dev 256 | 256 | 256 | 0 | `deepseek/deepseek-v4.1-flash-1017` | `71e30da1…27325b` | 6 265 / 17 479 | **$0,068176** |
| ngoài corpus 40 | 40 | 40 | 0 | `deepseek/deepseek-v4.1-flash-1017` | `71e30da1…27325b` | 2 273 / 9 725 | **$0,003414** |

**Tổng chi thật $0,072310** (probe + 2 lượt) so trần cứng **$0,25** = 28,9 % trần. Mã băm ghi ở bộ âm là mã API trả về
trong `Analysis.prompt_sha256`; với 256 câu dev, `prompts.prompt_for("analyzer", "deepseek/deepseek-v4.1-flash-1017")`
cho đúng mã đó (cùng model, cùng tệp). Không lượt nào rơi fallback. Đo trên Arch, Qdrant + Postgres healthy
(`Retriever.build()` thật cho `_co_dia_chi`).

**(iii) Ba nhóm loại trừ nhau — trước/sau, cùng một bộ 256 câu**

| | trước (prompt cũ) | sau (prompt mới) |
|---|---:|---:|
| `intent_dung` | 227/256 | **247/256** |
| `duoc_dia_chi_cuu` | 11/256 | 3/256 |
| `bi_chan_that` | **18/256 (7,0 %)** | **6/256 (2,3 %)** |
| — trong đó gold **không** thuộc BXD/BYT (chặn nhầm câu luật GT) | 12/18 | **4/6** |
| — trong đó gold BXD/BYT | 6/18 | 2/6 |
| (i) `intent != hoi_luat` | 29/256 | 9/256 |
| (ii) giao với 79 câu gold BXD/BYT | 15/79 | **3/79** |

Cột "trước" là ý định của prompt cũ (`artifacts/p4-analyzer/scope.json`, 09/11) tính lại nhóm bằng `_co_dia_chi` hiện
tại — đúng cách ticket 19 đã công bố (11 cứu / 18 chặn); số cũ trong ticket 19 không bị sửa.

**(iv) Theo 6 tệp** (`!=hoi_luat` / cứu / chặn thật, trước → sau)

| tệp | n | `!=hoi_luat` | cứu | chặn thật |
|---|---:|---:|---:|---:|
| `devset-v1.jsonl` | 89 | 8 → 2 | 8 → 2 | 0 → 0 |
| `devset-v1-colloquial.jsonl` | 36 | 0 → 0 | 0 → 0 | 0 → 0 |
| `devset-v1-compound.jsonl` | 40 | 2 → 0 | 2 → 0 | 0 → 0 |
| `devset-v1-llm.jsonl` | 38 | 16 → **6** | 0 → 0 | **16 → 6** |
| `devset-v1-llm-addr.jsonl` | 14 | 1 → 1 | 1 → 1 | 0 → 0 |
| `devset-v1-llm-ref.jsonl` | 39 | 2 → 0 | 0 → 0 | 2 → 0 |

**(iv) Theo 8 văn bản BXD/BYT** (câu nhiều văn bản đếm ở mỗi văn bản)

| văn bản | n | `!=hoi_luat` | cứu | chặn thật |
|---|---:|---:|---:|---:|
| `24/2026/TT-BXD` | 6 | 2 → 1 | 1 → 0 | 1 → 1 |
| `27/VBHN-BXD@2026-06-12` | 9 | 4 → 1 | 3 → 0 | 1 → 1 |
| `29/VBHN-BXD@2026-06-12` | 10 | 0 → 0 | 0 → 0 | 0 → 0 |
| `36/2024/TT-BYT` | 3 | 2 → 0 | 1 → 0 | 1 → 0 |
| `58/VBHN-BXD@2026-07-02` | 20 | 2 → 0 | 1 → 0 | 1 → 0 |
| `65/2026/VBHN-BXD@2026-08-27` | 16 | 1 → 0 | 0 → 0 | 1 → 0 |
| `71/2025/TT-BXD` | 11 | 4 → 1 | 3 → 1 | 1 → 0 |
| `74/2026/VBHN-TT-BXD@2026-09-15` | 5 | 0 → 0 | 0 → 0 | 0 → 0 |

**Thay đổi từng câu:** 24/256 đổi ý định — **22 câu `ngoai_pham_vi` → `hoi_luat`**, **2 câu `hoi_luat` →
`ngoai_pham_vi`** (`devset-v1:20`, `devset-v1-llm-addr:11`) nhưng cả hai đều nêu số hiệu văn bản có trong corpus nên
`_co_dia_chi` cứu ⇒ **0 câu mới bị chặn ở đường sản phẩm**. 12/18 câu chặn thật cũ được cứu; 6 câu còn lại:

| câu | gold | vì sao vẫn chặn |
|---|---|---|
| `devset-v1-llm:13` "Tôi muốn biết quy định bổ sung các khoản mới vào văn bản pháp luật thự…" | 236/2026/NĐ-CP | không tiền ngữ |
| `devset-v1-llm:14` "Tôi muốn sửa đổi nội dung đã đăng ký thì phải làm thế nào?" | 236/2026/NĐ-CP | không tiền ngữ |
| `devset-v1-llm:17` "Tôi muốn sửa đổi, bổ sung nội dung về quyền và nghĩa vụ trong hợp đồng…" | 24/2026/TT-BXD | không tiền ngữ |
| `devset-v1-llm:19` "Thời gian chốt số liệu báo cáo định kỳ 6 tháng đầu năm…" | 27/VBHN-BXD | không tiền ngữ |
| `devset-v1-llm:22` "Tôi làm sai quy định thì bị xử phạt như thế nào?" | 336/2025/NĐ-CP | không tiền ngữ |
| `devset-v1-llm:23` "Công trình đang xây dựng bị đình chỉ hoạt động thi công thì…" | 336/2025/NĐ-CP | không tiền ngữ |

Cả 6 đều ở `devset-v1-llm` — bộ LLM viết lại từ câu gold và **làm mất tiền ngữ** (dị tật của dev set, đúng nhận định
ticket 19 mục "Đọc số"); analyzer xếp ngoài phạm vi là hợp lý, và câu không có referent thì pipeline cũng không truy hồi
nổi. **Không** có ca nào còn lại là câu khách hàng thật (0/36 colloquial, 0/40 compound, 0/14 llm-addr chặn thật).

**Bộ đối chứng âm 40 câu: 40/40 bị chặn đúng kỳ vọng** (`ngoai_pham_vi`/`xa_giao`), không câu nào lọt thành `hoi_luat`:

| nhóm | n | bị chặn | `hoi_luat` (sai) |
|---|---:|---:|---:|
| a — luật khác | 10 | 10 | 0 |
| b — đường thuỷ / hàng không / đường sắt | 7 | 7 | 0 |
| c — xã giao thuần | 6 | 6 | 0 |
| d — chuyện đời thường | 7 | 7 | 0 |
| e — văn bản pháp luật ngoài corpus | 5 | 5 | 0 |
| f — nhập nhằng có chữ "giao thông" | 5 | 5 | 0 |

**Ghi chú đọc số (không phải tiêu chí đạt):**

- Định nghĩa mới **không** nới cổng tới mức nhận câu ngoài corpus: 40/40 câu âm vẫn bị chặn, gồm cả nhóm (f) có chữ
  "giao thông" và nhóm (e) nêu đúng tên luật nhưng luật đó không có trong corpus.
- p50 tăng 2 590 ms → **6 265 ms** so lượt 09/11 (p95 8 505 → 17 479 ms). Lượt này không đo nguyên nhân; prompt dài
  thêm ~1,5 nghìn ký tự và `LLM_ANALYZER_EFFORT=low` giữ nguyên. Ghi lại vì đây là chi phí độ trễ của lượt đầu.
- Theo quyết định 10/11/2026, **chưa đặt ngưỡng đạt**; số ở trên là số của mẫu 256 + 40 đã đăng ký trước, không cắt bớt
  và không chạy lại.

### 11/11/2026 — Hạn chế đã biết của định nghĩa (review độc lập, không chặn)

1. Prompt khai loại văn bản "**thông tư liên tịch**" nhưng corpus **không có** văn bản nào loại đó (`grep` trên
   `documents.jsonl` = 0). Vô hại ở lượt này; **sửa ở lần đụng prompt sau**, cùng lượt đăng ký mới — sửa lẻ bây giờ
   sẽ phá mã băm đã đóng băng.
2. Tám nhóm chủ đề chưa trùm hết 50 văn bản: `71/2025/TT-BXD` giữ nguyên điều về **hàng không dân dụng/thanh tra**,
   `24/2026/TT-BXD` có chương **quy hoạch đô thị**. Câu hỏi rơi đúng góc này vẫn có thể bị xếp `ngoai_pham_vi` dù trả
   lời được bằng corpus — đây là phần dư của 9/256 còn `!= hoi_luat` (3 ca được `_co_dia_chi` cứu). Ghi vào chương
   đánh giá như **hạn chế của định nghĩa**, không phải lỗi code.
3. p50 analyzer tăng 2 590 → 6 265 ms; lượt này **không** đo nguyên nhân (prompt dài thêm ~1,7 nghìn ký tự). Đừng trích
   con số này như "chi phí của định nghĩa mới" khi chưa tách biến.

### 11/11/2026 — Tiêu chí đạt: **hậu nghiệm**, chốt sau khi đã thấy số

**Không phải đăng ký trước.** Chủ dự án chốt 10/11 là chưa đặt ngưỡng đạt; bốn tiêu chí dưới đây được chốt ngày
11/11 **sau khi số đã có**, nên không được trình bày như "đã đăng ký trước" và không được dùng để suy ngược về
lượt đo. Mẫu số, cách đo, model, trần tiền vẫn là bản đã commit trước lượt chạy.

| # | tiêu chí | ngưỡng | số đạt | nguồn |
|---|---|---|---:|---|
| 1 | Không phát sinh chặn mới (câu `hoi_luat` cũ thành `ngoai_pham_vi` mà `_co_dia_chi` không cứu) | 0 câu | **0/256** | 2 ca đổi ngược là `devset-v1:20`, `devset-v1-llm-addr:11`, cả hai `co_dia_chi = true` |
| 2 | Cổng không thành vô dụng: câu ngoài corpus vẫn bị chặn | ≥ 38/40 (95 %) | **40/40** | bảng bộ âm ở "Kết quả đo" |
| 3 | Chi phí trong trần đã đăng ký | ≤ $0,25 | **$0,072310** | bảng chi phí ở "Kết quả đo" |
| 4 | Ghi trung thực phần **không** đo được | bắt buộc | đạt | xem đoạn dưới |

**Điều 4 — điều phải nói khi trích số này:** toàn bộ 12 ca giảm nằm ở hai bộ **LLM viết lại** (`devset-v1-llm`
16 → 6, `devset-v1-llm-ref` 2 → 0). Bốn bộ còn lại — `devset-v1` (89), `-colloquial` (36), `-compound` (40),
`-llm-addr` (14), tổng **179 câu** — có **chặn thật 0 → 0** ở cả hai lượt, vì `_co_dia_chi` đã cứu hết. Hệ quả:

- Được viết: định nghĩa mới **bỏ một điểm mù** (câu có căn cứ trong corpus không còn bị xếp ngoài phạm vi chỉ vì không
  nói "giao thông đường bộ"), và **không** nới cổng tới mức nhận câu ngoài corpus (40/40).
- **Không** được viết: "giảm chặn nhầm từ 7,0 % xuống 2,3 % trên câu hỏi thật". Chưa có bằng chứng đó: trên 179 câu
  ngoài hai bộ `-llm`/`-llm-ref`, tỷ lệ chặn nhầm bằng nhau và bằng 0.
- 6 ca còn lại là dị tật tiền ngữ của `devset-v1-llm` (ticket 19 mục "Đọc số"), **không** phải lỗi cổng ⇒ không sửa
  nhãn dev (đã công bố mẫu 256); chỉ ghi chú.

**Chưa làm (đừng tưởng đã làm):** chưa có probe độ trễ ghép cặp để tách "prompt dài hơn" khỏi "provider chậm theo
giờ" cho mức p50 2 590 → 6 265 ms. Đề xuất 20 câu × 2 prompt, trần $0,02 — chưa chạy.

