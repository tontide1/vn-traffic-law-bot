# Deck slide báo cáo tiến độ 10/11/2026

14 slide 16:9 dựng bằng `pptxgenjs`. Nội dung lấy từ `docs/reports/tien-do-10-11/main.tex`, số tra ở
`nguon-so.md`; hình thức theo `slide/DESIGN.md`.

Nội dung: bìa · bài toán và phạm vi · bốn câu hỏi nghiên cứu · dữ liệu · kiến trúc hai chặng · cổng quyết định
Jev · bốn mô hình · RQ1 (bảng và giá của bước tra hiệu lực) · RQ2 (hai mươi ứng viên, giá của bước xếp lại) ·
RQ3 · RQ4 · tiến độ và việc còn lại.

## Tệp

| tệp | nội dung |
|---|---|
| `build.js` | dựng deck, xuất `deck.pptx`. Sửa nội dung thì sửa ở đây |
| `package.json` | dependency `pptxgenjs` |
| `render-hinh.sh` | chép nguồn HTML của báo cáo, đổi bảng màu sang palette lam, render PNG 2x vào `assets/` |
| `assets/h1-pipeline.png`, `h2-pipeline-rag.png`, `h3-tien-do.png` | ba hình dùng trong slide 4, 5, 14 (3200 px rộng) |
| `assets/nguon/*.html` | bản SVG nguồn đã đổi màu — sửa hình thì sửa ở đây rồi chạy lại `render-hinh.sh` |
| `deck.pptx`, `deck.pdf` | bản bàn giao |
| `render/deck/*.jpg`, `contact-sheet.jpg` | ảnh từng slide để soát bố cục |

## Build

```bash
npm install          # lần đầu
node build.js        # -> deck.pptx
```

## Render và kiểm

```bash
bash /home/tontide1/coding/presentation-intern/.claude/skills/slide-deck/scripts/render.sh "$PWD/deck.pptx"
python3 /home/tontide1/coding/presentation-intern/.claude/skills/slide-deck/scripts/check-pptx.py deck.pptx
pdfinfo deck.pdf | grep Pages     # phải là 14
```

`render.sh` xuất `deck.pdf` cạnh tệp pptx, ảnh `slide-NN.jpg` và một contact sheet vào `render/deck/`.
Xem **toàn bộ** ảnh trước khi chốt: tràn chữ, ảnh cắt, bảng khó đọc, lệch lề.

Dựng lại hình: `bash render-hinh.sh` (cần `chromium` và `magick`; không gọi mạng).

## Quy ước đang dùng

- Font khai `Arial`; máy không có Arial thì LibreOffice/fontconfig thay `Liberation Sans` (cùng metric) nên
  layout không đổi.
- Cỡ chữ: tiêu đề 30 pt, thân 15,5–18 pt, nhãn 11,5–13 pt. Thấp hơn khoảng khởi đầu ở `slide/DESIGN.md` §3
  vì tiêu đề tiếng Việt dài phải giữ một dòng; thứ bậc tiêu đề/thân/nhãn vẫn giữ.
- Mỗi slide một thông điệp; chi tiết và nguồn số nằm trong speaker notes (mở phần notes của slide để đọc
  `main.tex:<dòng>` hoặc tên ADR/ticket).
- Số dùng dấu phẩy thập phân; mỗi gạch đầu dòng là một text run (pptxgenjs sinh một `<a:pPr>` cho mỗi run,
  trộn nhiều run trong một đoạn sẽ ra XML không hợp lệ).
