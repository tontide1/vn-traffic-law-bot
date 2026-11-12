# HANDOFF — 12/11/2026 — báo cáo 6 trang đã chốt (3 hình, font có điều kiện); video là đường găng

Phiên trước: `git show c0f4ade:HANDOFF.md`. Đọc `AGENTS.md` trước, rồi `docs/reports/AGENTS.md` (đặc tả báo cáo +
video) và `docs/reports/DESIGN.md` (video). Máy: **Arch (Omarchy)** ⇒ chạy được workload nặng.

## 0. Trạng thái git

- `main` = `origin/main` = **`c0f4ade`** (10/11 13:43) — không có commit nào chưa push.
- Cây làm việc sạch, **trừ** `?? slide/DESIGN.md`: tệp chưa track, tạo 12/11 15:14, tiêu đề "Thiết kế slide"
  (khác `docs/reports/DESIGN.md` "Thiết kế video"); không thuộc commit nào ⇒ chủ dự án quyết giữ hay xoá.
- Từ mốc HANDOFF trước (`d0fb5ce`, 09/11 16:56) tới nay: **7 commit**, toàn bộ thuộc báo cáo 10/11.

## 1. Đã xong kể từ `d0fb5ce`

| việc | kết quả | commit |
|---|---|---|
| Chốt bộ hình **bản B** | 3 hình H1/H2/H3 dựng bằng HTML+SVG inline (Arial), xoá nguồn Excalidraw + 3 HTML bản 08/11 | `045eac7` |
| Viết lại 6 trang theo giọng chủ dự án | dạng gạch đầu dòng, bỏ ký hiệu nội bộ | `10fe068` |
| Cập nhật HANDOFF/TODO phiên 10/11 | — | `44e18c9` |
| Pin recipe `latexmk -xelatex` cho VS Code | `.vscode` | `309c880` |
| **Chốt 3 hình** + sửa số lệch trong `docs/reports/AGENTS.md` | `:77` "3 hình PNG", `:180` "1.073 test … 15.047 dòng", `:43,85,148` "72/83", `:220` checklist "Đủ **3 hình** H1–H3" | `8eadc47` |
| Vẽ lại H2, ghi đủ tên mô hình | `DeepSeek V4.1 Flash` | `481272f` |
| Tinh chỉnh nội dung 6 trang | cho bối cảnh gửi giảng viên | `c0f4ade` |

**Đã kiểm lại 12/11** (không chép từ tài liệu cũ): `pdfinfo` → **6 trang A4**; `pdffonts` → `LiberationSans{, -Bold,
-Italic}` nhúng; `fc-list | grep -i arial` → **0** (máy này không có Arial, nên `\IfFontExistsTF` chọn Liberation —
`main.tex:11`, đúng như `docs/reports/AGENTS.md` §3); PDF khớp `main.tex` mới nhất — `pdftotext` có `Giảng viên hướng
dẫn` + `1. Giới thiệu`, hai chuỗi chỉ xuất hiện từ `c0f4ade`;
`uv run --extra dev pytest --collect-only -q` → **1.073 test**; `find src -name '*.py'` → **55 tệp / 15.047 dòng**;
vé: **83 = 69 `done` + 3 `wontfix` + 11 mở** (7 `ready-for-agent`, 4 `ready-for-human`).

## 2. Việc tiếp, theo thứ tự

1. **VIDEO 5–6 phút (K0-5) — đường găng, hạn 10/11 ĐÃ TRƯỢT.** Chưa có thư mục `video-tien-do-10-11/`. Bê cấu trúc
   từ `slide-video/` (Remotion 4.0.541, `src/Root.tsx`, `src/Deck.tsx`, `scripts/tts.py`) — **đọc, không sửa** thư mục
   đó. Theo `docs/reports/DESIGN.md` + `AGENTS.md` §5: chữ trên cảnh **≤ 12 từ**, cảnh **≤ 40 s**, cỡ chữ ≥ 64/40/28 px,
   không quay giao diện, có cảnh đính chính P3-18 ≤ 25 s, mỗi cảnh tối đa 2 số.
2. **Sửa lỗi câu trong `main.tex`** (mới phát hiện 12/11, chưa ai sửa):
   - `main.tex:36-37` câu cụt: "Phạm vi là 50 văn bản … thư viện pháp luật. **quan trọng ngang phần trả lời.**"
     (mất chủ ngữ; chỗ này phải là ý "trích dẫn nguyên văn quan trọng ngang phần trả lời" — câu đã bị xoá đầu).
   - Lẫn tiếng Anh giữa câu: `benchmark`, `rag`, `user`, `feedback` ở §3 (Lớp 1) và §5; `main.tex` §3 còn câu
     "Dùng để tìm phân tích hệ thống".
   - §5 "Ba việc còn lại" nhưng liệt kê **4** gạch đầu dòng.
3. **Ba chương RQ1/RQ2/RQ4** (`TODO.md` Khối 4, khuôn `docs/research/chuong-rq3.md`) — chỉ dùng số đã có.
4. **Soát 11 vé mở.** Bốn vé có `Status` lệch thực tế: `p4-answer-product/13` (ghi "chờ ngưỡng Q4" — Q4 chốt 0,7 từ
   07/11), `p4-answer-product/19` (ghi "chưa chạy" — đã chạy + `_co_dia_chi` đã sửa), `p7-crossref-augment/03`
   (ghi "chưa commit" — có `06fd8c3`, `0689170`), `p4-answer-product/15` (checklist còn `- [ ]` nhưng hàng RJ đã đo ở K2).
5. **Lỗi phạm vi analyzer, phần còn lại**: **18/256 (7,0 %)** vẫn bị cổng analyzer (`answer/turn.py:300-311`) chặn
   trước truy hồi, độc lập ngưỡng Jev; **14/18 không có tiền ngữ** (dị tật `devset-v1-llm`), 4 ca chỉ nêu Điều/Khoản.
   Muốn đóng hẳn phải **đổi câu hỏi định nghĩa** của analyzer ("câu này có nằm trong 50 văn bản của corpus không") +
   đăng ký lượt đo mới (ticket 19, mục "Khuyến nghị").
6. **Chờ chủ dự án**: `P5-01` (nguồn LLM cho bản public + hạn mức demo), dọn `reference/` (257 MB, 397 tệp đang
   được git track), câu "nón bảo hiểm" vào dev set hay không (`b2s3b` đo lại 07/11: no-op).

## 3. Số chốt (dùng lại, đừng đo lại)

| số | giá trị | nguồn |
|---|---|---|
| dev 255 `b2s1s3a` → `rjs3a` | R@10 **0,7020 → 0,7314** (p=0,016); MRR 0,4385 → 0,4562 (**p=0,064 — trong nhiễu**) | `docs/adr/0030-…md:24-25` |
| gold 95 `b2s1s3a` → `rjs3a` | R@10 **0,8000 → 0,8825** (p=0,000); MRR 0,3797 → **0,4630** (p=0,000); hạ cấp 0/95 | `docs/adr/0030-…md:26-27,34` |
| giá bước xếp lại | 759 ms p50 · 1 139 ms p95 · **$0,337–0,374 / 1.000 câu** (rerank cục bộ R1: 11 147 ms) | `docs/adr/0030-…md:41` |
| ngưỡng cổng | Q1 **1,01** (tắt) · Q2 **0,90** (bật) · Q4 **0,7** · sàn khớp 0,6 | `src/traffic_law_chatbot/answer/jev.py:105-109` |
| Q1 quét dev (chặn sớm) | 0,70 → **52/256** · 0,90 → **26/256** · 0,95 → **17/256** ⇒ không ngưỡng nào đạt | ticket 14, bảng "A1" |
| Q2 sau khi sửa Q3 | A2 **30/30** `di_tat` đúng `id`, 0 id sai; dev **0** lần `di_tat` | ticket 14, mục 09/11 |
| phạm vi analyzer | cứu **11/256**; chặn thật **18/256 = 7,0 %** (6 BXD/BYT + 12 luật GT, đều có gold trong corpus) | ticket 19 |
| corpus | 50 văn bản · **32.040** điều khoản · **4.947** quan hệ · **3.190** đoạn (`wc -l` 12/11) · mã `2026-10-08@bfc575b04422` | `docs/corpus/artifacts/*.jsonl` |
| sản phẩm | **1.073 test** · 55 tệp `.py` / **15.047** dòng | `uv run --extra dev pytest --collect-only -q`; `find src` (12/11) |
| vé | **83** = 69 `done` + 3 `wontfix` (72 đóng, 86,7 %) + 11 mở | `.scratch/*/issues/*.md` |
| báo cáo | `main.pdf` **6 trang A4** · 3 hình H1–H3 · font nhúng = Liberation Sans (máy không có Arial) | `pdfinfo`, `pdffonts` (12/11) |
| dựng sẵn | **30/30** đã duyệt — **nội bộ**, không đưa vào báo cáo/video | `data/prebuilt/answers.jsonl` |

Chưa kiểm: ngưỡng chữ ≥ 35 px trên 3 PNG; số trong `nguon-so.md` khớp từng dòng `main.tex`; layout 6 trang có tràn
bảng/hình không (`pdftoppm` từng trang).

## 4. Bẫy đã gặp

- **`uv run pytest` KHÔNG chạy được** trên cây này: `pytest` nằm trong `optional-dependencies.dev` (`pyproject.toml:16-20`)
  ⇒ phải `uv run --extra dev pytest …`. Lỗi điển hình: `Failed to spawn: pytest`.
- **Tài liệu bàn giao tự lạc hậu**: HANDOFF 09/11 khai HEAD = `d0fb5ce` khi đã có 7 commit mới, và khai "font Arial
  nhúng" trong khi `main.tex:11` đã chuyển sang font **có điều kiện**. Đọc `git log --oneline -10` trước khi tin §0/§3.
- **`pdfinfo` CreationDate không phải lần biên dịch thật**: PDF hiện tại ghi `10/11 11:58` trong khi `main.tex` được
  sửa lúc `13:43` cùng ngày, mà nội dung PDF lại có chuỗi của bản `13:43`. Muốn biết PDF cũ hay mới thì so **nội dung**
  (`pdftotext main.pdf - | grep '<chuỗi mới>'`), đừng so ngày.
- **`pdffonts` ra Liberation không phải lỗi**: `\IfFontExistsTF{Arial}{…}{Liberation Sans}`; máy Arch này không cài
  `ttf-ms-fonts` (`fc-list | grep -ci arial` = 0). Muốn ra ArialMT phải cài font, không phải sửa `.tex`.
- **`1.0` không phải "tắt"**: `decide` so `>=` và **7/256** câu dev có `p` đúng 1,000 ⇒ tắt thật = **1.01**. Đã vào
  default và có test ghim.
- **Q1 sai định nghĩa phạm vi, không phải chuyện chỉnh ngưỡng**: nhãn `ngoai_pham_vi` của Jev = "không phải luật giao
  thông", còn phạm vi sản phẩm = **50 văn bản** (có cả BXD/BYT) ⇒ câu bị chặn vẫn có gold trong corpus. **Đừng bật Q1**.
- **Miễn Q3 cho `khong_ro` là bẫy**: 2/6 câu đối chứng xấu vẫn đi tắt sang bản dựng sẵn gắn **một** loại xe ⇒ khách đi
  ô tô nhận mức phạt xe máy. Giữ Q3 chặt, sửa nhãn dữ liệu.
- **`AddressIndex` cố ý không sinh provision cho câu chỉ nêu số hiệu** ⇒ `turn._co_dia_chi` phải xét thêm mức `van_ban`
  và `provision_khong_co`, vẫn chặn `ngoai_corpus`/`khong_phan_giai`.
- **Đổi mặc định Jev ⇒ test/script gọi API thật**: `tests/conftest.py` autouse đặt `JEV_ENABLED=false`;
  `scripts/eval_answer.py` ghim mẫu số về `b2s1s3a` khi không truyền `--variant`.
- **Thiếu khoá Jev**: `default_config()` rơi về `none_rerank`; lỗi *cấu hình* của bước RJ bị ném ra ngoài `try`
  (ADR-0026) nên không được chọn `jev` khi thiếu khoá.
- **`pkill -f 'uvicorn …'` tự giết shell của mình** (pattern khớp chính lệnh đang chạy). Dùng `pgrep` rồi `kill` theo PID.
- **Đọc trace thật** (không cần đọc `.env`): `docker exec vn-traffic-law-bot-postgres-1 sh -c 'psql -U "$POSTGRES_USER"
  -d "$POSTGRES_DB" …'` rồi soi `detail->'jev'->>'nhanh'`, `detail->>'chan_boi'`, `detail->>'variant'`.
- **Hình báo cáo KHÔNG dùng Excalidraw nữa**: nguồn sống duy nhất là `hinh/nguon/ban-b/*.html` (SVG inline, Arial);
  `.excalidraw` và 3 HTML bản 08/11 đã xoá 10/11 — lấy lại bằng `git show d0fb5ce:…`, đừng đi tìm trong `nguon/`.
- **`AGENTS.md` §4 dùng canvas 1600 px, `DESIGN.md` §3 dùng 1280 px** — đừng so trực tiếp hai ngưỡng (`AGENTS.md:105-107`).
- **Đừng tin số dòng/tệp chép tay**: đếm lại bằng lệnh; đã có lần `AGENTS.md:162` ghi 14.979 dòng trong khi thật là 15.047.

## 5. Tệp quan trọng

- `docs/reports/AGENTS.md` — đặc tả báo cáo + video; số liệu **đã đồng bộ 12/11** (3 hình, 1.073 test, 72/83).
- `docs/reports/DESIGN.md` — thiết kế video (palette lam, cỡ chữ px, luật nội dung, QA).
- `docs/reports/tien-do-10-11/` — `main.tex` (nguồn sự thật), `main.pdf` (6 trang), `nguon-so.md` (81 dòng),
  `hinh/{h1-pipeline,h2-pipeline-rag,h3-tien-do}.png` + `hinh/nguon/ban-b/*.html`.
- `slide-video/` — khuôn video (Remotion 4.0.541, `Deck.tsx`, `scripts/tts.py`); **không sửa**.
- `docs/adr/0030-jev-default-on-and-rerank-replacement.md` — Jev mặc định + số đo + ngưỡng chốt.
- `docs/research/chuong-rq3.md` — chương mẫu để viết RQ1/RQ2/RQ4 (Khối 4).
- `.scratch/p4-answer-product/issues/{14-jev-decision-gate,19-analyzer-scope-denominator}.md` — đăng ký trước + kết quả.
- `artifacts/` (gitignored): `p6-jev-default/`, `p4-jev/{q12,q3fix}-sweep.json`, `p4-analyzer/scope.json`.

## 6. Vận hành

- Test: `uv run --extra dev pytest tests/<file>` (bắt buộc `--extra dev`, xem §4). Lint: `uv run --extra dev ruff check`.
- API thật: `set -a; . ./.env; set +a; uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1
  --port 8765`; gọi `POST /api/chat` (SSE); tắt bằng `pgrep -f 'traffic_law_chatbot.api' | xargs -r kill`.
- Docker đang chạy: `vn-traffic-law-bot-postgres-1`, `vn-traffic-law-bot-qdrant-1`. **Không** `docker compose down -v`.
- LaTeX: `~/.local/bin/tectonic -X compile main.tex` (0.17.0); font `\IfFontExistsTF{Arial}{…}{Liberation Sans}`.
- Ảnh: `chromium --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=W,H --screenshot=…`;
  cắt `magick x.png -trim +repage -border 24`.
- Video: `npx remotion render <Composition> out/<ten>.mp4 --scale=1.5` (1920×1080 từ 1280×720).
- TTS: `~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py` (mẫu `slide-video/scripts/tts.py` — đọc, không sửa).
- `.env`: **không đọc**; cần env thì `set -a; . ./.env; set +a` trong subshell, không in giá trị.

## 7. Chi phí đo (ngày 09/11, chưa phát sinh mới)

Việc A đo quy mô analyzer **$0,0775** (trần $0,30) · đối chứng xấu Q3 **$0,00025** · đo lại 6 câu **$0,00042** ·
lượt đo lại bằng JSON **$0** ⇒ **≈ $0,078**. Bảng ngưỡng Q1/Q2 (311 lượt, 08/11) tính riêng: $0,0114.

## 8. Skill nên gọi

| Việc | Skill |
|---|---|
| Giao việc / đọc report từ pane khác | `herdr-orch` |
| Chốt câu chữ, grill quyết định | `grilling`, `domain-modeling` |
| Viết/sửa test | `test-audit` |
| Review diff trước khi commit | `code-review`, `ponytail-review` |
| Dựng video | `.agents/skills/remotion-best-practices` (đọc, **không sửa**) |
| Chuyển phiên | `handoff` |

## 9. Quyết định đã chốt

| # | ngày | Quyết định | Nội dung |
|---|---|---|---|
| 1 | 08/11 | Jev mặc định **bật** | Bước xếp lại `rjs3a` + cổng đầu lượt (ADR-0030). Căn cứ: gold R@10 0,8825 vs 0,8000, p=0,000 |
| 2 | 08/11 | Cách nói: **thêm** bước xếp lại | Sản phẩm chưa từng chạy rerank; không nói "thay rerank" |
| 3 | 09/11 | **Q1 tắt, Q2 bật** | Q1 = 1,01; Q2 = 0,90 sau khi sửa Q3 (A2 30/30, dev 0) — ghi vào **default của code** |
| 4 | 09/11 | Q4 = **0,7** | 27/31 chặn đúng, 1 chặn nhầm `d6`, dev 0/256 |
| 5 | 09/11 | Sửa `_co_dia_chi` dù chỉ cứu ~1,2 % dev | Đó là hợp đồng ADR-0004; lỗi phạm vi thật nằm ở câu hỏi định nghĩa của analyzer |
| 6 | 09/11 | Báo cáo/video: **ngôn ngữ tự nhiên** | Không ADR/PLAN/ticket/`path:line` trong PDF và lời bình; nguồn số ở `nguon-so.md` |
| 7 | 09/11 | Hình: **ít chữ, chữ to** | ≤ 60 từ/hình, chữ ≥ 35 px/1600, caption một dòng, không footnote/ghi chú dưới hình |
| 8 | 09/11 | Video: chữ trên cảnh **≤ 12 từ** | cảnh ≤ 40 s, cỡ chữ ≥ 64/40/28 px, không quay giao diện |
| 9 | 10/11 | **Chốt 3 hình** (H1–H3), không dựng H4 | Đặc tả `docs/reports/AGENTS.md` sửa theo (§4 "Ba hình"); báo cáo dùng đúng 3 hình (`main.tex:54,70,248`) |

## 10. Còn chờ chủ dự án

- **Video**: dựng ngay phiên này hay đổi hạn (hạn cũ 10/11 đã trượt; freeze 20/11 còn 8 ngày) — chặn K0-5.
- **`slide/DESIGN.md`** chưa track: giữ (đưa vào commit) hay xoá.
- `P5-01` (nguồn LLM cho bản public + hạn mức demo) · dọn `reference/` (257 MB, 397 tệp đang được git track).
- (nhỏ) Có thêm câu "nón bảo hiểm" vào dev set hay không (`b2s3b` đo lại 07/11: no-op).
