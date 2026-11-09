# TODO — đầu việc ngắn hạn (tới freeze 20/11/2026)

Danh sách **thứ tự thực hiện**. Nguồn chuẩn vẫn là `PLAN.md`, `docs/adr/` và ticket trong `.scratch/`: file này **không**
đổi phạm vi, không đổi đăng ký trước, không thay quyết định nào. Xong thì tick + ghi Commit/ngày (một dòng).

**Định nghĩa "xong RQ" (chốt 06/11): có số + bảng trong ticket.** Chương viết sau freeze (`PLAN.md:3`).

**Quy ước (từ `AGENTS.md` + `PLAN.md`):** đăng ký trước phải **commit trước** lượt đo; số chạy trên **Arch**; không chạy hai
job GPU cùng lúc; `.env` không đọc (dùng `set -a; . ./.env; set +a` rồi in masked); không sửa sau khi có số.

Trạng thái RQ (cập nhật 09/11/2026, khuya):

| RQ | Số đo | Chương | Thiếu |
|---|---|---|---|
| RQ1 cấu trúc | ✅ dev 255 + gold 95 (`.scratch/p3-retrieval-seam/issues/18-…md:111-135`) | ❌ | câu chữ S3b |
| RQ2 rerank | ✅ 4 cấu hình trên trục `--rerank-candidates` (`.scratch/p6-measurement/issues/07-…md:217-307`) **+ mặc định mới `rjs3a`** (`docs/adr/0030-…md:29-52`) | ❌ | chương; phải nói **Q2 đã bật 0,9** |
| RQ3 trích dẫn | ✅ | ✅ `docs/research/chuong-rq3.md` | — |
| RQ4 chunking | ✅ dev + gold + theo tầng (`.scratch/p6-measurement/issues/05-…md:85-125`) | ❌ | — |

**Sản phẩm đang chạy khác mốc đo:** bước xếp lại mặc định = **Jev `rjs3a`**; cổng Jev bật với **Q1 tắt (1,01), Q2 = 0,90,
Q4 = 0,7** (`src/traffic_law_chatbot/answer/jev.py:105-109`). Gold R@10 0,8000 → **0,8825**, MRR 0,3797 → **0,4630** (p=0,000). Chi tiết + hệ quả:
`HANDOFF.md` §1, §9.

---

## Khối 0 — Báo cáo 10/11 + video (ƯU TIÊN 1)

Đặc tả: `docs/reports/AGENTS.md` (§3 tỉ lệ 6 trang, §4 hình, §5 video, §6 nguồn số) + `docs/reports/DESIGN.md` (video).
Vị trí: `docs/reports/tien-do-10-11/`.

- [x] **K0-1** Chốt nội dung 6 trang — `main.tex` (thứ tự mục 1–5; bảng RQ1 **3 hàng** trên gold 95; bảng RQ2 4 hàng).
      **09/11, `d0fb5ce`** — chủ dự án soát lại thứ tự trang khi đọc PDF.
- [x] **K0-2** Dựng hình theo ngưỡng mới: H1 `h1-pipeline`, H2 `h2-pipeline-rag` (gộp H2+H3 cũ), H3 `h3-tien-do`;
      nguồn HTML+SVG ở `hinh/nguon/ban-b/` (Arial, canvas 1600). **10/11, chốt bản B, xoá bản A và C**
- [x] **K0-3** `main.tex` + `nguon-so.md` (81 dòng, mỗi số một dòng `giá trị — path:line`); RQ2 có hàng "Cấu hình đang
      dùng 0,7314"; không ADR/PLAN/ticket/`path:line` trong PDF (đã grep). **09/11, `d0fb5ce`**
- [x] **K0-4** `tectonic -X compile main.tex`; `pdfinfo` = **6 trang**. **09/11, `d0fb5ce`**
      *(lần soát 09/11 23:15 chỉ kiểm số trang — font Arial nhúng và `pdftoppm` soi tràn bảng chưa kiểm lại.)*
- [ ] **K0-5** **Video 5–6 phút**: dựng `video-tien-do-10-11/` (Remotion, bê cấu trúc `slide-video/` — composition
      `Report` 1280×720 + `scripts/tts.py`, **không sửa** thư mục đó), 5 mục theo §5, chữ trên cảnh ≤ 12 từ, cảnh ≤ 40 s,
      có cảnh đính chính P3-18 ≤ 25 s.
- [ ] **K0-6** Chốt **3 hay 4 hình** rồi sửa đặc tả đang tự mâu thuẫn: `AGENTS.md:86` ("Bốn hình"), `:63` ("4 hình PNG"),
      `:198` (checklist đòi H1–H4) vs bảng `:112-114` chỉ còn 3 hình và báo cáo dùng 3 (`main.tex:56,70,251`);
      §3 `:68-71` và §5 `:129-130` còn chia H2/H3/H4 theo cách cũ. Cùng lúc sửa số lệch: `:129` "1.068 test"
      → 1.073; `:162` "14.979 dòng" → **15.047**; `:71,130` "71/82 đầu việc" → **72/83**.

**Điều kiện xong:** `main.pdf` đúng 6 trang font Arial nhúng + hình đúng ngưỡng (± H4 nếu K0-6 chọn (b)) + video 5–6 phút
1920×1080, không cảnh nào quay giao diện, không có `ADR`/`PLAN`/ticket trong PDF và lời bình.

## Khối 1–3, 5 — đã xong (giữ để tra commit)

| việc | xong | commit / nguồn |
|---|---|---|
| **K1** RQ2 đường cong `--rerank-candidates` 10/20/50 | 06/11, 5 h 33, $0 | ticket `p6-measurement/10-…md` |
| **K2** RQ2 hàng Jev (`b2rj`) + lưới `rc` 10/20/35 | 06–07/11, **$0,7012** | `9951460`, `a735b80`; `p6-measurement/07-…md` |
| **K3-1** `crossref_metrics.py` (3 cột + trần cấu trúc) | 06/11, QA 4/4 | `p7-crossref-augment/02-…md` |
| **K3-3** RQ4 cắt số theo tầng | 06/11 | ticket `p6-measurement/05-…md` |
| **K3-2** cờ `--group` (`ref`/`plain`) + 2 bảng | 06/11, QA 7/7 | `06fd8c3`, `0689170` |
| **K5-1** 24 slide HTML (`slide/`) | 06/11 | `4fd04ec` |
| P6-09 bảng 8 nhóm × ba nhãn | 07/11, 7/8 `đã đo` | ticket `p6-measurement/09-…md` |
| P3-18 kiểm chứng độc lập | 08/11, 4/4 ĐẠT, bắt lỗi R2 pool | `e5a797b`, `13d3ea6` |
| **Jev bật mặc định** (`rjs3a` + cổng, ADR-0030) | 08/11, $0,128 đo | `3633af5`; ADR-0030 |
| Ngưỡng Q1/Q2 đo trên dev → **Q1 tắt, Q2 = 0,9** | 09/11, $0,0114 | `67c0000`; ticket 14 (Status `done`) |
| Q3: bỏ miễn `khong_ro` + nhãn `pb03/pb08/pb23` | 09/11, đối chứng xấu 2/6 → 0/6 | `19735f9`, `bf25822` |
| **Lỗi phạm vi analyzer**: đo $0,0775 + sửa `_co_dia_chi` | 09/11, cứu 11/256, chặn thật 21 → 18/256 | `d9f24d7`, `4b2d27f`, `76e01cf`, `c44e240` |
| **Ngưỡng vào default của code** (`intent=1.01`, `match=0.9`) | 09/11 | `d0fb5ce`; `src/traffic_law_chatbot/answer/jev.py:105-109` |
| **Báo cáo 10/11** (`main.tex`, 3 hình, `nguon-so.md`) | 09/11, `pdfinfo` 6 trang | `d0fb5ce` |

## Khối 4 — Chương RQ1 / RQ2 / RQ4 (sau freeze, không thuộc định nghĩa xong RQ)

Khuôn theo `docs/research/chuong-rq3.md` (§1–§8). Chỉ dùng số đã có, không chạy lại.

- [ ] **K4-1** Chương RQ1 — bảng gold 10 hàng + bảng theo tầng; **nói thẳng giá của S3a** (`b2s1s3a` MRR **0,3797** so `b2`
      0,5362, Δ −0,1565, p=0,004): S3a bật vì **đúng đắn**, trả giá bằng thứ hạng (ADR-0020 addendum 01/11).
- [ ] **K4-2** Chương RQ2 — gồm cả **quyết định bật Jev làm mặc định**: vì sao Jev thay được rerank cục bộ (759 ms so
      11 147 ms, $0,37/1.000 câu), **vì sao Q1 tắt** (câu bị chặn vẫn có gold trong corpus) và **Q2 bật 0,9** (A2 30/30,
      dev 0 lần đi tắt).
- [ ] **K4-3** Chương RQ4 — A3 hơn A0 ở N=10 (+0,1549 dev; gold +0,0632 CI chứa 0 ⇒ **chưa đủ lực**), equal-token Δ≈0
      ⇒ ưu thế là **ngân sách token**; A2 giảm `money_kept` (603/607) nên không bao giờ là mặc định.

## Việc nhỏ đang treo

- [ ] **Soát Status của 11 vé mở** (7 `ready-for-agent` + 4 `ready-for-human`). Bốn vé lệch thực tế:
      `p4-answer-product/13` (ghi "chờ ngưỡng Q4" — Q4 chốt 0,7 từ 07/11), `p4-answer-product/19` (ghi "chưa chạy" — đã
      chạy + đã sửa), `p7-crossref-augment/03` (ghi "chưa commit" — có `06fd8c3`, `0689170`), `p4-answer-product/15`
      (checklist còn `- [ ]` nhưng hàng RJ đã đo ở K2).
- [ ] **Lỗi phạm vi analyzer, phần còn lại** — **18/256 (7,0 %)** bị cổng analyzer chặn trước truy hồi; 14/18 không có
      tiền ngữ (dị tật `devset-v1-llm`), 4 ca chỉ nêu Điều/Khoản. Đóng hẳn phải **đổi câu hỏi định nghĩa** của analyzer
      ("câu này có nằm trong 50 văn bản của corpus không") + **đăng ký lượt đo mới** (ticket 19, mục "Khuyến nghị").
- [ ] **Xoá `reference/`** (257 MB, 397 tệp đang được git track) trước khi public repo — chủ dự án.
- [ ] **P5-01** nguồn LLM cho bản public + hạn mức buổi demo — `ready-for-human`.
- [ ] (nhỏ) Quyết định có thêm câu "nón bảo hiểm" vào dev set hay không (`b2s3b` đo lại 07/11: no-op).

## Đã chốt (mới nhất ở trên)

**09/11/2026** — 8 quyết định, ghi đủ ở `HANDOFF.md` §9: Jev bật mặc định; nói "thêm bước xếp lại" chứ không "thay
rerank"; **Q1 tắt (1,01) / Q2 bật (0,90) — đưa vào default của code**; Q4 = 0,7; sửa `_co_dia_chi` nhận mức văn bản
(ADR-0004) dù chỉ cứu ~1,2 % dev; báo cáo/video dùng ngôn ngữ tự nhiên + bảng quy đổi; hình ≤ 60 từ / chữ ≥ 35 px /
không ghi chú dưới hình; video ≤ 12 từ mỗi cảnh.

**07/11/2026** — duyệt cả 8 nhãn bảng 8 nhóm + xác nhận chấm nhóm (g); ngưỡng Q4 = 0,7 (đăng ký trước, tie-break lấy
ngưỡng cao hơn).

**06/11/2026** — "xong RQ" = có số + bảng; làm Khối 1 (không khai "không đo được" cho trục thời gian RQ2); duyệt $0,67 cho
P6-07; S3a nói thẳng; duyệt dòng S3b "nón bảo hiểm"; `JEV_TIMEOUT_SECONDS=3`.
