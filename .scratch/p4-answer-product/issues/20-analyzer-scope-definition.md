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

**Status:** ready-for-agent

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
