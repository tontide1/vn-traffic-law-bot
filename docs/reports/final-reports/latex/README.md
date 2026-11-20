# Mẫu báo cáo KLTN (IUH – Khoa CNTT) bằng LaTeX

Bản LaTeX của `../Mau bao cao KLTN_DS.docx` — mẫu báo cáo khóa luận tốt nghiệp
năm 2026, ngành Khoa học dữ liệu, Trường Đại học Công nghiệp TP. Hồ Chí Minh.

## Tệp

| tệp | nội dung |
|---|---|
| `main.tex` | toàn bộ mẫu: bìa Việt/Anh, Abstract, Tóm tắt, Lời cảm ơn, 3 trang nhận xét, mục lục, danh mục hình/bảng, danh mục viết tắt, chương 1–5, tài liệu tham khảo, phụ lục, nhật ký làm việc |
| `hinh/logo-iuh.png` | logo tách từ `word/media/image1.png` của bản Word |
| `main.pdf` | bản biên dịch tham chiếu (32 trang) |

## Biên dịch

Cần XeTeX/LuaTeX vì dùng `fontspec`; **không** dùng `pdflatex`.

```bash
cd docs/reports/final-reports/latex
~/.local/bin/tectonic -X compile main.tex     # Arch, bản tĩnh
# hoặc
latexmk -xelatex -interaction=nonstopmode main.tex
```

Mẫu dùng Times New Roman; máy không có font này thì `main.tex` tự rơi về
Liberation Serif (metric-compatible, bố cục gần như không đổi).

## Cần thay khi viết báo cáo thật

- Tên sinh viên: hai dòng `HỌ VÀ TÊN SINH VIÊN 1/2` ở bìa Việt, hai dòng
  `FULLNAME OF THE ...` ở bìa Anh, và `\runningfoot` (footer mọi trang).
- Tên đề tài: tiêu đề trên hai bìa, dòng `GUIDANCE AND SAMPLE ...` ở trang
  Abstract, và `pdftitle` trong `\hypersetup`.
- Ngành, giảng viên hướng dẫn, năm: các dòng tương ứng trên bìa và trang đầu.
- Header: `\runninghead`.
- Logo: thay `hinh/logo-iuh.png`, giữ tỉ lệ 241:68,7 hoặc sửa `width=8.5cm`.

## Ánh xạ style Word → LaTeX

| style trong Word | LaTeX |
|---|---|
| Heading 1 (`CHƯƠNG n`) | `\chapter{TÊN CHƯƠNG}` |
| Heading 2 (`n.m`) | `\section{}` |
| Heading 3 (`n.m.k`) | `\subsection{}` |
| Heading 4 (`n.m.k.l`) | `\subsubsection{}` |
| Content | đoạn văn thường: 13 pt, dãn 1,5, không thụt đầu dòng |
| Bullet | `itemize` |
| Caption | `\caption{}` hoặc `\captionof{}` (tự gắn số chương) |
| CoverB, Heading1N | `\chapter*{}` (đề mục cấp chương, không số) |
| Table Grid | `tabularx` kẻ đầy đủ |

Số chương/mục, mục lục, danh mục hình/bảng, số trang đều tự sinh. Muốn thêm
hình: `\begin{figure}` với `\caption{}`; bảng: `\caption{}` đặt **trên**
`tabularx`.

## Đã sửa so với bản Word

- **Caption tự sinh.** Bản Word bị lỗi field, hiện `Hình ĐỊNH DẠNG.1` /
  `Bảng ĐỊNH DẠNG.1`; LaTeX ra `Hình 2.1` / `Bảng 2.1` và tự cập nhật hai danh
  mục.
- **Mục lục, danh mục hình/bảng** sinh từ cấu trúc, không còn các dòng tĩnh
  lệch số trang.
- **Đánh số trang.** Bản Word để trống footer ở phần đầu/phụ lục và có section
  đánh chữ cái `a, b, c` nhưng footer không in số. Bản LaTeX đánh La Mã cho
  phần đầu (i–xi) và Ả Rập liên tục từ chương 1 (1–19).
- **Bỏ viền trang trí WordArt** ở bìa tiếng Việt (không có tương đương trong
  XeTeX); khung bìa tiếng Anh vẫn giữ.
- **Bỏ trang trắng** do page break thủ công (bản Word có một trang trắng ở giữa)
  và **một trong hai bìa tiếng Việt giống nhau** của bản Word (trang có viền và
  trang không viền); bản LaTeX giữ một bìa.
- Giữ nguyên văn bản hướng dẫn của trường, kể cả lỗi chính tả (`thường
  xudyên`, `đạo v…`) và dòng `... IN 2020` ở trang Abstract.

## Lưu ý

- Bản Word không đánh số trang phụ lục; nếu muốn bỏ số ở phần sau, xoá
  `\fancyfoot[R]` trong `\backpagesetup`.
- Một số bản Times New Roman (`ttf-ms-fonts` trên Arch) làm bước trích xuất văn
  bản từ PDF đổi dấu `;` thành U+037E (trông vẫn là `;`, chỉ sai khi copy/search).
  Dùng Liberation Serif nếu cần trích xuất sạch.
- Cỡ chữ, lề, dãn dòng đang theo đúng mẫu: A4, lề trên/dưới 3 cm, trái 3,5 cm,
  phải 2 cm; Times New Roman 13 pt; dãn dòng 1,5; Heading 1 14 pt, Heading 2–4
  13 pt.
