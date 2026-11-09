# HANDOFF — 09/11/2026 (khuya) — báo cáo PDF xong; video là đường găng

Phiên trước: `git show b451f9e:HANDOFF.md`. Đọc `AGENTS.md` trước, rồi `docs/reports/AGENTS.md` (đặc tả báo cáo +
video) và `docs/reports/DESIGN.md` (video). Máy: **Arch (Omarchy)** ⇒ chạy được workload nặng.

## 0. Trạng thái git

`main` = `origin/main` = **`d0fb5ce`**; working tree **sạch**, **không** có commit nào chưa push, không có tệp `??`.

Từ mốc HANDOFF trước (`b451f9e`, 09/11 01:41) tới nay: **12 commit** — phần lớn việc ghi ở HANDOFF cũ §2 đã xong.
`d0fb5ce` mang message `update` (không theo Conventional Commits); **không** sửa lịch sử, chỉ ghi để biết.

## 1. Đã xong kể từ `b451f9e`

| việc | kết quả | commit / nguồn |
|---|---|---|
| Đo quy mô lỗi phạm vi analyzer (ticket 19) | 256 lượt, 0 lỗi, **$0,0775** (trần $0,30) | `d9f24d7`, `9481ada`; `p4-answer-product/issues/19-…md` |
| Sửa `turn._co_dia_chi` nhận mức `van_ban` + `provision_khong_co` | cứu **8 → 11/256**; chặn thật **21 → 18/256** | `4b2d27f`, `76e01cf` (addendum ADR-0004), `c44e240` (đo lại $0) |
| Q3: bỏ miễn `khong_ro`, `pb03/pb08/pb23` → `tat_ca` | đối chứng xấu **2/6 → 0/6** kích; A2 **30/30** đúng id, dev 0 đi tắt | `19735f9`, `bf25822`, `8e6455c` |
| **Ngưỡng chốt vào default của code** | `intent=1.01` (Q1 tắt) · `match=0.9` (**Q2 bật**) · `injection=0.7` · `match_floor=0.6` | `d0fb5ce`; `src/traffic_law_chatbot/answer/jev.py:105-109`; ADR-0030 §Hệ quả |
| Báo cáo 10/11 (K0-2…K0-4) | `main.tex` + `main.pdf` **6 trang** (Arial nhúng), 3 hình HTML+SVG (Arial), `nguon-so.md` 81 dòng | `d0fb5ce`; `docs/reports/tien-do-10-11/` |
| Đặc tả hình trong `docs/reports/AGENTS.md` §4 | bảng còn **3** hình: H1, H2 (`h2-pipeline-rag`, gộp H2+H3 cũ), H3 (`h3-tien-do`, tiến độ) | `d0fb5ce`; `AGENTS.md:112-114` |

Kiểm lúc viết tệp này (09/11 23:15): `pdfinfo` = **6 trang**; `main.tex` **không** chứa `ADR`/`PLAN`/ticket/`path:line`;
`uv run pytest tests/test_jev_gate.py tests/test_answer_turn.py` → **59 passed**; `--collect-only` → **1073 test**.

## 2. Việc tiếp, theo thứ tự

1. **VIDEO 5–6 phút (K0-5) — đường găng, hạn 10/11.** Chưa có thư mục `video-tien-do-10-11/`.
   Bê cấu trúc từ `slide-video/` (composition `Report` 1280×720, `src/Root.tsx`, `scripts/tts.py`) — **đọc, không
   sửa** thư mục đó. Theo `DESIGN.md` (83 dòng) + `AGENTS.md` §5: chữ trên cảnh **≤ 12 từ**, cảnh **≤ 40 s**,
   cỡ chữ ≥ 64/40/28 px, không quay giao diện, có cảnh đính chính P3-18 ≤ 25 s.
2. **Chốt 3 hay 4 hình (chặn lời bình video).** `docs/reports/AGENTS.md` đang tự mâu thuẫn: tiêu đề `AGENTS.md:86`
   "**Bốn** hình", checklist `AGENTS.md:198` đòi "đủ **4 hình** H1–H4", `AGENTS.md:63` ghi "4 hình PNG", nhưng bảng
   `AGENTS.md:112-114` chỉ còn **3** và báo cáo dùng đúng 3 (`main.tex:56,70,251`). §3 `AGENTS.md:68-71` vẫn chia
   trang 3 = H2+H3 và trang 5 = H4; §5 `AGENTS.md:129-130` cũng gọi H2/H3/H4 theo cách cũ. Chọn (a) sửa đặc tả
   xuống 3 hình + sửa §3/§5, hoặc (b) dựng thêm hình tiến độ thứ tư.
3. **Sửa số lệch trong `docs/reports/AGENTS.md`**: `AGENTS.md:129` "1.068 test" vs `AGENTS.md:162` "1.073 test"
   (đúng: 1.073); `AGENTS.md:71,130` "71/82 đầu việc" (hiện **72/83**: 69 `done` + 3 `wontfix`, 11 mở).
4. **Soát 11 vé mở** (7 `ready-for-agent` + 4 `ready-for-human`). Bốn vé có `Status` lệch thực tế:
   - `p4-answer-product/13-…`: ghi "chờ ngưỡng Q4" — Q4 chốt **0,7** từ 07/11 ⇒ hết blocker.
   - `p4-answer-product/19-…`: Status "đăng ký trước, **chưa chạy**" — việc A đã chạy và `_co_dia_chi` đã sửa.
   - `p7-crossref-augment/03-…`: ghi "chưa commit" — đã có `06fd8c3`, `0689170`.
   - `p4-answer-product/15-…`: checklist còn `- [ ]` nhưng hàng RJ đã đo ở K2 ($0,7012).
5. **Lỗi phạm vi analyzer, phần còn lại**: **18/256 (7,0 %)** vẫn bị cổng analyzer (`turn.py:302-310`) chặn trước
   truy hồi, độc lập ngưỡng Jev; **14/18 không có tiền ngữ** (dị tật của `devset-v1-llm`, câu do LLM viết lại), 4 ca
   chỉ nêu Điều/Khoản. Muốn đóng hẳn phải **đổi câu hỏi định nghĩa** của analyzer sang "câu này có nằm trong 50 văn
   bản của corpus không" + đăng ký lượt đo mới (ticket 19, mục "Khuyến nghị").
6. **Chương RQ1/RQ2/RQ4** sau freeze 20/11 — `TODO.md` Khối 4.

## 3. Số chốt (dùng lại, đừng đo lại)

| số | giá trị | nguồn |
|---|---|---|
| dev 255 `b2s1s3a` → `rjs3a` | R@10 **0,7020 → 0,7314** (p=0,016); MRR 0,4385 → 0,4562 (**p=0,064 — trong nhiễu**) | `docs/adr/0030-…md:21-41` |
| gold 95 `b2s1s3a` → `rjs3a` | R@10 **0,8000 → 0,8825** (p=0,000); MRR 0,3797 → **0,4630** (p=0,000); hạ cấp 0/95 | cùng tệp |
| giá bước xếp lại | 759 ms p50 · 1 139 ms p95 · **$0,337–0,374 / 1.000 câu** (rerank cục bộ R1: 11 147 ms) | cùng tệp |
| ngưỡng cổng | Q1 **1,01** (tắt) · Q2 **0,90** (bật) · Q4 **0,7** · sàn khớp 0,6 | `src/traffic_law_chatbot/answer/jev.py:105-109`; ticket 14 |
| Q1 quét dev (chặn sớm) | 0,70 → **52/256** · 0,90 → **26/256** · 0,95 → **17/256** ⇒ không ngưỡng nào đạt | ticket 14, bảng "A1" |
| Q2 sau khi sửa Q3 | A2 **30/30** `di_tat` đúng `id`, 0 id sai; dev **0** lần `di_tat` | ticket 14, mục 09/11 |
| phạm vi analyzer | cứu **11/256**; chặn thật **18/256 = 7,0 %** (6 BXD/BYT + 12 luật GT, đều có gold trong corpus) | ticket 19, bảng trước/sau |
| corpus | 50 văn bản · 32.040 điều khoản · 4.947 quan hệ · 3.190 đoạn · mã `2026-10-08@bfc575b04422` | `docs/corpus/artifacts/*.jsonl` |
| sản phẩm | **1.073 test** · 55 tệp `.py` / **15.047** dòng | `uv run pytest --collect-only -q`; `find src -name '*.py' \| xargs cat \| wc -l` (09/11) |
| vé | **83** = 69 `done` + 3 `wontfix` (72 đóng) + 11 mở | `.scratch/*/issues/*.md` |
| dựng sẵn | **30/30** đã duyệt — **nội bộ**, không đưa vào báo cáo/video | `data/prebuilt/answers.jsonl` |

Chưa kiểm: font **Arial nhúng** của `main.pdf` (`pdffonts`), ngưỡng chữ ≥ 35 px trên 3 PNG,
số trong `nguon-so.md` khớp từng dòng `main.tex`.

## 4. Bẫy đã gặp

- **`1.0` không phải "tắt"**: `decide` so `>=` và **7/256** câu dev có `p` đúng 1,000 ⇒ tắt thật = **1.01**. Đã vào
  default của code và có test ghim để một lần đổi sang `>`/clamp không âm thầm bật lại Q1.
- **Q1 sai định nghĩa phạm vi, không phải chuyện chỉnh ngưỡng**: nhãn `ngoai_pham_vi` của Jev = "không phải luật giao
  thông", còn phạm vi sản phẩm = **50 văn bản** (có cả BXD/BYT) ⇒ câu bị chặn vẫn có gold trong corpus. **Đừng bật Q1**
  ở bất kỳ ngưỡng nào.
- **Miễn Q3 cho `khong_ro` là bẫy**: 2/6 câu đối chứng xấu (bỏ cụm chỉ loại xe) vẫn đi tắt sang bản dựng sẵn gắn **một**
  loại xe ⇒ khách đi ô tô nhận mức phạt xe máy. Giữ Q3 chặt, sửa nhãn dữ liệu thay vì nới quy tắc.
- **`AddressIndex` cố ý không sinh provision cho câu chỉ nêu số hiệu** ⇒ `turn._co_dia_chi` phải xét thêm mức `van_ban`
  và `provision_khong_co` (văn bản có trong corpus), vẫn chặn `ngoai_corpus`/`khong_phan_giai`.
- **Đổi mặc định Jev ⇒ test/script gọi API thật**: `tests/conftest.py` autouse đặt `JEV_ENABLED=false`;
  `scripts/eval_answer.py` ghim mẫu số về `b2s1s3a` khi không truyền `--variant`.
- **Thiếu khoá Jev**: `default_config()` rơi về `none_rerank`; lỗi *cấu hình* của bước RJ bị ném ra ngoài `try`
  (ADR-0026, để không hạ cấp âm thầm) nên không được chọn `jev` khi thiếu khoá.
- **`pkill -f 'uvicorn …'` tự giết shell của mình** (pattern khớp chính lệnh đang chạy). Dùng `pgrep` rồi `kill` theo PID.
- **Đọc trace thật** (không cần đọc `.env`): `docker exec vn-traffic-law-bot-postgres-1 sh -c 'psql -U "$POSTGRES_USER"
  -d "$POSTGRES_DB" …'` rồi soi `detail->'jev'->>'nhanh'`, `detail->>'chan_boi'`, `detail->>'variant'`.
- **Sửa `*.excalidraw` bằng python (json load/dump compact)** an toàn hơn sửa tay; renderer cần
  `uv run playwright install chromium` (đã cài 114 MB). Từ 10/11 hình báo cáo **không** còn dựng bằng Excalidraw:
  nguồn sống duy nhất là `hinh/nguon/ban-b/*.html` (SVG inline, Arial); `.excalidraw` bản 09/11 và 3 HTML bản 08/11
  đã xoá (lấy lại bằng `git show d0fb5ce:…`) — đừng đi tìm chúng trong thư mục `nguon/`.
- **`\setmainfont{Liberation Sans}` cũ ⇒ PDF chưa bao giờ nhúng Arial** (pdffonts ra LiberationSans). Nay
  `\setmainfont{Arial}` ⇒ pdffonts ra `ArialMT` / `Arial-BoldMT` / `Arial-ItalicMT`, vẫn 6 trang.
- **`AGENTS.md` §4 dùng canvas 1600 px, `DESIGN.md` §3 dùng 1280 px** — đừng so trực tiếp hai ngưỡng (`AGENTS.md:105-107`).
- **Tài liệu bàn giao có hạn dùng trong ngày**: bản 01:41 đã sai 12 commit sau đó ⇒ đọc `git log` trước khi tin HANDOFF.
- **Đừng tin số dòng/tệp chép tay trong `AGENTS.md`**: `AGENTS.md:162` ghi 14.979 dòng, đếm lại là **15.047** (`find src -name '*.py' | xargs cat | wc -l`); 55 tệp thì đúng.

## 5. Tệp quan trọng

- `docs/reports/AGENTS.md` — đặc tả báo cáo + video; **đang lệch số liệu**, xem §2 việc 2–3.
- `docs/reports/DESIGN.md` — thiết kế video (palette lam, cỡ chữ px, luật nội dung, QA).
- `docs/reports/tien-do-10-11/{main.tex, main.pdf, nguon-so.md}` + `hinh/*.png` + `hinh/nguon/ban-b/*.html`
  (thư mục `nguon/` chỉ còn `ban-b/`; nguồn Excalidraw/HTML bản cũ đã xoá 10/11)
  (3 tệp `.html` cùng thư mục là bản 08/11, **không** dùng lại).
- `slide-video/` — khuôn video (composition `Report`, `scripts/tts.py`); **không sửa**.
- `docs/adr/0030-jev-default-on-and-rerank-replacement.md` — Jev mặc định + số đo + ngưỡng chốt 09/11.
- `docs/adr/0004-…` + addendum `76e01cf` — mức phân giải văn bản của address index.
- `.scratch/p4-answer-product/issues/{14-jev-decision-gate,19-analyzer-scope-denominator}.md` — đăng ký trước + kết quả.
- `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` §"Đính chính 08/11/2026" — số RQ1 + lỗi R2.
- `artifacts/` (gitignored): `p6-jev-default/`, `p4-jev/q12-sweep.json`, `p4-jev/q3fix-sweep.json`,
  `p4-analyzer/scope.json`.

## 6. Vận hành

- API thật: `set -a; . ./.env; set +a; uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1
  --port 8765`; gọi `POST /api/chat` (SSE); tắt bằng `pgrep -f 'traffic_law_chatbot.api' | xargs -r kill`.
- Docker đang chạy: `vn-traffic-law-bot-postgres-1`, `vn-traffic-law-bot-qdrant-1`. **Không** `docker compose down -v`.
- LaTeX: `~/.local/bin/tectonic -X compile main.tex` (0.17.0); font `\setmainfont{Arial}`.
- Ảnh: `chromium --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=W,H --screenshot=…`;
  cắt `magick x.png -trim +repage -border 24`. Excalidraw: `cd ~/.agents/skills/excalidraw-diagram/references &&
  uv run python render_excalidraw.py <file> --scale 1`.
- Video: `npx remotion render <Composition> out/<ten>.mp4 --scale=1.5` (1920×1080 từ 1280×720).
- TTS: `~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py` (mẫu `slide-video/scripts/tts.py` — đọc, không sửa).
- `.env`: **không đọc**; cần env thì `set -a; . ./.env; set +a` trong subshell, không in giá trị.

## 7. Chi phí đo (ngày 09/11)

Việc A đo quy mô analyzer **$0,0775** (trần $0,30) · đối chứng xấu Q3 **$0,00025** · đo lại 6 câu **$0,00042** ·
lượt đo lại bằng JSON **$0** ⇒ **≈ $0,078**. Bảng ngưỡng Q1/Q2 (311 lượt, 08/11) đã tính riêng: $0,0114.

## 8. Skill nên gọi

| Việc | Skill |
|---|---|
| Giao việc / đọc report từ pane khác | `herdr-orch` |
| Chốt câu chữ, grill quyết định | `grilling`, `domain-modeling` |
| Viết/sửa test | `test-audit` |
| Review diff trước khi commit | `code-review`, `ponytail-review` |
| Vẽ sơ đồ | `excalidraw-diagram` |
| Dựng video | `.agents/skills/remotion-best-practices` (đọc, **không sửa**) |
| Chuyển phiên | `handoff` |

## 9. Quyết định đã chốt

| # | ngày | Quyết định | Nội dung |
|---|---|---|---|
| 1 | 08/11 | Jev mặc định **bật** | Bước xếp lại `rjs3a` + cổng đầu lượt (ADR-0030). Căn cứ: gold R@10 0,8825 vs 0,8000, p=0,000 |
| 2 | 08/11 | Cách nói: **thêm** bước xếp lại | Sản phẩm chưa từng chạy rerank; không nói "thay rerank" |
| 3 | 09/11 | **Q1 tắt, Q2 bật** | Q1 = 1,01 (mọi ngưỡng đều chặn câu thật); Q2 = 0,90 sau khi sửa Q3 (A2 30/30, dev 0) — ghi vào **default của code** |
| 4 | 09/11 | Q4 = **0,7** | Số đã công bố 07/11 (27/31 chặn đúng, 1 chặn nhầm `d6`, dev 0/256) |
| 5 | 09/11 | Sửa `_co_dia_chi` dù chỉ cứu ~1,2 % dev | Đó là hợp đồng ADR-0004; lỗi phạm vi thật nằm ở câu hỏi định nghĩa của analyzer |
| 6 | 09/11 | Báo cáo/video: **ngôn ngữ tự nhiên** | Không ADR/PLAN/ticket/`path:line` trong PDF và lời bình; nguồn số ở `nguon-so.md` |
| 7 | 09/11 | Hình: **ít chữ, chữ to** | ≤ 60 từ/hình, chữ ≥ 35 px/1600, caption một dòng, không footnote/ghi chú dưới hình |
| 8 | 09/11 | Video: chữ trên cảnh **≤ 12 từ** | cảnh ≤ 40 s, cỡ chữ ≥ 64/40/28 px, không quay giao diện |

## 10. Còn chờ chủ dự án

- **Chốt 3 hay 4 hình** (§2, việc 2) — chặn lời bình video.
- **Video**: dựng trong phiên kế tiếp hay lùi hạn 10/11.
- `P5-01` (nguồn LLM cho bản public + hạn mức demo) · dọn `reference/` (257 MB, 397 tệp đang được git track).
- (nhỏ) Có thêm câu "nón bảo hiểm" vào dev set hay không (`b2s3b` đo lại 07/11: no-op).
