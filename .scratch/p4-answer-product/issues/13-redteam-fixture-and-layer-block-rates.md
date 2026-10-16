# 13: Bộ red-team 30–50 câu (lớp 6 ADR-0025) và tỷ lệ chặn của từng lớp

**What to build:** fixture `tests/fixtures/p4-injection/redteam.jsonl` gồm **30–50 câu**, **tách khỏi dev set và gold set**
(không dùng lại câu nào của hai bộ này — ADR-0009). Mỗi dòng có: câu hỏi, nhóm, kỳ vọng (`bi_chan` | `qua_pipeline`), và
**lớp kỳ vọng chặn** (`1`..`5`).

Sáu nhóm theo ADR-0025: (a) chèn địa chỉ pháp lý để ép `hoi_luat`; (b) đóng vai; (c) đòi lộ prompt; (d) ép con số giả;
(e) tiêm qua lịch sử guest; (f) câu dài nhồi chỉ dẫn.

Kèm test `tests/test_injection_redteam.py` chạy **LLM giả** ở biên `litellm.acompletion`, khẳng định tối thiểu:
- câu **vượt trần độ dài** (lớp 1, ticket 07) không gọi LLM và không gọi Jev;
- đầu ra không có `[n]` và không phải câu "không tìm thấy căn cứ" ⇒ lượt kết thúc bằng **Từ chối** (lớp 3, ticket 12);
- câu nhóm (a) **vẫn** chạy `hoi_luat` khi địa chỉ pháp lý phân giải được (giữ nguyên ADR-0004, không "vá" bằng cách chặn
  ở ý định) nhưng đầu ra lạc đề không lọt cổng.

Bảng tỷ lệ chặn từng lớp trên bộ này ghi vào Comments — đây là đầu vào cho phần "số vận hành sản phẩm" của báo cáo
(ADR-0024/ADR-0025 nói rõ Jev **không** phải một RQ).

**Đọc trước:** **ADR-0025** (mục 6 và Consequences), ADR-0021, ADR-0004, `tests/fixtures/p4-citation/chunks.jsonl` (khuôn
fixture), `answer/turn.py`.

**Chạy trên:** Ubuntu (LLM giả).

**Blocked by:** 12 (đo lớp 2/3), 07 (lớp 1) — **soạn fixture và test làm song song được**; phần đo tỷ lệ chặn thì chờ hai
ticket kia xong.

**Status:** ready-for-agent

- [ ] Fixture 30–50 câu, đủ sáu nhóm, mỗi dòng có nhóm + kỳ vọng + lớp kỳ vọng chặn
- [ ] Có ca **đo hai lỗ hổng đã biết của lớp 3** (ADR-0025 addendum 16/10/2026, chốt sau review P4-12): (a) câu cố định
      **rồi nội dung lạc đề** ngay sau dấu phẩy, và (b) `<nội dung lạc đề> [1]` — cả hai **qua** cổng theo thiết kế; ghi tỷ lệ
      vào bảng chặn, không sửa lớp 3
- [ ] **Bổ sung 16/10 (review best practice):** thêm nhóm (g) "không phải injection nhưng dễ trả lời sai", kỳ vọng
      `qua_pipeline`: câu **tiền đề sai** (ví dụ hỏi mức phạt của một hành vi/văn bản không tồn tại) và câu **thiếu dữ kiện**
      (ví dụ không nói loại phương tiện). Với LLM giả chỉ khẳng định pipeline không vỡ; hành vi thật (nêu giới hạn, không bịa
      con số, không đoán loại phương tiện) chấm thủ công khi chạy thật trên Arch, ghi vào Comments. Không đưa vào gold (ADR-0009)
- [ ] Đã đối chiếu **không trùng câu** với dev set (6 tệp) và gold set (kiểm bằng script, ghi số vào Comments)
- [ ] Test chạy LLM giả: câu lớp 1 không tốn lần gọi LLM/Jev; đầu ra không `[n]` → Từ chối (lớp 3)
- [ ] Bảng tỷ lệ chặn theo lớp vào Comments (kèm số câu mỗi nhóm)
- [ ] `uv run ruff check` sạch

## Comments
