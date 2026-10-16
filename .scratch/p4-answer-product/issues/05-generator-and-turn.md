# 05: Generator + sinh lại một lần (G0/G1) + hàm một lượt

**What to build:** Generator (một lần gọi LLM) trả văn bản thường theo khuôn Kết luận + Chi tiết với `[n]`; prompt nhận chunk đánh số (địa chỉ hiển thị thứ tự tự nhiên + text), Ghi chú hiệu lực, cờ `degraded` (cấm kết luận "không tìm thấy căn cứ" khi degraded); dặn chép nguyên văn con số. Thêm **hàm định dạng địa chỉ hiển thị thứ tự tự nhiên** ở `answer/` ("Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP"); **không** đổi `display_address` ở `retrieval/retriever.py:85`. Hàm một lượt (không phụ thuộc FastAPI): câu hỏi + lịch sử → analyzer → truy hồi → generator → kiểm tra → (G1: trượt thì sinh lại một lần kèm danh sách lỗi; vẫn trượt → cờ cảnh báo + vị trí số trượt) → kết quả + bản trace (đủ trường spec, gồm mã băm prompt, `cost_unknown` khi `response_cost` rỗng). Xã giao/ngoài phạm vi → câu mẫu, không truy hồi. Phát sự kiện tiến trình qua callback để API đẩy SSE. Chế độ G0 (bỏ kiểm) cho harness.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (Generator, Kiểm tra trích dẫn, Truy hồi trong sản phẩm), ADR-0011, ADR-0020, HANDOFF §C2 (`sources=startup.LIVE_SOURCES`).

**Chạy trên:** Ubuntu (truy hồi chế độ hạn chế + Gemini).

**Blocked by:** 02, 04

**Status:** done (14/10/2026, pi `wA:p3`; kiến trúc sư `wA:p1` duyệt kế hoạch trước khi code)

- [x] Test với LLM giả: lần đầu trượt, lần hai qua → câu trả lời không cảnh báo; hai lần trượt → cờ cảnh báo + vị trí; G0 không gọi kiểm; xã giao không gọi generator; degraded truyền vào prompt (**ĐÃ KIỂM:** `tests/test_answer_turn.py`, 7 ca (5 hàm + 2 ca tham số hoá). LLM giả ở biên `litellm.acompletion` (cùng module nên phủ cả analyzer lẫn generator, định tuyến theo system prompt); Bằng chứng là chunk thật của `tests/fixtures/p4-citation/chunks.jsonl` nên `check_citations` chạy thật. Ca sinh lại còn ghim payload gửi lần hai có `ban_nhap` + `loi` = `con_so_khong_khop`/`7.000.000 đồng`.)
- [x] Hàm định dạng địa chỉ có test trên provision thật (Điều / Khoản / Điểm / VBHN) (**ĐÃ KIỂM:** `tests/test_answer_display.py`, 6 ca: `168/2024/NĐ-CP:Điều1`, `…:Điều6.Khoản5.Điểmb` → `Điểm b khoản 5 Điều 6 Nghị định 168/2024/NĐ-CP`, `…:Điều32.Khoản8.Điểma`, VBHN `41/VBHN-BCA@2025-09-11:Điều7.Khoản2` → `Khoản 2 Điều 7 Thông tư 79/2024/TT-BCA (VBHN 41/VBHN-BCA, 11/09/2025)`, VBHN có `#pN` (`58/VBHN-BXD@2026-07-02#p1:Điều3.Khoản1` — `#pN` không lọt ra chuỗi), và doc_id lạ → dùng chính doc_id. `display_address` ở `retrieval/retriever.py:85` KHÔNG đổi.)
- [x] Trace có mã Bản corpus, biến thể, mã băm cấu hình, mã băm prompt (**ĐÃ KIỂM:** `test_trace_du_ma_van_hanh_va_bang_chung` ghim `corpus`/`variant`/`config_hash` (bằng `retriever.queries[0][1].config_hash`)/`prompt_sha256` = hash của `analyzer.PROMPT_SHA256` + `generator.PROMPT_SHA256`; lượt chạy thật cũng in đủ 4 mã.)
- [x] Chạy thật trên ~10 câu dev, đọc output, ghi tỷ lệ phải sinh lại và ví dụ vào Comments (**ĐÃ KIỂM:** 11 câu trên Ubuntu, truy hồi chế độ hạn chế, **sinh lại 0/11 lượt**; bảng + ví dụ ở Comments.)
- [x] `ruff check` sạch (**ĐÃ KIỂM:** `uv run ruff check src/traffic_law_chatbot/answer/ tests/test_answer_turn.py tests/test_answer_display.py` → `All checks passed!`; `ruff format --check` trên đúng các tệp đó → sạch.)

## Comments

### 14/10/2026 — pi `wA:p3` (Ubuntu; LLM giả trong test, Gemini thật khi chạy dev)

**Tệp mới:** `answer/display.py` (địa chỉ hiển thị tự nhiên), `answer/generator.py` + `answer/generator_prompt.md` (prompt ở tệp riêng, `PROMPT_SHA256`), `answer/turn.py` (`answer_turn`), `tests/test_answer_turn.py`, `tests/test_answer_display.py`. `answer/__init__.py` để rỗng như cũ (không re-export: `__init__` rỗng nên `import citation_check` không kéo `litellm`; API/harness nhập thẳng `answer.turn`).

**Quyết định nhỏ (giả định, ticket 07 dùng lại y nguyên)**

1. **Sự kiện** qua callback đồng bộ `on_event(name, payload)` (API bọc `Queue.put_nowait`): `analyzing → retrieving → evidence → generating → checking → answer | refusal | error → done`. Xã giao: `analyzing → answer` (payload `status: xa_giao`, không truy hồi, không generator); ngoài phạm vi: `analyzing → refusal`. Sinh lại phát thêm `generating` với `retry: true` + `loi` (nên G1 có thể có 2 cặp `generating`/`checking`) và `checking` lần hai mang `lan: 2`.
2. `TurnResult.status` dùng đúng sáu trạng thái cuối của trace: `answer`/`answer_warning`/`refusal`/`xa_giao`/`error`. **Banner và câu cảnh báo vẫn do UI render** (spec "câu chữ cố định"); backend chỉ gửi `status`, `loi` (kèm `start`/`end` để tô vàng) và `degraded`. ~~Câu mẫu xã giao/từ chối có hằng số trong `turn.py` (`SAMPLE_XA_GIAO`, `SAMPLE_TU_CHOI`, `SAMPLE_LOI`) để UI/test khỏi chép lại — nếu UI muốn câu riêng thì render theo `status`.~~ **Sửa 16/10 (chủ dự án chốt):** lõi chỉ có `SAMPLE_LOI`; xã giao và Từ chối trả `text=""`, câu chữ do UI render theo `status` (spec "câu chữ cố định").
3. `mode`: `g1` (mặc định) và `g0` (bỏ hẳn `check_citations`, chỉ một lần sinh — harness RQ3 dùng). `mode` đi vào trace để đọc lại vết.
4. `config` để trống → `RETRIEVAL_PROFILE` (`mac_dinh` mặc định, `gpu`) theo ADR-0020; profile lạ **ném `ValueError`** thay vì im lặng rơi về mặc định. Biến này **chưa có trong `.env.example`** (tệp đang có thay đổi của chủ dự án, ticket này không đụng).
5. Payload cho generator: `{cau_hoi, bang_chung:[{n, dia_chi, noi_dung}], ghi_chu, degraded}` (+ `ban_nhap`/`loi` khi sinh lại); `dia_chi` là `natural_address(provision_id)`, `ghi_chu` lấy `message` của `Evidence.notes`. Văn bản rỗng từ LLM bị coi là lỗi (`ValueError`) → trạng thái `error`.
6. Lượt `xa_giao`/`ngoai_pham_vi` vẫn ghi trace (mã Bản corpus từ `retriever.corpus_code`, biến thể, hai mã băm, đầu ra analyzer, chi phí analyzer) nhưng `evidence = None`, `chunks = []`.

**Trace (cột JSONB)**

`corpus`, `variant`, `config_hash`, `prompt_sha256{analyzer,generator}`, `mode`, `cau_hoi_tho`, `y_dinh`, `analyzer{cau_viet_lai, cau_hoi_con, loai_phuong_tien, ten_thuong_goi, fallback_reason, raw_output}`, `truy_van` (parts đưa vào truy hồi), `evidence` (= `Evidence.trace`, gồm `startup`/`steps`/`resolution`), `so_chunk`, `chunks[{chunk_id, step, rank, dia_chi}]`, `generations[{text, cost_usd, usage, kiem{passed, loi[{kind, sentence, start, end, text}]}}]`, `chi_phi{total_usd, cost_unknown}`, `ms{analyzer, retrieval, generator, check, generator_retry?, check_retry?, total}`. `cost_unknown = true` khi bất kỳ `response_cost` nào rỗng (cộng 0 — giới hạn đã biết của ADR/spec).

**Chạy thật 11 câu dev** (Ubuntu, `Retriever.build(sources=startup.LIVE_SOURCES)`, Qdrant thiếu `qdrant_client` nên `degraded=True` toàn bộ — đúng "chế độ hạn chế"; `startup.complete=False`, lý do Qdrant không truy cập được; PG không được gọi vì không cần. 10 s giữa các câu để tránh trần 15 request/phút của free tier — không gặp 429):

| # | Nhóm | Ý định | Chunk | Trượt lần 1 | Sinh lại | Cảnh báo cuối | Trạng thái |
|---|---|---|---|---|---|---|---|
| 1 | colloquial "vượt đèn đỏ phạt bao nhiêu" | hoi_luat | 10 | không | không | không | answer |
| 2 | colloquial "không đội mũ bảo hiểm" | hoi_luat | 10 | không | không | không | answer |
| 3 | nhóm SỐ "nồng độ cồn vượt quá bao nhiêu" | hoi_luat | 10 | không | không | không | answer |
| 4 | compound (13/2025 + 74/2026 VBHN) | hoi_luat | 10 | không | không | không | answer |
| 5 | llm "thi lý thuyết trên máy tính" | hoi_luat | 10 | không | không | không | answer |
| 6 | llm "ra Công an huyện hay Phòng CSGT" | hoi_luat | 10 | không | không | không | answer |
| 7 | llm-addr "Theo Điều 5 TT 105/2026" | hoi_luat | 10 | không | không | không | answer |
| 8 | gold-L1 "Khoản 1 Điều 4 TT 105/2026" | **ngoai_pham_vi** | 0 | — | không | không | **refusal** |
| 9 | nhiều lượt "Còn xe máy thì sao?" | hoi_luat | 10 | không | không | không | answer |
| 10 | xã giao | xa_giao | 0 | — | không | không | xa_giao |
| 11 | ngoài phạm vi (ly hôn) | ngoai_pham_vi | 0 | — | không | không | refusal |

**Tỷ lệ phải sinh lại: 0/11 lượt** (0/9 lượt có truy hồi). Với `gemini/gemini-3.5-flash-lite`, lần sinh đầu **luôn** chép đúng con số của chunk và trích đúng `[n]` — chuỗi `checking` không phát hiện lỗi nào. Hệ quả: **nhánh G1 sinh lại chưa từng chạy với LLM thật** trong 11 lượt này; nó chỉ được chứng minh bằng test LLM giả (`test_lan_dau_truot_lan_hai_qua_thi_khong_canh_bao`, `test_hai_lan_truot_thi_canh_bao_kem_vi_tri`). Đây là điều ticket 06 phải nhớ khi đo RQ3 trên gold: nếu G1 gần như không bao giờ phải sinh lại thì chênh lệch G0/G1 nhỏ, và tỷ lệ sinh lại phải được báo cáo như một số riêng.

**Ví dụ một câu trả lời đầy đủ** (câu 2, `answer`, `degraded=True`, 3,5 s, không sinh lại):

> **Kết luận:** Người điều khiển xe mô tô, xe gắn máy và các loại xe tương tự không đội mũ bảo hiểm (hoặc đội mũ không cài quai đúng quy cách) bị phạt tiền từ 400.000 đồng đến 600.000 đồng [4]. Người được chở trên xe mô tô, xe gắn máy không đội mũ bảo hiểm (hoặc đội mũ không cài quai đúng quy cách) cũng bị phạt tiền từ 400.000 đồng đến 600.000 đồng [6].
>
> **Chi tiết:**
> - **Người điều khiển xe mô tô, xe gắn máy…:** Phạt tiền từ 400.000 đồng đến 600.000 đồng … [4] … [5].
> - **Người được chở trên xe mô tô…:** Phạt tiền từ 400.000 đồng đến 600.000 đồng … [6].
> - **Người điều khiển và người được chở trên xe đạp máy:** Phạt tiền từ 400.000 đồng đến 600.000 đồng … [3].

Đúng khuôn Kết luận + Chi tiết, tách theo loại phương tiện, con số chép nguyên văn kèm `[n]`, không viết phần Căn cứ và không nhắc hiệu lực.

**Hai phát hiện ngoài phạm vi ticket (ghi lại, không sửa ở đây)**

1. **Câu 8 bị analyzer xếp `ngoai_pham_vi`**: "Nội dung của Khoản 1 Điều 4 Thông tư 105/2026/TT-BCA là gì?" là câu hợp lệ trong gold (L1) nhưng bị từ chối, **không truy hồi**. Không phải fallback (fallback luôn là `hoi_luat` + câu thô) ⇒ model thật trả `ngoai_pham_vi`. Đây là lỗi của analyzer (ticket 04), không phải của lõi lượt; nhưng nó cho thấy từ chối hiện **không có lưới an toàn**: analyzer từ chối là hệ thống từ chối luôn.
2. **Chế độ hạn chế làm mất recall**: câu 1 trả "chưa tìm thấy căn cứ trong lần tra cứu này" dù có 10 chunk; câu 9 ("Còn xe máy thì sao?") trả về quy định ưu tiên của xe mô tô thay vì mức phạt. Không có dense (Qdrant tắt trên Ubuntu) nên đúng như dự kiến của spec, nhưng nghĩa là **số RQ3 đo trên Ubuntu là cận dưới của chất lượng**.

**Lệnh đã chạy**

- `uv run pytest -q tests/test_answer_turn.py tests/test_answer_display.py tests/test_citation_check.py tests/test_analyzer.py` → `59 passed in 4.29s`.
- `uv run ruff check src/traffic_law_chatbot/answer/ tests/test_answer_turn.py tests/test_answer_display.py` → `All checks passed!`.
- `set -a; . ./.env; set +a; uv run python -u /tmp/dev_turn.py` → bảng 11 câu ở trên (script vứt đi, không commit; harness thật là ticket 06).
