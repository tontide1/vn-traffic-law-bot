# Bản B — skin editorial `diagram-design` cho ba hình báo cáo

Ngày dựng: 09/11/2026. Phạm vi: chỉ thư mục này. Không sửa `main.tex`, không ghi đè
`../../h1-pipeline.png` / `../../h2-pipeline-rag.png` / `../../h3-tien-do.png`; thư mục này chỉ chứa nguồn.

Nguồn đã đọc: `~/.agents/skills/diagram-design/{SKILL.md, references/style-guide.md,
references/type-architecture.md, references/type-gantt.md, references/export.md}`;
`docs/reports/AGENTS.md` §4; nội dung nhãn lấy từ `.excalidraw` bản 09/11 (**chỉ đọc nội dung**; các tệp đó đã xoá
10/11/2026, xem `git show d0fb5ce:docs/reports/tien-do-10-11/hinh/nguon/`),
không port sang định dạng đó; hình ở đây vẽ lại bằng HTML + SVG inline).

## Tệp

| tệp | nội dung |
|---|---|
| `h1-pipeline.png` | 3200 × 760 px — luồng dữ liệu 5 bước |
| `h2-pipeline-rag.png` | 3200 × 2520 px — pipeline RAG hai chặng |
| `h3-tien-do.png` | 3200 × 1952 px — 8 giai đoạn trên trục thời gian |
| `h1-pipeline.html`, `h2-pipeline-rag.html`, `h3-tien-do.html` (cùng thư mục) | nguồn: HTML self-contained, SVG inline, `viewBox 0 0 1600 <H>`, `width/height` = 1600 × H. Sửa hình thì sửa ở đây rồi render lại. |

## Hướng của từng hình

- **H1 — luồng dữ liệu, đọc ngang.** Năm khối trên một hàng, mũi tên nối tiếp trái→phải: số liệu
  đứng trên (44 px), tên đứng dưới (36 px). Khối đầu là "vào" (nền xám nhạt), ba khối giữa là bước
  (nền trắng, viền mực), khối cuối là kho (`PostgreSQL + Qdrant`) mang **màu nhấn duy nhất** của hình.
- **H2 — hai chặng, mỗi chặng một dải có đường kẻ mảnh + nhãn nêu việc của chặng: `Khởi tạo dữ liệu` / `Trả lời câu hỏi`.**
  Chặng 1 đọc ngang 4 khối, nhánh quan hệ rẽ xuống dưới rồi chạy ngang sang `PostgreSQL` (hai kho xếp
  thành một cột phải). Chặng 2 chạy ngang 6 cột (BM25 ∥ Ngữ nghĩa là cặp khối xếp chồng, hai mũi tên
  song song vào và ra), rồi bẻ xuống hàng dưới 5 khối; nhánh `Kiểm trích dẫn` nối bằng **nét đứt**, có
  đường quay lại `Sinh trả lời` mang nhãn `trượt: sinh lại`. Hai khối Jev là focal (nền tint +
  viền accent), `Cổng Jev` mang nhãn `đang bật`. Hai khối gọi model dùng chung kiểu `external` và ghi
  **đủ tên** `DeepSeek V4.1 Flash`: một model cho cả phân tích câu lẫn sinh câu trả lời (ADR-0022).
- **H3 — Gantt một trục.** Cột nhãn trái (tên 40 px + ngày 36 px), 8 thanh theo ngày thật (22 px/ngày,
  mốc 0 = 05/10), lưới tuần mờ. Trạng thái bằng độ đậm + nét: đã xong = nền xám nhạt/viền liền;
  đang làm = nền tint + viền accent 4 px; sau = không nền + viền nét đứt. Hai mốc 08/11 và 20/11 là
  đường đứt dọc, nhãn đặt phía trên, canh phải sát đường (để không tràn mép phải 1600 px).

## Tokens đã dùng (không đổi token nào của skill)

Toàn bộ là giá trị mặc định của `style-guide.md`; không tạo token mới, không ghi đè file của skill.

| role | giá trị | dùng ở đâu |
|---|---|---|
| `paper` | `#f5f5f5` | nền canvas, mask |
| `ink` | `#2d3142` | chữ chính, viền khối |
| `muted` | `#4f5d75` | mũi tên, chữ phụ, ngày |
| `soft` | `#5a6580` | nhãn dải, viền khối "vào"/"sau", đường mốc |
| `accent` | `#bf4520` | **1–2 nút/hình**: kho ở H1; hai khối Jev ở H2; thanh "đang làm" + chữ `đang làm` ở H3 |
| `accent-tint` | `rgba(191,69,32,0.08)` | nền khối focal |
| node `backend` | `#ffffff` + viền `ink` | khối bước |
| node `store` | `ink @ 0.05` + viền `muted` | `Qdrant`, `PostgreSQL`, thanh "đã xong" |
| node `input` | `muted @ 0.10` + viền `soft` | `50 văn bản` |
| node `external` | `ink @ 0.03` + viền `ink @ 0.35` | `Phân tích` và `Sinh trả lời` — hai chỗ gọi model, cùng một model `DeepSeek V4.1 Flash` (ADR-0022) |
| `rule` | `rgba(45,49,66,0.12)` | đường kẻ mảnh phân dải, baseline trục |

Không dùng: `paper-2`, `link` (`#2e5aa8`), `series-*`.
Lý do bỏ `link`: hình không có legend (bị cấm) nên một màu mũi tên thứ hai sẽ là ký hiệu không ai giải
thích; mũi tên gọi model vẫn đọc được nhờ nhãn `DeepSeek V4.1 Flash` nằm ngay trong hai khối đó.

## Type ramp

| vai trò | cỡ/độ đậm | ghi chú |
|---|---|---|
| số liệu | 44 px / 600 | Arial |
| tên khối | 36 px / 600 | Arial, `tabular-nums` |
| nhãn phụ (tên model, ngày, trạng thái phụ) | 36 px / 400–500 | Arial |
| nhãn hàng H3 | 40 px / 600 | Arial |
| **nhỏ nhất** | **36 px** | ≥ 35 px trên canvas 1600 px |

Một họ chữ duy nhất: **Arial** (font hệ thống, không gọi mạng; khai báo `Arial, 'Liberation Sans', sans-serif`). Bỏ `Geist Mono` và `Instrument Serif` có chủ ý:
số 0 của Geist Mono có gạch chéo và dấu chấm hàng nghìn giãn rộng, ở 36–44 px đọc thành `4 . 947`;
hình không có tiêu đề trong ảnh nên không cần serif.

## Tự kiểm (đọc lại từng PNG sau khi render)

| hình | số từ (nhãn nhìn thấy) | chữ nhỏ nhất | PNG | lề hẹp nhất trong khối | tràn/cắt | `self_check.py` |
|---|---|---|---|---|---|---|
| H1 | **17** | 36 px | 3200 × 760 | 13,7 px (`4.947`) | không | OK |
| H2 | **60** | 36 px | 3200 × 2520 | 12,9 px (`DeepSeek V4.1 Flash`) | không | OK |
| H3 | **35** | 36 px | 3200 × 1952 | không có chữ trong khối; nhãn cách mép ≥ 32 px | không | OK |

Đã kiểm, không phải suy đoán:

- **Số từ**: đếm trên mọi `<text>` nhìn thấy của HTML (không tính `<title>`/`<desc>`); số và dấu câu
  tách theo khoảng trắng đều được tính (`32.040` = 1 từ, `Đóng băng` + `20/11` = 3 từ). H2 sát trần:
  chỉ một nhãn `đang bật` (đặt ở `Cổng Jev`) để giữ 60 ≤ 60.
- **Cỡ chữ nhỏ nhất**: chỉ có 36 / 40 / 44 px trong cả ba tệp.
- **Không tràn/cắt**: đo `getBBox()` thật của từng `<text>` trong Chromium — mọi chữ nằm trong
  `viewBox` và nằm gọn trong khối chứa nó (bảng trên là lề hẹp nhất); 4 mép của cả ba PNG đều là
  `#f5f5f5` thuần (không có điểm ảnh nội dung nào chạm mép) ⇒ không cần `magick -trim`.
- **Không có chữ cấm**: grep `ADR|PLAN|ticket|scratch|RQ[0-9]|P[0-7]|:số` trong HTML — không có.
  Không footnote, không legend, không ghi chú dưới hình, không caption trong ảnh (caption để LaTeX).
- **Đọc lại ảnh**: đã mở từng PNG bằng tool đọc ảnh, kiểm dấu tiếng Việt đủ (đ, ệ, ữ, ả, ồ…), không
  chữ nào đè lên mũi tên hay đường mốc.
- **`self_check.py`** của skill: cả ba HTML `OK` (hợp đồng SVG accessible, file self-contained, nội
  dung nằm trong `viewBox`).

## Contrast (WCAG 2.x, đo bằng công thức, không đoán)

| cặp | tỉ lệ | ngưỡng |
|---|---|---|
| `ink` trên `paper` | 11,82:1 | 4,5 ✓ |
| `muted` trên `paper` | 6,11:1 | 4,5 ✓ |
| `soft` trên `paper` | 5,34:1 | 4,5 ✓ |
| `accent` trên `paper` (chữ `đang làm`) | 4,71:1 | 4,5 ✓ |
| `ink` trên nền trắng (khối bước) | 12,89:1 | 4,5 ✓ |
| `ink` trên nền kho (`ink @ 0.05`) | 10,82:1 | 4,5 ✓ |
| `ink` trên nền "vào" (`muted @ 0.10`) | 10,30:1 | 4,5 ✓ |
| `ink` trên nền external (`ink @ 0.03`) | 11,21:1 | 4,5 ✓ |
| `ink` trên `accent-tint` | 10,61:1 | 4,5 ✓ |
| `accent` viền trên `accent-tint` (nét, không phải chữ) | 4,23:1 | 3,0 ✓ |
| `soft` viền nét đứt "sau" (nét) | 5,34:1 | 3,0 ✓ |
| `rule` / lưới tuần (trang trí) | 1,24 / 1,13:1 | không có ngưỡng, không mang nghĩa một mình |

`verify-contrast.py` không có trong skill đã cài (skill chỉ ship `drawio_extract.py`,
`excalidraw_extract.py`, `export_png.py`, `export_svg.py`, `mermaid_extract.py`, `self_check.py`),
nên tỉ lệ trên tính trực tiếp từ hex đã dùng.

## Lệnh render

`export_png.py` của skill cần Playwright (không có trên máy này), nên render bằng chromium headless
đúng như `references/export.md` mô tả (`--force-device-scale-factor=2`, `--window-size=1600,H`).
`H` là chiều cao `viewBox` của từng tệp; PNG ra đúng `viewBox × 2`.

```bash
cd docs/reports/tien-do-10-11/hinh/nguon/ban-b && OUT=../..
for pair in "h1-pipeline 380" "h2-pipeline-rag 1260" "h3-tien-do 976"; do
  set -- $pair
  chromium --headless=new --disable-gpu --hide-scrollbars --no-sandbox \
    --force-device-scale-factor=2 --window-size=1600,$2 \
    --virtual-time-budget=15000 --run-all-compositor-stages-before-draw \
    --screenshot="$OUT/$1.png" "file://$PWD/$1.html"
done
```

`--virtual-time-budget` chỉ để ổn định layout; **không** còn webfont/Google Fonts nên render không cần mạng.

Kiểm lại sau khi render:

```bash
for f in *.html; do python3 ~/.agents/skills/diagram-design/scripts/self_check.py "$f"; done
magick identify h1-pipeline.png h2-pipeline-rag.png h3-tien-do.png   # phải ra 3200 × …
```

## Lệch chuẩn có chủ ý / cần chủ dự án biết

1. **`AGENTS.md` §4 nói "một khối ≤ 3 chữ"**: các khối sau vượt vì chuỗi đã chốt, cắt là sai số/nghĩa —
   `4.947 / quan hệ / hiệu lực` (5, H1), `Cổng Jev / đang bật` (4), `Phân tích / DeepSeek V4.1 Flash` (5),
   `Sinh trả lời / DeepSeek V4.1 Flash` (6) (H2), hàng `Kho văn bản · 06–12/10` (4, H3 — cột nhãn chứ không
   phải khối). Nhãn mốc `Kiểm chứng độc lập 08/11` và nhãn mũi tên `trượt: sinh lại` cũng 4 chữ; coi chúng
   là nhãn, không phải khối. Hai nhãn model phải viết **đủ tên** `DeepSeek V4.1 Flash`, không tách thành
   `DeepSeek` / `V4.1 Flash`: vì thế hai hộp đó nới lên 376 px và hàng trên của chặng 2 chia lại cột.
2. **Ngày của "Sản phẩm"**: danh sách nhãn không cho ngày, nên thanh lấy 24/10–20/11 theo `PLAN.md`
   (P5, đang làm, freeze 20/11). Nếu chủ dự án muốn mốc khác thì sửa `d0/d1` của hàng đó trong HTML.
   "Ba chương" là "sau 20/11" nên vẽ thanh mở từ 20/11 tới mép trục 30/11.
3. **Bỏ `link` và hai họ chữ** như đã nêu ở trên. Nếu cần nhấn "gọi model qua API" thì thêm lại
   `link` cho hai mũi tên vào `Phân tích` và `Sinh trả lời` — nhưng khi đó phải chấp nhận một
   màu thứ hai không có legend.
4. **H3 dùng độ đậm + kiểu nét cho trạng thái**, không dùng 5 màu; "sau" không có nền nên đọc là
   "chưa bắt đầu" ngay cả khi in đen trắng.
5. Ba hình này **đã thay** `../../h1-pipeline.png`, `../../h2-pipeline-rag.png`, `../../h3-tien-do.png`
   (chủ dự án chốt bản B ngày 10/11/2026). `main.tex` giữ nguyên đường dẫn `hinh/<tên>.png` nên không
   phải sửa gì thêm; muốn quay lại bản cũ thì lấy từ git (`d0fb5ce`).
