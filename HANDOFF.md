# HANDOFF — 05/10/2026 (máy Ubuntu → máy Arch)

Phiên tiếp theo chạy trên máy Arch và **không dùng Claude Code**, nên mọi context nằm trong repo. File này chỉ gom những gì agent mới cần mà các tài liệu khác chưa ghi; còn lại thì trỏ tới đúng file. Xoá file này khi đã tiếp nhận xong.

## Trạng thái

- `main` đồng bộ với `origin/main` tại commit chứa file này. **Chưa có dòng code nào**: repo mới chỉ có tài liệu và ticket.
- Đã xong: chốt corpus v1 (19 đơn vị index, `docs/corpus/candidates.md`); chốt kiến trúc qua 6 vòng chất vấn (ADR-0010 đến ADR-0013 mới; bổ sung ADR-0002/0004/0005/0006/0008/0009; `CONTEXT.md`; `PLAN.md`).
- P0 🔄: ticket đã sẵn sàng. P1: đã có ticket đầu tiên.

## Đọc theo thứ tự

1. `AGENTS.md`: quy tắc máy Ubuntu/Arch; VinaLawRAG và `reference/` chỉ đọc.
2. `PLAN.md`: giai đoạn, cổng qua, § Tham khảo, § Rủi ro, § Để sau v1.
3. `CONTEXT.md`: thuật ngữ; dùng đúng khi đặt tên code, test, ticket.
4. `docs/adr/`: quan trọng nhất khi viết code là ADR-0004 (pipeline, analyzer, câu hỏi con, khuôn câu trả lời, từ chối), 0005, 0006 (tokenizer), 0008 (auth, admin, trace), 0011, 0012, 0013.
5. `.scratch/*/issues/`: ticket (quy ước ở `docs/agents/issue-tracker.md`).
6. `MEMORY.md`: bài học.

## Việc tiếp theo

| Ticket | Bị chặn bởi | Ghi chú |
|---|---|---|
| P0-01 Khung repo | — | Làm đầu tiên |
| P1-01 Tải file nguồn | — | Song song với P0; cần trình duyệt headless |
| P0-02 Spike BM25X (3 cổng) | P0-01 | |
| P0-04 LiteLLM pin + Ollama | P0-01 | Dùng GPU |
| P0-08 Đo VRAM embedding + reranker | P0-01 | Dùng GPU |
| P0-06 vLLM, P0-07 llama.cpp | P0-04 | Dùng GPU |
| P0-05 Gemini | P0-04 | Chờ chủ dự án đặt `GEMINI_API_KEY` vào `.env` |
| P0-03 | — | `wontfix` |

- Các ticket dùng GPU (04, 06, 07, 08) không chạy cùng lúc trên GTX 1660S 6 GB.
- Xong một ticket: tick checkbox, ghi kết quả và lệnh chạy vào `## Comments`, đổi `Status`. Cập nhật cột Trạng thái của `PLAN.md` khi chuyển giai đoạn.

## Thiết lập máy Arch

- Lấy repo qua SSH: `git clone git@github.com:tontide1/vn-traffic-law-bot.git`, hoặc `git pull` nếu đã có.
- Đặt git identity local cho repo: `user.name` là `tontide1`, email giống máy Ubuntu.
- Cần có: `uv`; Docker + compose; driver NVIDIA cho GTX 1660S; Ollama, vLLM, llama.cpp cho P0-04/06/07; Playwright hoặc trình duyệt headless khác cho P1-01.
- Chủ dự án xác nhận máy Arch đã có artifact UIT-DSC. Chưa kiểm trong đó có reranker checkpoint-4500 (dùng cho dòng R2 của RQ2) hay không; kiểm và ghi đường dẫn khi tới P2.
- `docs/overview.html` (trang tổng quan, chủ dự án commit ở `fee9aa5`) được tạo trước các vòng chất vấn kiến trúc, nên có thể chưa phản ánh quyết định mới. Khi có mâu thuẫn, ADR, `PLAN.md` và `CONTEXT.md` là nguồn đúng.

## Cạm bẫy

- VinaLawRAG và `reference/` chỉ để đọc, mượn ý tưởng; không port code. Máy Arch không cần VinaLawRAG cho P0 và P1.
- LiteLLM: pin chính xác phiên bản kèm hash, không dùng 1.82.7 hay 1.82.8 (ADR-0007).
- Luôn tra docs hiện hành của thư viện (ctx7 nếu có, không thì docs chính thức), không dựa vào trí nhớ. Các ticket đều yêu cầu điều này.
- Số hiệu VBHN không chứa năm; vbpl.vn render bằng JavaScript và tab Lược đồ cập nhật chậm; LLM hay bịa số hiệu (`MEMORY.md`).
- Trước khi chuyển repo sang public: xoá `reference/` khỏi lịch sử git (`PLAN.md` § Rủi ro).
- README còn câu cũ "`reference/` đã được gitignore"; ticket P0-01 sẽ sửa.

## Câu hỏi còn treo (đã ghi ở tài liệu tương ứng)

- Cách tách Phụ lục và QCVN của 51/2024/TT-BGTVT thành provision: quyết sau P1-01 (`candidates.md`).
- Nghĩa vụ pháp lý về dữ liệu cá nhân khi lưu trace: tra trước khi mở bản public (ADR-0008).
- Gói miễn phí của Cloudflare Access có chắn được theo đường dẫn không: kiểm ở P5 (ADR-0008).

## Cách làm việc với chủ dự án

- Trả lời bằng tiếng Việt.
- Đọc file trước rồi mới kết luận; dẫn chứng bằng `path:line`, lệnh hoặc output. Điều gì chưa kiểm thì ghi rõ là giả định.
- Với mỗi quyết định: đưa ra các phương án kèm đề xuất, rồi chờ chủ dự án chọn. Chủ dự án muốn bàn trước khi làm.
- Thay đổi nhỏ nhất mà đúng; không thêm abstraction hay dependency khi chưa cần; logic không tầm thường phải có test.
- Không push khi chưa được yêu cầu. Dùng Conventional Commits, mỗi commit một thay đổi logic.
- Khi chủ dự án dán đề xuất của ChatGPT: đối chiếu từng ý với bằng chứng trong repo, nói rõ đúng hay sai, rồi đưa phương án gọn kèm câu hỏi; không áp dụng nguyên xi.
- Những chỗ chủ dự án đã chọn khác đề xuất của agent (không mở lại): trang admin viết bằng React và truy cập được từ internet; spike LiteLLM với cả vLLM và llama.cpp; commit cả PDF; tên package `traffic_law_chatbot`.
