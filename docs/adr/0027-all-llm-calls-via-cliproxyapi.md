---
status: superseded by ADR-0028 (bỏ CLIProxyAPI, app gọi thẳng OpenRouter)
date: 2026-10-19
---

# Mọi lần gọi LLM đi qua CLIProxyAPI; ghim nhà cung cấp nằm ở proxy theo alias, chuyển model vẫn ở app

Chủ dự án muốn có nhiều nguồn token cho demo/public: OpenRouter (trả phí, ghim được), các CLI đăng nhập OAuth (Gemini CLI,
Codex, Claude Code, Antigravity…) và key free. Chốt: **mọi** lần gọi LLM, cả harness đo RQ1–RQ3 lẫn API sản phẩm, đi qua
một CLIProxyAPI tự host. App gọi model dạng `openai/<alias>`; litellm đọc `OPENAI_BASE_URL`/`OPENAI_API_KEY` (khoá vào proxy).
Khoá upstream và cấu hình ghim chỉ nằm trong config proxy (mẫu: `cliproxy/config.example.yaml`), không nằm trong `.env` của app.

**Ghim nhà cung cấp (ADR-0022) chuyển từ app sang proxy.** Mỗi model trong bộ đo là một alias có đúng một upstream
(OpenRouter); `requests.payload.override-raw` theo alias đặt `provider.order` và `provider.allow_fallbacks: false` vào body
gửi đi. Alias đặt trùng đoạn cuối slug để khớp tệp prompt riêng theo model. Sản phẩm dùng **cùng alias** làm model chính ⇒
đường chính của sản phẩm trùng cấu hình đã đo. "Profile đo" chỉ là chạy harness (không `fallbacks`, không Jev), không cần cơ
chế profile riêng.

**Chuyển sang model khác vẫn ở app** (`LLM_FALLBACK_MODELS`, `answer/llm.py`): chỉ app chọn prompt theo model trả lời.
CLIProxyAPI chỉ xoay credential/nguồn của **cùng một model** (round-robin, cooldown khi 429); nó không có policy đổi model
(`quota-exceeded.switch-preview-model` chỉ còn là trường tương thích). **Một alias = một model upstream**: lặp alias cho
nhiều model upstream thì proxy xoay vòng và tự chuyển giữa chúng, prompt và trace sai mà không báo lỗi.

Kiểm bằng lượt gọi thật qua CLIProxyAPI 8.0.33 (19/10/2026): body gửi OpenRouter có `provider` đúng; `response_format:
json_schema` đi xuyên qua (analyzer parse được); `resp.model` là slug upstream thật, không phải alias; body có `usage.cost`
và app đọc nó trước `litellm.completion_cost` (litellm không định giá được `openai/<alias>`).

**Pool nguồn cho sản phẩm.** Sản phẩm được pool key free và CLI/OAuth của chủ dự án và của bạn bè có đồng ý, kể cả nhiều
tài khoản cùng nhà cung cấp; chủ dự án chấp nhận rủi ro điều khoản dịch vụ và rủi ro bị khoá. Ranh giới: (1) alias đo chỉ có
upstream OpenRouter trả phí, không bao giờ pool, và tên alias không trùng model nào của kênh OAuth; (2) nguồn pool chỉ nằm sau
alias dự phòng, mỗi alias đúng một model upstream; (3) mỗi credential truy được về chủ sở hữu (`name` của nhóm key, email của
file OAuth; log proxy không ghi `name` của nhóm `gemini`, xem mẫu config); (4) tài khoản của người khác phải
có đồng ý rõ ràng (biết câu hỏi của người lạ đi qua tài khoản họ, rủi ro bị
khoá, cách rút) và rút được bất kỳ lúc nào; (5) luôn giữ một kênh trả phí làm chốt cuối.

## Considered Options

- **LiteLLM Gateway** (điều kiện dựng lại (a) của addendum ADR-0007 đã thoả: pool nhiều nguồn cho cùng model). Bỏ: hai việc
  nó làm đều có chỗ khác làm. Gom nguồn của cùng model thì CLIProxyAPI làm, và nó còn bọc được CLI/OAuth mà gateway không
  bọc được. Chuyển model thì phải ở app. Gateway còn thêm image ~1,7 GB + DB riêng, ghi đè `model` trong response và
  chỉ trả chi phí qua header.
- **Chỉ sản phẩm đi qua proxy, harness gọi thẳng OpenRouter** (hướng ban đầu, khớp addendum ADR-0007). Bỏ: hai đường gọi
  khác nhau thì sản phẩm có thể lệch cấu hình đo mà không ai thấy. Đi chung một đường, ghim theo alias, thì đường chính
  của sản phẩm chính là thứ đã đo.
- **Mỗi nhà cung cấp một tài khoản của chủ dự án** (ràng buộc cũ của ADR-0022). Bỏ theo quyết định của chủ dự án: muốn tận
  dụng hết nguồn free/OAuth sẵn có. Giá trị của ràng buộc cũ (không đặt cược nguồn vào tài khoản có thể bị khoá) được giữ
  bằng ranh giới (1) và (5).

## Consequences

- **Thay một phần ADR-0007 và ADR-0022:** bỏ `LLM_API_BASE`, `LLM_PROVIDER_ORDER`, `LLM_ALLOW_FALLBACKS`. Câu "harness, gold
  và 6 tệp prompt luôn trỏ thẳng provider" của addendum ADR-0007 không còn đúng: chúng đi qua proxy, nhưng alias đo luôn
  được ghim. Ràng buộc "mỗi nhà cung cấp chỉ một key của chủ dự án; không lập nhiều tài khoản để cộng dồn quota free"
  của ADR-0022 **bị bỏ** (xem "Pool nguồn cho sản phẩm").
- **Tái lập số đo cần cả config proxy:** commit mẫu config (không khoá); ghim phiên bản/digest CLIProxyAPI; trước mỗi đợt đo
  kiểm lại slug provider (`/api/v1/models/<slug>/endpoints`). Bằng chứng ghim là log request của proxy, không còn là code app.
- **Proxy là điểm hỏng chung:** proxy chết thì mọi lượt chết. Proxy bind `127.0.0.1`, không expose qua Cloudflare Tunnel
  (khoá upstream và phiên OAuth nằm trong đó).
- **Một lỗi 402/429 làm proxy cho credential nghỉ** (request sau trả 503 ngay). Ở sản phẩm, 503 kích chuyển model ở app. Upstream
  dùng để đo mà chỉ có một key thì đặt `disable-cooling: true`, kẻo một lần lỗi làm hỏng cả loạt câu.
- **`max_tokens` và bật/tắt reasoning thành tham số đo:** không gửi `max_tokens` thì OpenRouter giữ chỗ credit theo max của
  model; một số model (vd Qwen3.7 Flash) mặc định reasoning. Cả hai phải chốt và ghi lại cùng cấu hình **trước** gold.
- **Nguồn pool có thể mất bất kỳ lúc nào** (bị khoá, bạn rút tài khoản): chỉ ảnh hưởng alias dự phòng. Câu hỏi của người
  dùng có thể tới tài khoản của bạn bè và các nhà cung cấp tương ứng ⇒ trang giới thiệu liệt kê đủ nhà cung cấp (ADR-0022).
  Token OAuth của bạn bè nằm trên máy chủ dự án (`oauth.auth-dir`), không vào repo. Nguồn OAuth và key free **không** dùng
  cho số đo.
- Trace vẫn ghi model thật đã trả lời (ADR-0022). Lượt do model dự phòng trả lời nằm ngoài phạm vi số đã báo cáo.

## Addendum 21/10/2026 — `max_tokens` và reasoning

- **`max_tokens` theo vai** (`answer/llm.py`, `MAX_TOKENS`): analyzer **2048**, generator **4096**. Đây là trần an toàn, không
  phải độ dài câu trả lời (prompt lo việc đó). Gemini tính **cả token thinking** vào trần, chạm trần thì cắt/rỗng mà vẫn tính
  tiền ⇒ đặt rộng. `usage.finish_reason` ghi vào trace (`length` = chạm trần). Chỉnh về ~2 × p95 `completion_tokens` sau khi
  có trace thật trên Arch.
- **Reasoning:** chủ dự án chọn tắt, nhưng Gemini 3.x **không tắt được**, và Gemini 3.8 Flash không hỗ trợ `minimal` (docs
  Gemini API qua ctx7, 21/10/2026) ⇒ giữ `thinkingLevel: "low"` ở alias `gemini-3.8-flash-low` (mức thấp nhất). Model chính
  vẫn là `gemini-3.8-flash-low` (chủ dự án chốt 21/10).
- **Addendum 21/10/2026 (gỡ LiteLLM):** app gọi proxy bằng `httpx`, không còn litellm (addendum ADR-0007, ticket P4-18). Câu
  "litellm đọc `OPENAI_BASE_URL`/`OPENAI_API_KEY`" ở trên nay là `answer/llm.py` đọc hai biến đó.
- **Addendum 29/10/2026 (bỏ CLIProxyAPI):** chủ dự án chốt bỏ hẳn proxy; app gọi thẳng OpenRouter, ghim provider chỉ còn ở
  lượt đo. Xem ADR-0028 — phần pool nguồn và alias `openai/<alias>` ở trên không còn hiệu lực.
