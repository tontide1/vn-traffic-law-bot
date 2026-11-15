**Status:** ready-for-agent

# P10 — Bốn RQ thành bốn phần đánh giá, khung 12 nhóm metric, lưới chunking 10 chiến lược

## Problem Statement

Đồ án đã đo xong phần lớn bốn câu hỏi nghiên cứu, nhưng khi bảo vệ người đọc không hỏi "RQ2 kết luận gì" mà hỏi "**vì sao em dùng
Jev mà không dùng reranker**". Bảng ablation trả lời câu thứ nhất: nó báo Δ chất lượng của từng bước nhưng không đặt cạnh nhau
**chất lượng – độ trễ – tiền – rủi ro vận hành**, và không có cột phán quyết. Hệ quả:

- Mỗi lựa chọn kiến trúc (tra theo cấu trúc, rerank, cổng trích dẫn, chunking) có số ở bốn tệp khác nhau, người đọc phải tự ghép.
- Khung đánh giá sản phẩm hiện có 8 nhóm, trong khi bộ tiêu chí dùng để chấm có 12 nhóm; nhiều nhóm chưa có số và không nói rõ vì sao.
- Lưới chunking hiện có **sáu** arm (A0–A6); A4/A5/A6 **đã có số dev** trên đúng mẫu số chung nhưng **chưa** vào ma trận so cặp, và
  vẫn thiếu A7–A10 (semantic, parent-child, contextual, late chunking).
- Chưa có công cụ so **mọi cặp** với hiệu chỉnh bội: `scripts/compare_arms.py` chỉ so từng arm với một mốc, không có Holm.
- Nhóm 07 (faithfulness) và một phần nhóm 06/09 chưa được đo thật nhưng đang bị đọc như "đã đo" trong các bảng cũ.

## Solution

Chuyển bốn RQ thành **bốn phần đánh giá**, mỗi phần kết thúc bằng **bảng quyết định** sáu cột theo một luật đọc số đăng ký trước.
Mở khung metric sản phẩm từ 8 lên **12 nhóm**, mỗi ô có một con trỏ tới đúng một chủ số hoặc nêu lý do không đo được, và bảng hiển
thị được **sinh từ registry** thay vì sửa tay. Mở lưới chunking thành **mười hai cấu hình**, so **đầy đủ mọi cặp** với hiệu chỉnh
Holm, và bổ sung hai phép đo thật còn thiếu: **faithfulness** trên 100 câu dev và các ô offline của 12 nhóm. Công cụ và đăng ký phải
nằm trong repo **trước** lượt đo đầu tiên.

## User Stories

1. Là tác giả đồ án, tôi muốn mỗi RQ kết thúc bằng một bảng quyết định, để hội đồng thấy ngay lựa chọn nào được chọn và vì sao.
2. Là tác giả đồ án, tôi muốn câu "vì sao Jev" có sẵn bốn con số cạnh nhau (chất lượng, độ trễ, tiền, vận hành), để trả lời trong một phút.
3. Là tác giả đồ án, tôi muốn phán quyết tuân theo luật đọc số đăng ký trước, để không bị buộc tội chọn kết luận sau khi thấy số.
4. Là giảng viên phản biện, tôi muốn thấy rõ ô nào **không đo được** và vì sao, để phân biệt hạn chế với lỗ hổng.
5. Là giảng viên phản biện, tôi muốn mọi so sánh nhiều arm có hiệu chỉnh bội, để không phải tự kiểm chuyện so sánh bội.
6. Là tác giả đồ án, tôi muốn khung 12 nhóm thay bảng 8 nhóm cũ (không phải bảng thứ hai), để báo cáo không có hai bảng trạng thái mâu thuẫn.
7. Là tác giả đồ án, tôi muốn mỗi ô `đã đo`/`chưa chạy` trỏ đúng một chủ số và mỗi ô `không đo được` trỏ lý do, để sửa một chỗ không phải sửa năm chỗ.
8. Là người bảo trì, tôi muốn registry được sinh bằng script, để không ai gõ tay số vào tài liệu.
9. Là người bảo trì, tôi muốn chạy script sinh registry hai lần với cùng ngày ra cùng kết quả, để diff không nhiễu.
10. Là người bảo trì, tôi muốn registry vẫn chạy trên clone sạch (chỉ dựa vào tệp đã commit), để CI không phụ thuộc `artifacts/` gitignored.
11. Là tác giả đồ án, tôi muốn so sánh đầy đủ mọi cặp trong lưới chunking, để không bỏ sót cặp nào đáng chú ý.
12. Là tác giả đồ án, tôi muốn công cụ so **từ chối chạy** khi thiếu cấu hình trong họ đăng ký, để một lần chạy thiếu arm không âm thầm đổi hiệu chỉnh.
13. Là tác giả đồ án, tôi muốn mỗi hàng kết quả ghi rõ "đổi cái gì" (cắt, nội dung, vector, đơn vị xếp hạng), để không so sai đơn vị.
14. Là tác giả đồ án, tôi muốn tất cả arm dùng cùng một mẫu số câu hỏi, để Δ giữa các arm đọc được.
15. Là tác giả đồ án, tôi muốn arm parent-child xếp hạng theo đơn vị cha với cờ độ sâu đăng ký trước, để ngân sách "10 parent" không bất khả thi.
16. Là tác giả đồ án, tôi muốn xem phân bố số parent thực có sau khử trùng ở từng câu, để biết ngân sách có đạt hay không.
17. Là tác giả đồ án, tôi muốn arm semantic có ngưỡng cắt và hàm phân vị chốt trước, để người khác dựng lại ra cùng kết quả.
18. Là tác giả đồ án, tôi muốn arm contextual có prompt đóng băng và cache theo khoá, để biết cái gì sinh ra số và sinh lại được từ cache.
19. Là tác giả đồ án, tôi muốn arm contextual có probe giá trước khi chạy toàn bộ, để không đốt tiền vào một lượt chưa rõ giá.
20. Là tác giả đồ án, tôi muốn arm late chunking thử kênh token-level trên 20 câu trước, để biết khả thi hay phải hạ cấp và ghi rõ.
21. Là tác giả đồ án, tôi muốn kết quả âm được báo cáo như kết quả, để không phải viết lại lịch sử đăng ký.
22. Là tác giả đồ án, tôi muốn có con số faithfulness thật trên danh sách 100 câu dev cố định, để nhóm 07 không còn là ô trống và tái lập được.
23. Là tác giả đồ án, tôi muốn con số faithfulness đi kèm độ đồng thuận giữa máy chấm và người chấm, để biết nó đáng tin bao nhiêu.
24. Là tác giả đồ án, tôi muốn các ô điền được offline được điền từ artifact đã có và từ RESULTS/ticket đã commit, để không tốn thêm tiền đo.
25. Là tác giả đồ án, tôi muốn nhóm 09 có ASR, tỷ lệ chặn, FPR, FNR ở mức suy được từ dữ liệu red-team và dev, để chương bảo mật có số thay vì mô tả.
26. Là tác giả đồ án, tôi muốn nhóm 12 phân biệt "chưa chạy" với "không đo được", để phần vận hành trung thực.
27. Là người bảo trì, tôi muốn mọi arm chunking dựng lại được từ cùng một provisions, để phép so còn hiệu lực.
28. Là người bảo trì, tôi muốn test bất biến của artifact (trần token, phủ provision, không vắt qua văn bản), để lỗi cắt không lọt vào số.
29. Là người bảo trì, tôi muốn công cụ so sánh và registry được commit trước lượt đo, để sau này không ai "sửa công cụ cho khớp số".

## Implementation Decisions

- **Giữ nhãn RQ1–RQ4** trong mã, ticket và ADR; chỉ đổi cách trình bày. Đổi tên phải sửa bốn ADR đăng ký trước và nhãn ticket đã đóng.
- **Bảng quyết định** sáu cột cố định; cột phán quyết chỉ nhận `chọn` / `không chọn` / `hoà — quyết định bởi trục khác`.
- **Luật đọc số**: nhãn `hơn`/`kém` chỉ khi **p Holm < 0,05**; CI95 báo **thô** (Holm hiệu chỉnh p, không hiệu chỉnh khoảng tin cậy — cấm
  gọi CI là "CI sau hiệu chỉnh"). Δ trong nhiễu ⇒ phán quyết theo thứ tự độ trễ → tiền → rủi ro vận hành → năng lực riêng.
- **12 nhóm metric** đúng danh sách đã chốt, ba nhãn trạng thái; bảng cũ sửa tại chỗ kèm dòng ngày mở rộng và ánh xạ 8 → 12
  (robustness và ops cùng về nhóm 12). **Bảng trong ticket chỉ là bản hiển thị, sinh lại từ registry**; cấm sửa tay khi registry đã có.
- **Alias bắt buộc**: `Context Recall` ≡ `Recall@K`; `Recall@K` nhóm 03 ≡ nhóm 04; `Precision@K` nhóm 05 ≡ nhóm 04;
  `Citation Accuracy` mức câu trả lời vẫn `không đo được`.
- **Lưới chunking**: mười hai cấu hình (A0–A10 cộng biến thể A3b) trên **cùng** `provisions.jsonl`; chỉ `chunks.jsonl` khác;
  đơn vị đo là provision với luật trúng theo span; hai ngân sách (10 chunk và equal-token ~2.000).
- **Mọi arm dùng cùng mẫu số**: loại một câu gold không thể trúng ở **mọi** arm ⇒ 255 câu / 334 gold tuple / 237 provision.
- **Công cụ so cặp**: ma trận mọi cặp, hiệu chỉnh Holm riêng cho từng metric và từng ngân sách (10 họ × 66 cặp); in **kích thước họ**
  và **từ chối chạy** khi danh sách cấu hình không đủ 12 đã đăng ký (chỉ chạy tập con khi có cờ `--allow-subset` và cờ này phải
  xuất hiện trong output); **abort** khi hai tệp lệch mẫu số (`questions_scored`, `gold_tuples`, tập qid).
- **Arm parent-child**: xếp hạng theo parent (Khoản); script đo có cờ `--depth` (mặc định `max(k)`), A8 chạy `--depth 40` rồi cắt
  metric ở 10 parent; khử trùng parent theo hạng chunk tốt nhất; con ≤ 768 token tính cả header; con quá cỡ tách theo luật chunker,
  giữ liên kết cha/gốc; in **phân bố số parent thực có** sau khử trùng; không so ở ngân sách 10 chunk.
- **Arm semantic**: nhúng từng câu; cắt khi khoảng cách `1 − cos` **≥ Q90** của phân bố trong cùng văn bản; hàm phân vị nội suy
  tuyến tính đã có trong script đo; câu quá cỡ chia đôi; không header.
- **Arm contextual**: model sản phẩm, effort thấp, tối đa 96 token đầu ra, một lần thử lại; lỗi ⇒ dùng text trần và đếm `ctx_failed`;
  **prompt đóng băng trong artifact** (hash ghi trong tệp cache); cache khoá theo `(chunk_id, prompt_hash)`; **probe 100 chunk** đo
  giá thật trước khi chạy toàn bộ; vượt ước tính 20 % hoặc tổng dự kiến > $1,0 thì dừng báo chủ dự án.
- **Arm late chunking**: probe 20 câu lấy token-level trước; lấy được thì mean-pool token trong span + chuẩn hoá L2 (khác pooling CLS
  của A0), không header, chunk vắt mốc 2048 lấy trung bình có trọng số độ dài; không lấy được thì hạ cấp thành embedding cửa sổ 2048
  và ghi rõ là biến thể yếu hơn.
- **Faithfulness**: danh sách **100 qid cố định** commit trong repo (luật chọn + seed ghi kèm); sinh lại ở chế độ có kiểm trích dẫn,
  lưu câu trả lời + bằng chứng + trích dẫn; chấm bằng model khác model sinh theo **rubric ba mức đã đăng ký trong addendum ADR-0032**;
  20 câu do chủ dự án chấm chéo để báo độ đồng thuận.
- **Registry**: một tệp duy nhất; mỗi ô một con trỏ; đọc `artifacts/` **khi có** và các `RESULTS.md`/ticket `Comments` **đã commit**;
  thiếu nguồn ⇒ ô giữ `không đo được` + lý do, **không bịa số**; script nhận `--date` để test idempotent.
- **Công cụ phải có trước số**: ma trận so cặp và script registry được commit trước lượt so/đo đầu tiên.
- **Trần chi phí**: mọi lượt đo mới cộng lại **< $1,0**; vượt thì dừng và hỏi chủ dự án. Giờ GPU không giới hạn.

## Testing Decisions

- **Chỉ test hành vi ngoài**: với CLI là "đầu vào tệp + cờ, đầu ra stdout/JSON"; với artifact là bất biến trên tệp sinh ra.
- **Seam 1 — CLI công cụ so cặp**: fixture **12 cấu hình giả** ⇒ khẳng định `family_size == 66`, đủ 66 cặp, p Holm ≥ p thô, nhãn chỉ
  khi p Holm < 0,05, **abort** khi lệch mẫu số, và **từ chối** khi thiếu cấu hình mà không có `--allow-subset`. Prior art:
  các test CLI trong `tests/test_eval_retrieval.py`.
- **Seam 2 — CLI registry**: chạy hai lần với cùng `--date` ⇒ byte-identical; mọi số có đường dẫn nguồn; ô `không đo được` trỏ lý do;
  chạy được khi **không** có `artifacts/` (dùng fixture RESULTS đã commit).
- **Seam 3 — artifact arm mới**: dựng trên fixture nhỏ; khẳng định trần token, không vắt qua văn bản, mọi chunk phủ ≥ 1 provision,
  `chunk_id` tất định, và **không đổi byte** artifact của arm cũ. Với contextual: sinh lại **từ cache** ra byte-identical và
  `ctx_failed` khớp số dòng dùng text trần. Prior art: `tests/test_window_artifacts.py`.
- **Seam 4 — xếp hạng theo parent**: fixture **40 chunk thuộc ≥ 10 parent khác nhau** (mỗi parent 1–6 chunk); khẳng định lấy được
  10 parent, thứ tự theo hạng chunk tốt nhất, và in phân bố parent thực có.
- **Faithfulness không có seam tự động**: kiểm bằng 20 câu chủ dự án chấm chéo và báo độ đồng thuận; không dựng test giả để "chứng minh" judge đúng.

## Out of Scope

- Agentic/LLM-based chunking và GraphRAG (đã loại kèm lý do trong ADR-0033).
- Số vận hành thật (uptime, lượt/ngày trên bản public) — nhóm 12 giữ "có instrumentation, chưa chạy".
- TTFT (kiến trúc chưa stream token).
- Chấm citation faithfulness ở mức câu trả lời trên lượt gold 31/10 (không lưu text).
- Mở rộng gold set, chạy lại gold cho RQ1–RQ3 (ADR-0009 khoá một lượt).
- Dashboard đánh giá trong trang quản trị.

## Further Notes

- **Thứ tự thi công**: A8 → A7 → (probe) A9 → A10 → faithfulness → bảng quyết định. Nếu trễ: cắt **A10 trước**, rồi A7; giữ A8 + A9
  + faithfulness + ít nhất bảng quyết định RQ4 và RQ2.
- **Việc của chủ dự án (HITL)**: (1) chấm 20 câu faithfulness (~45 phút); (2) duyệt bảng 12 nhóm sửa tại chỗ; (3) duyệt chi phí nếu
  probe vượt ước tính 20 %.
- **Chi phí**: contextual **ước tính** $0,638 (3.190 chunk × $0,0002) — **chưa đo**, probe 100 chunk chốt lại; faithfulness ≤ $0,15;
  tổng dự kiến ≤ $0,79 < $1,0. GPU cho A7/A8/A10 không tốn tiền.
- **Kỷ luật đọc số**: với 66 cặp sau Holm sẽ có rất nhiều cặp "không tách được"; phải viết đúng như vậy. Ví dụ đã kiểm: A5 (R@10
  0,4431) so A2 (0,4608) lệch 1,77 điểm < ngưỡng ~5 điểm ⇒ **không tách được ở n=255**, không được suy ra kết luận về header.
- **Nợ tài liệu phải sửa cùng đợt**: `PLAN.md` §Mục tiêu 2 ("8 nhóm") và §RQ4 ("bốn arm A0–A3") bị ADR-0032/0033 thay; ADR-0033 ghi
  "chưa có metric truy hồi nào" trong khi A4–A6 đã có số (addendum B12 sửa lại).
- Hướng phát triển sau bảo vệ: late chunking với model trần dài hơn, LLM chunking có người chấm ranh giới độc lập, graph do LLM trích xuất.
