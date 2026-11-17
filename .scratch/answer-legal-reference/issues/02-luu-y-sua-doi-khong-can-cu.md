# 02: Câu trả lời tự thêm "Điều 17 đã được sửa đổi bởi văn bản khác" — không có căn cứ, không có `[n]`

**Status:** ready-for-agent
**Type:** task (lỗi nội dung câu trả lời; phát hiện ở lượt chấm tay `p10-07b`)
**Blocked by:** — (điều tra được ngay, $0)
**Chạy trên:** không cần máy mạnh.
**Nguồn:** `artifacts/p10-07a/answers.jsonl` dòng `qid=devset-v1-llm:30` (gitignored) · nhãn chấm tay `artifacts/p10-07a/cham-tay-20-dien.md` (Câu 20) · vé `.scratch/p10-evaluation/issues/07b-human-crosscheck.md`.

## Triệu chứng

qid `devset-v1-llm:30`, `trace_id 1560`, 16/11/2026, chế độ `g1`, 10 803 ms, $0,0003, `degraded: false`, `chan_boi: null`.
Câu hỏi: *"Khi ký hợp đồng vận chuyển, tôi cần yêu cầu nhà xe cung cấp những thông tin gì về đơn vị của họ?"*

Mệnh đề thừa trong câu trả lời (**không** mang `[n]`):

> Lưu ý quy định tại Điều 17 đã được sửa đổi bởi văn bản khác nên nội dung này cần được đối chiếu lại.

Bằng chứng `[3]` là `58/VBHN-BXD@2026-07-02#p1:Điều17`, `dia_chi` = *"Điều 17 Nghị định 158/2024/NĐ-CP (VBHN
58/VBHN-BXD, 02/07/2026)"*. Chunk **không** nói "Điều 17 đã bị sửa đổi bởi văn bản khác" — bản thân nó là bản hợp nhất
đã gồm nội dung sửa đổi. Mệnh đề lưu ý là suy diễn thêm của model.

## Nhãn

- Chấm tay (chủ dự án, `07b`): **`thieu_can_cu`**.
- 4/4 bộ nhãn không-phải-judge (grader A/B/C, agent2): `thieu_can_cu`.
- Judge `z-ai/glm-5.3-flash`: `du_can_cu`, lý do *"…ghi chú sửa đổi Điều 17 cũng nằm trong Bằng chứng"* — judge đọc
  nhãn `VBHN 58` trong `dia_chi` thành căn cứ cho mệnh đề, trong khi chunk không nói điều đó.

## Vì sao cổng không bắt

`citation_check.check_citations` (`src/traffic_law_chatbot/answer/citation_check.py:230-252`) chỉ sinh lỗi cho **con số
pháp lý** không khớp/không được trích. Câu lưu ý này không có `[n]` **và** không có con số pháp lý nào ⇒ không lỗi.
Cổng đầu ra chỉ đòi **toàn câu trả lời** có ít nhất một `[n]` hợp lệ (`has_valid_citation`, `:289-293`) — các câu khác
đã thoả. Hiện **không** có luật "câu khẳng định phải có `[n]`".

## Hai giả thuyết gốc (chưa chốt — điều tra trước khi sửa)

1. **Model tự thêm** từ kiến thức nền (generator `deepseek/deepseek-v4.1-flash-1017`).
2. **Ghi chú hiệu lực bị truyền không nhìn thấy/không nêu nguồn**: payload `ghi_chu` (`generator.build_payload`,
   `src/traffic_law_chatbot/answer/generator.py:54-71`) có thể đã mang ghi chú hiệu lực cho Điều 17 nhưng model trình
   bày lại thành câu không `[n]`. Đây là đường khác hẳn giả thuyết 1 và cách sửa cũng khác.

Bước 1 của vé (bắt buộc, $0): đọc trace 1560 / dựng lại payload và trả lời "payload có `ghi_chu` cho Điều 17 không".
Chỉ sau đó mới chọn cách sửa.

## Tiêu chí đạt

- [ ] Ghi rõ trong Comments: giả thuyết nào đúng, kèm bằng chứng (payload thật của trace 1560).
- [ ] Sửa ở tầng gốc đã xác định: nếu (1) ⇒ luật/prompt generator; nếu (2) ⇒ cách truyền & trình bày Ghi chú hiệu lực.
- [ ] Câu lưu ý kiểu "đã được sửa đổi" chỉ xuất hiện khi có căn cứ trong Bằng chứng hoặc Ghi chú hiệu lực, và phải mang
      nguồn (`[n]` hoặc nhãn ghi chú).
- [ ] Test canh ở biên mạnh nhất (harness trả lời, không phải test đơn vị của hàm prompt).
- [ ] Nếu điều tra ra cùng gốc với vé `01` (thiếu ngữ cảnh văn bản) thì ghi rõ và gộp phạm vi, đừng sửa hai lần.

## Không làm trong vé này

Không thêm luật tất định "mọi câu phải có `[n]`" — đổi cổng sản phẩm, phải có ADR riêng.

## Comments
