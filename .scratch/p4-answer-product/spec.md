# Spec: Tầng trả lời có kiểm tra trích dẫn và sản phẩm chat (P4, RQ3)

**Status:** ready-for-agent (kiến trúc sư `wA:p1` duyệt 14/10/2026, có 7 chỗ sửa đã áp)

Thuật ngữ dùng đúng `CONTEXT.md` (Provision, Địa chỉ pháp lý, Lời dẫn, Con số pháp lý, Bản corpus, Chunk, Bằng chứng, Ghi chú hiệu lực, Câu hỏi con, Trích dẫn, Kiểm tra trích dẫn, Từ chối, Gold set, Gold provision, Dev set, Biến thể, Guest, Tài khoản, Admin). Quyết định đã chốt ở ADR-0004 (kể cả addendum 14/10/2026: câu đưa vào truy hồi), 0005, 0007, 0009, 0011, 0020 và **ADR-0021 (mới)**. Spec này là kết quả phiên grill chủ đề 2 + 3 với chủ dự án ngày 14/10/2026. Mockup trang chủ: `docs/mockup/00-home-start.png`.

## Problem Statement

**Chủ dự án** đã có bộ truy hồi (`Retriever.search` → `Evidence`, mặc định `b2s1s3a`, ADR-0020) nhưng chưa có gì để người dùng hỏi và nhận câu trả lời: không analyzer, không generator, không kiểm tra trích dẫn, không API, không UI. RQ3 ("kiểm tra trích dẫn tất định giảm con số pháp lý sai bao nhiêu") chưa đo được vì chưa có G0/G1, và gold set không có đáp án viết sẵn để chấm con số. Còn 8 ngày (16–24/10) trước P5 và freeze 31/10.

**Người dùng cuối** cần hỏi bằng lời thường, nhận câu trả lời ngắn có con số pháp lý đúng, xem được nguyên văn provision được trích, và được báo rõ khi hệ thống không chắc (con số chưa đối chiếu được, chế độ hạn chế, câu ngoài phạm vi).

## Solution

Một luồng: câu hỏi → analyzer (1 lần gọi LLM) → truy hồi → generator (1 lần gọi LLM, văn bản thường có dấu `[n]`) → kiểm tra trích dẫn tất định (ADR-0021) → nếu trượt thì sinh lại một lần → gửi câu trả lời (kèm cảnh báo nếu vẫn trượt). API FastAPI đẩy tiến trình và bằng chứng qua SSE; câu trả lời chỉ gửi sau kiểm tra (ADR-0011). Mỗi lượt ghi một trace. UI React theo mockup. Harness `scripts/eval_answer.py` đo G0/G1 cho RQ3.

## User Stories

**Người dùng cuối (guest và tài khoản)**

1. Là người dùng, tôi gõ câu hỏi bằng lời thường và thấy tiến trình (phân tích → tra cứu → bằng chứng → viết → kiểm tra) trong lúc chờ.
2. Là người dùng, tôi thấy danh sách bằng chứng ngay khi truy hồi xong, trước khi có câu trả lời.
3. Là người dùng, tôi nhận câu trả lời theo khuôn Kết luận + Chi tiết; mỗi câu có dấu `[n]` bấm được.
4. Là người dùng, khi bấm `[n]` hoặc một mục Căn cứ, tôi thấy nguyên văn chunk ở panel (desktop: panel phải; mobile: sheet trượt từ dưới), kèm địa chỉ pháp lý theo thứ tự tự nhiên ("Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"), ngày hiệu lực của văn bản và ghi chú hiệu lực nếu có.
5. Là người dùng, nếu con số chưa đối chiếu được sau lần sinh lại, tôi thấy banner cảnh báo và các con số trượt được tô vàng.
6. Là người dùng, khi hệ thống ở chế độ hạn chế, tôi thấy banner "Đang tra cứu ở chế độ hạn chế, kết quả có thể thiếu", và câu trả lời không khẳng định "không có quy định".
7. Là người dùng, câu ngoài phạm vi nhận câu từ chối mẫu kèm phạm vi corpus; câu xã giao nhận câu mẫu, không tốn lần gọi generator.
8. Là người dùng, tôi hỏi tiếp trong cùng hội thoại ("thế còn ô tô thì sao?") và hệ thống hiểu ngữ cảnh 6 lượt gần nhất.
9. Là người dùng, tôi bấm 👍/👎 kèm ghi chú tuỳ chọn cho từng câu trả lời.
10. Là guest, lịch sử hội thoại của tôi nằm trong trình duyệt (localStorage) và hiện ở sidebar; server không lưu hội thoại của tôi.
11. Là người dùng, tôi chọn một trong 4 câu gợi ý ở trang chủ để hỏi nhanh.
12. Là người dùng, tôi thấy các chức năng chưa có (đính kèm ảnh/biên bản, tra cứu văn bản trong ô nhập, Ctrl K, và mọi mục bị cắt) ở trạng thái disabled, rê chuột hiện "(SẮP CÓ)".

**Tài khoản**

13. Là người dùng, tôi đăng ký bằng email + mật khẩu (không xác minh email), đăng nhập, đăng xuất, đổi mật khẩu ở "Cài đặt".
14. Là tài khoản, lịch sử hội thoại của tôi lưu trên server và hiện ở sidebar, nhóm theo ngày (Hôm nay / Hôm qua / 7 ngày trước…).
15. Là tài khoản, tôi có hạn mức cao hơn guest.

**Admin (chủ dự án)**

16. Là admin (tạo bằng lệnh CLI seed), tôi xem danh sách tài khoản, khoá tài khoản, đặt mật khẩu tạm.
17. Là admin, tôi xem danh sách trace (lọc theo trạng thái cuối), feedback, và chi phí theo ngày.

**Chủ dự án (tác giả đồ án)**

18. Là tác giả, tôi chạy `scripts/eval_answer.py` để có G0 vs G1 trên cùng bằng chứng đã cache, với metric của ADR-0021, báo riêng nhóm SỐ.
19. Là tác giả, mọi đầu ra đo và mọi trace ghi mã Bản corpus, biến thể, mã băm cấu hình và mã băm prompt.
20. Là chủ hệ thống public, chi phí LLM mỗi ngày không vượt trần toàn cục; vượt thì người dùng nhận thông báo "đã hết lượt hôm nay".

## Implementation Decisions

**Bố cục code**

- `src/traffic_law_chatbot/answer/`: analyzer, generator, kiểm tra trích dẫn, và hàm điều phối một lượt (câu hỏi + lịch sử → kết quả + trace). Không phụ thuộc FastAPI, để harness gọi thẳng.
- `src/traffic_law_chatbot/api/`: FastAPI, SSE, auth, rate limit, ngân sách, ghi DB.
- `src/traffic_law_chatbot/db/migrations/002_app.sql`: tài khoản, hội thoại, tin nhắn, trace, feedback.
- `frontend/`: React + Vite, build tĩnh, serve bằng nginx (ADR-0005).
- Thư viện mới (FastAPI, uvicorn, JWT, băm mật khẩu…) chọn khi làm ticket, tra docs bằng ctx7 theo đúng phiên bản, pin trong `uv.lock`. Không dùng LiteLLM (gỡ ở ticket 18) và không dùng proxy trung gian: mọi lời gọi LLM đi thẳng OpenRouter (ADR-0028).

**Analyzer (ADR-0004 + addendum 14/10/2026)**

- Một lần gọi LLM, trả JSON gồm: ý định (`hoi_luat` / `xa_giao` / `ngoai_pham_vi`), câu viết lại thành câu độc lập, câu hỏi con, loại phương tiện, tên thường gọi. Không có trường địa chỉ pháp lý.
- JSON được **kiểm schema phía code** (không tin `json_object` của Gemini). Sai schema hoặc lỗi gọi thì coi là `hoi_luat` với câu thô, ghi vào trace, không ném lỗi.
- Câu đưa vào truy hồi: đơn lượt → **câu thô**; có lịch sử → câu viết lại; câu ghép → các câu hỏi con. `Query.raw` luôn là câu thô (S1 parse câu thô trước). Cờ config "luôn dùng câu viết lại" giữ để đo trên dev set.
- Lịch sử: 6 lượt gần nhất. Tài khoản: lấy từ PG. Guest: frontend gửi kèm, server không lưu. Lịch sử guest là **dữ liệu không tin cậy**: server cắt còn 6 lượt và cắt mỗi lượt theo trần ký tự (biến môi trường), chỉ đưa vào prompt analyzer như dữ liệu; không ghi vào trace như câu của server.
- `xa_giao` → câu mẫu cố định, không truy hồi, không gọi generator. `ngoai_pham_vi` → Từ chối mẫu, không truy hồi.

**Generator**

- Một lần gọi LLM, trả **văn bản thường** theo khuôn Kết luận (1–2 câu, có con số pháp lý và trích dẫn) + Chi tiết (tách theo loại phương tiện khi câu hỏi không nêu). Dấu `[n]` trỏ tới chunk thứ n trong Bằng chứng (1..N). Không viết phần Căn cứ và câu miễn trừ (UI render).
- Prompt nhận: các chunk có đánh số (địa chỉ hiển thị + text), Ghi chú hiệu lực, cờ `degraded`. Khi `degraded`, prompt cấm kết luận "không tìm thấy căn cứ"; dùng "chưa tìm thấy căn cứ trong lần tra cứu này". Khi bằng chứng không đủ (không degraded), generator trả lời "không tìm thấy căn cứ".
- Prompt dặn chép nguyên văn con số pháp lý.
- Prompt nằm trong file có mã băm, ghi vào trace và đầu ra đo.

**Kiểm tra trích dẫn (ADR-0021)**

- Tách câu; mỗi câu: mọi `[n]` ∈ 1..N; mọi con số pháp lý (sáu loại: tiền đồng, điểm, tháng, ngày, tốc độ km/h, nồng độ cồn miligam/100 mililít máu hoặc miligam/1 lít khí thở) xuất hiện nguyên văn trong ít nhất một chunk mà chính câu đó trích; câu có con số mà không trích gì là trượt. Khoảng số ("từ 800.000 đến 1.000.000 đồng", đơn vị chỉ ở số sau) bắt **cả hai đầu**. Chuẩn hoá chỉ bỏ dấu phân cách hàng nghìn; **không** đổi dấu phẩy thập phân ("0,25").
- Kết quả kiểm trả về danh sách lỗi có vị trí (để prompt sinh lại nêu cụ thể lỗi và để UI tô vàng).
- G1: trượt → sinh lại **một lần**, prompt kèm danh sách lỗi; vẫn trượt → gửi câu trả lời kèm cờ cảnh báo và vị trí con số trượt.
- **v1 chưa có lớp kiểm loại xe** bằng nhãn cấu trúc (ghi rõ trong báo cáo).
- G0 = bỏ bước kiểm (chỉ dùng cho đo).

**Truy hồi trong sản phẩm**

- Khởi động: `Retriever.build(..., sources=startup.LIVE_SOURCES)` (HANDOFF §C2); profile `none_rerank` (`b2s1s3a`) hoặc `rerank` (`r1s3a`) chọn bằng biến môi trường (ADR-0020, amendment 30/10/2026).
- Gọi trong threadpool, **một khoá toàn cục** bọc phần suy luận model (ADR-0005: một worker, model nạp một lần). LLM gọi bằng `httpx` thẳng OpenRouter (ADR-0028), không khoá.
- Chế độ hạn chế: `Evidence.degraded` → sự kiện SSE và banner UI.

**API và SSE (ADR-0005, ADR-0011)**

- Mỗi request một `asyncio.Queue` riêng. Thứ tự sự kiện: `analyzing` → `retrieving` → `evidence` → `generating` → `checking` → `answer` | `refusal` | `error` → `done`. Câu trả lời chỉ gửi trong `answer`, một lần.
- Timeout 180 s mỗi request (nâng từ 60 s ngày 21/10/2026: model chính 57–131 s/lượt); tối đa N request đồng thời (biến môi trường, mặc định 6; ADR-0022), vượt thì 429. Không dùng hàng đợi job ngoài (Celery/Redis).

### Bảng hợp đồng sự kiện SSE (Ticket P4-16)

| Tên sự kiện | Mô tả & Thời điểm | Các khoá payload | Kiểu dữ liệu & Giá trị mẫu |
|---|---|---|---|
| `analyzing` | Bắt đầu phân tích ý định câu hỏi | (rỗng) | `{}` |
| `retrieving` | Bắt đầu truy hồi căn cứ pháp lý | (rỗng) | `{}` |
| `evidence` | Trả Bằng chứng sau khi truy hồi | `chunks`<br>`ghi_chu`<br>`degraded`<br>`degraded_reason` | `chunks`: `list[object]` (chi tiết cấu trúc bên dưới)<br>`ghi_chu`: `list[str]` (danh sách phẳng các thông báo)<br>`degraded`: `bool`<br>`degraded_reason`: `str \| null` |
| `generating` | Bắt đầu sinh câu trả lời bằng LLM | `lan`<br>`retry`<br>`loi` | `lan`: `int` (1 hoặc 2)<br>`retry`: `bool` (`false` ở lần 1, `true` ở lần 2)<br>`loi`: `list[dict]` (danh sách lỗi kiểm trượt ở lần 1, rỗng ở lần 1) |
| `checking` | Bắt đầu kiểm tra trích dẫn câu trả lời | `lan` | `lan`: `int` (1 hoặc 2) |
| `answer` | Trả lời thành công / có cảnh báo / xã giao | `text`<br>`status`<br>`degraded`<br>`loi` | `text`: `str` (văn bản câu trả lời; `""` nếu `xa_giao`)<br>`status`: `str` (`"answer"` \| `"answer_warning"` \| `"xa_giao"`)<br>`degraded`: `bool`<br>`loi`: `list[dict]` (danh sách vị trí con số trượt trong text; rỗng nếu đạt) |
| `refusal` | Từ chối ngoài phạm vi / hết ngân sách / chặn lớp 1 / chặn lớp 3 / chặn lớp 4 (Jev Q4) | `text`<br>`status`<br>`reason` | `text`: `str` (`""`, UI tự render thông báo theo status/reason)<br>`status`: `str` (`"refusal"` \| `"budget"`)<br>`reason`: `str \| null` (`"vuot_tran_do_dai"`, `"het_ngan_sach"`, `"ngoai_pham_vi"`, `"khong_dat_cong"`, `"injection"`) |
| `error` | Lỗi hệ thống hoặc quá thời gian xử lý | `message`<br>`reason` | `message`: `str` (câu thông báo thân thiện chung, KHÔNG chứa tên exception hay stack trace nội bộ)<br>`reason`: `str \| null` (`"timeout"`, `"loi_truy_hoi"`, `"loi_sinh"`, `"loi_he_thong"`) |
| `done` | Kết thúc stream SSE của request | `status`<br>`trace_id`<br>`conversation_id` | `status`: `str` (`"answer"` \| `"answer_warning"` \| `"refusal"` \| `"xa_giao"` \| `"error"` \| `"budget"`)<br>`trace_id`: `int \| null` (ID dòng bản ghi trong bảng `traces`)<br>`conversation_id`: `int \| null` (hội thoại PG của tài khoản; `null` với guest — P4-09) |

**Cấu trúc mỗi chunk trong `evidence.chunks`:**
- `n`: `int` (số thứ tự trích dẫn, 1..N)
- `chunk_id`: `str` (định danh chunk trong index, ví dụ `"168/2024/NĐ-CP:Điều6.Khoản5.Điểmb"`)
- `dia_chi`: `str` (địa chỉ tự nhiên hiển thị cho người đọc, ví dụ `"Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"`)
- `noi_dung`: `str` (toàn văn nội dung đoạn luật trong chunk)
- `doc_id`: `str` (định danh văn bản hoặc part, ví dụ `"168/2024/NĐ-CP"`)
- `so_hieu`: `str | null` (số hiệu văn bản từ `documents.jsonl`, ví dụ `"168/2024/NĐ-CP"`)
- `loai_van_ban`: `str | null` (loại văn bản từ `documents.jsonl`, ví dụ `"Nghị định"`, `"Thông tư"`, `"Luật"`)
- `nhan`: `str | null` (nhãn văn bản hiển thị từ `documents.jsonl`, ví dụ `"Nghị định 168/2024/NĐ-CP"`)
- `dieu`: `str | null` (tách từ provision_id theo logic `display.py`, ví dụ `"Điều 6"`)
- `khoan`: `str | null` (tách từ provision_id theo logic `display.py`, ví dụ `"Khoản 5"`)
- `diem`: `str | null` (tách từ provision_id theo logic `display.py`, ví dụ `"Điểm b"`)
- `hieu_luc`: `str` (trạng thái hiệu lực provision từ `EvidenceChunk.status`, ví dụ `"con_hieu_luc"`, `"bi_sua_doi"`, `"bi_bai_bo"`)
- `ngay_hieu_luc`: `str | null` (ngày có hiệu lực của văn bản từ `documents.jsonl`, ví dụ `"2025-01-01"`; thiếu thì `null`)
- `ghi_chu`: `list[str]` (danh sách ghi chú hiệu lực gắn riêng cho chunk này từ `Evidence.notes`, lọc theo `provision_id`)

### Response HTTP trước khi mở stream (POST `/api/chat`)

Các lỗi này trả JSON thường (không phải SSE), nên client xử lý theo mã HTTP, không chờ sự kiện `error`/`done`.

| HTTP | Tình huống | Body JSON | Ghi chú |
|---|---|---|---|
| 429 | Quá N request đồng thời (`MAX_CONCURRENT_REQUESTS`) | `{"detail": "Hệ thống đang bận", "code": "he_thong_ban"}` | Client phân biệt bằng `code`, không dò `detail`; thử lại sau ít phút. |
| 429 | Guest vượt hạn mức theo giờ theo IP (`GUEST_HOURLY_LIMIT`) | `{"detail": "Vượt quá giới hạn câu hỏi", "code": "vuot_han_muc"}` | Như trên. |
| 422 | Câu hỏi rỗng / chỉ khoảng trắng, hoặc sai schema `ChatRequest` | `{"detail": [...]}` (chuẩn FastAPI, không có `code`) | Frontend chặn gửi câu rỗng nên không gặp trong luồng thường. |

`detail` giữ nguyên để hiển thị/gỡ lỗi; mã ổn định là `code`.

### Bảng quy ước lỗi và huỷ (Ticket P4-16)

| Tình huống lỗi / huỷ | Sự kiện SSE tới client | Trạng thái lượt (`status`) | Hành vi hệ thống & Trace |
|---|---|---|---|
| Timeout request (vượt `REQUEST_TIMEOUT_SECONDS`, mặc định 180 s) | `error` (`reason="timeout"`) + `done` | `error` | Huỷ đợi tác vụ `answer_turn`, giải phóng semaphore; ghi trace `status="error"`, `timeout=true`, `detail.error="Timeout..."` |
| Client ngắt kết nối giữa chừng (disconnect / abort stream) | Kết nối đóng (client không nhận thêm SSE) | Theo kết quả thực tế | Tác vụ `run_turn_task` tiếp tục chạy nền tới hết để ghi nhận trace vào DB và cộng chi phí LLM thực tế vào ngân sách ngày (bảo vệ bằng trần ngày $1 và hạn mức IP guest). Semaphore được giải phóng khi tác vụ kết thúc. |
| Lỗi truy hồi (retrieval error: BM25/Qdrant/database exception) | `error` (`reason="loi_truy_hoi"`) + `done` | `error` | Lượt dừng ngay, không gọi generator; ghi trace `status="error"`, `detail.error` lưu tên và chuỗi exception gốc; client nhận `SAMPLE_LOI`. |
| Lỗi sinh lần 1 (generator LLM call thất bại sau khi thử router) | `error` (`reason="loi_sinh"`) + `done` | `error` | Ghi trace `status="error"`, `detail.error` lưu tên và chuỗi exception gốc; client nhận `SAMPLE_LOI`. |
| Lỗi sinh lại (generator LLM call thất bại ở lần 2 khi đã có bản nháp lần 1) | `answer` (`status="answer_warning"`, `text=bản nháp 1`, `loi=lỗi kiểm lần 1`) + `done` (nếu bản nháp đạt cổng lớp 3); HOẶC `refusal` (`status="refusal"`, `reason="khong_dat_cong"`) + `done` (nếu bản nháp không đạt cổng lớp 3) | `answer_warning` hoặc `refusal` | Sử dụng bản nháp lần 1 kèm cờ cảnh báo nếu đạt cổng lớp 3 (ADR-0025); nếu không đạt cổng lớp 3 thì Từ chối (`chan_boi=3`); trace ghi nhận lỗi gọi sinh lại ở `trace["generations"][1]["loi_goi"]`. |
| Lớp 1: Trần độ dài câu hỏi (câu hỏi > trần độ dài, mặc định 500 ký tự) | `refusal` (`status="refusal"`, `reason="vuot_tran_do_dai"`, `text=""`) + `done` | `refusal` | Chặn ngay tại API, không gọi LLM hay truy hồi, giải phóng semaphore; ghi trace `status="refusal"`, `chan_boi=1`, `intent=None`. |
| Vượt trần ngân sách ngày (chi phí ngày vượt $1) | `refusal` (`status="budget"`, `reason="het_ngan_sach"`, `text=""`) + `done` | `budget` | Chặn ngay tại API, không gọi LLM hay truy hồi, giải phóng semaphore; ghi trace `status="budget"`, `intent=None`. |

**Giới hạn và ngân sách (lõi)**

- Trần ngân sách **toàn cục** theo ngày: cộng `response_cost` của mọi lần gọi LLM; vượt thì từ chối với thông báo cố định. Mặc định $1/ngày.
- Guest: 20 câu/giờ/IP (lõi). Tài khoản: 100 câu/ngày (cắt được, bước 3).
- Mọi con số là biến môi trường.
- `response_cost` rỗng (model local hoặc không có bảng giá): cộng 0 và ghi cờ `cost_unknown` vào trace. Giới hạn đã biết: khi đó trần ngày không bảo vệ được chi phí.
- IP của guest: mặc định lấy peer IP; chỉ khi bật cờ cấu hình "sau Cloudflare" (mặc định tắt) mới lấy từ header `CF-Connecting-IP`. Không tin header khi không có tunnel; nếu không có cờ này, sau Cloudflare Tunnel (P5) mọi request cùng một IP và giới hạn guest thành giới hạn toàn cục.
- Model: theo ADR-0022. Benchmark 3 model cố định qua OpenRouter (Gemini 3.5 Flash-Lite, Qwen3.7 Flash, DeepSeek V4.1 Flash), mỗi model một prompt riêng; sản phẩm gọi thẳng OpenRouter bằng httpx, model chính là model thắng benchmark, các model còn lại làm dự phòng tuần tự (`LLM_FALLBACK_MODELS`, addendum ADR-0022 21/10/2026).

**Tài khoản và admin (cắt được, bước 2 và 4)**

- Đăng ký mở, email + mật khẩu, không xác minh email. JWT trong **cookie httpOnly**.
- Admin tạo bằng lệnh CLI seed; không có UI cấp quyền admin.
- Trang admin: tài khoản (khoá, đặt mật khẩu tạm), trace (lọc theo trạng thái), feedback, chi phí theo ngày. Cắt phần feedback/chi phí trước (xem bằng SQL), rồi cả trang.

**Trace (lõi)**

- Một bảng, mỗi lượt một dòng. Cột có index: thời điểm, tài khoản hoặc guest, ý định, trạng thái cuối (`answer` / `answer_warning` / `refusal` / `xa_giao` / `error` / `budget`), cờ chế độ hạn chế, chi phí, độ trễ tổng. Cột JSONB: mã Bản corpus, biến thể, mã băm cấu hình, mã băm prompt, câu thô, đầu ra analyzer, `Evidence.trace` (gồm `resolution` của tra theo địa chỉ), danh sách chunk (id/bước/hạng), từng lần sinh kèm kết quả kiểm, token/chi phí từng lần gọi, độ trễ từng bước.
- Câu của guest **có** lưu trong trace (cần để đếm nhu cầu thật theo các addendum ADR-0004). IP chỉ lưu dạng **HMAC với secret của server** (biến môi trường), không lưu IP thô và không dùng hash trần (hash trần IPv4 dò ngược được trong vài giây). UI có một dòng thông báo. Giữ 90 ngày. Chưa có thao tác xoá cho người dùng.

**Feedback (lõi)**

- 👍/👎 + ghi chú tuỳ chọn, gắn `trace_id`, guest và tài khoản đều gửi được. Lưu trong một bảng nhỏ.

**UI (theo mockup + quyết định khi grill)**

- **Ticket UI đầu tiên:** dựng màn trả lời trên **Stitch MCP** từ mockup trang chủ trước khi code: đang trả lời (tiến trình + bằng chứng), đã trả lời có mở panel, kèm biến thể cảnh báo / chế độ hạn chế / từ chối. Chạy song song với backend, timebox 0,5 ngày; không chặn frontend (H): Stitch trễ thì H code theo mockup trang chủ. Mọi việc thiết kế giao diện dùng Stitch MCP. **(15/10/2026, chủ dự án đổi: mockup làm local bằng HTML + Tailwind ở `docs/mockup/src/`, không dùng Stitch; ảnh `docs/mockup/00–18`.)**
- Trang chủ theo mockup, với các điều chỉnh:
  - "Đính kèm ảnh/biên bản", nút "Tra cứu văn bản" trong ô nhập, Ctrl K: hiện nhưng **disabled, tooltip "(SẮP CÓ)"**.
  - **Quy tắc chung:** mọi chức năng mà backend chưa có (kể cả các mục bị cắt khi trễ) hiện ở trạng thái disabled, rê chuột hiện "(SẮP CÓ)"; không xoá khỏi UI.
  - "Văn bản pháp luật" (header): trang chỉ đọc liệt kê văn bản của corpus (số hiệu, tên, trạng thái hiệu lực) từ bảng `documents`; không có trang đọc toàn văn. Cắt được (khi đó hiển thị "(SẮP CÓ)").
  - "Hướng dẫn": modal tĩnh (phạm vi corpus, cách hỏi, miễn trừ).
  - Dark mode: dựng bằng token CSS ngay từ đầu; cắt được.
  - "Cài đặt": đổi mật khẩu (tài khoản), đăng xuất.
  - **Bỏ badge/dòng dữ liệu corpus** ("50 văn bản giao thông đường bộ · cập nhật 08/10/2026") khỏi frontend — ADR-0023; phạm vi cho người dùng nằm ở modal "Hướng dẫn" và câu Từ chối (mô tả bằng lời, không số đếm/ngày).
  - 4 câu gợi ý lấy từ dev set (không lấy từ gold), mỗi câu trả lời được trên corpus; sửa nhóm sai (câu "quá tốc độ 10 km/h" không thuộc "Giấy phép lái xe").
- Địa chỉ pháp lý hiển thị theo thứ tự tự nhiên kèm loại văn bản ("Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"); `provision_id` giữ làm ID máy. **Không** đổi `display_address` (`retrieval/retriever.py:85`): nó nằm trong Evidence/trace và test P3, và ticket P3-18 đang treo sẽ rebase. Thêm hàm định dạng hiển thị thứ tự tự nhiên ở tầng `answer/`, dùng cho prompt và UI (API trả chuỗi đã định dạng).
- Phần Căn cứ do UI render từ danh sách trích dẫn: địa chỉ, ngày hiệu lực văn bản, Ghi chú hiệu lực ngay dưới trích dẫn tương ứng. LLM không viết câu về thời điểm áp dụng.
- Câu chữ cố định (UI render): banner chế độ hạn chế; banner "Một số con số chưa đối chiếu được với văn bản trích dẫn, hãy kiểm tra nguyên văn ở panel bên phải" + tô vàng con số trượt; câu Từ chối kèm phạm vi corpus; câu xã giao; thông báo hết ngân sách / hết hạn mức.
- Guest: lịch sử trong localStorage; đăng nhập không đồng bộ lịch sử cũ lên server.

**Harness đo RQ3 (`scripts/eval_answer.py`)**

- Truy hồi bằng mặc định `b2s1s3a` **một lần**, cache Bằng chứng; chạy G0 và G1 trên cùng bằng chứng.
- Metric (ADR-0021): tỷ lệ con số đúng (nguyên văn trong gold provision kèm lời dẫn cha); citation P/R theo gold provision; tỷ lệ con số không có trong chunk được trích (phụ); tỷ lệ từ chối; độ trễ p50/p95; chi phí/câu. Báo riêng nhóm SỐ. Paired bootstrap như harness P3.
- Tinh chỉnh prompt trên dev set; G0/G1 trên gold **một lần** (ADR-0009). Đầu ra in mã Bản corpus, biến thể, mã băm cấu hình, mã băm prompt, model.

**Thứ tự cắt khi trễ (PLAN.md P4)**

Lõi không cắt: câu hỏi → truy hồi → generator → kiểm tra trích dẫn → UI chat + panel nguyên văn → trace, cùng trần ngân sách toàn cục, giới hạn IP guest, lưu feedback. Cắt theo thứ tự: (1) xem feedback/chi phí ở admin → (2) cả trang admin → (3) hạn mức riêng cho tài khoản → (4) tài khoản JWT (chỉ còn guest). Mục bị cắt hiện "(SẮP CÓ)". Nếu chủ dự án xin được gia hạn deadline, phần thời gian dôi ra dành cho các mục bị cắt; spec vẫn nhắm 24/10.

## Testing Decisions

**Một test tốt** kiểm hành vi bên ngoài trên chunk thật trích từ Bản corpus chốt; chỉ giả ở biên ngoài nặng (HTTP của OpenRouter, và dense ở chế độ hạn chế); không test từng hàm con. Dùng skill `test-audit` trước khi viết test. Không viết code production chỉ để phục vụ test.

1. **Kiểm tra trích dẫn: bộ test owner** (quyết định RQ3, chạy được trên Ubuntu): trên chunk thật (ví dụ Khoản 5 Điều 6 NĐ 168, lời dẫn mang mức phạt): số đúng nguyên văn → qua; số sai → trượt, có vị trí; `4.000.000` vs `4000000` → qua; "4 triệu" → trượt; `[n]` ngoài 1..N → trượt; số có ở chunk mà câu khác trích nhưng không ở chunk câu này trích → trượt; câu có số mà không trích → trượt; đủ sáu loại con số (kể cả km/h và nồng độ cồn có dấu phẩy thập phân "0,25"); khoảng số "từ 800.000 đến 1.000.000 đồng" sai một đầu → trượt; tách câu đúng trên fixture thật có "NĐ-CP.", "Điều 6.", "đ)".
2. **Analyzer:** JSON sai schema (mảng thay object, thiếu trường) → quay về `hoi_luat` + câu thô; đơn lượt thì `parts` là câu thô; có lịch sử thì dùng câu viết lại; `Query.raw` luôn là câu thô.
3. **Một test luồng trọn vẹn** qua API: câu hỏi → các sự kiện SSE đúng thứ tự → `answer` một lần, sau `checking`; LLM giả ở biên HTTP của OpenRouter (lần sinh đầu trượt, lần hai qua; và trường hợp vẫn trượt → cờ cảnh báo); truy hồi chạy thật ở chế độ hạn chế trên Bản corpus chốt; trace được ghi đủ trường bắt buộc. Cần PG thì đánh dấu `pg`.
4. **Ngân sách và giới hạn:** vượt trần ngày → từ chối, không gọi LLM; guest vượt hạn mức IP → 429; khi tắt cờ "sau Cloudflare", header `CF-Connecting-IP` giả không đổi được IP dùng để tính hạn mức.
5. **Đồng thời:** hai request song song không lẫn sự kiện SSE (lỗi hàng đợi global của repo tham khảo, ADR-0005).
6. **Harness:** smoke CLI trên vài câu dev với LLM giả; đầu ra có mã Bản corpus, biến thể, mã băm cấu hình và prompt.
7. Frontend: không bắt buộc test đơn vị; kiểm bằng chạy thật (skill `run`) trên luồng chính và các trạng thái banner.

Test cần dense/Qdrant/GPU đánh dấu `integration` (chạy trên Arch). Ubuntu chỉ chạy test nhắm đích, không full suite.

## Out of Scope

- Lớp kiểm loại xe bằng nhãn cấu trúc trong kiểm tra trích dẫn (ADR-0021).
- Đính kèm ảnh/biên bản (vision), tìm kiếm trong hội thoại (Ctrl K), trang đọc toàn văn văn bản: v1 chỉ hiện "(SẮP CÓ)".
- Đồng bộ lịch sử guest lên server khi đăng nhập; thao tác xoá dữ liệu của người dùng.
- Xác minh email, tự đặt lại mật khẩu qua SMTP (PLAN "Để sau v1").
- So model LLM khác cho generator; chọn provider mặc định cho bản public (ADR-0007 để ngỏ).
- Stream token câu trả lời (ADR-0011).
- Ngưỡng điểm reranker để từ chối (ADR-0004).
- Đóng gói profile compose, CI, deploy, `make bootstrap` (P5).

## Further Notes

- **Gợi ý tách ticket** (kiến trúc sư chốt): (A) màn trả lời trên Stitch MCP; (B) kiểm tra trích dẫn + bộ test owner; (C) analyzer + addendum truy vấn; (D) generator + prompt + sinh lại một lần (G0/G1), nối với truy hồi thành hàm một lượt; (E) `scripts/eval_answer.py` + chạy dev; (F) migration 002 + trace + feedback; (G) API SSE + khoá model + timeout/429 + ngân sách + giới hạn IP; (H) frontend trang chủ + chat + panel + guest localStorage + "(SẮP CÓ)"; (I) auth JWT + tài khoản + lịch sử server + đổi mật khẩu; (J) trang admin; (K) trang "Văn bản pháp luật". Thứ tự cắt: J (phần feedback/chi phí) → J → hạn mức tài khoản trong G → I. **Đã tách (14/10/2026) thành 11 ticket trong `issues/`**: 01=A, 02=B, 03=F, 04=C, 05=D, 06=E, 07=G, 08=H, 09=I, 10=J, 11=K. Thứ tự: 01, 02, 03 song song → 04 → 05 → 06/07 → 08 → 09 → 10/11.
- **Phụ thuộc chéo với P3:** G0/G1 trên gold chạy **sau** khi ticket P3-18 xong và gold chính thức chạy một lần (HANDOFF). Nếu P3-18 mở lại ADR-0020, cache bằng chứng của RQ3 phải dựng lại.
- **Rủi ro:** (1) model flash-lite có thể không chép nguyên văn con số đủ ổn định → tỷ lệ cảnh báo cao; đo trên dev trước; (2) tách câu tiếng Việt có viết tắt ("NĐ-CP.", "Điều 6.", "đ)") có thể cắt sai câu và làm kiểm theo câu trượt oan; đã đưa vào Testing #1; (3) metric "con số đúng" là cận trên (số đúng nhưng áp sai điều kiện vẫn tính đúng; ADR-0021); (4) dense trên Ubuntu không có, nên mọi thử nghiệm P4 trên Ubuntu ở chế độ hạn chế.
- **Đã sửa khi grill:** `CONTEXT.md` (Gold set không có đáp án viết sẵn; Guest có lịch sử trên trình duyệt), ADR-0004 addendum 14/10/2026, ADR-0021, `PLAN.md` hàng P4 (thứ tự cắt + link spec).
