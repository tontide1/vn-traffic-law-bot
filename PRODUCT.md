# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Người dân phổ thông** là người dùng chính, ở hai tình huống mà sản phẩm không tách riêng:

- Vừa bị lực lượng chức năng lập biên bản, mở điện thoại tra ngay mức phạt và căn cứ pháp lý; cần số tiền và địa chỉ provision nhanh, ít chữ.
- Tra trước khi cần: chuẩn bị thi giấy phép lái xe, tìm hiểu quy định, kiểm tra thủ tục; đọc kỹ hơn, cần thêm ngữ cảnh và văn bản gốc.

Khách dùng được ngay không cần tài khoản; tài khoản (JWT) để giữ lịch sử và đổi mật khẩu.
Người dùng thứ cấp: **chủ dự án kiêm quản trị** dùng trang webadmin để cấp/thu tài khoản, cấu hình khoá OpenRouter, xem trace, feedback và chi phí theo ngày.

## Product Purpose

Trả lời câu hỏi tiếng Việt về pháp luật giao thông đường bộ, mỗi câu trả lời kèm trích dẫn tới Điều/Khoản/Điểm và bảng nguyên văn provision để người đọc tự kiểm chứng.

Sản phẩm tồn tại vì hai lý do không tách rời: (1) người dân cần một câu trả lời đúng và truy được nguồn, thay vì đọc cả văn bản luật; (2) đồ án tốt nghiệp cần đo được hiệu quả của retrieval hiểu cấu trúc và của kiểm tra trích dẫn trên cùng một sản phẩm chạy thật.

Thành công: người dùng ra được quyết định đúng (nộp phạt bao nhiêu, cần giấy tờ gì, căn cứ ở đâu) mà không phải mở văn bản gốc; và mỗi câu trả lời trên sản phẩm đều quy về được một provision cụ thể.

## Positioning

**Chất lượng được đo, không phải được khẳng định.** Sản phẩm không đòi người dùng tin vào lời giới thiệu: chất lượng trả lời có gold set 100 câu do chủ dự án duyệt, bảng ablation có paired bootstrap, và mỗi bước chỉ được bật vào sản phẩm khi vượt ngưỡng đăng ký trước (ADR-0019).

Một chatbot pháp luật khác có thể nói "có trích dẫn" hay "dùng RAG"; sản phẩm này công bố được số Recall@k ở mức provision, tỷ lệ trích dẫn đúng, độ đúng con số pháp lý, latency và chi phí mỗi câu — kèm đường cong theo cấu hình chứ không phải một điểm đẹp nhất.

Chưa có số so sánh trực tiếp với sản phẩm chatbot khác, và không được trình bày như đã có.

## Operating Context

- Người dùng hỏi bằng ngôn ngữ tự nhiên, thường kèm khẩu ngữ, viết tắt và tên thường gọi ("luật giao thông", "nghị định 100"), hoặc mô tả hành vi + loại xe thay vì nêu điều luật.
- Phần lớn lượt hỏi diễn ra trên điện thoại; phiên ngắn, một câu hỏi một lần.
- Câu trả lời không stream từng token: SSE chỉ đẩy tiến trình và bằng chứng, câu trả lời gửi một lần sau khi kiểm tra trích dẫn xong (ADR-0011) — người dùng chờ, đổi lại không bao giờ thấy con số pháp lý sai hiện lên rồi bị xoá.
- Văn bản nguồn tải từ vbpl.vn, Công báo/Chính phủ/Bộ Công an; VBHN được index như văn bản đang áp dụng (ADR-0002).
- Chủ dự án vận hành bản demo trên PC nhà (GTX 1660S) một origin, tuỳ chọn Cloudflare Tunnel; ngân sách và giới hạn lượt hỏi đặt theo buổi demo.
- Hội đồng/dự giảng đánh giá sản phẩm qua buổi bảo vệ và báo cáo có bảng số, không qua dùng thử dài ngày.

## Capabilities and Constraints

Đã có (theo `README.md`, `HANDOFF.md`, `frontend/src/`):

- Chat hỏi–đáp có trích dẫn, panel nguyên văn provision, đánh dấu con số chưa đối chiếu được với nguyên văn, feedback hữu ích/không, lịch sử phiên.
- Xem danh sách văn bản pháp luật đã ingest.
- Webadmin: tài khoản, cấu hình khoá OpenRouter qua DB (thắng env), trace, feedback, chi phí theo ngày.
- Gói tự host docker compose (api + web + PostgreSQL + Qdrant một origin), đổi LLM qua API hoặc LLM local, có trần ngân sách toàn cục theo ngày và rate limit theo IP/tài khoản.

Ràng buộc chủ dự án xác nhận là **không đánh đổi**:

1. Chỉ trả lời trong corpus đã ingest (`docs/corpus/candidates.md`); câu ngoài phạm vi bị từ chối, không suy diễn.
2. Câu trả lời chỉ được gửi sau khi qua kiểm tra trích dẫn (ADR-0011); không hạ chuẩn này để trả lời nhiều hơn.
3. Chỉ tiếng Việt, luôn kèm "Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý"; định danh văn bản bằng số hiệu + ngày, địa chỉ pháp lý đầy đủ theo `CONTEXT.md`.

Ràng buộc kỹ thuật khác: ưu tiên provision còn hiệu lực, ghi chú hiệu lực theo `docs/corpus/effectivity_future.toml`; trace giữ 90 ngày; ngân sách/giới hạn lượt là cấu hình vận hành, không phải tính năng sản phẩm.

Chưa quyết định (ghi lại, không tự chốt): mở corpus ra ngoài phạm vi đường bộ; có mở public lâu dài sau buổi bảo vệ hay chỉ giữ bản demo; có hỗ trợ thêm ngôn ngữ.

`PLAN.md` freeze feature 20/11/2026 là mốc lịch của đồ án; chủ dự án **không** đặt nó làm ràng buộc sản phẩm.

## Brand Commitments

- Tên hiển thị: **Trợ lý luật giao thông** (`frontend/index.html`, `Home.tsx`).
- Ngôn ngữ duy nhất: tiếng Việt, kể cả nhãn nút và thông báo lỗi.
- Giọng: trung tính, nói thẳng, không hù doạ, không hứa hẹn; mỗi khẳng định pháp lý kèm căn cứ. Ví dụ trong `TurnView.tsx`: "Câu trả lời chưa đạt kiểm tra trích dẫn nên mình không hiển thị."
- Câu miễn trừ cố định: "Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý." (`README.md`).
- Ghi chú dưới composer trang chủ nói thẳng giới hạn của công cụ: **"Chatbot là một AI và có thể mắc sai sót."** đứng trên, dưới là câu miễn trừ pháp lý (chủ dự án chọn trong live mode, 15/11/2026). Thông tin lưu dữ liệu/email/xoá sau bảo vệ đồ án vẫn hiện ở note của `Composer` trong màn chat và trong `GuideModal` — không lặp lại ở trang chủ.
- Không có logo, bộ nhận diện, hay tài sản thương hiệu nào khác.

## Evidence on Hand

- `docs/gold/gold-100.md` + `.scratch/p4-answer-product/gold-100/RESULTS.md`: gold set 100 câu đã duyệt và lượt đo chính thức (một lượt duy nhất, ADR-0009).
- `docs/gold/devset-v1*.jsonl` + `docs/gold/devset-v1-report.md`: dev set 256 câu (gồm biến thể khẩu ngữ, câu ghép, địa chỉ pháp lý).
- Bảng ablation, metric và ngân sách bằng chứng: `PLAN.md`; cấu hình mặc định của sản phẩm: `docs/adr/0020`, `docs/adr/0030`.
- Số RQ4 và lưới pool RQ2: `.scratch/p6-measurement/`; phê bình metric cross-ref: `.scratch/p7-crossref-augment/TRUTH.md`.
- 30 ADR trong `docs/adr/`, spec và ticket trong `.scratch/`, corpus nguồn + manifest trong `docs/corpus/`.
- Số demo: `.scratch/p5-deploy/issues/01-….md` (150 lượt, model chốt, fallback), Jev 24/40.

Không có: người dùng thật ngoài chủ dự án, testimonial, case study, số liệu so sánh với sản phẩm chatbot khác, ảnh/logo thương hiệu. Future work không được bịa các mục này.

## Product Principles

1. **Trích dẫn trước, văn xuôi sau.** Không có provision nguyên văn thì không có khẳng định pháp lý.
2. **Thà từ chối còn hơn trả lời không kiểm chứng được.** "Chưa đủ tin cậy" là trạng thái hợp lệ, không phải lỗi cần che.
3. **Chỉ bật cái đã đo.** Mỗi bước vào sản phẩm cần số đo và ngưỡng từ trước, không bật theo cảm giác.
4. **Người dùng không phải nói đúng thuật ngữ.** Hệ thống chuẩn hoá loại xe, viết tắt, tên thường gọi; không bắt người hỏi học cách gọi tên văn bản.
5. **Tự chủ hạ tầng.** Chạy được trên một máy có GPU của chủ dự án, không khoá vào một nhà cung cấp LLM.
