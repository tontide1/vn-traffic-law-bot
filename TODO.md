# TODO — đầu việc ngắn hạn (tới freeze 20/11/2026)

Danh sách **thứ tự thực hiện**. Nguồn chuẩn vẫn là `PLAN.md`, `docs/adr/` và ticket trong `.scratch/`: file này **không**
đổi phạm vi, không đổi đăng ký trước, không thay quyết định nào. Xong thì tick + ghi Commit/ngày (một dòng).

**Định nghĩa "xong RQ" (chốt 06/11): có số + bảng trong ticket.** Chương viết sau freeze (`PLAN.md:3`).

**Quy ước (từ `AGENTS.md` + `PLAN.md`):** đăng ký trước phải **commit trước** lượt đo; số chạy trên **Arch**; không chạy hai
job GPU cùng lúc; `.env` không đọc (dùng `set -a; . ./.env; set +a` rồi in masked); không sửa sau khi có số.

Trạng thái RQ (cập nhật 09/11/2026):

| RQ | Số đo | Chương | Thiếu |
|---|---|---|---|
| RQ1 cấu trúc | ✅ dev 255 + gold 95 (`.scratch/p3-retrieval-seam/issues/18-…md:111-135`) | ❌ | câu chữ S3b |
| RQ2 rerank | ✅ 4 cấu hình trên trục `--rerank-candidates` (`.scratch/p6-measurement/issues/07-…md:217-307`) **+ mặc định mới `rjs3a`** (`docs/adr/0030-…md:29-52`) | ❌ | sửa Q3 để bật được Q2 |
| RQ3 trích dẫn | ✅ | ✅ `docs/research/chuong-rq3.md` | — |
| RQ4 chunking | ✅ dev + gold + theo tầng (`.scratch/p6-measurement/issues/05-…md:85-125`) | ❌ | — |

**Sản phẩm đang chạy khác mốc đo:** mặc định rerank = **Jev** (`rjs3a`), cổng Jev bật nhưng **chỉ Q4 sống** (Q1/Q2 đặt 1.01).
Gold R@10 0,8000 → **0,8825**, MRR 0,3797 → **0,4630** (p=0,000). Chi tiết + hệ quả: `HANDOFF.md` §1, §8.

---

## Khối 0 — Báo cáo 10/11 + video (ƯU TIÊN 1, hạn 10/11/2026)

Đặc tả: `docs/reports/AGENTS.md` (§3 tỉ lệ 6 trang, §4 hình, §5 video, §6 nguồn số) + `docs/reports/DESIGN.md` (video).
Vị trí: `docs/reports/tien-do-10-11/`.

- [ ] **K0-1** Chốt trong chat: thứ tự từng mục của 6 trang + bảng RQ1 cắt còn mấy hàng + bảng RQ2 gồm hàng nào.
- [ ] **K0-2** Dựng **H1–H4** theo ngưỡng mới (≤ 60 từ/hình, chữ ≥ 35 px trên canvas 1600, caption một dòng, **không**
      footnote/ghi chú dưới hình). Nguồn ý cho H2/H3: `hinh/nguon/kien-truc.excalidraw` (**thu gọn**, bản đó ≈120 từ).
- [ ] **K0-3** Viết `main.tex` + `nguon-so.md` (mỗi số một dòng `giá trị — path:line`). Câu chữ RQ2: Jev **đang bật**,
      thêm hàng mặc định mới; **không** ADR/PLAN/ticket/`path:line` trong PDF; dịch thuật ngữ theo bảng quy đổi §2.
- [ ] **K0-4** Biên dịch + kiểm: `tectonic -X compile main.tex`; `pdfinfo` = **6 trang**; `pdffonts` thấy Arial;
      `pdftoppm -r 110` soi 6 trang, bắt bảng tràn.
- [ ] **K0-5** Video 5–6 phút: dựng `video-tien-do-10-11/` (Remotion, bê cấu trúc `slide-video/`, **không sửa** thư mục đó),
      5 mục theo §5, chữ trên cảnh ≤ 12 từ, cảnh ≤ 40 s, có cảnh đính chính P3-18 ≤ 25 s.

**Điều kiện xong:** `main.pdf` đúng 6 trang font Arial nhúng + 4 hình đúng ngưỡng + video 5–6 phút 1920×1080, không cảnh
nào quay giao diện, không có `ADR`/`PLAN`/ticket trong PDF và lời bình.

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
| **Jev bật mặc định** (`rjs3a` + cổng, ADR-0030) | 09/11, $0,128 đo | `docs/adr/0030-…md` (chưa commit) |
| **Ngưỡng Q1/Q2 đo trên dev** → giữ tắt | 09/11, $0,0115 | `p4-answer-product/14-…md` §"SA kiểm lại" |

## Khối 4 — Chương RQ1 / RQ2 / RQ4 (sau freeze, không thuộc định nghĩa xong RQ)

Khuôn theo `docs/research/chuong-rq3.md` (§1–§8). Chỉ dùng số đã có, không chạy lại.

- [ ] **K4-1** Chương RQ1 — bảng gold 10 hàng + bảng theo tầng; **nói thẳng giá của S3a** (`b2s1s3a` MRR **0,3797** so `b2`
      0,5362, Δ −0,1565, p=0,004): S3a bật vì **đúng đắn**, trả giá bằng thứ hạng (ADR-0020 addendum 01/11).
- [ ] **K4-2** Chương RQ2 — gồm cả **quyết định bật Jev làm mặc định**: vì sao Jev thay được rerank cục bộ (759 ms so
      11 147 ms, $0,37/1.000 câu), và vì sao **không** bật Q1/Q2 (17/17 câu bị chặn có gold trong corpus).
- [ ] **K4-3** Chương RQ4 — A3 hơn A0 ở N=10 (+0,1549 dev; gold +0,0632 CI chứa 0 ⇒ **chưa đủ lực**), equal-token Δ≈0
      ⇒ ưu thế là **ngân sách token**; A2 giảm `money_kept` (603/607) nên không bao giờ là mặc định.

## Việc nhỏ đang treo

- [ ] **Commit phiên 09/11** — 10 `M` + 7 `??` (danh sách ở `HANDOFF.md` §0). Đề xuất tách 2 commit:
      `feat(jev): bật Jev mặc định (ADR-0030)` và `docs(reports): chuẩn hoá đặc tả báo cáo + video`.
- [ ] **Sửa 3 chú thích trong `.env`** (giá trị đã đúng): `JEV_BASE_URL` trống = **OpenRouter** (không phải TypeSafe);
      khoá là **OpenRouter**; "ngưỡng TẠM" đã hết tạm.
- [ ] **Sửa Q3 để bật được Q2** — 4 ca: `pb03`/`pb08`/`pb23` (Jev đoán `khong_ro`, bản ghi gắn `xe máy`), `pb18`
      ("xe đạp điện" → `xe đạp`). Sửa xong thì **đăng ký tiêu chí mới** ("0 id sai + 0 lần kích trên dev"), không nới 90 %.
- [ ] **Lỗi phạm vi analyzer** (mới phát hiện 09/11, xem `HANDOFF.md` §1.4): câu hỏi về văn bản BXD/BYT **trong corpus** bị
      `ngoai_pham_vi` chặn trước khi truy hồi. Chọn: (a) đo quy mô ~256 lượt analyzer ≈ **$0,05**; (b) sửa parser địa chỉ
      nhận `14/2025/TT-BXD` + dạng `(VBHN …)`; (c) chấp nhận phạm vi hẹp (không sửa được dev/gold sau khi công bố).
- [ ] **Push 3 commit** `f75d30d` `e5a797b` `13d3ea6` — chỉ khi chủ dự án bảo.
- [ ] **Xoá `reference/`** (257 MB, đang được git track) trước khi public repo — chủ dự án.
- [ ] **P5-01** nguồn LLM cho bản public + hạn mức buổi demo — `ready-for-human`.
- [ ] (nhỏ) Quyết định có thêm câu "nón bảo hiểm" vào dev set hay không (`b2s3b` đo lại 07/11: no-op).

## Đã chốt (mới nhất ở trên)

**09/11/2026** — 8 quyết định, ghi đủ ở `HANDOFF.md` §8: Jev bật mặc định; không nói "thay rerank" mà nói "thêm bước xếp
lại"; Q1/Q2 giữ tắt (tắt thật = 1.01); Q4 = 0,7; báo cáo/video dùng ngôn ngữ tự nhiên + bảng quy đổi; hình ≤ 60 từ / chữ
≥ 35 px / không ghi chú dưới hình; video ≤ 12 từ mỗi cảnh; 3 hình cũ đã xoá.

**06/11/2026** — "xong RQ" = có số + bảng; làm Khối 1 (không khai "không đo được" cho trục thời gian RQ2); duyệt $0,67 cho
P6-07; S3a nói thẳng; duyệt dòng S3b "nón bảo hiểm"; `JEV_TIMEOUT_SECONDS=3`.

**07/11/2026** — duyệt cả 8 nhãn bảng 8 nhóm + xác nhận chấm nhóm (g); ngưỡng Q4 = 0,7 (đăng ký trước, tie-break lấy ngưỡng
cao hơn).
