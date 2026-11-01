---
status: accepted
date: 2026-10-15
---

# Cổng quyết định Jev ở đầu lượt hỏi: chặn sớm câu xã giao/ngoài phạm vi và đi tắt bằng Câu trả lời dựng sẵn; tắt khi đo

Chủ dự án chốt đưa **Jev** (model "System One" của TypeSafe AI: nhận một state và nhiều câu hỏi có kiểu, trả quyết định có
xác suất trong một lượt, không sinh văn bản) vào sản phẩm qua **API của TypeSafe**. Mỗi lượt hỏi gọi Jev **một lần** ở đầu
lượt (Cổng quyết định) với các câu hỏi chạy song song trên cùng câu của người dùng:

- **Q1 Choice: ý định**: `hoi_luat` / `xa_giao` / `ngoai_pham_vi` (cùng ba giá trị với analyzer, ADR-0004).
- **Q2 Choice: khớp Câu trả lời dựng sẵn**: các lựa chọn là top-k (mặc định 5) câu hỏi của bộ dựng sẵn do BM25 + dense
  có sẵn tìm trên **chính các câu hỏi** của bộ, cộng lựa chọn "không khớp". Jev không phải chọn trong cả bộ.
- **Q3 Choice: loại phương tiện**: các loại xe dùng trong corpus, cộng "không rõ".
- **Q4 Noul: tín hiệu injection**: chỉ là một tín hiệu phụ, quy tắc dùng ở ADR-0025.

Rẽ nhánh:

1. **Chặn sớm.** Q1 là `xa_giao` hoặc `ngoai_pham_vi` với xác suất ≥ ngưỡng thì UI render câu mẫu / Từ chối như hiện nay,
   **0 lần gọi LLM**. Ngoại lệ giữ đúng ADR-0004: câu có địa chỉ pháp lý mà code phân giải được thì không bị chặn vì ý định.
2. **Đi tắt.** Trả Câu trả lời dựng sẵn, 0 lần gọi LLM, **chỉ khi đủ mọi điều kiện**: Q2 chọn một câu với xác suất ≥ ngưỡng
   khớp; Q3 trùng loại phương tiện gắn với câu dựng sẵn (hoặc câu dựng sẵn đã tách theo mọi loại xe); điểm khớp truy hồi của
   câu đó vượt sàn; câu dựng sẵn mang **mã Bản corpus đang chạy**; Q4 dưới ngưỡng. Thiếu một điều kiện là chạy pipeline.
3. **Còn lại** (kể cả Jev lỗi, timeout, hết quota): pipeline đầy đủ như hiện nay (analyzer → truy hồi → generator → Kiểm tra
   trích dẫn). Analyzer vẫn chạy vì chỉ nó viết lại câu và tách câu hỏi con; Jev không ghi đè ý định của analyzer trên nhánh này.

**Câu trả lời dựng sẵn** không viết tay: sinh offline bằng chính pipeline mặc định (`b2s1s3a` + generator của model chính,
ADR-0022), phải qua Kiểm tra trích dẫn không cảnh báo, rồi chủ dự án duyệt từng câu. Mỗi câu lưu kèm mã Bản corpus, model và
mã băm prompt; mint Bản corpus mới thì mọi câu cũ tự vô hiệu cho tới khi sinh và duyệt lại. Bộ đầu tiên **30 câu** phổ biến;
câu hỏi của bộ phải **rời gold set** (ADR-0009).

**Ngưỡng** (Q1, Q2, sàn điểm khớp) chọn trên dev set có **cặp gần giống cố ý** (ví dụ mũ bảo hiểm khi lái xe máy / chở người
/ xe đạp máy; vượt đèn đỏ xe máy / ô tô), với mục tiêu **tỷ lệ khớp nhầm = 0** trên tập đo; tỷ lệ đi tắt là mục tiêu phụ.

## Considered Options

- **Jev thay analyzer**: bị loại vì Jev không sinh văn bản, còn analyzer phải viết lại câu và tách câu hỏi con.
- **Chỉ dựa vào Jev để đi tắt** (một câu hỏi "direct có/không"): bị loại vì đi tắt thực chất là so khớp với *một* câu cụ thể,
  và khớp nhầm giữa các câu gần giống trả sai con số phạt mà không qua Kiểm tra trích dẫn. Bài JevOut (arXiv 2609.30243)
  cho thấy ngữ cảnh trông vô hại lật được 61–73% quyết định đúng, thường thành sai mà tự tin ⇒ bắt buộc hai tín hiệu độc lập.
- **Đi tắt chỉ bằng so khớp embedding, không Jev**: khả thi và tự host được; chủ dự án chọn Jev cho bản public vì chất lượng
  sản phẩm, còn so khớp truy hồi được giữ làm tín hiệu thứ hai bắt buộc.
- **Dùng Jev cho định tuyến lĩnh vực luật, đoán hiệu lực, lọc bài viết không phải văn bản gốc, thay Kiểm tra trích dẫn bằng
  ngưỡng xác suất, chuyển giao luật sư**: bị loại. Corpus chỉ có văn bản giao thông đường bộ đã chọn lọc; hiệu lực đã được
  S3a xử lý tất định từ metadata; Kiểm tra trích dẫn tất định mạnh hơn ngưỡng xác suất; sản phẩm không có luật sư phía sau.

## Consequences

- Sửa câu "mỗi câu hỏi tốn đúng hai lần gọi mô hình ngôn ngữ" của ADR-0004 thành **một lần gọi Jev + 0 hoặc 2 lần gọi LLM**.
  Truy hồi vẫn tất định; Jev chỉ chọn nhánh trong các lựa chọn định trước, không sinh văn bản.
- **Số đo của đồ án không đổi nghĩa**: harness RQ1–RQ3 và lượt chạy gold chạy với cờ `JEV_ENABLED` **tắt**. Jev được báo cáo
  như số vận hành sản phẩm (tỷ lệ chặn sớm, tỷ lệ đi tắt, tỷ lệ khớp nhầm, độ trễ), không phải một RQ trừ khi được đăng ký sau.
- Jev không bao giờ chặn đường chính: lỗi/timeout (biến môi trường, mặc định 1 s)/hết quota ⇒ pipeline. Trace ghi
  `trace["jev"]` (xác suất từng câu hỏi, nhánh đã chọn, `ms`, chi phí); chi phí Jev cộng vào trần ngân sách ngày.
- Client Jev riêng, **không** đi qua LiteLLM Router (Jev không phải LLM sinh văn bản), nên không đổi ADR-0022. Khi viết code
  phải đọc docs API Jev hiện hành (ctx7), không viết theo trí nhớ.
- **Tự host / profile `local-llm`**: Jev mặc định tắt (cần key TypeSafe). Bản open-weight của Jev **chưa kiểm chứng** được
  (nguồn đã đọc ngày 15/10/2026 nói Jev là model đóng, chỉ adapter là mã nguồn mở); nếu xác nhận được thì ghi addendum.
- Trang giới thiệu ghi thêm TypeSafe vào danh sách nhà cung cấp nhận câu hỏi (cùng tinh thần ADR-0022).
- Rủi ro nhà cung cấp (waitlist, giá chưa ổn định): sản phẩm vẫn chạy đủ khi Jev tắt, chỉ mất phần chặn sớm và đi tắt.
- Lịch: code sau ticket P4-07 (cắm vào `turn.py` và luồng SSE). Câu hỏi Jev kiểm loại phương tiện trong câu trả lời
  (khoảng hở "con số đúng nhưng sai loại xe" của ADR-0004) **ngoài phạm vi** ADR này, xét sau freeze như một biến thể G2.

## Addendum 18/10/2026: gọi Jev qua OpenRouter (System One API) là một lựa chọn hợp lệ

Jev có trên OpenRouter, và OpenRouter mở **đúng** System One API ở `POST https://openrouter.ai/api/v1/systemone`
(docs OpenRouter 18/10/2026, trang *Jev SDK for TypeScript and Python*): cùng `model`, `state`, `questions` và cùng
`answers`/`usage`; khác là dùng khoá OpenRouter, tiền tính vào tài khoản OpenRouter, và response trả thêm `id`,
`provider`, `usage.cost`. Vì vậy chuyển nguồn Jev chỉ là **đổi base URL** (`JEV_BASE_URL`), không đổi code, không qua
LiteLLM router (ADR-0007 vẫn nguyên: LiteLLM chỉ dùng cho model sinh văn bản).

- Đặt `JEV_BASE_URL=https://openrouter.ai/api` ⇒ gọi qua OpenRouter; để trống ⇒ gọi thẳng TypeSafe. `JEV_API_KEY` là
  khoá tương ứng của nguồn đang dùng.
- **Chi phí:** OpenRouter trả `usage.cost` ⇒ dùng số đó; chỉ khi nguồn không trả thì mới tự tính
  `input_tokens × $0,042/1M` (giá cả hai nguồn giống nhau, output miễn phí).
- **Model id:** System One API nhận cả id trần (`jev-latest`, `jev-1.13`) và id có tiền tố (`typesafe/jev-1.13`);
  `model` trong response là id OpenRouter thật (kèm hậu tố ngày) và được ghi vào trace cùng `provider`.
- **Không dùng `typesafe/jev-router`**: đó là router chọn model + reasoning effort cho một lượt chat, trả **text** và
  giá biến động theo model được chọn. Dùng nó cho Q1–Q4 là mất toàn bộ câu trả lời có kiểu (probabilities).

## Addendum 01/11/2026: OpenRouter là nguồn **duy nhất** cho Jev

Chủ dự án chốt 01/11/2026: gọi Jev qua OpenRouter, **không** gọi thẳng TypeSafe nữa. Addendum 18/10/2026 ở trên đã kiểm
đúng System One API của OpenRouter; addendum này bỏ nhánh "để trống = gọi thẳng TypeSafe" để không còn đường nào âm
thầm dùng khoá/hoá đơn khác.

- **Endpoint:** mặc định `https://openrouter.ai/api/v1/systemone` (`_BASE` trong `answer/jev.py`). `JEV_BASE_URL` chỉ còn
  để trỏ nơi khác khi test.
- **Khoá:** một khoá cho cả LLM sinh văn bản và Jev (ADR-0028): `OPENROUTER_API_KEY`. `JEV_API_KEY` vẫn đọc nếu có
  (đặt trước, để chạy song song hai tài khoản), nhưng thiếu nó không còn chặn cổng quyết định.
- **Model id:** `jev-latest` vẫn hợp lệ; OpenRouter route thành `~typesafe/jev-latest` (docs *System One*, đọc
  01/11/2026). `model` trong response là id thật có hậu tố ngày, ghi vào trace; ghim phiên bản cụ thể vẫn là yêu cầu
  trước lượt đo gold.
- **Giá:** endpoint `typesafe/jev-1.14` báo `$42/1M` token vào, output `$0` — cùng mức addendum 18/10 ghi. Tiền tính vào
  tài khoản OpenRouter, chung ngân sách với LLM sinh văn bản, nên Jev cũng nằm dưới `DAILY_BUDGET_USD`.
- **Không dùng `typesafe/jev-router`** (lý do đã ghi ở addendum 18/10: nó trả text, không trả câu trả lời có kiểu).
- **Hệ quả cho việc treo từ trước:** lý do "thiếu `JEV_API_KEY`" chặn ticket P4-13/14/15 và hàng RJ của RQ2 **hết hiệu
  lực**; chặn còn lại là ngân sách OpenRouter và việc đóng băng câu hỏi/ngưỡng trước lượt đo.

**Đo thật 01/11/2026** (một lượt, 2 ứng viên Q2, qua đúng client `ask_jev`): endpoint `https://openrouter.ai/api/v1/systemone`,
`model` yêu cầu `jev-latest` → phục vụ bởi **`typesafe/jev-1.14-20261014`**, `provider` = TypeSafe, `usage.cost` =
`3,17e-05` USD, **1344 ms**. Q1/Q2/Q3/Q4 ra xác suất hợp lý (ý định `hoi_luat` 1,00; khớp câu dựng sẵn đúng 0,83 / sai 0,01).

- **Hệ quả bắt buộc:** mặc định `JEV_TIMEOUT_SECONDS` cũ (1 s) **thấp hơn** độ trễ đo được ⇒ mọi lượt sẽ hạ cấp về
  pipeline. Đã nâng mặc định lên **2 s**; p95 thật vẫn phải chốt trên dev set trước lượt đo gold, và cổng "p95 bước rerank
  ≤ 2 s" của ADR-0026 vì thế là **cổng thật**, không phải hình thức.
- **Ghim phiên bản:** khi đóng băng, ghim `typesafe/jev-1.14-20261014` (không ghim `jev-1.13.0` như ghi cũ, và không dùng
  alias `jev-latest` cho lượt đo gold).
**Đo lưới pool 01/11/2026** (15 lượt, state = câu hỏi dev thật + chunk A0 thật của văn bản gold, một lần gọi mỗi câu, timeout
rộng để không cắt đuôi phân phối; `typesafe/jev-1.14-20261014`):

| pool | n | p50 | p95 | max | > 2 s | $/câu |
|---|---|---|---|---|---|---|
| 20 | 6 | 731 ms | 1.535 ms | 1.535 ms | 0 | $0,000229 |
| 50 | 5 | 855 ms | 922 ms | 922 ms | 0 | $0,000555 |
| 100 | 4 | 1.044 ms | 1.083 ms | 1.083 ms | 0 | $0,001071 |

- **Độ trễ gần như không phụ thuộc kích thước pool** (731 → 1.044 ms khi pool ×5) ⇒ mặc định 2 s là đủ cho cả pool 100,
  và cổng "p95 bước rerank ≤ 2 s" của ADR-0026 **khả thi**; vẫn phải đo lại trên dev đủ 128 câu vì mẫu này chỉ 15 lượt.
- **Chi phí:** $0,00023 / $0,00056 / $0,00107 mỗi câu. Cả lưới RQ2 (128 câu dev × 3 pool × **2 lượt** theo ticket P4-15)
  ≈ **$0,48**, gold một lượt cho 100 câu ≈ **$0,19** ⇒ hàng RJ tốn **≈ $0,67**, bằng ~23% ngân sách OpenRouter còn lại.



- **Hệ quả cần đo:** thêm một hop ⇒ phải đo lại độ trễ thật so với `JEV_TIMEOUT_SECONDS` (mặc định 1 s) trên Arch; hết
  credit OpenRouter thì Jev tắt theo — `JevGate` fail-open về `pipeline` nên lượt hỏi không hỏng.
- **Ràng buộc học thuật giữ nguyên:** khi chốt ngưỡng Q1/Q2/Q4 và khi đo, ghim **model + nguồn**; đổi nguồn Jev là đổi
  điều kiện đo, phải ghi ngày đo và model trong báo cáo (ticket 14/15).
