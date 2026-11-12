# Thiết kế slide — báo cáo tiến độ

Áp cho **deck slide báo cáo tiến độ** (16:9, `.pptx` + PDF), không áp cho video: video có luật riêng ở
`docs/reports/DESIGN.md`, hình trong báo cáo PDF theo `docs/reports/AGENTS.md` §4. Tệp này không thay hai tệp kia.

Nội dung lấy từ `docs/reports/tien-do-10-11/main.tex` (nguồn sống; `main.pdf` chỉ để đối chiếu) và tra số ở
`nguon-so.md`. Dựng bằng `pptxgenjs`, bê toolchain từ `~/coding/presentation-intern`: mẫu dựng deck ở `deck/build.js`,
còn `render.sh` + `check-pptx.py` ở `.claude/skills/slide-deck/scripts/`.

## 1. Định hướng thị giác

- Tối giản, thoáng, đọc được từ cuối phòng và trên màn hình nhỏ.
- Nền sáng, chữ đậm rõ, tiêu đề lớn canh trái.
- Chữ ít, đi cùng hình/bảng có nghĩa; hình phải mang thông tin, không trang trí.
- Nhất quán từ slide đầu tới slide cuối: cùng lề, cùng kiểu tiêu đề, cùng cách đánh số.
- Chỉ dùng logo trường `img/logo-school.png` khi được phép.

## 2. Bảng màu

| vai trò | mã |
|---|---|
| lam chủ đạo | `#3155B7` |
| lam đậm | `#203D91` |
| nền | `#F7F8FA` |
| chữ chính | `#26344D` |
| chữ phụ | `#60708A` |
| lam nhạt | `#DCE6FA` |

Dùng lam có chọn lọc: tiêu đề, chỗ cần nhấn, sơ đồ, con số chính. Xám/đen chỉ để chữ và đường kẻ.

**Hình tái dùng phải đổi màu theo bảng này.** Ba hình H1–H3 có nguồn SVG inline ở
`docs/reports/tien-do-10-11/hinh/nguon/ban-b/*.html` đang dùng bảng xám/cam (`#2d3142`, `#4f5d75`, `#f5f5f5`,
`#bf4520`). Khi đưa vào deck thì chép nguồn rồi đổi mã màu sang palette trên — **không sửa** bản trong báo cáo.

## 3. Chữ

- Font **Arial**; máy không có Arial thì LibreOffice/fontconfig tự thay **Liberation Sans** (metric-compatible nên
  layout không đổi) — cứ khai `Arial` trong `fontFace`.
- `pptxgenjs` tính cỡ bằng **point** trên canvas `LAYOUT_WIDE` (13,333 × 7,5 in ≈ 1280 × 720 px @96 dpi):
  `pt = px × 0,75`. Đừng gõ thẳng số px vào `fontSize`.
- Neo theo **vai trò**, không theo con số cứng: tiêu đề phải nổi rõ so với thân; thân phải đọc được khi chiếu; nhãn
  nhỏ nhất vẫn đọc được khi xem trên laptop hoặc điện thoại.
- Điểm khởi đầu tham khảo (được phép lệch nếu bố cục cần): tiêu đề ~40–48 pt, thân ~18–24 pt, nhãn/nguồn ~12–16 pt.
- Deck `slide/tien-do-14-11/` dùng **32 / 18–20 / 13 pt** (bảng 18, số KPI 40–54, phụ đề 16, footer 11): tiêu đề tiếng
  Việt dài phải giữ một dòng nên hạ cỡ; **giảm chữ chứ không thu nhỏ cỡ** — tối đa 4 gạch đầu dòng mỗi slide, chi tiết
  đẩy vào speaker notes.
- Không nhồi chú thích dưới đáy slide. Nguồn và giải thích dài để ở **speaker notes**.

## 4. Bố cục

- Khung 16:9 (`LAYOUT_WIDE`), một hệ header/footer thống nhất, nhãn mục ở góc trên bên phải khi cần.
- Nội dung chính canh theo một lề trái thống nhất, khoảng trắng rộng, lề an toàn đủ để không sát mép khi chiếu/in.
- Ưu tiên hai cột khi có chữ đi cùng hình/bảng.
- Thẻ viền và thẻ tô lam chỉ xen kẽ khi giúp hiểu nhanh hơn; đừng biến mỗi slide thành một lưới ô.
- Bảng: ít cột, số canh phải, tiêu đề cột ngắn; bảng dài thì tách slide chứ không thu nhỏ chữ.

## 5. Nội dung

- **Thuật ngữ ML/IR giữ tiếng Anh, không dịch nghĩa**: rerank, embedding, vector, retrieval, chunk/chunking, span,
  token, Recall@10, MRR, nDCG@10, gold set, dev set, pipeline, gate, LLM, benchmark, BM25, dense, hybrid, RRF,
  cross-encoder, fine-tune. Phần nghiệp vụ viết tiếng Việt (văn bản, điều khoản, hiệu lực, câu hỏi, trích dẫn).
  Hình tái dùng từ báo cáo cũng theo luật này — `render-hinh.sh` có bước thay chữ trên bản sao, không sửa bản gốc.
- Mỗi slide một thông điệp, đọc được trong vài giây. Chia 2–4 gạch đầu dòng ngắn thay vì đoạn văn; slide có bảng
  hoặc sơ đồ thì bảng/sơ đồ là nội dung chính, chữ chỉ để dẫn.
- Không lặp thông tin giữa các slide.
- **Speaker notes là nơi chứa chi tiết**: lời giải thích, mạch dẫn, nguồn số, số liệu phụ, câu trả lời dự phòng.
  Trên slide chỉ để nhãn và số chính.
- Số trên slide: vài số chính mỗi slide, ghi đơn vị rõ, dùng dấu phẩy thập phân. Mọi số phải tra ngược được trong
  `nguon-so.md` hoặc ticket/ADR — không bịa số, không bịa trích dẫn, không bịa chi tiết triển khai.
- Nguồn: mặc định để ở notes. Nếu cần đặt trên slide thì một dòng nhỏ, không phá bố cục.
- Kiến trúc, luồng xử lý, quan hệ giữa các phần: **vẽ sơ đồ**. Ảnh chụp giao diện chỉ dùng khi nó là bằng chứng
  (sản phẩm chạy được) và phải có chú thích ngắn.
- Kết quả định lượng: từ ba điểm dữ liệu trở lên thì dùng biểu đồ/bảng; số đơn lẻ thì để thành con số lớn đặt cạnh
  nghĩa của nó.
- Nội dung thực tế khác dự kiến (thêm slide, gộp hai ý, phải thêm bảng) thì ưu tiên nhịp đọc và nhất quán; được lệch
  các con số tham khảo ở §3, miễn giữ đúng thứ bậc thị giác và ghi lại lý do khi commit.

## 6. Luật cho đề tài AI và kỹ thuật phần mềm

- Nói bài toán trước khi nói kiến trúc.
- Tách kiến trúc tổng thể khỏi chi tiết triển khai.
- Nêu rõ phần tự làm và các quyết định kỹ thuật, kèm đánh đổi và giới hạn.
- Trình bày cách đánh giá trước khi trình bày kết quả.
- Sơ đồ có nhãn rõ, không trang trí thừa.

## 7. Kiểm chất lượng

- `node build.js` → `.pptx`; `render.sh` → PDF + JPG từng slide + contact sheet; `check-pptx.py` để bắt lỗi cấu trúc.
- Xem **toàn bộ** slide đã render, không xem từng slide rời: tràn chữ, ảnh bị cắt, bảng khó đọc, tương phản, lề,
  nhịp giữa các slide.
- Đối chiếu mọi con số với `nguon-so.md` / ticket trước khi chốt; đọc lại notes xem có câu nào sai nguồn.
- Sửa rồi render lại. Xuất được tệp **không** phải bằng chứng deck đã đạt.
- Bàn giao: `.pptx` (sửa được), `.pdf`, và script dựng lại được. Không bàn giao MP4.
