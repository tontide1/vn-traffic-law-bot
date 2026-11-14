# HANDOFF — 13/11/2026 — 4 RQ đã đủ số; video + 3 chương hoãn tới sau MVP; deck đã dọn cho buổi 14/11

Phiên trước: `git show 00b8fb6:HANDOFF.md`. Đọc `AGENTS.md` trước, rồi `slide/DESIGN.md` (deck) và
`docs/reports/AGENTS.md` (báo cáo + video). Máy hiện tại: **Arch (Omarchy)** ⇒ chạy được workload nặng.

## 0. Trạng thái git

- `main` = `origin/main` sau phiên 13/11 (commit cuối là tài liệu này). Deck đổi ở `bc464a9` (restyle) và `8decf07`
  (mốc 14/11 + đổi tên thư mục); gom `slide/` ở `084eb84`. Cây làm việc sạch, không còn commit chờ push.
- **Đổi máy — hai thứ không đi theo git:**
  - `artifacts/` (JSON thô của mọi lượt đo) **bị gitignore** (`.gitignore:22`) ⇒ máy mới **không tái lập** được số
    RQ1/RQ2/RQ3, chỉ đọc được số chép trong ticket/ADR. Muốn đo lại phải chạy Qdrant + dense thật.
  - `slide/tien-do-14-11/{deck.pptx,deck.pdf,render/}` gitignored ⇒ dựng lại: `npm ci && node build.js`, rồi
    `render.sh` (§6). Không có `node_modules` trong repo.

## 1. Đã xong phiên này

| việc | kết quả | commit |
|---|---|---|
| Đồng bộ tài liệu với code sau p4-20 | PLAN P3/P4/P7 + 3 ràng buộc P6 viết lại; TODO line-ref; `docs/reports/AGENTS.md` 1.075 test; `nguon-so.md` tách bản nộp/hiện tại | `3eff42b` |
| Deck: ít chữ, chữ to, thuật ngữ ML/IR giữ tiếng Anh | 32 / 18–20 / 13 pt, bảng 18, KPI 44–54, ≤ 4 bullet; rerank/embedding/chunk/gold set/dev set/Recall@10/MRR… | `bc464a9` |
| Deck: mốc **14/11** + đổi tên thư mục | `slide/tien-do-10-11/` → `slide/tien-do-14-11/`, `package name`, README, DESIGN §3, TODO K0-8 | `8decf07` |
| Gom deck vào `slide/` | `slide/{DESIGN.md,README.md,deck-html/,tien-do-14-11/}`; `slide/DESIGN.md` đã track | `084eb84` |
| Kiểm 4 RQ + 7 vé mở (2 scout + tự kiểm) | cả 4 RQ đạt định nghĩa "có số + bảng"; chi tiết §2, §3 | — (không sửa code) |
| Đóng `p4/17` theo chuẩn "gold trong top-10 + trích đúng"; mở `p3/19` | đo lại trên biến thể ship `rjs3a`: tầng `S1/*` 4/12 hạng 1, R@10 1,0000, MRR 0,5250; việc bỏ chèn đầu hoãn sau freeze (`PLAN.md` "Để sau v1", ADR-0020 addendum 13/11) | chưa commit |

## 2. Việc tiếp, theo thứ tự

**Chủ dự án chốt 13/11: MVP hoàn chỉnh trước, video + 3 chương RQ sau.** Hai việc đó **không còn là đường găng**; nội
dung giữ nguyên trong `TODO.md` (K0-5, Khối 4) và `docs/reports/DESIGN.md`, chỉ đổi thứ tự.

1. **Buổi 14/11**: dựng lại deck trên máy mới (`§6`), xem **toàn bộ 14 ảnh** trước khi in. Wire lại 3 hình nếu
   `render-hinh.sh` chạy trên máy khác (cần `chromium`, `magick`).
2. **Đường găng mới — đưa sản phẩm tới MVP** (mốc feature: freeze 20/11, không mở lại việc đã cắt):
   a. **`p5/01`** — **xong 14/11/2026**, chủ dự án duyệt < $0,3: B1 chốt model, B2 fallback GLM thật, B3 150 lượt (150 HTTP 200, 145 answer + 5 refusal lớp 1, không 429/budget, $0,098988, p50 7.505 / p95 17.754 ms); egress máy thứ 2 chưa đo, giữ `GUEST_HOURLY_LIMIT=200`. Số ở `.scratch/p5-deploy/issues/01-…md`.
   b. **`p4/13` lớp 4 (Jev)** — `scripts/redteam_real.py` với `JEV_ENABLED=1`, có `--max-usd`, ~$0,1; chặn 1 hàng của
      bảng 8 nhóm (`p6/09:33`).
   c. **Đóng `p6/01`** (5 phút, agent): 5/5 ô `[x]`, nhánh `p6-01-span-aware` **đã xoá**, code ở `main` (`1bd0910`);
      chỉ sửa `Status:` ở `01-…md:49` và bỏ câu "Còn lại của ticket 01" ở `PLAN.md:54`.
   d. **Nợ tài liệu** (`§4.2`) — sửa sau khi chủ dự án duyệt vì đụng ADR/PLAN đã đăng ký.
   e. **Trước khi public repo**: xoá `reference/` (257 MB, 397 tệp đang track) — chủ dự án.
3. **Hoãn tới khi xong MVP** (chủ dự án chốt 13/11): **K0-5 video 5–6 phút** (vẫn chưa có thư mục, hạn 10/11 đã trượt)
   và **3 chương RQ1/RQ2/RQ4** (`TODO.md` Khối 4). Mở lại ngay khi danh sách ở mục 2 xong; khi viết vẫn chỉ dùng số đã
   có, RQ2 phải nói 3 lỗ hổng số (`§3`) và **Q2 đã bật 0,90**, RQ3 nói rõ metric chính là macro 28 câu.
4. **Chờ chủ dự án quyết** (`§10`): số cho `p5/01`, câu "nón bảo hiểm", prebuilt vs dev set cho câu "xe máy vượt đèn
   đỏ". (`p4/17` đã chốt 13/11 — chuẩn top-10 + trích đúng; thứ tự khối cấu trúc thành vé `p3/19`, sau freeze.)

## 3. Số chốt (đã kiểm 13/11, đừng đo lại)

| số | giá trị | nguồn |
|---|---|---|
| RQ1 gold 95 | `b2` .7000/.5362 · `b2s1` .8053/.6587 · `b2s1s3a` .8000/.3797 (R@10/MRR) | `.scratch/p3-retrieval-seam/issues/18-…md:117-128` |
| RQ1 dev 255 | `b2` R@5 .3725 · `b2s1` .6373 (bảng dev đầy đủ **chỉ ở** `artifacts/p3-ablation/bang.md`, gitignored) | `artifacts/p3-ablation/norerank-*.json` |
| RQ2 mặc định `rjs3a` | gold R@10 **.8825** so .8000, MRR **.4630** so .3797 (p=0,000); dev .7314 so .7020 (p=0,016); 759 ms, $0,337/1.000 câu | `docs/adr/0030-…md:22-41` |
| RQ2 hàng RJ (rc10/20/20c/35) | R@10 .4765/.5353/.5471/.5373 · $0,19–0,61/1.000 câu · đo ở `JEV_TIMEOUT_SECONDS=2` | `.scratch/p6-measurement/issues/07-…md:225-232` |
| RQ2 rc20e (trần **3 s**, = sản phẩm) | R@5 .5039 · R@10 **.5353** · MRR .4626 · degraded 0 — **chưa vào bảng RQ2** | `artifacts/p6-rj/b2rj-rc20e.json` |
| RQ3 micro (PDF đã nộp) | số đúng .610 → .583, p=0,132; số ngoài chunk .025 → **.000** | `.scratch/p4-answer-product/gold-100/RESULTS.md:26-36` |
| RQ3 macro (metric chính từ 02/11) | 28 câu có số: .637 → .663, **+2,6 điểm, p=0,169** | `RESULTS.md:198-201`, chương `chuong-rq3.md:130-131` |
| RQ4 dev 255 | A0 .4667 · A1 .5216 (+.0549) · A2 .4608 · A3 **.6216 (+.1549 [+.1039;+.2118])** · A3b .6059; equal-token Δ−.0039 p=.906; `money_kept` A2 603/607 | `p6-measurement/issues/04-…md:262-286` |
| RQ4 gold 95 | A3 .7632 **+.0632 [−.0246;+.1421] p=.158**; equal-token +.0018 p=.930; cắt theo tầng: chỉ mô tả | `05-…md:85-152` |
| ngưỡng cổng | Q1 **1,01** (tắt) · Q2 **0,90** · Q4 **0,7** · sàn khớp **0,6** | `src/traffic_law_chatbot/answer/jev.py:105-109` |
| corpus | 50 văn bản · 32.040 provision · 4.947 quan hệ · 3.190 chunk · mã `2026-10-08@bfc575b04422` | `docs/corpus/artifacts/*.jsonl` |
| sản phẩm | **1.075 test** · 55 tệp `.py` / 15.047 dòng | `uv run --extra dev pytest --collect-only -q`; `find src` |
| vé | **85** = 75 `done` + 3 `wontfix` (78 đóng) + **7 mở** (6 agent, 1 human) | `.scratch/*/issues/*.md` |
| báo cáo đã nộp | `docs/reports/tien-do-10-11/báo-cáo-đồ-án-chatbot-luật-2026-11-10.pdf`: **6 trang A4**, LiberationSans* nhúng; `main.pdf` **không còn** (đã đổi tên) | `pdfinfo`, `pdffonts` |

## 4. Chẩn đoán + bẫy

### 4.1 Vì sao câu nêu địa chỉ đầy đủ chỉ được **hạng 3** (`p4/17`)

- `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc` **không có chunk** (chỉ 755/5.948 node `Điểm` có chunk; `Khoản 7` có 1 chunk).
- `AddressIndex.emit()` **đã** thêm cả Khoản và Điều (`retrieval/address_lookup.py:437-455`) ⇒ S1 **có** đưa chunk
  `Khoản 7` lên đầu.
- Nhưng thứ tự bước của `b2s1s3a` là `… → s1 → s3a` (`retriever.py:1454-1456`), và `promote_structural` **luôn chèn
  vào đầu** danh sách (`retriever.py:283-286`) ⇒ S3a chèn cặp (`238/2026:Điều19.Khoản14`, `168/2024:Điều48.Khoản1.Điểma`)
  **lên trên** chunk S1 vừa đặt. Hạng 1 hiện tại là chỉ dẫn "Bỏ cụm từ …" (9 chunk loại này trong corpus).
- Hướng sửa (chưa làm, phải đăng ký + đo lại dev/gold vì **đổi số RQ1**): chèn theo thứ tự bước thay vì luôn chèn đầu.
- Vế "giấy phép liên vận": không phải lỗi S1 — provision `58/VBHN-BXD#p1:Điều59.Khoản7.Điểmc` có text đúng
  ("01 ngày làm việc") nhưng `status = bi_sua_doi` ⇒ S3a gắn ghi chú + cổng trả lời từ chối. Thuộc S3a/hiệu lực, để sau.

### 4.2 Nợ tài liệu đã kiểm (chưa sửa)

1. `docs/adr/0020-…md:12` ghi `b2s1 .6378 vs b2 .2677` (số trước khi sửa bộ chấm) — thật: `.6373` / `.3725`.
2. `docs/adr/0026-…md:31-33` nói bản tự host mặc định `b2s1s3a` không rerank — nay là `rjs3a` (`retriever.py:1483`).
3. `PLAN.md:10,19` đăng ký trục RQ2 là lưới pool 20/50/100 — trục thật là `--rerank-candidates` 10/20/35.
4. `PLAN.md:38`: "9 ticket" (P6 có **10**) và "01/02/03/06 xong" (vé 01 vẫn mở).
5. `PLAN.md:54`: "còn lại ticket 01: bất biến A0 + chạy dev" — đã xong 04/11.
6. `TODO.md` bảng RQ4 trỏ số **dev** vào `05-…md:85-125` (vùng gold); dev ở `04-…md:262-266`.
7. `p4-answer-product/issues/15-…md:44-48` nói "addendum ADR-0020 không cần nữa" nhưng ADR-0020 **đã có** addendum 08/11.

### 4.3 Bẫy cũ vẫn đúng

- `uv run pytest` **không chạy** — phải `uv run --extra dev pytest …` (pytest ở `optional-dependencies.dev`).
- `ruff check` có **1 lỗi có sẵn** `E501` ở `slide-video/scripts/tts.py:1` (không sửa — thư mục khuôn).
- `JEV_TIMEOUT_SECONDS` mặc định **3 s**, nhưng bảng RQ2 đo ở **2 s** ⇒ trích thẳng bảng cũ là trích cấu hình khác sản phẩm.
- `GUEST_HOURLY_LIMIT` mặc định **20**, tính thuần theo IP ⇒ demo 150 lượt trong phòng chung wifi sẽ 429 từ lượt 21.
- Đọc trace thật không cần `.env`: `docker exec <pg> sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" …'`, soi
  `detail->'model'->>'generator'`, `detail->>'chan_boi'`, `detail->>'variant'`.
- Nhánh `p6-01-span-aware` đã xoá; code ở `main` — đừng đi tìm nhánh.

## 5. Tệp quan trọng

- `slide/DESIGN.md` — đặc tả deck (palette, cỡ chữ 32/18–20/13, luật thuật ngữ ML/IR).
- `slide/tien-do-14-11/` — `build.js` (nguồn deck), `assets/` + `render-hinh.sh` (3 hình, đổi màu + đổi chữ trên bản sao).
- `docs/reports/tien-do-10-11/` — `main.tex` (nguồn báo cáo), `nguon-so.md` (81 dòng), PDF đã nộp.
- `docs/adr/0030-…` (Jev mặc định), `0031-…` (phạm vi analyzer = corpus).
- `.scratch/p3-retrieval-seam/issues/18-…` (RQ1), `p6-measurement/issues/{04,05,07,09}-…` (RQ4, RQ2, 8 nhóm),
  `p4-answer-product/gold-100/RESULTS.md` (RQ3).
- `docs/research/chuong-rq3.md` — khuôn viết 3 chương RQ1/RQ2/RQ4 (hoãn tới sau MVP, §2.3).

## 6. Vận hành

```bash
uv run --extra dev pytest tests/<file>          # lint: uv run --extra dev ruff check
cd slide/tien-do-14-11 && npm ci && node build.js   # -> deck.pptx
bash /home/tontide1/coding/presentation-intern/.claude/skills/slide-deck/scripts/render.sh "$PWD/deck.pptx"
python3 /home/tontide1/coding/presentation-intern/.claude/skills/slide-deck/scripts/check-pptx.py deck.pptx
```
- API: `set -a; . ./.env; set +a; uv run uvicorn --factory traffic_law_chatbot.api:create_app --host 127.0.0.1 --port 8765`;
  gọi `POST /api/chat` (SSE); tắt `pgrep -f traffic_law_chatbot.api | xargs -r kill`.
- Docker đang chạy: `vn-traffic-law-bot-postgres-1`, `vn-traffic-law-bot-qdrant-1`. **Không** `docker compose down -v`.
- LaTeX: `~/.local/bin/tectonic -X compile main.tex`.
- TTS: `~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py` (mẫu `slide-video/scripts/tts.py` — đọc, không sửa).

## 7. Chi phí đo (tích luỹ)

P6-07 hàng RJ **$0,7012** · analyzer scope $0,0775 + $0,0723 · gold RQ3 **≈$0,1336** · red-team $0,029 · Jev thử 16 lượt
$0,0084 ⇒ **≈$1,02**. Chưa gồm: diễn tập demo `p5/01` (~$0,3) và lớp 4 red-team (~$0,1).

## 8. Skill nên gọi

`herdr-orch` (giao việc giữa pane) · `grilling`/`domain-modeling` (chốt câu chữ, ADR) · `test-audit` (viết test) ·
`code-review` (trước commit) · `slide-deck` + `pptx` (sửa deck, QA ảnh) · `remotion-best-practices` (video) ·
`handoff` (chuyển phiên).

## 9. Quyết định đã chốt

| # | ngày | Quyết định |
|---|---|---|
| 1 | 08/11 | Jev bật **mặc định** (`rjs3a` + cổng), ADR-0030 |
| 2 | 09/11 | **Q1 tắt (1,01) / Q2 bật (0,90) / Q4 = 0,7** — vào default code |
| 3 | 09/11 | Báo cáo/video: ngôn ngữ tự nhiên; **deck**: thuật ngữ ML/IR **giữ tiếng Anh** (13/11) |
| 4 | 10/11 | Chốt **3 hình** H1–H3, không dựng H4 |
| 5 | 11/11 | Phạm vi analyzer = **corpus 50 văn bản** (ADR-0031); tiêu chí đạt chốt hậu nghiệm |
| 6 | 13/11 | Deck: ít chữ, chữ to (32/18–20/13), ≤ 4 bullet; mốc **14/11**; thư mục `slide/tien-do-14-11/` |
| 7 | 13/11 | **MVP hoàn chỉnh trước; video K0-5 + 3 chương RQ1/RQ2/RQ4 hoãn tới sau MVP** — điều kiện mở lại = danh sách ở §2.2 |

## 10. Còn chờ chủ dự án

- ~~**`p4/17`** chuẩn đạt của ô cuối~~ — **chốt 13/11**: chuẩn đạt = "gold trong top-10 + trích đúng" (tầng `S1/*`
  gold: R@10 1,0000 ở cả ba biến thể, 4/12 câu hạng 1 trên `rjs3a` = `b2s1s3a`); điều kiện "bằng chứng đầu" thành vé
  `.scratch/p3-retrieval-seam/issues/19-…` (sau freeze, kèm `config_hash` mới + `code_rev` + test đỏ trước). Còn chờ:
  câu 21–22 `devset-v1-colloquial.jsonl` (viết lại hay để).
- **`p5/01`** (chặn cổng P5): đo 10 lượt/model → chốt `LLM_MODEL` + `LLM_FALLBACK_MODELS` (≥1 provider khác) →
  `curl ifconfig.me` từ 2 máy → đặt `GUEST_HOURLY_LIMIT` (150 lượt ⇒ 200) và `DAILY_BUDGET_USD` (≈ 150 × $/lượt × 2–3) →
  kiểm fallback bằng slug sai → diễn tập 150 lượt. Tổng < $0,3.
- **Prebuilt vs dev set**: câu "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?" đang là **câu dev** (gold
  `168/2024/NĐ-CP:Điều7.Khoản7.Điểmc`, `devset-v1-bo-sung.jsonl`) — không được vừa đo vừa làm câu dựng sẵn (ADR-0009).
- Câu **"nón bảo hiểm"** vào dev set hay không (`b2s3b` đo lại 07/11: no-op).
- Xoá `reference/` (257 MB, 397 tệp đang track) trước khi public repo.
- ~~**K0-5 video** và hạn nộp~~ — **hoãn 13/11** tới khi xong MVP (§2.3); hạn nộp cuối do chủ dự án chốt.
