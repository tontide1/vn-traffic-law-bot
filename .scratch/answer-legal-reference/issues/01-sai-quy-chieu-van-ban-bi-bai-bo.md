# 01: Trả lời sai quy chiếu văn bản — "Điều 14 TT 71/2025/TT-BXD đã bị bãi bỏ" (bãi bỏ đó là của TT 29/2024)

**Status:** ready-for-agent
**Type:** task (lỗi nội dung câu trả lời; phát hiện ở lượt chấm tay `p10-07b`)
**Blocked by:** phần sửa nằm ở vé `03` — bản ghi lỗi này không chặn ai.
**Chạy trên:** không cần máy mạnh (chỉ đọc artifact + corpus đã commit).
**Nguồn:** `artifacts/p10-07a/answers.jsonl` dòng `qid=devset-v1-compound:16` (gitignored) · nhãn chấm tay `artifacts/p10-07a/cham-tay-20-dien.md` (Câu 13) · vé `.scratch/p10-evaluation/issues/07b-human-crosscheck.md`.

## Triệu chứng

qid `devset-v1-compound:16`, `trace_id 1062`, 16/11/2026, chế độ `g1`, 11 799 ms, $0,0004.
Câu hỏi: *"Quy định về Quy định cụ thể trong Thông tư 62/2026/TT-BCA gồm những gì; ngoài ra, theo **Điều 14 Thông tư
71/2025/TT-BXD**, nội dung quy định là gì?"*

Câu trả lời (nguyên văn hai mệnh đề mâu thuẫn nhau, cùng một câu trả lời):

> … Còn Điều 14 Thông tư 71/2025/TT-BXD **đã bị bãi bỏ** [9]; trước đây điều này sửa đổi, bổ sung một số điểm, khoản
> của Điều 339 [3].
> Chi tiết:
> - Điều 14 sửa đổi, bổ sung điểm e khoản 1 … [3].

## Gốc

Chunk model nhận được (nguyên văn `noi_dung` trong Bằng chứng):

| `[n]` | chunk | nội dung |
|---|---|---|
| `[9]` | `71/2025/TT-BXD:Điều63` | `Điều 63. Bãi bỏ Điều 13, Điều 14, Điều 15, Điều 16 của Chương IV` |
| `[3]` | `71/2025/TT-BXD:Điều14` | `Điều 14. Sửa đổi, bổ sung một số điểm, khoản của Điều 339` + nội dung (còn hiệu lực) |

Cùng hai chunk đó trong `docs/corpus/artifacts/chunks.jsonl` mang metadata đủ để phân biệt:

| chunk | `chapter` | `chapter_title` (rút gọn) |
|---|---|---|
| `71/2025/TT-BXD:Điều63` | **Chương XI** | `SỬA ĐỔI, BỔ SUNG MỘT SỐ ĐIỀU CỦA THÔNG TƯ SỐ 29/2024/TT-BGTVT …` |
| `71/2025/TT-BXD:Điều14` | **Chương I** | `SỬA ĐỔI, BỔ SUNG MỘT SỐ ĐIỀU CỦA THÔNG TƯ SỐ 19/2017/TT-BGTVT …` |

⇒ "Chương IV" trong Điều 63 là Chương IV **của TT 29/2024** (văn bản bị sửa đổi), không phải của TT 71. Điều 14 của
chính TT 71 nằm ở Chương I và **không** bị bãi bỏ. Mệnh đề "Điều 14 TT 71 đã bị bãi bỏ" **trái bằng chứng**.

Nhưng metadata đó không tới được model: `header` của chunk không mang Chương/Mục (`docs/adr/0016-…md:6,12` — cố ý, để
tiết kiệm 48 token/Điều), `payload_of` không đưa `chapter`/`chapter_title` vào Qdrant
(`src/traffic_law_chatbot/retrieval/embed_index.py:127-141`), `EvidenceChunk` không có trường đó
(`src/traffic_law_chatbot/retrieval/retriever.py:133-144`), và `build_payload` chỉ gửi `text` + `dia_chi`
(`src/traffic_law_chatbot/answer/generator.py:54-64`). Model phải tự suy "Chương IV của văn bản nào" và suy sai.

## Vì sao hai lớp canh hiện tại không bắt

- `citation_check.check_citations` (`src/traffic_law_chatbot/answer/citation_check.py:230`) chỉ đối chiếu **6 loại con số
  pháp lý** (tiền, điểm, tháng, ngày, km/h, nồng độ cồn — `:145`) với chunk được trích. Mệnh đề sai không chứa con số
  nào thuộc 6 loại đó ⇒ `loi_trich_dan: []`, cổng đầu ra vẫn đạt.
- Judge faithfulness `z-ai/glm-5.3-flash` cho `du_can_cu` (`ly_do`: *"…Điều 14 TT 71/2025/TT-BXD bị bãi bỏ theo Điều
  63 [9]…"*): nó chấm "mệnh đề có căn cứ trong Bằng chứng", không chấm **quy chiếu văn bản**.
- 4/5 bộ nhãn tự động cũng gán `du_can_cu`; grader B bắt được dấu hiệu nhưng gán `thieu_can_cu`. Không bộ nào gán
  `trai_bang_chung`.

## Tiêu chí đạt

- [ ] Chạy lại đúng qid này sau khi vé `03` xong: **không** còn mệnh đề nói Điều 14 TT 71/2025/TT-BXD đã bị bãi bỏ; nếu
      nêu bãi bỏ thì phải nêu đúng văn bản bị bãi bỏ.
- [ ] Câu trả lời không còn tự mâu thuẫn: cùng một điều không vừa "bị bãi bỏ" vừa được trích dẫn nội dung.
- [ ] Có test canh ở **biên mạnh nhất của tầng đã sửa** (tầng payload/`build_payload` ⇒ test ở harness trả lời; tầng
      chunker ⇒ test ở chunker). Không viết test giả lập riêng cho ca này.
- [ ] Ghi lại trong Comments: qid, `trace_id`, nhãn trước/sau, và đường dẫn artifact của lượt chạy lại.

## Không làm trong vé này

Không đổi cổng đầu ra (`passes_output_gate`), không thêm luật tất định "bãi bỏ phải cùng văn bản" — đó là đề xuất
riêng, cần ADR vì nó đổi cổng sản phẩm.

## Comments
