# Chấm nhãn lượt trích ngoài nhánh gold (RQ3, hậu kiểm 02/11/2026)

## Vì sao cần

`cite P` (G1 = 0,486) đo "tỷ lệ trích dẫn nằm trong **nhánh gold**", không đo "trích dẫn đúng/sai"
(`RESULTS.md` §8). Câu chữ RQ3 trong `PLAN.md:11` hỏi **"giảm tỷ lệ trích dẫn sai"** — vế này hiện **chưa
có số**. Muốn có thì chỉ có một cách: chấm bằng người.

**Cần cả hai chế độ.** Tsv có cột `che_do` (g0/g1): **288 lượt** (g0 146, g1 142). Chỉ chấm G1 thì đo được
*mức*, không đo được *giảm* — mà RQ3 hỏi "giảm bao nhiêu".

## Chấm cái gì (không cần text câu trả lời)

`raw.json` không lưu text câu trả lời, nên câu chấm được là:

> **Provision này có phải căn cứ pháp lý cho câu hỏi này không?**

## Thang nhãn (cột `nhan`)

| nhãn | nghĩa |
|---|---|
| `dung_luat` | Là căn cứ pháp lý đúng cho câu hỏi, dù gold không ghi nhãn (ví dụ Điều quy định mức phạt chung, Khoản cho loại xe khác trong cùng Điều) |
| `lien_quan` | Cùng chủ đề nhưng **không** phải căn cứ để trả lời (định nghĩa, phạm vi, thủ tục, thẩm quyền) |
| `sai` | Không liên quan tới câu hỏi, hoặc sai văn bản / đã bị thay thế |

## Cột trong `nhan-ngoai-nhanh.tsv`

`che_do`, `qid`, `tier`, `cau_hoi`, `gold`, `trich_dan`, `address`, `hieu_luc`, **`tro_giup`** (`cung_text` =
text trùng với một provision trong nhánh gold — 14 dòng, khả năng `dung_luat` rất cao), `co_canh_tham_chieu`,
`text` (400 ký tự đầu), **`nhan`** (`?` = chưa chấm; điền `dung_luat` / `lien_quan` / `sai`).
Ghi chú dài thì thêm vào cuối dòng bằng ` | ` trong chính ô `nhan`, hoặc ghi ra tệp riêng.

## Thời lượng thực tế

- **Chấm hết 288 dòng: ~3–4 giờ.** Chấm theo câu **không** giúp giảm việc: 63 câu đã chiếm 275 dòng (câu
  nhiều nhất có 11 lượt).
- Nếu chỉ cần một con số để nêu khi bảo vệ: **chấm 100 dòng ngẫu nhiên seed cố định** (~1–1,5 giờ) → CI 95%
  ±10 điểm ở trường hợp xấu nhất (tỉ lệ 50 %). Ghi rõ đã chấm bao nhiêu dòng.
- Nhóm chấm trước: 4 dòng có `hieu_luc = bi_sua_doi` (dễ sai thật) và các dòng có `co_canh_tham_chieu`.

## Kết quả mẫu 100 dòng (02/11/2026) — **nhãn do agent gán, chưa có người chấm lại**

Mẫu 100/288 dòng, seed `20261102`, nhãn ở `nhan-mau-100-da-gan.tsv`:

| nhãn | n | tỷ lệ | CI 95 % |
|---|---|---|---|
| `dung_luat` | 46 | 46 % | [36,6; 55,7] |
| `lien_quan` | 49 | 49 % | [39,4; 58,7] |
| **`sai`** | **5** | **5 %** | **[2,2; 11,2]** |

Theo chế độ: g0 46,3 / 50,0 / **3,7 %** (n=54); g1 45,7 / 47,8 / **6,5 %** (n=46). Δ "sai" = +2,8 điểm,
CI [−5,2; +11,5] ⇒ không kết luận. Chi tiết và cách đọc: `RESULTS.md` §10.

**Hai điều phải ghi khi trích con số này:** người chấm là **agent** (`deepseek-v4.1-flash`, một người chấm,
**trùng dòng model đã sinh câu trả lời** trong lượt gold), chưa có đồng thuận giữa hai người chấm; và phép
chấm ở **mức câu hỏi**, không phải mức câu trả lời.

**Việc còn lại của người:** chấm lại 20–30 dòng trong `nhan-mau-100-da-gan.tsv` (cột `nhan` đã điền sẵn để
đối chiếu, sửa trực tiếp nếu thấy sai). Lệch nhiều thì chấm lại cả 100 dòng; khớp thì ghi vào báo cáo là
"agent gán nhãn, người xác nhận N/30 dòng".

## Cách dùng kết quả

1. Tính theo từng chế độ: `tỷ lệ sai = (sai + 0,5 × lien_quan) / số dòng` — hoặc báo cả ba nhãn riêng, đừng
   gộp tuỳ tiện; nếu gộp thì ghi rõ trọng số.
2. Δ (g0 − g1) trên cùng tập câu: đó là câu trả lời cho vế "trích dẫn sai" của RQ3.
3. Nếu tỷ lệ `dung_luat` trong phần ngoài nhánh **cao** (≥50 %): thêm đúng một câu vào chương — "`cite P`
   0,486 là **cận dưới**".
4. Cả hai trường hợp: **không** đổi `cite P` đã công bố; chỉ thêm câu diễn giải + đường dẫn tới tệp này.
5. Chấm xong: đổi tên `nhan-ngoai-nhanh-da-cham.tsv` để phiên sau không chấm lại.
