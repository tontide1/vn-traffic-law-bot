# Chấm nhãn 142 lượt trích ngoài nhánh gold (RQ3, hậu kiểm 02/11/2026)

## Vì sao cần

`cite P` của G1 = 0,486 đo "tỷ lệ trích dẫn nằm trong **nhánh gold**", không đo "trích dẫn đúng/sai"
(`RESULTS.md` §8). 240 lượt trích của G1: **98 trong nhánh**, **142 ngoài nhánh**. Nếu phần lớn 142 lượt đó
đúng luật (chỉ là gold không ghi nhãn), thì một câu trong chương RQ3 phải viết lại thành "cite P là **cận
dưới**". Muốn biết thì chỉ có một cách: chấm bằng người.

## Chấm cái gì (không cần câu trả lời của model)

`raw.json` **không lưu text câu trả lời**, nên đừng cố chấm "trích dẫn này có chống lưng cho câu đó không".
Câu hỏi chấm được, và cũng là câu hỏi RQ3 cần:

> **Provision này có phải căn cứ pháp lý cho câu hỏi này không?**

## Thang nhãn (cột `nhan`)

| nhãn | nghĩa |
|---|---|
| `dung_luat` | Là căn cứ pháp lý đúng cho câu hỏi (dù gold không ghi nhãn) — ví dụ Điều quy định mức phạt chung, Khoản về loại xe khác trong cùng Điều |
| `lien_quan` | Cùng chủ đề nhưng **không** phải căn cứ để trả lời (định nghĩa, phạm vi, thủ tục, thẩm quyền) |
| `sai` | Không liên quan tới câu hỏi, hoặc sai văn bản / đã bị thay thế |

Cột `ghi_chu` để trống hoặc ghi một dòng khi ca khó.

## Tệp và cột

`nhan-ngoai-nhanh.tsv` — 142 dòng, mỗi dòng một lượt trích của **G1** (chế độ đang ship):

`qid`, `tier`, `cau_hoi`, `gold` (provision gold của câu), `trich_dan` (provision model trích), `address`,
`hieu_luc` (trạng thái hiệu lực), `co_canh_tham_chieu` (`y` = có cạnh `tham_chieu` trực tiếp với gold trong
`relations.jsonl`), `text` (400 ký tự đầu của provision), `nhan`, `ghi_chu`.

Lọc trước nếu muốn nhanh: 66 dòng `cung_van_ban_khac_dieu` (cùng văn bản, khác Điều — khả năng `dung_luat`
cao nhất), 68 dòng khác văn bản, **4 dòng có `hieu_luc = bi_sua_doi`** (đọc kỹ, dễ sai thật).

## Đã tự động hoá được gì

- **8/142** là **cùng một quy phạm** với nhánh gold (heuristic: text khớp ≥ 40 ký tự hoặc tương đồng > 0,85
  sau khi bỏ số/mục đầu dòng) — không cần chấm, đọc lại một lần rồi đánh `dung_luat` nếu đồng ý.
- **0/142** là bản hợp nhất (VBHN) của chính văn bản gold theo `relations.jsonl` — giả thuyết "phần lớn là
  bản hợp nhất" **không** đúng.
- **134/142** cần mắt người.

## Thời lượng và cỡ mẫu

- Chấm hết 134 dòng: **~90–120 phút** (mỗi dòng ~40–50 s đọc 400 ký tự + đối chiếu câu hỏi).
- Nếu chỉ muốn một con số đủ chắc: chấm **60 dòng ngẫu nhiên** (seed cố định) → CI 95% ±13 điểm ở trường
  hợp xấu nhất (tỉ lệ 50 %); chấm 134 dòng → ±8 điểm. Ghi rõ đã chấm bao nhiêu dòng trong báo cáo.

## Cách dùng kết quả

1. Tính `tỷ lệ dung_luat` trên phần đã chấm.
2. Nếu tỷ lệ đó **cao** (≥ 50 %): thêm một câu vào chương RQ3 — "cite P 0,486 là **cận dưới**: trong X/Y
   lượt trích ngoài nhánh được chấm, Z % là căn cứ pháp lý đúng nhưng gold không ghi nhãn".
3. Nếu **thấp**: giữ nguyên cách đọc hiện tại và ghi "đã chấm, phần ngoài nhánh chủ yếu không phải căn cứ".
4. Cả hai trường hợp: **không** đổi `cite P` đã công bố; chỉ thêm câu diễn giải + đường dẫn tới tệp này.
5. Bảng nhãn đã chấm xong: đổi tên `nhan-ngoai-nhanh-da-cham.tsv` để phiên sau không chấm lại.
