---
status: accepted
date: 2026-11-10
---

# Phạm vi của analyzer là corpus 50 văn bản, không phải "luật giao thông"

Analyzer đang chấm `y_dinh = ngoai_pham_vi` theo định nghĩa "không phải câu hỏi luật giao thông đường bộ", còn phạm vi
sản phẩm là **50 văn bản của corpus** (ADR-0001) — trong đó có văn bản Bộ Xây dựng về đào tạo lái xe, vận tải đường bộ,
đăng kiểm và văn bản Bộ Y tế về sức khoẻ người lái. Hai định nghĩa khác nhau nên câu có gold trong corpus vẫn bị
`turn.py` chặn (`refusal`/`xa_giao`) **trước** truy hồi, trừ khi `turn._co_dia_chi` cứu (ADR-0004 addendum 09/11/2026).

Ticket 19 đo trên 256 câu dev (prompt cũ): 29/256 câu `intent != hoi_luat`, trong đó 11 câu được `_co_dia_chi` cứu ⇒
**18/256 (7,0 %)** bị chặn thật dù câu có gold. Đọc từng ca: **14/18 không có tiền ngữ** (không nêu số hiệu văn bản,
không nêu Điều/Khoản — 16 ca nằm ở `devset-v1-llm`, bộ do LLM viết lại từ câu gold và làm mất tiền ngữ), 4 ca còn lại
chỉ nêu Điều/Khoản. Cùng lỗi định nghĩa này làm **Q1 của Jev** (`answer/jev.py:164-168`) chặn nhầm 17/17 câu có gold
trong corpus, nên Q1 đã tắt (`intent=1,01`, ticket 14, ADR-0030).

## Quyết định

**Định nghĩa phạm vi = câu trả lời được bằng 50 văn bản của corpus**, mô tả theo **nhóm chủ đề** suy từ
`docs/corpus/artifacts/documents.jsonl` (không dán danh sách 50 số hiệu vào prompt): trật tự an toàn giao thông đường bộ;
xử phạt vi phạm hành chính và trừ điểm/phục hồi điểm giấy phép lái xe; đăng ký xe – biển số – kiểm định – khí thải; đào
tạo, sát hạch, giấy phép lái xe; vận tải đường bộ, bến xe, trạm dừng nghỉ; tốc độ – khoảng cách – báo hiệu đường bộ –
kết cấu hạ tầng; sức khoẻ người lái xe; thủ tục hành chính và phân cấp thẩm quyền thuộc các lĩnh vực đó. Câu chốt:
câu trả lời được bằng các văn bản thuộc các nhóm trên thì là `hoi_luat`, kể cả khi câu không nói "giao thông đường bộ"
và kể cả văn bản do Bộ Xây dựng / Bộ Y tế / Bộ Công an ban hành.

Hai tệp prompt (`analyzer_prompt.md`, `analyzer_prompt.deepseek-v4.1-flash-1017.md`) mang **cùng một đoạn định nghĩa**
(từ dòng `PHẠM VI TRẢ LỜI ĐƯỢC` tới dòng `Chốt:`), có test chống lệch (`tests/test_analyzer.py`). Lý do phải sửa cả
hai: `prompts.prompt_for` chọn bản riêng theo model, hai bản lệch nhau thì sản phẩm đổi hành vi theo model mà không ai
biết (ADR-0022).

**Không đổi** hợp đồng đầu ra: đúng 5 khoá, `y_dinh` chỉ 3 giá trị `hoi_luat` / `xa_giao` / `ngoai_pham_vi`; không
đổi `analyzer._SCHEMA`, không đổi `analyzer.py`, không đổi `turn.py` (`_co_dia_chi`, cổng quyết định), không đổi nhãn
Q1 của Jev.

## Hệ quả

- **Cổng rộng hơn ⇒ tốn thêm lượt gọi LLM cho câu trước đây bị chặn.** Câu từng trả `refusal`/`xa_giao` bằng 0 đồng
  nay chạy truy hồi + generator (~$0,0005–0,001 và ~12 s p50 mỗi câu, ADR-0022/effort-levels). Đây là giá của việc
  không từ chối câu có căn cứ; rủi ro đổi lại là nhận câu ngoài corpus, được đo bằng bộ đối chứng âm 40 câu (ticket 20).
- **Số RQ đã công bố giữ nguyên**, không chạy lại: RQ1/RQ2 đo bằng harness truy hồi trên **câu thô** (không gọi
  analyzer) nên không chịu ảnh hưởng; RQ3 đo bằng prompt analyzer **cũ** nên số của nó là số của prompt cũ.
- **Mã băm prompt đổi** — trace/harness phải ghi mã băm mới, và không được trộn hai bộ số:

  | tệp | trước | sau |
  |---|---|---|
  | `analyzer_prompt.md` | `310a1f916abe81ede663ae4e710bbac8c4c37ca18eed48a796d4d4fcab5de85e` | `51e428a10a018ee1f3783d60db1947eab4a50b5b1202afb3864922ea0204d20b` |
  | `analyzer_prompt.deepseek-v4.1-flash-1017.md` | `00cfdcda8b4f87dded06ab56205384ee86a86174bad7e6472c9e0e68ff93030f` | `71e30da152319f153cf303ecbea89841a25064b59e4ca9a0ce3f3d4e9277325b` |

  Mã băm `00cfdc…` là mã đã công bố ở ADR-0022 addendum 31/10/2026 cho analyzer của DeepSeek V4.1 Flash; **nó không
  còn mô tả tệp hiện tại**.
- **Q1 của Jev giữ nguyên tắt** (`intent=1,01`) và không đổi nhãn Q1 trong `jev.py`: bật lại Q1 phải áp **cùng định
  nghĩa mới** này, nếu không lỗi định nghĩa cũ quay lại nguyên vẹn.
- **Lượt này chỉ đo và báo số.** Chủ dự án chốt 10/11/2026: chưa đặt ngưỡng đạt; tiêu chí đạt chốt sau khi có số, trên
  mẫu số/cách đo/model/trần tiền đã đăng ký trước ở ticket 20. Tiêu chí đạt đã chốt **hậu nghiệm** ngày 11/11 (ticket 20,
  bốn tiêu chí, đều đạt) — kèm điều cấm: **không** trích "giảm chặn nhầm trên câu hỏi thật", vì 179 câu ngoài hai bộ
  `-llm`/`-llm-ref` có chặn thật 0 → 0.
- Sửa được lớp "analyzer hiểu phạm vi hẹp"; **không** sửa dị tật của `devset-v1-llm` (14/18 ca chặn thật không có tiền
  ngữ): câu không có referent thì vẫn không truy hồi nổi, dù analyzer có gắn `hoi_luat`.
- **Hạn chế của định nghĩa** (review độc lập 11/11, ticket 20): tám nhóm chủ đề chưa trùm hết 50 văn bản
  (`71/2025/TT-BXD` có mảng hàng không dân dụng/thanh tra, `24/2026/TT-BXD` có chương quy hoạch đô thị), và prompt
  khai "thông tư liên tịch" trong khi corpus không có văn bản loại đó. Sửa cả hai ở lần đụng prompt sau, kèm lượt đo
  đăng ký mới.
