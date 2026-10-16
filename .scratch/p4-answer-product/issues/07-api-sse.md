# 07: API FastAPI: SSE, khoá model, ngân sách, giới hạn guest, trace, feedback

**What to build:** `src/traffic_law_chatbot/api/`: endpoint hỏi trả SSE (Queue riêng mỗi request; sự kiện `analyzing`→`retrieving`→`evidence`→`generating`→`checking`→`answer`|`refusal`|`error`→`done`; câu trả lời chỉ trong `answer`); truy hồi trong threadpool với **một khoá toàn cục** quanh suy luận model; LLM `litellm.acompletion`; timeout 60 s; tối đa N request đồng thời (env, mặc định 6), vượt thì 429. **LiteLLM `Router` theo ADR-0022:** model chính = model thắng benchmark, các model còn lại dự phòng theo thứ tự, chỉ chuyển khi 429/timeout/5xx; mỗi model dùng prompt riêng; trace ghi model thực sự trả lời. Kiểm API Router của LiteLLM 1.104.0 và cách lấy chi phí từ OpenRouter bằng ctx7. Trần ngân sách toàn cục/ngày từ `response_cost` ($1, env; rỗng → cộng 0 + `cost_unknown`). Giới hạn guest 20 câu/giờ/IP: peer IP mặc định, `CF-Connecting-IP` chỉ khi bật cờ "sau Cloudflare". Ghi trace + endpoint feedback. Endpoint thông tin corpus (mã Bản corpus, số văn bản, ngày) cho badge. Khởi động `Retriever.build(..., sources=startup.LIVE_SOURCES)`, chọn profile `mac_dinh`/`gpu` bằng env. Thư viện mới tra docs bằng ctx7, pin `uv.lock`.

**Đọc trước:** [spec](../spec.md), `CONTEXT.md`, spec (API và SSE, Giới hạn và ngân sách, Trace), ADR-0005, ADR-0007, ADR-0011, ADR-0020, ADR-0022.

**Chạy trên:** Ubuntu (chế độ hạn chế, marker `pg`); test dense đánh dấu `integration` cho Arch.

**Blocked by:** 03, 05

**Status:** done

**Bổ sung 16/10 (ADR-0025, lớp 1):** trần độ dài câu hỏi ở API (biến môi trường, **mặc định 500 ký tự**); vượt trần thì trả
**thông báo cố định**, **không** gọi LLM và **không** gọi Jev (ticket 14). Trace ghi lớp 1 đã chặn để trang admin đếm được
⇒ `chan_boi = 1`. Hợp đồng chung (`CONTEXT.md`, mục "Chặn bởi"): `chan_boi` = **số hiệu lớp phòng thủ injection đã chặn**
(số nguyên), nằm trong `traces.detail`; lượt không bị chặn thì trường này vắng. Ticket 12 ghi `chan_boi = 3`, ticket 14
ghi `4`; lớp 2 (prompt) và lớp 5 (frontend) **không** có điểm chặn ở backend nên không ghi giá trị 2/5 — ba ticket dùng
chung một khoá, không đặt tên khác.

- [x] Test luồng trọn vẹn: sự kiện SSE đúng thứ tự, `answer` một lần sau `checking`, trace ghi đủ (LLM giả, truy hồi thật chế độ hạn chế)
- [x] Hai request song song không lẫn sự kiện
- [x] Vượt trần ngày → từ chối, không gọi LLM; guest vượt hạn mức → 429; cờ "sau Cloudflare" tắt thì header `CF-Connecting-IP` giả không đổi IP tính hạn mức
- [x] Timeout và 429 khi quá N request
- [x] `detail` ghi vào `traces` = `TurnResult.trace` của lượt (kể cả `chan_boi` khi lớp 1 chặn và `generations[].kiem.dat_cong`;
      lượt `xa_giao`/`refusal` không có bước sinh vẫn ghi trace bình thường)
- [x] Model chính trả 429 (LLM giả) → Router chuyển sang dự phòng, trace ghi model dự phòng
- [x] `ruff check` sạch

## Comments

### 16/10/2026 — Hoàn thành ticket P4-07

- Đã xây dựng package `src/traffic_law_chatbot/api/`:
  + `config.py`: cấu hình từ `os.environ` (timeout 60s, semaphore 6, guest limit 20 req/h, ngân sách $1/ngày, trần độ dài 500 ký tự).
  + `rate_limit.py`: sliding window rate limiter theo IP; hỗ trợ băm HMAC IP cho trace; chỉ tin `CF-Connecting-IP` khi `BEHIND_CLOUDFLARE=true`.
  + `budget.py`: quản lý ngân sách ngày từ `response_cost` LLM; vượt trần thì từ chối, không gọi LLM.
  + `router.py`: LiteLLM `Router` (ADR-0022), fallback tuần tự khi 429/timeout/5xx; nạp prompt riêng theo từng model và ghi nhận model thực tế.
  + `schemas.py`: Pydantic models cho request và response.
  + `app.py`: FastAPI app, SSE chat endpoint qua Queue riêng mỗi request, thread lock cho model inference của retriever, endpoint `/api/feedback`, endpoint `/api/corpus`.
- Bổ sung cập nhật `prompt_sha256` khi Router fallback model trong `analyzer.py` và `generator.py`. Lõi `turn.py` giữ nguyên hợp đồng.
- Kiểm thử đầy đủ 8 ca kiểm trong `tests/test_api_sse.py`:
  + `test_luong_tron_ven_sse_va_trace`
  + `test_hai_request_song_song_khong_lan_su_kien`
  + `test_vuot_tran_ngan_sach_ngay`
  + `test_guest_rate_limit_va_cloudflare`
  + `test_qua_n_request_dong_thoi_tra_429`
  + `test_lop_1_chan_do_dai_cau_hoi`
  + `test_model_chinh_tra_429_router_chuyen_sang_du_phong`
  + `test_feedback_va_corpus_endpoints`
- Kết quả kiểm thử: `uv run --extra dev pytest -q tests/test_api_sse.py tests/test_answer_turn.py tests/test_answer_display.py` đạt 33/33 passed.
- `uv run ruff check` sạch 100%.
