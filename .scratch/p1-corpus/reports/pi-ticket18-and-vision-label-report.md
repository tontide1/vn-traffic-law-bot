# Báo cáo việc 1–3 (nhãn bảng vision + ticket 18 + danh sách việc ticket 17)

Máy: **Ubuntu** (HTML + `pdftotext` vài trang; không chạy PDF nặng, không embedding).
**Không commit, không `git add -A`, không push.** File của tôi: `corpus/vision_extract.py`,
`tests/test_vision_extract.py`, `retrieval/chunk_index.py`, `tests/test_chunk_index.py`,
`## Comments` ticket 17 + 18. Không đụng `chunker.py`/`invariants.py` (omp đang review chéo),
không đụng `common_names.py`/`legal_address.py`/`cross_references.py`/`build.py`.

## VIỆC 1 — kiểm nhãn "Bảng N" (nợ ticket 08) — XONG

Thêm cạnh `check_numbers` trong `vision_extract.py`:

- `source_table_labels(text)`: nhãn "Bảng N" có ở **text layer nguồn** (theo thứ tự);
- `extracted_table_labels(body)`: nhãn của **phần thân** bản trích — chỉ tính dòng nhãn
  đứng ngay trước mỗi bảng Markdown, **bỏ qua front-matter và dòng tiêu đề `#`** (đúng cái
  bẫy đã làm `auto_check` pass nhầm);
- `check_table_labels(body, source_text)`: nhãn có ở nguồn mà thiếu trong thân;
- nối vào cả hai đường (`extract`, `assemble`) → `build_artifact(..., missing_labels=...)`:
  thiếu nhãn ⇒ `auto_check: needs-review` (không index) và ghi thẳng vào mục "Kiểm tự động"
  của artifact.

Test (`tests/test_vision_extract.py`, 5 test mới; tổng 8):
`test_check_table_labels_bat_ban_trich_thieu_ca_mot_bang` dùng chuỗi thật của bản CŨ
(tiêu đề "Bảng 1 + Bảng 2", thân chỉ có bảng Bảng 2) → `extracted_table_labels == ["2"]`
và `check_table_labels == ["1"]` ✓ (test đỏ với bản cũ đúng như yêu cầu);
`…bo_qua_nhan_trong_tieu_de_va_front_matter`; `…ban_moi_cua_74_dieu6_du_hai_bang`
(artifact hiện tại `== ["1", "2"]`, thiếu `== []`) ✓;
`test_build_artifact_missing_label_forces_needs_review` ✓;
`test_every_extracted_artifact_covers_the_source_table_labels` — chạy `pdftotext` trên
đúng trang của **cả 6 artifact** (`74 Điều 6` 2 nhãn, `74 Điều 11` 2 nhãn, 4 artifact khác
không có nhãn trong text layer) → không thiếu nhãn nào ✓.

Không gọi model, không viết code trích bảng, **không sửa** artifact trong
`docs/corpus/extracted/`.

## VIỆC 2 — ticket 18: BM25 trên chunk, áp trạng thái hiệu lực — CODE/TEST XONG (16 văn bản HTML)

`retrieval/chunk_index.py`: `ChunkIndex.build(chunks, rows=...)` lọc theo trạng thái rồi
dựng BM25; chunk giữ lại mang `status`, `via`, `repealed_payload`. Giao diện ticket 16 dùng
ngay (`status` ∈ con_hieu_luc/bi_bai_bo/bi_sua_doi, `status_via`, `status_inherited_from`;
thiếu `status` ⇒ còn hiệu lực). **Chunker không đọc trạng thái** (ADR-0016) — có test chứng
minh cùng tập ID chunk khi có/không có `status`.

**Quy tắc (đề xuất của tôi — cần anh duyệt, đã ghi ở Comments ticket 18):**

1. chunk của văn bản `index = false` không vào index;
2. provision hoặc **tổ tiên** `bi_bai_bo` ⇒ bỏ mọi chunk của provision đó (kể cả `~n`,
   `#tail` — cùng `provision_id` nên thừa hưởng trạng thái);
3. nếu **mọi** provision đóng góp phần thân đều `bi_bai_bo` (Khoản mà tất cả Điểm con bị
   bãi bỏ; Điều sửa đổi mà mọi đoạn trích bị bãi bỏ) ⇒ bỏ chunk — text của Điều/Khoản có
   con là Lời dẫn ở header, không tính là "còn sống";
4. còn lại thì index; nếu bản thân/tổ tiên/provision đóng góp thân là `bi_sua_doi` ⇒
   `status="bi_sua_doi"` + `via` (hợp mọi `status_via` liên quan) + `repealed_payload`
   (các provision bị bãi bỏ vẫn nằm trong chunk) để bước truy hồi ưu tiên provision mới và
   UI ghi chú.

Test `tests/test_chunk_index.py` (11 test): fixture cho từng luật (bãi bỏ, tổ tiên bãi bỏ,
mọi payload bị bãi bỏ, payload bị bãi bỏ một phần → giữ + ghi chú, `via`, văn bản
`index=false`, thiếu `status`) + **ca thật trên corpus**: đánh dấu
`168/2024/NĐ-CP:Điều6.Khoản9` bị bãi bỏ → chunk đó + chunk con biến mất và truy vấn "Không
chấp hành hiệu lệnh của đèn tín hiệu giao thông" không trả về nó; đánh dấu `bi_sua_doi` +
`via = ["238/2026/NĐ-CP:Điều2"]` → vẫn tìm thấy, chunk mang `status`/`via`; hai lần dựng
cùng thứ hạng; truy vấn bằng số hiệu văn bản ưu tiên đúng văn bản (≥4/5 chunk thuộc 168).

**Số đo 16 văn bản HTML** (trần mặc định ADR-0016): 1.512 chunk đem index (0 provision bị
bãi bỏ vì ticket 16 chưa bàn giao trạng thái) · dựng index **1,23 s** · RAM đỉnh 46,9 MB ·
chunk JSONL tương đương 3,23 MB (1,23 MB ký tự đem index) · một truy vấn **~11 ms** (chưa
cần tối ưu — ghi nhận, không tối ưu sớm). **12 đơn vị PDF chưa đo — chờ máy Arch.**

**14 truy vấn thử** (top-5 đầy đủ ở Comments ticket 18 và phần dưới): đúng ngay top-1 ở
10 câu (mũ bảo hiểm xe mô tô → `Điều7.Khoản2.Điểmh`; nồng độ cồn xe ô tô → `Điều6.Khoản11`;
xe máy chuyên dùng quá tốc độ → `Điều8.Khoản6.Điểma`; cấp/thu hồi chứng nhận đăng ký xe →
5/5 chunk `41/VBHN-BCA`; cơ sở đào tạo lái xe → `94/2026:Điều19.Khoản3`; xe đạp vi phạm →
`Điều9.Khoản1.Điểm*`; xử phạt trong hoạt động đường bộ → 5/5 chunk `336/2025`; trừ điểm →
`Điều34.Khoản7`; kiểm định xe cơ giới → `Điều40.Khoản1`; điều khoản chuyển tiếp →
`238/2026:Điều21` trong top-2), 4 câu còn lại top-1 vẫn liên quan nhưng **không phải văn
bản chủ trì**: "phục hồi điểm GPLX" → `73/2024:Điều23.Khoản5`, còn `65/2024/TT-BCA` hạng
**8**; "tuần tra, kiểm soát, xử lý vi phạm của CSGT" → `72/2024:Điều5.Khoản2` (#1) và
`73/2024/TT-BCA` (#2–#5); "hành vi đèn tín hiệu" không nêu loại xe → `Điều8.Khoản7` (cùng
hành vi có ở 4 Điều); "sát hạch, cấp GPLX" → `12/2025:Điều30.Khoản2.Điểm*` (đúng chủ đề).
Tra theo địa chỉ pháp lý vẫn không phải việc của BM25 (S1, ADR-0004) — không đặt làm tiêu chí.

**Ô đã tick**: "Provision bị bãi bỏ không xuất hiện…", "Test xếp hạng trên fixture nhỏ…",
"Hai lần dựng cho cùng thứ hạng…". **Ô chưa tick** (cần máy Arch): "đủ 19 đơn vị", "≥10 câu
trên toàn corpus (kể cả Luật VBHN và Thông tư PDF)", "thời gian/dung lượng toàn corpus".

## VIỆC 3 — danh sách việc CODE làm được trên Ubuntu cho ticket 17 — ĐÃ GHI

Đã thêm mục "Danh sách việc CODE làm được trên Ubuntu" vào `## Comments` ticket 17 (7 việc:
registry 12 văn bản PDF; điền ngày ban hành/hiệu lực 25 hàng `loaded=false` bằng
`document_meta.py`; nhật ký nhiễu PDF `_is_noise`; audit tiêu đề Chương/Mục PDF; cổng
"không mất chữ" cho phần cắt trước seam; mở rộng bộ bất biến chunk cho đơn vị PDF; bộ lọc
theo Điều nếu cần). **Chưa làm gì** — chờ anh duyệt rồi giao.

## Validation

```
$ uv run --extra dev pytest tests/test_chunk_index.py tests/test_chunk_search.py tests/test_vision_extract.py tests/test_bm25.py tests/test_tokenizer.py -q
31 passed
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
409 passed
$ uv run --extra dev ruff check .
All checks passed!
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected           # chưa chạy — chờ Arch
```

## Câu hỏi cần quyết / ghi chú

1. **Duyệt quy tắc trạng thái ở mục 3** của Việc 2 (bỏ chunk khi *mọi* provision đóng góp
   thân đều bị bãi bỏ; giữ + `repealed_payload` khi chỉ một phần) — đây là đề xuất của tôi
   như anh yêu cầu.
2. Khi ticket 16 bàn giao trạng thái thật, em sẽ **quét lại toàn bộ 1.512 chunk** để đếm tổ
   hợp trạng thái thật (kể cả ca "Khoản có một số Điểm bị bãi bỏ") và ghi vào Comments.
3. Ưu tiên provision mới khi `bi_sua_doi` hiện là **metadata** (`status`, `via`); chưa
   re-rank (việc P2, tune trên dev set).
4. `tests/test_amendments.py` (vùng opencode) đang có 1 dòng trống cuối file làm
   `git diff --check` báo — không phải file của em; `ruff check .` toàn repo hiện sạch,
   `tests/test_cross_references.py` đã xanh trở lại.
