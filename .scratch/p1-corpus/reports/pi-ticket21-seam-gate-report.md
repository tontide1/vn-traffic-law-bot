# Ticket 21 — Cổng "không mất chữ" mức DÒNG cho nhánh PDF (báo cáo)

Trạng thái: **xong**, chạy đủ trên máy Arch/Omarchy 08/10/2026 (worktree `.worktrees/t13`).
Không commit/add/push; chỉ sửa `corpus/seam_gate.py` + `tests/test_seam_gate.py` + tệp ticket/report
(đúng ràng buộc của kiến trúc sư).

Bản ghi chính thức: `.scratch/p1-corpus/issues/21-pdf-block-seam-gate.md` (`## Comments`).
**Chọn chỗ ghi:** ticket **mới 21**, không ghi vào ticket 17 — ticket 17 là bản ghi P1 đã đóng băng,
còn đây là việc mới đúng như `HANDOFF.md` mục 8 khuyến nghị ("mở ticket nhỏ").

## 1. Hàm mới

`src/traffic_law_chatbot/corpus/seam_gate.py`:

```python
pdf_block_violations(
    pages: Sequence[tuple[int, Sequence[str]]],   # (số trang, dòng thô) từ _pages
    nodes: Sequence[dict],                        # output parse_vbhn_pdf (đọc text + title)
    log: Sequence[dict],                          # nhật ký làm sạch của chính lần parse đó
    page_errata: dict[int, list[str]] | None = None,   # _PAGE_ERRATA[doc_id]
    text_errata: Mapping[str, str] | None = None,      # {**_ERRATA, **_ERRATA_SUBSTR}
) -> list[str]
```

Hàm thuần (không đọc registry/parser): với mỗi trang, mọi dòng thô đã chuẩn hoá khoảng trắng phải được
kế toán bởi hợp của (a) chữ trong provision/node (`text` + `title`), (b) dòng trong nhật ký làm sạch,
(c) dòng chép trong errata trang, (d) chữ sau khi áp errata chữ đã đối chiếu. Vi phạm trả về kèm
**số trang + dòng nguyên văn** (đã chuẩn hoá để tìm lại được).

**Phạm vi cổng (ghi rõ vì ảnh hưởng cách đọc số):**
1. **Một chiều** — mọi dòng nguồn phải được kế toán. Chiều ngược không phải bất biến: `_apply_errata`
   được phép sửa chữ đã đối chiếu, và parser chỉ ghép lại dòng nguồn nên không tự thêm chữ.
2. **Node không mang số trang** (parser gộp đoạn qua trang) ⇒ chữ của node đối chiếu **toàn văn bản**;
   số trang trong báo cáo là trang của **dòng bị bỏ**. Hệ quả: dòng bị bỏ mà chữ y hệt có ở đoạn khác
   thì cổng không bắt được (ca trùng chữ ở NĐ 168 — cổng provision/đối chiếu hai nguồn phụ trách).
   Muốn theo trang phải cho `parse_vbhn_pdf` mang provenance trang: **ngoài phạm vi ticket này**.
3. Trang có **khoá** trong `page_errata` bị bỏ qua toàn bộ: danh sách có nội dung = trang đã thay bằng
   bản chép từ ảnh; danh sách rỗng = trang bỏ có chủ đích (manifest lưu ý 10) — `pdf_page_violations`
   phụ trách trang đó.
4. Chữ số nhỏ `\x00N\x01` được parser **giữ** (số mũ, số chỉ lệch dãy) hoặc **bỏ** (số chỉ footnote),
   nên cổng so **hai dạng** (ký hiệu → chữ số; và bỏ mọi chữ số). Đổi lại, cổng không bắt dòng **chỉ**
   khác chữ số.
5. Chỉ áp được cho PDF parser **parse trọn**; 9 part làm parser raise thì cổng chưa chạy được (việc của
   các ticket parser đã mở ở ticket 13).

## 2. Chạy đủ trên Arch: 22 part, 1.700 trang, 59.908 dòng — **0 vi phạm**

Quét mọi PDF đã nạp (17 part nhóm `vbpl_pdf` trong registry + 14 part nhóm cặp nguồn ticket 13), mỗi
part parse một lần **kèm nhật ký**, rồi chạy cổng trên chính lần parse đó:

| Nhóm | Part parse được | Trang | Dòng | Trang errata | Vi phạm |
|---|---|---|---|---|---|
| registry `vbpl_pdf` (17 part) | 17 | 1.504 | 52.414 | 12 | **0** |
| cặp nguồn ticket 13 (14 part) | 5 (336/2025, 12/2025#p1, 12/2025#p2, 105/2026, 65/2024) | 196 | 7.494 | 1 | **0** |
| **tổng** | **22** | **1.700** (trừ 13 trang errata ⇒ **1.687 trang kiểm dòng**) | **59.908** | 13 | **0** |

⇒ **Không có vi phạm thật nào để báo nguyên văn.** Ba "suýt vi phạm" khi dựng cổng đều là **lỗi của
cổng**, đã sửa (ghi lại vì là bài học cho người đọc số sau này):
- `74/2026/VBHN`: 5 dòng tiêu đề Chương ("QUY ĐỊNH CHUNG", "TỐC ĐỘ THIẾT KẾ CỦA ĐƯỜNG BỘ;…",
  "HIỆU LỰC THI HÀNH") bị báo oan — parser giữ tiêu đề ở key `title`, không nằm trong `text` ⇒ cổng
  tính cả `title` là đã giữ.
- `58/VBHN-BXD#p2`: 57 dòng ở trang 27 (mẫu GMS tiếng Anh) bị báo oan — trang này **bỏ có chủ đích**,
  `_PAGE_ERRATA[..., 27] = []` (danh sách **rỗng**) ⇒ cổng phải bỏ qua mọi trang **có khoá** trong
  errata, kể cả giá trị rỗng.
- `36/2024/TT-BYT` trang 1: 1 dòng "hạng Cl, C, DI, D2, D, BE, CIE, CE, DIE, D2E và DE. `\x001\x01`
  //È IƯ" bị báo oan — chữ số nhỏ ở đây được parser **giữ** (số chỉ lệch dãy) nên dạng so thứ hai
  (bỏ chữ số) mới khớp.

Chưa áp được cổng (parser raise — không phải vi phạm cổng): `184/2025` (`Điều20.Khoản2`), `13/2025#p1`
(`Điều1.Khoản1`), `13/2025#p2` (`Điều1`), `72/2024` (`Điều29.Khoản1`), `72/2025` (`Điều25.Khoản1`),
`168/2024` (`Điểm sai thứ tự`), `94/2026` + `236/2026` + `238/2026` (PDF scan không lớp text) — 9 part.

### Cách chạy lại (đoạn đo, không thêm file vào repo theo ràng buộc)

```python
# uv run python /tmp/t13/gate_totals.py     (script đo đã dùng; nội dung như dưới)
log = []
nodes = parse_vbhn_pdf(path, part_id, expected_pages=_pdf_page_count(path), log=log)
pages = [(n, [raw for *_x, raw in rows])
         for n, (_h, rows) in enumerate(_pages(path), start=1)]
pdf_block_violations(pages, nodes, log, _PAGE_ERRATA.get(part_id, {}),
                     {**_ERRATA.get(part_id, {}), **_ERRATA_SUBSTR.get(part_id, {})})
```

## 3. Test

`tests/test_seam_gate.py` (giữ nguyên mọi test cũ; **41 passed** trong 13,4 s):

| Test | Nội dung |
|---|---|
| `test_pdf_block_gate_passes_on_real_pdfs` (6 ca) | `74-VBHN`, `105/2026`, `62/2026`, `36-BYT`, `47/2024`, `51/2024#p4` — mỗi ca assert `== []` |
| `test_pdf_block_gate_real_cases_cover_the_five_situations` | bộ ca phải **thật sự** chạm: ô bảng theo `_NUM_FRAG_RE`, dòng OCR hỏng "//È IƯ", nhiễu có trang trong nhật ký, trang trong `_PAGE_ERRATA`, trang thường |
| `test_pdf_block_gate_bites_when_a_logged_line_disappears` | **ca ÂM trên dữ liệu thật** (`105/2026`): bỏ đúng một mục nhật ký ⇒ **đúng một** vi phạm, đúng trang, chứa nguyên văn dòng đó |
| `test_pdf_block_gate_union_of_accounted_sources` | hợp ba nguồn + errata chữ + trang errata rỗng (fixture tổng hợp) |

Sáu PDF thật được chọn để phủ 5 tình huống mà vẫn nhẹ (~13 s cho cả file): trang thường, trang có bảng
(47-BGTVT tr.65 có 5 dòng ô-bảng), trang header/số trang Công báo, trang `_PAGE_ERRATA`
(51-BGTVT#p4 tr.95), trang lớp OCR hỏng (36-BYT tr.1).

## 4. Việc còn lại / câu hỏi

1. **Cổng chưa phủ 9 part parser raise.** Muốn cổng mức dòng phủ hết 25 part thì phải sửa parser trước
   (hook `prov-content`/`annex` + luật dòng "3." đứng riêng — đã nêu ở ticket 13; 3 PDF scan cần OCR).
   Kiến trúc sư muốn tôi mở ticket cho phần nào trước?
2. **Provenance trang cho node**: nếu muốn cổng bắt cả ca "dòng bị bỏ nhưng chữ trùng ở đoạn khác" thì
   phải cho `parse_vbhn_pdf` gắn số trang vào paragraph/node (thay đổi parser dùng chung, có test riêng).
   Hiện tôi **không** làm vì ràng buộc ticket chỉ cho sửa `seam_gate.py` + test. Có mở ticket không?
3. Cổng có nên chạy như một bước trong `build.py` (chặn dựng artifact khi có vi phạm) hay chỉ là công cụ
   đo? Hiện là hàm thuần + test, chưa nối vào bộ dựng (và ticket này không cho sửa `build.py`).
