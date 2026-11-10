# Thiết kế video

Áp cho video cập nhật 5–6 phút. Nội dung, thứ tự và thời lượng theo `AGENTS.md` §5.

Hình trong báo cáo PDF theo luật riêng ở `AGENTS.md` §4 — không dùng bảng màu và cỡ chữ của tệp này.

## 1. Định hướng thị giác

- Tối giản, thoáng, dễ đọc.
- Nền trắng hoặc gần trắng.
- Chữ xanh đậm, đậm và rõ.
- Tiêu đề lớn, in đậm, canh trái.
- Chữ ít, đi cùng hình có nghĩa.
- Nhất quán từ cảnh đầu tới cảnh cuối.

Chỉ dùng logo trường `img/logo-school.png` khi được phép.

## 2. Bảng màu

| vai trò | mã |
|---|---|
| lam chủ đạo | `#3155B7` |
| lam đậm | `#203D91` |
| nền | `#F7F8FA` |
| chữ chính | `#26344D` |
| chữ phụ | `#60708A` |
| lam nhạt | `#DCE6FA` |

Dùng lam có chọn lọc: tiêu đề, chỗ cần nhấn, sơ đồ, con số chính.

## 3. Cỡ chữ

Canvas 1280×720, xuất ra 1920×1080. Cỡ tính bằng px trên canvas.

| thành phần | cỡ |
|---|---|
| tiêu đề cảnh | **≥ 64 px**, in đậm |
| chữ nội dung | **≥ 40 px** |
| nhãn nhỏ nhất | **≥ 28 px** |

- Không cỡ nào dưới 28 px: video được xem trên điện thoại.
- Không có dòng chú thích, không footnote, không chữ nhỏ ở đáy cảnh.
- Font **Arial**, máy không có Arial thì **Liberation Sans** (metric-compatible); đủ dấu tiếng Việt.

## 4. Luật bố cục

- Khung 16:9.
- Nhãn mục ở góc trên bên phải khi cần.
- Nội dung chính canh theo một lề trái thống nhất.
- Khoảng trắng rộng, không nhồi.
- Ưu tiên hai cột khi có chữ đi cùng hình.
- Chỉ xen kẽ thẻ viền và thẻ tô lam khi giúp hiểu nhanh hơn.
- Giữ lề an toàn và độ tương phản đủ.

## 5. Luật nội dung

- Mỗi cảnh một thông điệp.
- Tối đa **3 gạch đầu dòng**, mỗi dòng **≤ 5 từ**. Tổng chữ trên một cảnh **≤ 12 từ**.
- Không lặp thông tin giữa các cảnh.
- Kiến trúc, luồng xử lý, quan hệ giữa các phần: **vẽ sơ đồ**. Không chụp màn hình giao diện.
- Kết quả định lượng: biểu đồ khi có từ ba điểm dữ liệu trở lên; một số đơn lẻ thì để thành con số lớn đặt cạnh nghĩa của nó.
- Số chỉ cần tra ngược được trong bảng nguồn nội bộ. **Trên hình không ghi nguồn**, không ghi đường dẫn, không ghi số hiệu văn bản.
- Không bịa số, không bịa trích dẫn, không bịa chi tiết triển khai.
- Video không có speaker notes: toàn bộ lời giải thích nằm ở lời bình (âm thanh). Trên hình chỉ để nhãn.

## 6. Luật cho đề tài AI và kỹ thuật phần mềm

- Nói bài toán trước khi nói kiến trúc.
- Tách kiến trúc tổng thể khỏi chi tiết triển khai.
- Nêu rõ phần tự làm và các quyết định kỹ thuật.
- Nói rõ đánh đổi và giới hạn.
- Trình bày cách đánh giá trước khi trình bày kết quả.
- Sơ đồ có nhãn rõ, không trang trí thừa.

## 7. Kiểm chất lượng

- Render toàn bộ video rồi xem hết, không xem từng cảnh rời.
- Kiểm tràn chữ, ảnh bị cắt, cỡ chữ, canh lề, tương phản, khoảng trắng.
- Sơ đồ phải đọc được ở cỡ hiển thị thật.
- Đối chiếu mọi con số với bảng nguồn nội bộ trước khi chốt.
- Sửa bố cục rồi render lại.
- Bàn giao: **MP4 1920×1080** + mã nguồn Remotion dựng lại được. **Không** bàn giao PPTX hay PDF.
- Xuất được tệp không phải bằng chứng video đã đạt.
