# HANDOFF — 09/11/2026 (khuya) — Jev bật mặc định; báo cáo 10/11 là đường găng

Phiên trước: `git show f75d30d:HANDOFF.md`. Đọc `AGENTS.md` trước, rồi `docs/reports/AGENTS.md` (đặc tả báo cáo +
video, đã chuẩn hoá lại phiên này). Máy: **Arch (Omarchy)** ⇒ chạy được workload nặng.

## 0. Trạng thái git

`main` = **`f75d30d`**, `origin/main` = **`d26eac1`** ⇒ **3 commit chưa push** (`f75d30d`, `e5a797b`, `13d3ea6`).

Working tree: **21 `M` + 10 `D` + 28 `??`**. Trong đó **của phiên này** (chưa commit, chờ chủ dự án):

- `M`: `src/traffic_law_chatbot/{answer/jev.py,answer/turn.py,api/config.py,retrieval/retriever.py}`,
  `scripts/eval_answer.py`, `tests/{test_jev_gate.py,test_retriever.py}`, `.env.example`,
  `docs/adr/0020-…md`, `.scratch/p4-answer-product/issues/14-jev-decision-gate.md`.
- `??`: `docs/adr/0030-jev-default-on-and-rerank-replacement.md`, `tests/conftest.py`, `scripts/jev_q12_threshold.py`,
  `tests/fixtures/p4-jev/a3-xa-giao-ngoai-pham-vi.jsonl`, `docs/reports/{AGENTS.md,DESIGN.md}`,
  `docs/reports/tien-do-10-11/hinh/nguon/{kien-truc.excalidraw,kien-truc.png}`.
- 72 tệp còn lại (`D`, `M docs/adr/0026-…md` do phiên trước sửa đường dẫn, `docs/reports/weekly-2026-10-10/`, `slide-video/`, `.agents/skills/remotion-*`, `img/`,
  `skills-lock.json`, `M HANDOFF.md` cũ…) **không phải của phiên này** — không revert, không stage hộ.

## 1. Phiên này đã làm gì

1. **Đo và bật Jev mặc định** (ADR-0030, số do agent `pi/deepseek-v4.1-flash` chạy):
   - Thêm biến thể **`rjs3a`** = `bm25 → dense → rrf → rerank(Jev) → s1 → s3a` (đúng thứ tự `r1s3a`) + profile `jev`.
   - Dev 255: R@10 **0,7020 → 0,7314** (+0,0294, p=0,016); MRR 0,4385 → 0,4562 (**p=0,064, trong nhiễu**).
   - Gold 95: R@10 **0,8000 → 0,8825** (+0,0825, **p=0,000**), MRR **0,3797 → 0,4630** (+0,0833, p=0,000), hạ cấp **0/95**.
   - Giá: **$0,374/1.000 câu** (dev) · bước xếp lại p50 **759 ms** (rerank cục bộ R1: 11 147 ms).
   - Đổi mặc định ở 4 chỗ: `retriever.DEFAULT_VARIANT`, `turn.default_config`, `api/config.RETRIEVAL_PROFILE`,
     `jev.from_env` (JEV_ENABLED mặc định **bật**). Kèm fallback: **thiếu khoá ⇒ rơi về `none_rerank`**.
2. **Đo ngưỡng Q1/Q2 trên dev** (agent thứ hai, $0,0115, 314 lượt): **không ngưỡng nào đạt** ⇒ **giữ tắt**.
   - Q1 chặn nhầm: 0,70 → 52/256 · 0,90 → 26/256 · 0,95 → **17/256**.
   - **Nguyên nhân gốc, không phải ngưỡng**: 17/17 câu bị chặn đều có gold **trong corpus** — nhãn
     `ngoai_pham_vi` của Jev là "không phải luật giao thông", còn phạm vi sản phẩm là **50 văn bản** (có cả BXD/BYT).
   - Q2: `di_tat` đúng id **26/30 = 87 %** (< 90 % đã đăng ký), **0 id sai**, 4 ca hỏng vì **Q3**
     (`pb03`,`pb08`,`pb23` đoán `khong_ro`; `pb18` "xe đạp điện" → `xe đạp`). Trên dev **0 lần** đi tắt.
3. **Phát hiện `1.0` không phải tắt**: `decide()` so `>=`, 7 câu dev có p đúng 1,000 vẫn bị chặn ⇒ tắt thật = **1.01**.
4. **Chạy thật end-to-end 2 lượt** (`uvicorn --factory … --port 8765`, PG + Qdrant thật, $0,0004):
   - Trace 198 (câu luật trong corpus): Jev `pipeline` / `q2_khong_khop`, `nguong.intent=1.01`, **`variant=rjs3a`** ⇒ bật
     rerank và tắt Q1 **đúng như thiết kế**. Nhưng status vẫn `refusal` — **do analyzer** (`intent=ngoai_pham_vi`,
     `chan_boi` trống), tức **lỗi có sẵn**: tầng LLM phân loại ý định cũng hiểu phạm vi = luật GT.
   - Trace 199 ("Chào bạn…"): `xa_giao`, Jev `pipeline` ⇒ đúng.
   - Manh mối: `14/2025/TT-BXD` **có** trong corpus, `relations.jsonl` có `consolidate` 27/VBHN-BXD → 14/2025/TT-BXD,
     nhưng bộ parse địa chỉ **không** nhận chuỗi `"Thông tư 14/2025/TT-BXD (VBHN 27/VBHN-BXD, 12/06/2026)"` ⇒ ADR-0004
     không cứu. **Chưa xác nhận nguyên nhân** (ngoặc đơn? khác số hiệu bản gốc/hợp nhất?).
5. **Chuẩn hoá lại đặc tả báo cáo/video** (`docs/reports/AGENTS.md`, 206 dòng) + viết lại `DESIGN.md` bằng tiếng Việt
   (83 dòng). Điểm mới có ngưỡng đo được: hình **≤ 60 từ**, chữ **≥ 35 px** trên canvas 1600 (vì H2/H3 dùng lại trong
   video, co ×0,8 ⇒ 28 px), **không footnote / không ghi chú dưới hình**, video **≤ 12 từ/cảnh**, bảng quy đổi
   "từ trong mã → câu cho giảng viên", checklist §9 có mục kiểm cỡ chữ + ≤ 40 s/cảnh.
6. **Vẽ hình kiến trúc** để đối chiếu với code: `hinh/nguon/kien-truc.excalidraw` + `.png` (76 phần tử, Jev nét liền
   "đang bật", 4 lớp, 2 ngưỡng chặn, hộp bằng chứng ghi đường đi mặc định). Đã cài `playwright install chromium`
   (114 MB) cho renderer của skill.
7. **Xoá 3 hình cũ** trong `docs/reports/tien-do-10-11/hinh/` theo lệnh chủ dự án (`h1-pipeline.png`,
   `h2-luong-tra-loi.png`, `h3-tien-do.png`). `hinh/` hiện **trống**, chỉ còn `hinh/nguon/` (3 HTML cũ **không dùng lại**).

## 2. Việc tiếp, theo thứ tự

1. **BÁO CÁO 6 TRANG — hạn 10/11/2026 (đường găng).** Chưa có `main.tex`, chưa có `nguon-so.md`, chưa có hình nào.
   - Dựng **H1–H4** đúng ngưỡng mới (`AGENTS.md` §4); dùng `kien-truc.excalidraw` làm nguồn ý cho H2/H3 rồi **thu gọn**
     (bản excalidraw ≈ 120 từ, vượt ngưỡng 60 — không bê nguyên).
   - `main.tex`: 6 trang theo tỉ lệ §3; **RQ2 giờ có 2 hàng** (mốc `b2s1s3a` và mặc định mới `rjs3a`) và câu chữ phải là
     "Jev **đang bật**", không còn "đã tích hợp — mặc định tắt".
   - `nguon-so.md`: mỗi số một dòng `giá trị — path:line` (bảng §6 đã có hàng mới trỏ `docs/adr/0030-…md:29-52`).
2. **VIDEO 5–6 phút**: dựng `video-tien-do-10-11/` (Remotion, cấu trúc bê từ `slide-video/`, **không sửa** thư mục đó),
   theo `DESIGN.md` + 5 mục ở `AGENTS.md` §5.
3. **Sửa phạm vi analyzer** (lỗi §1.4) — chọn 1 trong 3: (a) đo quy mô trước (~256 lượt analyzer ≈ **$0,05**);
   (b) sửa parser địa chỉ để nhận `14/2025/TT-BXD` + dạng `(VBHN …)` (fix hẹp, ADR-0004 tự cứu); (c) chấp nhận phạm vi
   hẹp và loại câu BXD/BYT khỏi dev/gold — **không làm được sau khi đã công bố số RQ**.
4. **Q2**: sửa Q3 (4 ca) rồi **đăng ký tiêu chí mới** ("0 id sai + 0 lần kích trên dev") — không nới tiêu chí 90 % cũ.
5. **Chương RQ1/RQ2/RQ4** — sau freeze 20/11 (`TODO.md` Khối 4). RQ2 phải nói thêm việc bật Jev mặc định.

## 3. Bẫy đã gặp / đã kiểm trong phiên này

- **`1.0` không tắt được nhánh nào** vì `decide()` so `>=`. Tắt thật = **1.01**. Đã kiểm bằng `decide()` thuần:
  p=1,0 + ngưỡng 1,0 ⇒ `chan_som`; + 1,01 ⇒ `pipeline`.
- **Đổi mặc định sản phẩm ⇒ mọi lượt chết nếu thiếu khoá Jev**: lỗi *cấu hình* của bước RJ bị ném ra ngoài `try`
  (ADR-0026, để không hạ cấp âm thầm) ⇒ `default_config()` phải rơi về `none_rerank` khi không có khoá. Test SSE
  (`test_sse_di_tat_evidence…`) đỏ vì đúng lý do này, không phải test sai.
- **`scripts/eval_answer.py` lấy `turn.default_config()` khi không truyền `--variant`** ⇒ đổi mặc định sản phẩm là
  **đổi mẫu số lượt đo**. Đã ghim mặc định của harness về `b2s1s3a`.
- **Test có thể gọi API thật** sau khi mặc định bật: thêm `tests/conftest.py` autouse đặt `JEV_ENABLED=false`.
- **Jev "ngoài phạm vi" ≠ biên corpus** (corpus có văn bản Xây dựng/Y tế) ⇒ đừng bật Q1 ở bất kỳ ngưỡng nào.
- **`pkill -f 'uvicorn …'` tự giết shell của mình** (pattern khớp chính lệnh đang chạy). Dùng `pgrep` rồi `kill` theo PID.
- **Đọc trace thật**: `docker exec vn-traffic-law-bot-postgres-1 sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" …'`
  rồi soi `detail->'jev'->>'nhanh'`, `detail->>'chan_boi'`, `detail->>'variant'` — không cần đọc `.env`.
- **Sửa `*.excalidraw` bằng python (json load/dump compact)** an toàn hơn sửa tay; renderer cần
  `uv run playwright install chromium` (đã cài).
- **`AGENTS.md` §4 dùng canvas 1600 px, `DESIGN.md` §3 dùng 1280 px** — đừng so trực tiếp hai ngưỡng; lý do đã ghi ở
  `AGENTS.md:105-107`.

## 4. Tệp quan trọng

- `docs/reports/AGENTS.md` — **đặc tả báo cáo + video đã chuẩn hoá** (giọng văn, bảng quy đổi từ mã → câu cho giảng
  viên, ngưỡng hình/video, checklist §9). Đọc trước khi viết một dòng nào.
- `docs/reports/DESIGN.md` — thiết kế video (palette lam, cỡ chữ px, luật nội dung, QA).
- `docs/adr/0030-jev-default-on-and-rerank-replacement.md` — quyết định bật Jev + số đo + hệ quả; addendum ở ADR-0020.
- `.scratch/p4-answer-product/issues/14-jev-decision-gate.md` — đăng ký trước + kết quả Q4 (07/11) và Q1/Q2 (08–09/11);
  mục cuối "SA kiểm lại: Q1 sai định nghĩa phạm vi".
- `docs/reports/tien-do-10-11/hinh/nguon/kien-truc.excalidraw` — hình kiến trúc để đối chiếu code.
- `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` §"Đính chính 08/11/2026" — số RQ1 + lỗi R2.
- `docs/corpus/artifacts/*.jsonl` — 50 / 32.040 / 4.947 / 3.190; `docs/gold/devset-v1*.jsonl` — dev 255 + gold 100.
- `artifacts/` gitignored: raw của lượt này ở `artifacts/p6-jev-default/`, `artifacts/p4-jev/q12-sweep.json`.

## 5. Vận hành

- API thật: `set -a; . ./.env; set +a; uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1
  --port 8765`; gọi `POST /api/chat` (SSE), tắt bằng `pgrep -f 'traffic_law_chatbot.api' | xargs -r kill`.
- Docker đang chạy: `vn-traffic-law-bot-postgres-1`, `vn-traffic-law-bot-qdrant-1`. **Không** `docker compose down -v`.
- LaTeX: `~/.local/bin/tectonic -X compile main.tex` (0.17.0); font `\setmainfont{Arial}`.
- Ảnh: `chromium --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=W,H --screenshot=…`;
  cắt `magick x.png -trim +repage -border 24`.
- Render video: `npx remotion render <Composition> out/<ten>.mp4 --scale=1.5` (1920×1080 từ 1280×720).
- TTS: `~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py` (mẫu `slide-video/scripts/tts.py` — đọc, không sửa).
- `.env`: **không đọc**; cần env thì `set -a; . ./.env; set +a` trong subshell, không in giá trị.

## 6. Đội agent (Herdr)

`herdr agent list` là nguồn đúng. Phiên này dùng 2 delegate `pi/opencode-go/deepseek-v4.1-flash` (thinking max):
một đo dev+gold `rjs3a` ($0,128), một hiệu chỉnh Q1/Q2 ($0,0115). Tổng chi phiên ≈ **$0,14**.

## 7. Skill nên gọi

| Việc | Skill |
|---|---|
| Giao việc / đọc report từ pane khác | `herdr-orch` |
| Chốt câu chữ, grill quyết định | `grilling`, `domain-modeling` |
| Viết/sửa test | `test-audit` |
| Review diff trước khi commit | `code-review`, `ponytail-review` |
| Vẽ sơ đồ (đã dùng) | `excalidraw-diagram` |
| Dựng video | `.agents/skills/remotion-best-practices` (đọc, **không sửa**) |
| Chuyển phiên | `handoff` |

## 8. Quyết định đã chốt (09/11/2026, chủ dự án)

| # | Quyết định | Nội dung |
|---|---|---|
| 1 | Jev mặc định **bật** | Bước xếp lại mặc định `rjs3a` + cổng đầu lượt (ADR-0030). Căn cứ: gold R@10 0,8825 vs 0,8000, p=0,000 |
| 2 | **Sửa lại cách nói**: không phải "thay rerank" | Sản phẩm chưa từng chạy rerank; việc thật là **thêm** bước xếp lại |
| 3 | Q1/Q2 **giữ tắt** | Không ngưỡng nào đạt; tắt thật = **1.01**. Q1 sai định nghĩa phạm vi (17/17 gold trong corpus) |
| 4 | Q4 = **0.7** | Số đã công bố 07/11 (27/31 chặn đúng, 1 chặn nhầm `d6`, dev 0/256); 0,5 cho kết quả y hệt nhưng lệch sổ |
| 5 | Báo cáo/video: **ngôn ngữ tự nhiên** | Không ADR/PLAN/ticket/`path:line`; bảng quy đổi từ mã → câu cho giảng viên; nguồn số ở `nguon-so.md` |
| 6 | Hình: **ít chữ, chữ to, không ghi chú** | ≤ 60 từ/hình, chữ ≥ 35 px/1600, caption một dòng; **không** footnote/ghi chú dưới hình |
| 7 | Video: chữ trên cảnh **≤ 12 từ** | tiêu đề ≤ 6 từ, ≤ 2 số/cảnh trong lời bình, cảnh ≤ 40 s, cỡ chữ ≥ 64/40/28 px |
| 8 | 3 hình cũ | Đã xoá; `hinh/` trống, H1–H4 **chưa dựng** |

## 9. Còn chờ chủ dự án

- **Commit phiên này** (10 `M` + 7 `??`) — SA chốt `feat(jev): bật Jev mặc định + ADR-0030` và
  `docs(reports): chuẩn hoá đặc tả báo cáo/video`.
- **Push 3 commit** trên `main` (`f75d30d`, `e5a797b`, `13d3ea6`) — chỉ khi được bảo.
- **Sửa 3 chú thích trong `.env`** (giá trị đã đúng): `JEV_BASE_URL` trống = **OpenRouter**, không phải TypeSafe;
  khoá là **OpenRouter**; "ngưỡng TẠM" đã hết tạm (Q4 chốt 0,7; Q1/Q2 chốt tắt).
- **Chốt nội dung 6 trang** (thứ tự trang, bảng RQ1 cắt còn mấy hàng) trước khi viết `main.tex`.
- **Chọn hướng cho lỗi phạm vi analyzer** (§2.3 a/b/c).
- `P5-01` (nguồn LLM bản public + hạn mức demo) · dọn `reference/` 257 MB trước khi public.
