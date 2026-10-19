# HANDOFF — 19/10/2026 (Arch → Ubuntu → Arch)

Phiên trên máy Arch (omp), cập nhật cùng ngày trên Ubuntu (§0, §0b). Phiên kế tiếp chạy trên **Arch**: đọc §0b trước.
Đọc `git status` trước khi làm gì; đừng commit thay chủ dự án.

## 0b. Chiều 19/10 (Ubuntu) → việc cần làm khi sang Arch

**Trạng thái `main` (đã push):** frontend có câu riêng cho `refusal.reason="injection"`; mẫu proxy thêm alias
`gemini-3.8-flash-low` và sửa mô tả nhãn log; ADR-0027 ranh giới (3) sửa theo nhãn thật.

**Đã kiểm trên Ubuntu (chỉ truy hồi BM25 `b0`, không dense — Ubuntu không có Qdrant/embedding):**

| Model qua proxy | Nguồn | Một lượt `answer_turn` | Ghi chú |
|---|---|---|---|
| `xing4.0-29b-a4b` | OpenRouter `:free` | 160 s | chỉ để test |
| `gemini-3.5-flash-lite` | key AI Studio | 2,4 s | `cost=None` (Gemini không trả `usage.cost`) ⇒ trace `cost_unknown` |
| `gemini-3.8-flash-high` | OAuth Antigravity | 14,5 s | `resp.model=gemini-3.8-flash-n` |
| `gemini-3.8-flash-low` | OAuth Antigravity | 6,1–7,5 s | alias tự đặt; log proxy xác nhận `thinkingLevel: low` |

Cả 4 `status=answer`, `errors=()`, analyzer `fallback_reason=None` (`json_schema` đi xuyên). Câu "vượt đèn đỏ xe máy" đều ra
"không tìm thấy căn cứ" vì BM25 `b0` không lấy Điều 7 168/2024 — lỗi truy hồi profile thử, **không** kết luận chất lượng.
Chủ dự án tạm chọn **`LLM_MODEL=openai/gemini-3.8-flash-low` để test** (không phải model đo).

**Phát hiện:**
- Antigravity cũng có `gemini-3.5-flash-lite` ⇒ trùng tên alias AI Studio, proxy gộp nguồn (4/4 lượt thử đi AI Studio nhờ
  `priority: 1`). Ổn cho alias dự phòng; nếu model này vào bộ đo RQ3 thì đổi alias (ADR-0027 ranh giới 1).
- Thinking mức low cho model OAuth: `oauth.model-alias` (`fork: true`) + `requests.payload.override` theo alias, đường dẫn
  **không** có tiền tố `request.` (có thì 400). Trace không ghi mức thinking (chỉ `gemini-3.8-flash-n`).
- Log proxy: nhóm `gemini` luôn `label=gemini-apikey` (không ghi `name`); `openai-compatibility` ghi `label=<name>`; OAuth ghi email.
- HTTP 422 → "mất kết nối" (HANDOFF §8 cũ): không sửa, UI không thể gây 422 (ticket 08 Comments).
- Postgres trên **Ubuntu** đã thông (`traffic-law-chatbot-postgres-1`, 32040 provision, `.env` có `POSTGRES_PASSWORD` khớp
  container; `tests/test_db_*` 11 passed). §1 là chuyện container **trên Arch** — vẫn phải gỡ ở đó.

**Khi sang Arch, theo thứ tự:**
1. **Dựng CLIProxyAPI trên Arch** — config và OAuth chỉ nằm trên máy Ubuntu (`~/cliproxyapi/config.yaml`,
   `~/.cli-proxy-api/`), không vào repo. Copy `cliproxy/config.example.yaml` ra ngoài repo, điền khoá, đăng nhập lại
   (`cli-proxy-api -antigravity-login`), bind `127.0.0.1`, `request-log: false`. Cập nhật `.env` trên Arch
   (`OPENAI_BASE_URL`, `OPENAI_API_KEY` = khoá **vào proxy**, `LLM_MODEL`, `LLM_FALLBACK_MODELS`).
2. **Gỡ chặn PG trên Arch (§1)** rồi chạy **full suite** + `ruff check .` cho tới khi xanh.
3. **Truy hồi đầy đủ** (Qdrant + embedding, profile `mac_dinh`) rồi chạy lại một lượt thử câu "vượt đèn đỏ xe máy" để thấy
   Điều 7 168/2024 trong bằng chứng ⇒ mở được ticket 06 dev (`--limit 5`), ticket 08 chạy thật (API + frontend), 13, 14.
4. **Kiểm fallback thật** (ô P5-01): model chính hỏng ⇒ vẫn có đáp án, `trace.model` = model dự phòng.
5. Chủ dự án vẫn còn chặn gold: bộ model RQ3 + `max_tokens`/reasoning (§5.1), 6 tệp prompt, credit OpenRouter.

**Còn treo trên máy Ubuntu (chủ dự án):** dòng 1216 `~/cliproxyapi/config.yaml` là dòng chú thích cũ mất `#`, chứa khoá
truy cập proxy thật (đã lộ trong output agent) ⇒ xoá dòng + rotate khoá; tắt `request-log`; bỏ rule tạm `max_tokens: 700`.

Mục tiêu phiên Arch: kiểm chứng trạng thái `main` sau loạt merge 06/13/14, và brainstorm kiến trúc nguồn LLM cho sản phẩm (§3–§5).

## 0. Cập nhật 19/10 (Ubuntu): mọi model đi qua CLIProxyAPI — thay §3.1–§3.3 và mục gateway ở §4/§7

**Chủ dự án chốt:** bỏ LiteLLM Gateway; **mọi model** (cả profile đo lẫn sản phẩm) đi qua CLIProxyAPI. Ghi ở **ADR-0027**,
kèm addendum 19/10 ở ADR-0007 và ADR-0022.
Chủ dự án cũng chốt **pool key free + CLI/OAuth của mình và bạn bè có đồng ý** (bỏ ràng buộc một tài khoản mỗi nhà cung cấp
của ADR-0022), chỉ sau alias dự phòng; alias đo không bao giờ pool. Ví dụ cấu hình ở `cliproxy/config.example.yaml`.

- **Code (commit `refactor(llm)` phiên này):** app gọi `openai/<alias>`, litellm đọc `OPENAI_BASE_URL`/`OPENAI_API_KEY`
  (khoá vào proxy). Đã xoá `prompts.provider_extra_body`, `LLM_PROVIDER_ORDER`, `LLM_ALLOW_FALLBACKS`, `LLM_API_BASE`,
  tham số `extra_body`. `llm._cost` đọc `usage.cost` trước (litellm không định giá được `openai/<alias>`).
  `.env.example` rút gọn; mẫu proxy ở `cliproxy/config.example.yaml`.
- **Ghim provider nằm ở proxy:** mỗi model đo một alias (trùng đoạn cuối slug ⇒ khớp tệp prompt riêng), một upstream,
  `requests.payload.override-raw` đặt `provider.order` + `provider.allow_fallbacks: false`. Sản phẩm dùng cùng alias làm model
  chính ⇒ đường chính = cấu hình đo. Profile đo = chạy harness (không fallback, không Jev), không cần cơ chế profile riêng.
- **Fallback giữa model khác nhau vẫn ở app** (`LLM_FALLBACK_MODELS`): CLIProxyAPI chỉ xoay credential của cùng model,
  không có policy đổi model. **Một alias = một model upstream**: lặp alias cho nhiều upstream thì proxy tự xoay/chuyển model
  ⇒ prompt và trace sai mà không báo.
- **Spike thật qua proxy (CLIProxyAPI 8.0.33, `~/cliproxyapi`, systemd user `cliproxyapi.service`):** body gửi OpenRouter có
  `provider` đúng (rule khớp cả alias lẫn tên upstream); `json_schema` đi xuyên (analyzer `fallback_reason=None`);
  `resp.model` = slug upstream thật; `usage.cost` có trong body và app giờ đọc được (`cost=0` với model free); độ trễ
  `qwen3.7-flash` 3,3 s gọi thẳng, analyzer free model 8,9–42 s.
- **Phát hiện:** (a) không gửi `max_tokens` ⇒ OpenRouter giữ chỗ credit theo max của model (65536) ⇒ 402 khi credit thấp
  (OpenRouter **chưa nạp credit**); (b) một 402/429 ⇒ proxy cho credential nghỉ, request sau 503 ngay ⇒ upstream đo một key
  đặt `disable-cooling: true`; (c) `qwen3.7-flash` mặc định reasoning (200/200 token ra là reasoning). `max_tokens` và bật/tắt
  reasoning là **tham số đo, chủ dự án chốt trước gold**.
- **Config proxy trên máy (ngoài repo, backup `config.yaml.bak-20261019`):** đã bind `127.0.0.1`, xoá khoá mẫu
  `your-api-key-3`, thêm alias `qwen3.7-flash` (ghim `alibaba`) và `xing4.0-29b-a4b` (free, chỉ để test, ghim `phala`).
  **Còn phải dọn:** tắt `request-log` (ghi cả prompt), bỏ rule tạm `payload.default max_tokens: 700`, rotate 2 khoá
  `access.api-keys` (đã lộ trong output lệnh của agent).
- **`.env` thật cần đổi:** thêm `OPENAI_BASE_URL`, `OPENAI_API_KEY`; `LLM_MODEL=openai/<alias>`. Để `openrouter/...` thì
  litellm gọi thẳng OpenRouter **không ghim provider**.
- Kiểm: `pytest` 10 tệp chạm đường LLM `168 passed`; `ruff check .` sạch. Full suite chưa chạy (Ubuntu).

## 1. Đã kiểm trong phiên (số thật)

| Lệnh | Kết quả |
|---|---|
| `uv run --extra dev pytest tests/test_jev_http.py tests/test_retriever.py tests/test_startup.py -q` | `100 passed in 18.71s` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run --extra dev pytest -q` (full) | `1 failed, 981 passed, 9 errors in 1027.58s` |

10 ca đỏ **đều không phải lỗi code**: `tests/test_db_app.py`, `tests/test_db_corpus.py` không nối được Postgres —
`FATAL: password authentication failed for user "traffic"`. Nguyên nhân (đã kiểm bằng `docker inspect`): container
`vn-traffic-law-bot-postgres-1` tạo 14/10 với `POSTGRES_USER=traffic-law-chatbot`, volume `vn-traffic-law-bot_pgdata` init theo
role đó (corpus còn nguyên: `select count(*) from provisions` → **32040**), còn `.env` khai user `traffic` ⇒ role `traffic`
không tồn tại. Sửa `.env` **không** đổi được volume đã init.

Hai cách gỡ, chờ chủ dự án chọn: (a) sửa `.env` khớp container — `docker inspect vn-traffic-law-bot-postgres-1 --format
'{{range .Config.Env}}{{println .}}{{end}}'`, giữ nguyên corpus + trace cũ; (b) `docker compose down -v && docker compose up -d`
rồi nạp lại corpus từ artifact — **xoá** dữ liệu PG hiện có.

## 2. Working tree của phiên Arch

Đã commit hết (`6d0f3d9`, `f603399`, `c322024`, `b2d7cd7`); phần LLM được thay tiếp ở `26cc461` và §0.

## 3. Quyết định brainstorm 18–19/10 (chưa thành ADR/ticket; mục 1–3 đã được §0 thay phần gateway)

1. **Hai profile tách bạch** — chủ dự án chốt hướng:
   - **Profile đo** (harness, gold, RQ1–RQ3): model đi **thẳng** OpenRouter, ghim provider (`LLM_PROVIDER_ORDER`), không
     gateway, Jev tắt, `LLM_FALLBACK_MODELS` **rỗng** mỗi lệnh đo.
   - **Profile sản phẩm/demo**: app → LiteLLM Gateway (1 virtual key) → các deployment, trong đó có CLIProxyAPI
     (wrap Gemini CLI / Codex / Claude Code / Antigravity / Kimi … bằng OAuth) như một upstream OpenAI-compatible.
   - Bằng chứng cho việc "đo không bị lẫn": `setup_llm_router` **chỉ** được gọi ở `api/app.py:73` (trong `create_app`),
     harness không cài Router fallback ⇒ đo hiện tại là single-model, đúng ADR-0022.
2. **Phạm vi gateway = sản phẩm, không phải tầng đo.** Đã thoả điều kiện dựng lại (a) của addendum ADR-0007 ("pool ≥ 2 key
   cùng provider"): CLI/OAuth + nhiều API key free là đúng ca đó. Cần một addendum mới thay phạm vi, kèm ràng buộc: một route
   = một model, tắt fallback ngầm của gateway, image ghim **digest** (không dùng `main-stable` — compose spike
   `litellm-gateway/docker-compose.quickstart.yml:14` đang dùng tag đó, và volume/container cũ `litellm-gateway-160019124_*`
   còn nằm trong máy), bind `127.0.0.1`, key thật chỉ trong env.
3. **"Xoay tua" phải tách hai thứ**:
   - *Trong cùng một model, nhiều account/key* → LiteLLM `simple-shuffle` với nhiều deployment cùng `model_name`, và
     CLIProxyAPI đã làm sẵn round-robin theo provider. **Đây mới là chỗ chữa 429 quota.**
   - *Giữa các model khác nhau* → chỉ là `fallbacks` (chỉ kích khi lỗi), **không** luân phiên đều; và phải để ở **app**
     (`LLM_FALLBACK_MODELS`), vì chỉ app đổi prompt theo model (`router.py:113-119`, ADR-0022). Gateway nhảy model mà không
     viết lại prompt = model dự phòng chạy prompt của model chính.
4. **Thứ tự nguồn (chủ dự án chốt):** OpenRouter (chính thức, ghim được, có `usage.cost`) → CLI/OAuth → key free. Hợp lý
   **vì** model chính chọn loại rẻ (§5) nên trần ngân sách không bị chạm; nếu sau này sản phẩm dùng model hạng Opus/GPT-5.6
   trên OpenRouter thì phải đảo 1↔2 (xem bảng giá §6).
5. **Chốt của chủ dự án:** chấp nhận rủi ro ToS của OAuth CLI và sẽ dùng nó như nguồn production; P5-01 là việc bắt buộc cho
   demo. Tôi đã nêu 1 lần và không tranh luận thêm: nguồn OAuth có thể bị thu hồi không báo trước ⇒ giữ một kênh trả phí làm
   chốt cuối, và trace phải ghi model/nguồn thật của từng lượt.

## 4. Lỗi/lỗ hổng phát hiện trong phiên (chưa sửa)

- ~~**`is_fallback_error` (`api/router.py:41-44`) thiếu 402/401/403.**~~ **Đã sửa 19/10 (Ubuntu):** `api/router.py` (monkeypatch
  `litellm.acompletion`) được thay bằng `answer/llm.py` (`complete`); fallback nhận 401/402/403, `LLM_API_BASE` chỉ áp
  cho model chính, `answer_turn(..., fallbacks=)` — harness để rỗng ⇒ single-model. Ghi chú gốc: Chỉ nhận 429/408/≥500. Theo bảng map của litellm trong
  `.venv`, OpenRouter hết credit (402) rơi vào nhánh mặc định ⇒ `APIError`, không khớp danh sách ⇒ lượt **gãy cứng**, không
  nhảy sang CLI/OAuth. Đây đúng là kịch bản "OpenRouter lỗi thì route qua CLI". Kiểm nhanh: đặt key OpenRouter sai và xem
  litellm ném loại nào, rồi nới danh sách + test từng mã.
- ~~Gateway~~ (bỏ, §0) — **Proxy restamp body `model`** (docs LiteLLM *Response Headers*): qua gateway, `resp.model` không còn là model thật ⇒ chọn
  prompt và trace sai. Phải đọc `x-litellm-model-group` / `x-litellm-model-id`.
- ~~Gateway~~ (bỏ, §0) — **Chi phí qua gateway**: SDK có đường lấy `x-litellm-response-cost` (`cost_calculator.py:1907-1921`, dùng ở `:1988`); với
  tên model lạ (group name) chưa chắc chạm tới đường đó ⇒ tiêu chí nghiệm thu: một lượt thật qua gateway phải có
  `trace.chi_phi.cost_unknown == false`, nếu không thì `budget.py` (trần `DAILY_BUDGET_USD`) bị vô hiệu.
- **Đã kiểm 19/10 (§0): cả (a)(b)(c) đạt, chi phí sau khi sửa `_cost`.** Ghi chú gốc — **Ba điều kiện phải kiểm bằng 1 lượt thật qua CLIProxyAPI** trước khi tin: (a) `response_format: json_schema` đi xuyên qua
  (analyzer ép schema ở `answer/analyzer.py:150-152`; bỏ rơi ⇒ mọi câu rơi `hoi_luat` + câu thô, harness dừng ở
  `--max-fallback-rate`); (b) model thật đọc được từ header; (c) chi phí như trên. Thêm: đo độ trễ 2 hop so với
  `REQUEST_TIMEOUT_SECONDS=60`.
- **`~deepseek/deepseek-v4-flash-latest` là alias trượt phiên bản** (dấu `~` + hậu tố `latest`, cùng loại bẫy với
  `jev-latest`): không ghim được provider/version ⇒ không dùng cho số phải trích dẫn. `deepseek-v4-flash-0731` (snapshot theo
  ngày) dùng được nhưng **cùng family** với `deepseek-v4.1-flash` ⇒ chỉ thêm 1 cặp prompt + thời gian gold, không thêm thông tin.
- **Model `:free` trên OpenRouter hiện chỉ 16 cái**, toàn loại nhỏ/preview, không có cái nào thuộc các family đang cân nhắc ⇒
  "ưu tiên model free" gần như không thực hiện được cho model dùng thật; free = chốt cuối của sản phẩm, không dùng cho đo.

## 5. Chờ chủ dự án quyết (đang CHẶN lượt gold)

1. **Bộ model cuối cùng của RQ3.** PLAN đang ghi 3 model: Gemini 3.5 Flash-Lite, Qwen3.7 Flash, DeepSeek V4.1 Flash; chủ dự án
   muốn ưu tiên rẻ (`qwen/qwen3.7-flash`, `deepseek/deepseek-v4.1-flash`, `xiaomi/mimo-v2.6-flash`, `qwen/qwen3.8-flash`,
   `qwen/qwen3.8-27b`). Đổi dòng thứ ba (Gemini đắt gấp ~10 lần) chỉ làm được **bây giờ**, vì ADR-0009 gold chạy **một lần**
   và ADR-0022 mỗi model cần một cặp prompt đóng băng hash **trước** gold. Khuyến nghị của phiên này: 3 model, bỏ các biến
   thể cùng family.
2. **Model chính của sản phẩm**: model rẻ (⇒ khớp model đã đo, hết divergence) hay model mạnh qua CLI/OAuth (⇒ phải đưa đúng
   model đó vào bộ đo, hoặc chấp nhận tuyên bố "sản phẩm khác cấu hình đo" trong báo cáo).
3. **Credential PG** (§1, máy Arch; Ubuntu đã gỡ — §0b) và các key trong `.env` (agent không đọc `.env`).

## 6. Số liệu brainstorm (đo 18–19/10/2026, để phiên sau không phải đo lại)

Giá OpenRouter `$/M token vào–ra`, và ước tính `$/lượt` với giả định **~6k vào + 800 ra** cho một lượt (analyzer + generator),
chưa đo thật:

| Model | $/M vào–ra | ~$/lượt | 150 lượt demo | 600 lượt gold (3 model × 100 câu × G0/G1) |
|---|---|---|---|---|
| `qwen/qwen3.7-flash` | 0,03 / 0,13 | 0,00028 | ~$0,04 | ~$0,17 |
| `deepseek/deepseek-v4.1-flash` | 0,04 / 0,144 | 0,00036 | ~$0,05 | ~$0,21 |
| `deepseek/deepseek-v4-flash-0731` | 0,005 / 0,45 | 0,00039 | ~$0,06 | ~$0,23 |
| `xiaomi/mimo-v2.6-flash` | 0,14 / 0,28 | 0,00106 | ~$0,16 | ~$0,64 |
| `qwen/qwen3.8-flash` | 0,15 / 0,47 | 0,0013 | ~$0,19 | ~$0,77 |
| `qwen/qwen3.8-27b` | 0,24 / 2,20 | 0,0032 | ~$0,48 | ~$1,9 |
| `google/gemini-3.5-flash-lite` | 0,3 / 2,5 | 0,0038 | ~$0,57 | ~$2,3 |
| *tham chiếu:* `anthropic/claude-opus-5.5` | 4 / 20 | 0,040 | ~$6 | ~$24 |

Provider để ghim (`/api/v1/models/<slug>/endpoints`, lấy `tag`; chạy lại trước mỗi đợt đo vì đổi theo ngày):

| Model | Endpoint | Ghi chú |
|---|---|---|
| `google/gemini-3.5-flash-lite` | `google-vertex/global` (8 endpoint) | base slug `google-vertex` khớp mọi region nhưng không tự chọn tier `/flex` |
| `qwen/qwen3.7-flash` | `alibaba` (2 endpoint) | cả hai có `response_format` |
| `deepseek/deepseek-v4.1-flash` | `deepinfra/fp8` (34 endpoint, có fp4/fp8/mxfp4) | **phải** chọn quant, mặc định OpenRouter cân tải theo giá sẽ đổi quant giữa các lượt |
| `xiaomi/mimo-v2.6-flash` | `darkbloom/fp4`, `gmicloud/bf16` … (8) | có endpoint `bf16` (không lượng tử hoá) |
| `qwen/qwen3.8-27b` | 20 endpoint | `tenstorrent/fp4` **không** hỗ trợ `response_format` |

Lệnh lấy slug: `curl -s https://openrouter.ai/api/v1/models/<author>/<slug>/endpoints | python3 -c "import json,sys;[print(e['tag'],e['quantization'],e['pricing']['prompt'],'response_format' in (e.get('supported_parameters') or [])) for e in json.load(sys.stdin)['data']['endpoints']]"`

Một biến `LLM_PROVIDER_ORDER` áp cho **mọi** model trong một lệnh chạy ⇒ đo 3 model phải là **3 lệnh riêng**, mỗi lệnh một
giá trị ghim (harness hiện chưa có bảng `model → provider order`).

## 7. Việc tiếp theo theo thứ tự

0. **Thứ tự mới cho phiên Arch ở §0b** (dựng proxy → PG → truy hồi đầy đủ → fallback); danh sách dưới giữ để tham chiếu.
1. Gỡ chặn PG (§1) rồi chạy lại full suite + ruff cho tới khi xanh — trước mọi việc khác.
2. Chủ dự án chốt bộ model (§5.1) + chủ dự án/agent soạn và đóng băng **6 tệp prompt** theo model (ADR-0022).
3. **Ticket 06 dev thật**: `uv run python scripts/eval_answer.py --gold docs/gold/devset-v1.jsonl --model <m> --limit 5` rồi cả
   dev; kiểm **từng hàng số** trước khi báo (MEMORY.md). **Gold chỉ chạy một lần khi kiến trúc sư cho phép.**
4. **Ticket 08 chạy thật**: `uvicorn --factory traffic_law_chatbot.api:create_app` + `cd frontend && npm run dev`; kiểm luồng
   chính, banner, câu gợi ý "cà vẹt xe đi Campuchia"; tick ô "Chạy thật" kèm ảnh.
5. **Ticket 14 với key thật**: đo độ trễ TypeSafe so với timeout 1 s; chọn ngưỡng Q1/Q2/Q4/sàn trên dev; sinh 30 câu dựng sẵn
   (`scripts/gen_prebuilt.py`) → chủ dự án duyệt.
6. **Ticket 13 model thật**: bảng tỷ lệ chặn (đo lớp 2) + chấm tay nhóm (g). **Ticket 15** (biến thể RJ, RQ2).
7. **P5-01** (hạn mức demo, 0 code) — chủ dự án chốt là việc bắt buộc cho demo.
8. ~~Gateway~~ (bỏ, §0; ADR-0027). Còn: ticket P5 đưa CLIProxyAPI vào
   compose (ghim digest, bind `127.0.0.1`); chốt `max_tokens` + reasoning trước gold; dọn config proxy (§0).

## 8. Còn mở (nhỏ)

- ~~Frontend: HTTP 422 hiện như "mất kết nối"; `refusal.reason="injection"` rơi vào câu "ngoài phạm vi"~~ (19/10: injection có
  câu riêng; 422 không xảy ra từ UI, xem ticket 08 Comments).
- Embedding chưa ghim revision (`embed_index.EMBED_MODEL`); harness in `revision=?`.
- `ask_jev` tạo `httpx.AsyncClient` mỗi lượt (`ponytail:`).
- Ticket chưa làm: 09, 10, 11 (giới hạn thời gian thì làm sau), 15. P5 mới có ticket 01.
- Dọn được: `.worktrees/p4-{06,07,08,13,14,14b,16,429}`; container/volume cũ `litellm-gateway-160019124_*` (12 ngày).
- Việc chủ dự án: xem PLAN.md mục "Việc của chủ dự án" (rotate key Stitch, S3b "nón bảo hiểm", purge `reference/`, …).

## 9. Quy ước phiên sau

- `.env` **không đọc** (AGENTS.md); muốn truyền biến thì `set -a; . ./.env; set +a` không in giá trị.
- Không tự ý commit/merge thay chủ dự án; `main` hiện sạch nhưng working tree thì không.
- Mọi khẳng định về code/test phải có lệnh đã chạy trong phiên; số liệu brainstorm ở §6 ghi rõ ngày đo.
- Handoff này xoá sau khi đã tiếp nhận xong (AGENTS.md).
