# Cross-review ticket 09 (parser làm sạch) — mắt thứ hai, chỉ đọc

Người review: opencode (wA:p3). Phạm vi: diff chưa commit của pi trên
`provision_parser.py`, `vbpl_html_parser.py`, `vbpl_pdf_parser.py`,
`tests/test_vbpl_html_parser.py`, `tests/fixtures/provision_ids_html.json`
(đọc tại trạng thái cây lúc review; pi còn đang sửa lặt vặt).
KHÔNG sửa file nào trong repo. Chạy nhẹ trên Ubuntu: pytest 141 passed,
ruff sạch (bằng chứng ở §5).

## Kết luận nhanh

Không phát hiện lỗi nghiêm trọng. Chữ pháp lý được bảo toàn tuyệt đối
(tự đối chiếu cũ/mới 25 file: 0 text mất/không giải thích được, §5).
Hai phát hiện đáng chú ý nhất đều ở mức trung bình (chi tiết §1, §2).
Test có cắn thật, không weaken test cũ (§5).

## 1. [Trung bình] Gom tiêu đề có thể nuốt dòng không phải tiêu đề

`_title_of_chapter` (provision_parser.py) gom mọi dòng sau Chương/Mục chỉ cần:
kind text, không quoted/annex/struct, và **không có ký tự thường nào**
(`any(ch.islower() for ch in line)`). Dòng chỉ gồm số hoặc ký hiệu
(không có chữ thường) bị nuốt thành tiêu đề, không còn node riêng:

```
$ uv run python3 -c "...classify_text_blocks([('text','Chương I'),('text','123'),...])"
== E dong so sau Chuong
   chapter ... | Chương I        # title == "123", dòng "123" mất node riêng
```

- Không mất chữ (text nằm trong `title`, cổng `test_no_source_block_lost` vẫn
  xanh) và không sai ID, nhưng sai ngữ nghĩa nếu dòng đó là số trang còn sót,
  dòng phân cách, hay nội dung thật viết hoa toàn bộ.
- Hai cổng hiện có KHÔNG bắt được ca này (title non-empty + text-in-title đều
  thỏa). Trên 25 file HTML không có ca nào (kiểm bằng tay output), nhưng nhánh
  PDF gộp dòng theo lề nên rủi ro cao hơn — đề nghị khi chạy Arch (ô PDF chưa
  tick) audit thêm: mọi `title` phải là tiêu đề thật, không phải số/ký hiệu.
- Đề xuất nhỏ (không bắt buộc): chỉ gom dòng có ít nhất một ký tự chữ hoa
  (`any(ch.isupper() ...)`), để dòng "123"/"---" rơi về preamble.

## 2. [Trung bình] ~270 node quoted đổi parent Khoản→Điểm: đúng hướng, nhưng là
   thay đổi hành vi ngoài ticket cần ticket 16 biết

So cũ/mới có alignment đúng (difflib, không zip thô) trên 25 file: mọi parent
đổi đều là content Khoản→Điểm (vd 184/2025 Điều4.Khoản3: 53 node;
09/2025: 23; 72/2025: 25; 168: 14 gồm các dòng trích Điều 52). Kiểm tay ca
184 Điều4.Khoản3.Điểma (`a) Sửa đổi, bổ sung khoản 1 như sau:` + quote
`“1. Những người sau đây…`): quote mới gắn vào **chỉ thị Điểm mở quote**,
cũ gắn Khoản3 — mới trung thực hơn với cấu trúc và tốt cho ticket 16.

Nhưng có kẽ hở đi kèm: `item_open` (Điểm kết thúc ":") không bao giờ reset khi
vùng quote đóng — chỉ reset ở struct tiếp theo. Ca kích hoạt cần: quote kết
thúc mà dòng sau là đoạn không đánh số (không phải chỉ thị/khoản/điều mới),
đoạn đó sẽ dính nhầm vào Điểm-chỉ thị cũ. Trong văn bản sửa đổi thật, sau quote
luôn là chỉ thị tiếp theo (có đánh số) nên chưa thấy ca nào trên 25 file;
đề nghị ticket 16 khi duyệt parent của node quoted thì để ý.

Liên quan: `_inside_item_run` bỏ qua **mọi** block quoted khi nhìn trước, kể cả
dòng quoted trông như head cấu trúc — lookahead có thể xuyên qua head-quoted
sang vùng xa. Chưa có ca thật; cơ chế đã rõ, ghi nhận để ticket 16 đối chiếu.

## 3. [Thấp] Mẫu chữ ký là substring, không phải khớp nguyên dòng

`_signature_line`: `next((line for line in _SIGNATURE_LINES if line in text))`
— bảng cuối chứa "(Đã ký)" **giữa text** cũng thành annex (đã thử:
`'Số liệu (Đã ký) xác nhận'` → annex + log). Có guard bù (chỉ bảng, chỉ block
cuối) và là quyết định (a) của chủ dự án; nhưng việc pi vừa thêm `"(đã ký)"`
thường đang **nới rộng** matching theo hướng ngược ADR-0017 (khớp nguyên dòng).
Đề nghị giữ nguyên tắc: chỉ mở rộng đúng 2 chuỗi liệt kê, không thêm biến thể
hoa/thường khác nếu 336 còn kiểu gõ thứ ba.

Phát hiện kèm theo (drift text-vs-code, nhẹ): `## Comments` đoạn cũ viết
"336 gõ `(đã ký)` thường nên **vẫn là node table**" và "16 bảng giữ kind" —
code + test hiện tại đã cắt 336 thành annex (test
`test_signature_table_at_end_becomes_annex_and_logged` gồm 336, suite xanh;
`test_table_count...` chốt **15 table + 3 annex = 18**). Đoạn prose đó đã lỗi
thời, nên sửa cho khớp.

## 4. [Thấp] Lặt vặt khác

- Schema docstring ghi `title` = None khi không có tiêu đề, nhưng code **bỏ hẳn
  key** (`if title:`). Mọi chỗ dùng `.get("title")` nên vô hại; nên cho code
  khớp schema hoặc ngược lại.
- Footer: đã thử H (thiếu dòng đầu ở cuối → giữ, log rỗng), I (footer dạng bảng
  → giữ), partial-order — đều fail-safe đúng hướng (giữ chứ không bỏ).
- `owners`: code đúng (độ dài = số block trước cắt; tail nhiễu = None; consumed
  → node Chương/Mục; `assert next(nodes,None) is None` khớp vì mỗi block cho
  đúng 1 node). Footnote marker trong block tiêu đề → node Chương (không id,
  parent None, không crash); marker trong block nhiễu → bỏ qua (`if node is
  not None`). Test 41-VBHN footnote vẫn xanh.
- Ngoài phạm vi 09 nhưng liên quan cổng "không mất chữ": `_cut_signature`
  (HTML, ticket 06) cắt bảng Nơi nhận **trước seam** nên `test_no_source_block_lost`
  không bao quát; nhiễu PDF trong `_is_noise` bỏ không nhật ký — ticket đã tự
  khai ở lệch #3 (cần ticket riêng). Ghi nhận để cổng Arch khỏi hiểu lầm phạm vi.

## 5. Test có cắn thật, không weaken — bằng chứng

- `pytest tests/test_vbpl_html_parser.py -q` → **141 passed**;
  `ruff check .` → **All checks passed** (Ubuntu, 07–08/10/2026).
- Weaken: toàn bộ diff test chỉ có **1 dòng xóa** và đó là dòng docstring
  (`Dòng tên chương rơi vào preamble...` → diễn đạt `title`); mọi assert cũ
  giữ nguyên.
- Bite (chạy cùng input tổng hợp trên code HEAD cũ tải từ git, không sửa repo):
  old gắn cả hai đoạn vào Khoản1, new gắn đúng Điểma/Điểmb — các test đoạn nối
  đỏ trên code cũ. Tương tự: title test đỏ (code cũ không có key `title`),
  footer test đỏ (code cũ giữ footer), table test đỏ (code cũ gắn Điều).
- `test_provision_ids_unchanged_vs_snapshot`: fixture 25 dòng/7041 ID, assert
  count + sha256 từng file — mọi đổi ID đều đỏ; `doc_id_of` khớp fixture.
- `test_table_count_and_docs_match_measured_html` (15/3) trùng phủ một phần với
  test annex theo file, nhưng là tripwire toàn corpus — giữ là hợp lý.
- `test_no_source_block_lost` dùng private helper để dựng lại đúng biên seam
  (có comment giải thích) — không lặp logic cần kiểm; assert span-level.
- Tự chạy đối chiếu cũ/mới 25 file (old tải từ HEAD vào /tmp, ngoài repo):
  text dropped chỉ thuộc {3 dòng footer} ∪ {preamble thành title} ∪ {table→annex
  giữ text}; text added chỉ là 3 node annex — **0 ca không giải thích được**.
  Parent/address đổi có alignment ≈271, toàn bộ là Khoản→Điểm đúng hướng (§2).

## 6. Không vi phạm ADR-0017

Không LLM; `_trailing_noise` so sánh `!=` nguyên dòng + đúng thứ tự + cuối văn
bản; chữ ký giới hạn (bảng, block cuối) — chỉ lưu ý substring ở §3.
`_apply_errata` tách từ closure thành hàm module: logic **đồng nhất**
(so từng dòng), chỉ thêm tham số `doc_id`. Không đường nào sửa chữ pháp lý
ngoài errata. ID không đổi (snapshot xanh).

## Chưa kiểm chứng (cần Arch, đúng như ticket để ngỏ ô #8–#9)

`tests/test_pdf_only_units.py`, `tests/test_vbpl_pdf_parser.py`: nhánh PDF
dùng chung luật mới (owners đã đấu nối đúng trong `parse_vbhn_pdf`) nhưng chưa
chạy ở đây; đặc biệt cần hai cổng tập-ID + không-mất-chữ cho PDF và audit
title (§1) trên đoạn PDF.
