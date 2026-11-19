---
status: accepted
date: 2026-10-15
---

# Thêm biến thể rerank RJ (Jev qua API) vào RQ2, đăng ký trước khi chạy gold

Chủ dự án chốt đo **Jev** (ADR-0024) như một reranker, thành hàng **RJ** của bảng ablation RQ2, so với R1 (AITeamVN gốc),
R2 (checkpoint-4500) và R3 (fine-tune, nếu kịp). Lý do: R1 qua quy tắc chất lượng ADR-0019 (P3-18: tầng mới 128 câu ΔR@5
+0,0625 p=.008; dev hợp nhất 127 câu ΔR@5 +0,1181 p=.000) nhưng p50 **12,8 s/câu**, nên chỉ chạy ở profile `gpu`
(ADR-0020). Một reranker qua API với độ trễ dưới 1 s mà giữ được chất lượng ngang R1 sẽ trả lời được câu hỏi RQ2 rộng hơn
("reranker mã nguồn mở, bản fine-tune và một decision model qua API") và có thể đưa rerank vào bản public.

**Cách chấm.** Giữ nguyên hợp đồng của bước `rerank` (`retrieval/retriever.py`, `_step_rerank`): chỉ chấm lại ứng viên
**nội dung** của hybrid; chunk do bước cấu trúc (S1/S3a/S2) chọn không bị chấm lại; mỗi Câu hỏi con chấm pool riêng rồi gộp
theo hạn mức; chấm đúng `chunk["text"]`. Với mỗi phần, state gửi Jev gồm câu của phần đó và các chunk của pool, đánh số; mỗi
chunk một câu hỏi **Noul** "đoạn i có chứa quy định trả lời trực tiếp câu hỏi không?"; thứ tự mới là xác suất giảm dần, hoà
thì giữ thứ tự hybrid. Nếu context của Jev không chứa đủ pool thì gửi mỗi chunk một request song song; cách gửi được ghi vào
cấu hình biến thể và mã băm cấu hình. Câu chữ câu hỏi Noul và ngưỡng (nếu có) được đóng băng và ghi mã băm trước khi chạy gold.

**Biến thể và tham số.** `b2rj` (`bm25 → dense → rrf → rerank`, `rerank="rj"`) để so trực tiếp với `b2r1`/`b2r2`, và `rj`
(thêm `s1`) như `r1`/`r2`. Pool 20 như R1, N = 10 (ADR-0018). Jev lỗi, timeout hoặc hết quota thì hạ cấp như R1 thiếu model:
giữ thứ tự hybrid, ghi `degraded_reason`; lượt đo có câu bị hạ cấp phải báo số câu đó và không được tính như số của RJ.

**Đo.** Trên dev set (ADR-0009), cùng các tầng R1 đã dùng: dev hợp nhất 127 câu và tầng mới 128 câu. Quy tắc bật là ADR-0019
so với `b2` (bước liền trước). So sánh **RJ với R1** theo cặp (paired bootstrap, cùng câu, cùng Bản corpus) được **báo cáo**
nhưng không phải điều kiện bật. Ghi độ trễ p50/p95 của bước `rerank` (gồm mạng) và chi phí/câu. Chạy trên máy có dense thật
(Arch) để số so được với R1. Chạy lại dev **hai lần** và báo tỷ lệ câu có thứ tự top-10 trùng nhau, vì Jev là API đóng và
xác suất có thể dao động giữa các lượt. Gold chạy **một lần** cùng mọi biến thể khác.

**Tiêu chí dùng trong sản phẩm (đăng ký trước).** RJ trở thành rerank của bản public khi: qua ADR-0019 trên dev, **và** p95
của bước `rerank` ≤ 2 s, **và** tỷ lệ hạ cấp trên dev < 1%. Khi đó ghi addendum vào ADR-0020 (thêm profile dùng RJ);
cấu hình mặc định của bản tự host vẫn là `b2s1s3a` không rerank *(mốc đăng ký gốc 25/10; **đã bị thay** 08/11/2026 —
 ADR-0030 + addendum ADR-0020 08/11/2026 đặt mặc định là `rjs3a`)*. Không đạt thì RJ chỉ là một hàng của bảng ablation, kể cả
kết quả âm.

## Considered Options

- **Jev chọn một chunk tốt nhất bằng một câu hỏi Choice trên cả pool**: bị loại vì chỉ cho hạng 1, không cho thứ tự đầy đủ để
  tính Recall@5/10, MRR, nDCG.
- **Jev Score theo rubric nhiều mức**: bị loại cho lượt đầu vì phải thiết kế và tinh chỉnh rubric; Noul cho xác suất liên tục
  đủ để xếp hạng. Có thể thử như tham số trên dev nếu Noul kém.
- **Đo RJ ngoài bảng ablation, như số vận hành sản phẩm**: bị loại vì một reranker là đúng đối tượng của RQ2, và đăng ký trước
  khi chạy gold giữ được tính hợp lệ của phép so.

## Consequences

- Câu RQ2 trong `PLAN.md` mở rộng thành so ba nhóm reranker: mã nguồn mở gốc, bản tinh chỉnh (checkpoint-4500, fine-tune), và
  decision model qua API.
- Tầng truy hồi hết "chi phí 0 và tất định" **khi** bật RJ: báo cáo ghi chi phí/câu và độ ổn định giữa hai lượt chạy.
- **Khả năng tái lập yếu**: Jev là model đóng, phiên bản có thể đổi mà không báo. Mọi đầu ra đo ghi tên model/phiên bản Jev mà
  API trả về (nếu có) và ngày đo; báo cáo nêu đây là giới hạn của hàng RJ.
- Câu hỏi của dev set và gold set cùng các chunk (văn bản luật công khai) được gửi tới TypeSafe khi đo. Không có huấn luyện nào
  trên gold (ADR-0009), nhưng báo cáo ghi rõ việc gửi dữ liệu này.
- Code: thêm backend `rj` cạnh `r1`/`r2` trong `_rerank_backend`/`_step_rerank`, client Jev dùng chung với Cổng quyết định
  (ADR-0024), không đi qua khoá GPU. Docs API Jev đọc bằng ctx7 khi viết code.
- Lịch: phải đo xong trên dev và đóng băng câu hỏi Noul trước lượt chạy gold duy nhất.

## Addendum 01/11/2026: RJ gọi Jev qua OpenRouter

Chủ dự án chốt 01/11/2026 (cùng addendum ADR-0024): mọi lời gọi Jev đi OpenRouter, không gọi thẳng TypeSafe.

- **Dữ liệu gửi đi** (dòng Consequences ở trên): vẫn là câu hỏi dev/gold và chunk văn bản luật công khai, nhưng đi qua
  **OpenRouter** rồi tới TypeSafe. Báo cáo ghi đúng chuỗi này, không chỉ ghi "gửi tới TypeSafe".
- **Khoá và tiền:** `OPENROUTER_API_KEY`, chung ngân sách OpenRouter với LLM sinh văn bản; chi phí đo RJ nằm trong
  `DAILY_BUDGET_USD` của tài khoản, nên phải tính trước khi chạy lưới pool 20/50/100.
- **Tái lập:** vẫn yếu như dòng "Khả năng tái lập yếu"; thêm một tầng có thể đổi mà không báo là mapping của OpenRouter
  (`jev-latest` → phiên bản mới). Vì vậy hàng RJ phải ghim `JEV_MODEL` cụ thể trước lượt đo gold và ghi `model` trong
  response vào bảng số.
- **Code:** không đổi hợp đồng `ask_jev`/`JevResult`; backend `rj` dùng lại client của ADR-0024.

## Addendum 07/11/2026: trần timeout 3 s

Chủ dự án chốt 07/11/2026 (sau lượt chẩn đoán `rc20d`/`rc20e`, `docs/note/ghi-chu-ha-cap-rj.md:75-98`).

- **Biến dùng chung:** `JEV_TIMEOUT_SECONDS` áp cho **cả** cổng quyết định Jev (`src/traffic_law_chatbot/answer/jev.py`,
  ADR-0024) **và** bước rerank RJ — một biến, hai chỗ đọc. Đổi mặc định **2 → 3 s** (code, `.env.example`, ticket P4-14).
- **Cổng ADR-0026 vẫn đạt ở cả hai trần.** Điều kiện "tỷ lệ hạ cấp trên dev < 1 %": trần 2 s → **1/255 = 0,39 %** lý do
  `timeout` (lượt `rc20d`); trần 3 s → **0/255** (lượt `rc20e`), p95 bước rerank 1 530 ms < 3 s. Quyết định sản phẩm
  không đổi, chỉ đổi trần.
- **Hàng RJ đo ở trần nào:** `rc10`/`rc20`/`rc20b`/`rc20c`/`rc20d`/`rc35` đo ở trần **2 s**; `rc20e` đo ở trần **3 s**. Bảng số giữ
  nguyên nhãn đó, không gộp hai trần vào một cột. `rc35` là biên mỏng nhất của trần 3 s: p95 **1 732,6 ms** ở trần 2 s
  (`docs/note/ghi-chu-ha-cap-rj.md:31`).
- **Tái lập:** `timeout` là biến môi trường, **không** vào `config_hash` (`src/traffic_law_chatbot/retrieval/retriever.py:203-211`
  chỉ băm field của `VariantConfig`). Nên chạy lại `rc20`/`rc20c`/`rc20d` với `.env` trống sẽ ra **3 s**, tức số cũ **không**
  tái lập được mà không có gì tự báo; muốn tái lập phải truyền `JEV_TIMEOUT_SECONDS=2` tường minh.
- **Số RQ3 không phụ thuộc trần này:** lượt gold/RQ3 chạy **không** Jev — `scripts/eval_answer.py:260-267` gọi `answer_turn`
  không truyền `jev_gate`, và `src/traffic_law_chatbot/answer/turn.py:195,204` ghi `None ⇒ không Jev` cho harness. Vì vậy số
  trong `docs/research/chuong-rq3.md` **không** đổi, và **không** được mô tả là "đo ở trần 2 s". Trần 3 s chỉ đổi độ trễ đuôi
  của lượt **có** Jev (bản public).
