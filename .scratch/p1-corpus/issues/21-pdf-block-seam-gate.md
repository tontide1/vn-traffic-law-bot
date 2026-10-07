# 21: Cổng "không mất chữ" mức DÒNG cho nhánh PDF (cổng làm sạch)

**What to build:** Cổng "không mất chữ" của nhánh PDF hiện chỉ ở mức TRANG
(`seam_gate.pdf_page_violations`: "trang đọc được = trang parse + trang trong errata"), nên một dòng bị
`_is_noise`/`_read_line` bỏ **mà không vào nhật ký** vẫn lọt qua. Đây đúng lớp lỗi mà nhánh HTML đã đóng
bằng `html_tail_cut_violations` (ticket 09).

Thêm hàm thuần `pdf_block_violations(pages, nodes, log, page_errata, text_errata)` vào
`corpus/seam_gate.py`: với mỗi trang, mọi dòng thô (đã chuẩn hoá khoảng trắng) phải được kế toán bởi hợp
của (a) chữ trong provision/node (`text` và `title`), (b) dòng trong nhật ký làm sạch, (c) dòng chép trong
errata trang, (d) chữ sau khi áp errata chữ đã đối chiếu (`_ERRATA`/`_ERRATA_SUBSTR`). Trả về danh sách vi
phạm kèm **số trang + dòng nguyên văn**.

Cổng là cổng **phát hiện**, không phải cổng để vá: phát hiện dòng bị mất thật thì báo nguyên văn cho kiến
trúc sư, KHÔNG tự sửa parser.

**Đọc trước:** `docs/adr/0017-clean-corpus-at-parser-boundary.md` (mục "Cổng kiểm chứng"), `HANDOFF.md`
mục 8, `docs/corpus/manifest.md` lưu ý 10 (quy ước `_PAGE_ERRATA`), ticket 09 (cổng mức block nhánh HTML).

**Blocked by:** 17.

**Status:** done

- [x] Hàm thuần trong `corpus/seam_gate.py` kiểm mức dòng, trả vi phạm kèm trang + dòng
- [x] Test bằng **trang thật** (6 PDF nhỏ: trang thường, trang có bảng, trang có header Công báo, trang `_PAGE_ERRATA`, trang lớp OCR hỏng) — 0 vi phạm
- [x] Ca ÂM trên dữ liệu thật: bỏ một dòng khỏi nhật ký ⇒ cổng báo đúng trang + đúng dòng
- [x] Báo cáo trong `## Comments`: phạm vi cổng, số trang/dòng đã kiểm, mọi vi phạm thật
- [x] `ruff check .` sạch; test không cần GPU/mạng

## Comments

### Báo cáo (08/10/2026, máy Arch/Omarchy; pi trong worktree `.worktrees/t13`)

Báo cáo đầy đủ: `.scratch/p1-corpus/reports/pi-ticket21-seam-gate-report.md`.

**Chọn chỗ ghi:** ticket **mới 21** (không ghi vào ticket 17) — ticket 17 là bản ghi đã đóng băng của P1,
còn đây là việc mới đúng như `HANDOFF.md` mục 8 khuyến nghị ("mở ticket nhỏ").

**Hàm mới:** `pdf_block_violations(pages, nodes, log, page_errata=None, text_errata=None)` trong
`src/traffic_law_chatbot/corpus/seam_gate.py` (hàm thuần, không đọc registry/parser). Đầu vào:
`pages` = `(số trang, các dòng thô)` từ `vbpl_pdf_parser._pages`; `nodes` = output `parse_vbhn_pdf`;
`log` = nhật ký làm sạch của chính lần parse đó (mục có `position` "page N …" thuộc trang N, mục
`end_of_document` thuộc toàn văn bản); `page_errata` = `_PAGE_ERRATA[doc_id]`; `text_errata` =
`{**_ERRATA[doc_id], **_ERRATA_SUBSTR[doc_id]}`.

**Phạm vi cổng (đọc kỹ trước khi tin số):**
1. Kiểm **một chiều**: mọi dòng nguồn phải được kế toán (hướng mất chữ). Chiều ngược lại không phải bất
   biến: `_apply_errata` được phép sửa chữ đã đối chiếu, và parser chỉ ghép lại dòng nguồn nên không thể
   tự thêm chữ.
2. Node **không mang số trang** (parser gộp đoạn qua trang), nên chữ của node được đối chiếu **toàn văn
   bản**; số trang trong báo cáo là trang của **dòng bị bỏ**. Hệ quả đã biết: một dòng bị bỏ mà chữ y hệt
   có ở đoạn khác thì cổng không bắt được (ca trùng chữ đã gặp ở NĐ 168 — cổng provision/đối chiếu hai
   nguồn phụ trách). Muốn theo trang phải cho `parse_vbhn_pdf` mang provenance trang — ngoài phạm vi ticket.
3. Trang có **khoá** trong `page_errata` được bỏ qua toàn bộ: danh sách có nội dung = trang đã thay bằng bản
   chép từ ảnh; danh sách rỗng = trang bỏ có chủ đích (manifest lưu ý 10) — `pdf_page_violations` phụ trách.
4. Chữ số nhỏ (`\x00N\x01`) được parser **giữ** khi là chữ số mũ/số chỉ lệch dãy và **bỏ** khi là số chỉ
   footnote, nên cổng so hai dạng (ký hiệu → chữ số; và bỏ mọi chữ số) để không báo oan. Đổi lại cổng không
   bắt được dòng **chỉ** khác chữ số (việc của cổng provision và cổng đối chiếu hai nguồn).
5. Chỉ áp được cho PDF mà parser **parse trọn**; PDF làm parser raise (9 part, xem dưới) thì cổng chưa chạy
   được — đó là việc của các ticket parser đã mở ở ticket 13.

**Chạy đủ trên Arch — 0 vi phạm.** Quét **mọi** PDF đã nạp (17 part nhóm `vbpl_pdf` trong registry + 14 part
nhóm cặp nguồn của ticket 13), mỗi part parse một lần kèm nhật ký:

| Nhóm | Part parse được | Trang đã kiểm | Dòng đã kiểm | Vi phạm |
|---|---|---|---|---|
| registry `vbpl_pdf` (17 part) | 17 | 1.504 | 52.414 | **0** |
| cặp nguồn ticket 13 (14 part) | 5 (336/2025, 12/2025#p1, 12/2025#p2, 105/2026, 65/2024) | 196 | 7.494 | **0** |
| **tổng** | **22** | **1.700** (trừ 13 trang errata ⇒ 1.687 trang kiểm dòng) | **59.908** | **0** |

Không có vi phạm thật nào để báo nguyên văn. Hai lần "suýt vi phạm" khi dựng cổng đều là **lỗi của cổng**,
đã sửa và ghi lại vì đều là bài học:
- 74/2026/VBHN: 5 dòng tiêu đề Chương ("QUY ĐỊNH CHUNG", "HIỆU LỰC THI HÀNH"…) bị báo oan vì parser giữ
  tiêu đề ở key `title`, không nằm trong `text` ⇒ cổng đã tính cả `title` là đã giữ.
- 58/VBHN#p2 (57 dòng trang 27) và 36-BYT (1 dòng trang 1): trang 27 là mẫu GMS tiếng Anh **bỏ có chủ đích**
  (`_PAGE_ERRATA[..., 27] = []`) nên cổng phải bỏ qua mọi trang **có khoá** trong errata, kể cả danh sách
  rỗng; và dòng OCR "hạng Cl, C, DI, D2, D, BE, CIE, CE, DIE, D2E và DE. \x001\x01 //È IƯ" (chữ số nhỏ được
  parser **giữ**) cần dạng so thứ hai bỏ chữ số.

**Chưa áp được cổng (parser raise, không phải vi phạm cổng):** 184/2025 (`Điều20.Khoản2`), 13/2025#p1
(`Điều1.Khoản1`), 13/2025#p2 (`Điều1`), 72/2024 (`Điều29.Khoản1`), 72/2025 (`Điều25.Khoản1`), 168/2024
(`Điểm sai thứ tự`), 94/2026 + 236/2026 + 238/2026 (PDF scan không lớp text) — 9 part, đã ghi ở ticket 13
với đề xuất hook `prov-content`/`annex` và OCR.

**Test.** `tests/test_seam_gate.py` (cùng file, giữ nguyên các test cũ):
- 6 ca thật, mỗi ca assert `pdf_block_violations(...) == []`: `74-VBHN`, `105/2026`, `62/2026`, `36-BYT`,
  `47/2024`, `51/2024#p4` (~13 s cả file).
- 1 test chứng minh bộ ca **thật sự chạm** đủ năm tình huống (ô bảng theo `_NUM_FRAG_RE`, dòng OCR hỏng
  "//È IƯ", nhiễu có trang trong nhật ký, trang trong `_PAGE_ERRATA`, trang thường) — nếu không, test trên
  là vô nghĩa.
- 1 ca **ÂM** trên dữ liệu thật (`105/2026`): bỏ đúng một mục nhật ký ⇒ cổng trả **đúng một** vi phạm, đúng
  trang và chứa nguyên văn dòng đó.
- 1 test hợp ba nguồn + errata chữ + trang errata rỗng (fixture tổng hợp).
- `uv run --extra dev ruff check .` sạch; toàn bộ `tests/test_seam_gate.py` = 41 passed (13,4 s).
