# HANDOFF — 08/10/2026 (P1 Corpus, phiên trên máy Arch/Omarchy)

Bàn giao phiên điều phối. Kiến trúc sư: pi `w6:p1`; agent: pi `w6:p5`, opencode `w6:p7`, omp `w6:p3` (QA vision).
Đọc file này trước, rồi `MEMORY.md`, rồi ticket đang dở trong `.scratch/p1-corpus/issues/`.

## 1. Trạng thái một câu

P1 Corpus **gần xong**: đã nạp **đủ 19 đơn vị index** (16 văn bản HTML + 12 văn bản PDF), quan hệ sửa đổi/tham chiếu
và trạng thái hiệu lực **đã nối vào bộ dựng và đã chấm chéo độc lập**, tham số chunk **đã đóng băng** (512/768/1024).
Còn: dựng lại `docs/corpus/artifacts/` (bản trong repo **vẫn là bản cũ**, xem mục 6), ticket 18 (BM25 trên 19 đơn vị,
đang chạy), ticket 19 (nhúng + Qdrant), ticket 20 (PostgreSQL), ticket 13 (đối chiếu HTML↔PDF 11 văn bản).

`main` = `4bcd149`, **6 commit chưa push** (origin/main = `297c423`). Cây làm việc đang có việc dở của agent (mục 4).

## 2. Số chốt của Bản corpus (dùng để trích trong báo cáo)

| Đại lượng | Số |
|---|---|
| Đơn vị index | **19** (tương ứng 28 văn bản `index = true`; 38 hàng `loaded`; 50 hàng `documents.jsonl`) |
| Provision | **32.040** (11.879 ID duy nhất, **0 trùng**) |
| Quan hệ | **4.947** = 53 cấp văn bản + 1.059 sửa đổi + 3.835 tham chiếu (3.517 có `target_id`) |
| Trạng thái | 31.181 `con_hieu_luc` / 821 `bi_sua_doi` / 38 `bi_bai_bo` |
| Chunk (đã đóng băng) | **3.199**; trung vị 164; p90 377; p99 497; max 763; header > 2× thân 10,2%; 108 Khoản bị tách; 11 chunk tách trên 3 lá; 14 tail; 14 thân rỗng (câu luật ở header) |

Cổng đã qua trên **cây sạch** (`.worktrees/verify`): 4 file test bắt buộc **172 passed**; toàn bộ suite **538 passed**
(766,9 giây); `ruff check .` sạch. Trần chunk đóng băng 08/10/2026, số đo 3 cấu hình ở ADR-0016.

## 3. Đã commit trong phiên này

| Commit | Nội dung |
|---|---|
| `2c322dc` | nối parser PDF vào bộ dựng + quan hệ/trạng thái mức provision + hết cụt số hiệu (P1-15/16) |
| `5cbf2a0` | phân giải đích theo **đuôi địa chỉ** để ID mang tiền tố part `#pN` khớp được |
| `9bb78fd` | nạp đủ 19 đơn vị PDF, tiêu đề Mục sạch, `scripts/chunk_stats.py` (P1-17) |
| `62e2185` | cổng nhãn bảng nhận "Bảng số N" (điểm mù của `auto_check`, P1-08) |
| `fce10fb` | ADR-0016 số đo 19 đơn vị + đóng băng tham số; Comments ticket 17 |
| `4bcd149` | điểm trần sau "khoản này" thuộc khoản bao, không nhảy sang Điều sau (P1-15) |

Bốn lỗi thật do **kiến trúc sư** tìm ra (không agent nào tự nêu): parser PDF chưa nối vào bộ dựng; số hiệu cụt
`36/2024/TT-` ở gãy dòng (81 quan hệ mất link); **ID tiền tố part không khớp khi phân giải đích** (đơn vị 4 —
58/VBHN, 4.973 provision — mất sạch nhãn trạng thái, 195 địa chỉ có thật mà không giải được); danh sách điểm kiểu
"điểm b, c, d, đ, e, g khoản này" ra null kèm note sai.

Chấm chéo độc lập (omp, mẫu 100 quan hệ phân tầng, `random.Random(20261008)`): **99/99 ca phán được = ĐÚNG, 0 SAI**,
1 ca không đủ thông tin. Cơ chế errata PDF cũng đã QA bằng ảnh (3 lượt): không trang nào bị bỏ oan.

## 4. Việc đang chạy khi bàn giao

| Pane | Việc | Trạng thái |
|---|---|---|
| `w6:p7` opencode | (A) trích lại `27/VBHN-BXD` Điều 7 **giữ nhãn "Bảng số 1..4"** để cổng xanh (hiện **đúng 1 test đỏ** mang tính thiết kế: `test_every_extracted_artifact_covers_the_source_table_labels`); (B) thêm `sources` vào `documents.jsonl` (`_DOC_FIELDS`) | đang chạy |
| `w6:p5` pi | ticket 18: BM25 áp trạng thái trên 19 đơn vị + ≥10 truy vấn + `doc_indexed` hỗn hợp ⇒ `raise` + test `~n`/cây ba tầng (`scripts/bm25_status_report.py`) | đang chạy |
| `w6:p3` omp | đã xong chấm chéo (mục 3) | rảnh |

## 5. Thứ tự việc còn lại (đề xuất)

1. **Dựng lại `docs/corpus/artifacts/` trên cây sạch rồi commit** (kiến trúc sư) — sau khi (A)+(B) của opencode vào.
   Đây là **sản phẩm chốt của P1**; bản đang trong repo là bản cũ (mục 6).
2. Ticket 18 xong → kiểm độc lập → commit.
3. Ticket 19 (nhúng `AITeamVN/Vietnamese_Embedding`, trần 2048, Qdrant) → 20 (nạp PostgreSQL; cần `documents.sources`).
4. Ticket 13 (đối chiếu HTML↔PDF 11 văn bản) — **spawn agent thứ 4 trong worktree riêng** (`.worktrees/t13`):
   đây là điều kiện kích hoạt worktree đã chốt (chạy song song ticket 17).
5. Chạy lại audit từ vựng trên 19 đơn vị (`reports/prompts/lexical-audit-method.md`) — mốc (7) ticket 17 chưa làm.
6. P2: gold set 100 câu (LLM viết nháp → **chủ dự án duyệt**), dev set, chạy B0–B2/R1/R2.

## 6. CẦN NGƯỜI QUYẾT (chặn hoặc ảnh hưởng kết quả)

1. **Push**: 6 commit đang ở máy này, `origin/main` còn `297c423`. Kiến trúc sư **không tự push** theo luật dự án.
2. **`reference/` (91MB, đang tracked) có chuỗi giống Gemini API key của tác giả gốc** — phải purge khỏi lịch sử git
   trước khi public. Cần bạn cho phép rewrite history và chọn thời điểm (khuyến nghị: trước P5, sau khi freeze).
3. **`xe đạp điện` thuộc loại xe nào** theo luật (16 văn bản chỉ nói "xe đạp máy, xe thô sơ") — cần cho chuẩn hoá truy vấn
   và gold set P2. Kiến trúc sư không tự suy nghĩa từ.
4. **Chuẩn hoá truy vấn (kết quả audit từ vựng 19 đơn vị đã có, xem Comments ticket 17):**
   đời thường top-5 12/25, theo luật 11/25; còn đúng 4 cụm 0 hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi");
   "xe tải" và "xe đạp điện" đã có hit nhờ Luật 35/2024 (qua VBHN 49). Khuyến nghị: mở rộng **viết tắt** (GPLX, CSGT —
   đã có 2 ca chứng minh), bảng đồng nghĩa nhỏ **có nguồn** cho 4 cụm 0 hit, **không** viết lại truy vấn thành câu luật
   dài, và gold set P2 phải dựng trên đúng Bản corpus 19 đơn vị này.
5. **Có mở trục ablation "nâng trần chunk ~1024" không?** Số đo 19 đơn vị: 512 → 3.199 chunk (trung vị 164);
   1024 → 1.680 chunk (**−47%**, trung vị 254); 2048 → 1.167. Đây là trục **thật**, đã ghi ADR-0016. Quyết ở P2/P3.
6. **3 ca null của 218/2026** (`12/6/b`, `21/3/a`, `45/4/b`): địa chỉ chỉ tồn tại ở bản gốc `158/2024` (`index = false`),
   bản VBHN không có. Khuyến nghị **giữ null + note** (không neo vào tổ tiên) — cần bạn xác nhận.
7. **Hai hạn chế quan hệ** (đã ghi Comments ticket 16, cố ý không sửa để không phá bản chấm chéo + số đóng băng):
   (a) note rỗng khi `target_doc` ngoài corpus mà địa chỉ không phân giải được (ca `09/2025:Điều1.Khoản2`);
   (b) tham chiếu tương đối trong **khối văn bản trích thay thế** bị gán cho chính văn bản sửa đổi khi văn bản bị sửa
   **ngoài corpus** (`65/2026 Điều 67` — 1 ca thành `65/2026:Điều1.Khoản2`, SAI). Đối chứng đúng: `238/2026 Điều12.Khoản1`
   → gán đúng cho 168. Sửa sau đóng băng (khuyến nghị) hay sửa ngay (phải dựng lại artifact + chấm chéo lại)?
8. **Cổng "không mất chữ" nhánh PDF mới ở mức TRANG** (`seam_gate.pdf_page_violations`), chưa có cổng mức block như
   nhánh HTML (ticket 09). Bằng chứng hiện tại là kiểm tay multiset 17 part = 0 mất chữ. Khuyến nghị mở **ticket nhỏ**.
9. **Ticket 13 có cắt không?** PLAN ghi P2 bắt đầu 09–15/10; nếu P2 gấp thì 13 (đối chiếu 11 văn bản) là việc cắt được
   (không chặn 18/19/20). Cần bạn chọn: chạy song song (spawn) hay hoãn sau freeze.
10. Cũ, vẫn mở: ghi chú `#n` trong ADR-0012 đủ chưa hay tách ADR riêng.

## 7. Môi trường & cách làm việc (giữ nguyên cho phiên sau)

- `uv` cho mọi lệnh Python; `ruff` + `pytest`. Việc nặng chỉ chạy trên **Arch** (máy này là Omarchy).
  `poppler-utils` (`pdftotext`, `pdftoppm`, `pdfinfo`) cho nhánh PDF; `opencode` CLI cho vision (ADR-0015);
  Docker Compose cho Qdrant/PostgreSQL (ticket 19/20).
- **Không agent nào commit/push**. Kiến trúc sư commit bằng **pathspec**: `git commit -F <msg> -- <paths>`
  (KHÔNG dùng `git add` + `git commit`, vì agent có thể đã staged file khác — đã xảy ra một lần ở `2c322dc`).
- **Kiểm độc lập**: kiến trúc sư dựng lại số bằng script riêng trên **`.worktrees/verify`** (cây sạch = commit +
  đúng tập file của ticket). `git -C .worktrees/verify merge --ff-only main` để làm mới. Worktree **chỉ** cho
  kiến trúc sư; tách agent sang worktree riêng khi chạy song song hai ticket cùng đụng parser/bộ dựng (ticket 13).
  Lưu ý: `grep -r`/`find` thô **thấy** bản sao trong `.worktrees/` → dùng `git grep` hoặc `--exclude-dir=.worktrees`.
- **Giao thức herdr**: phong bì `[herdr-orch] from pi <pane>` + `TASK` + `REPORT BACK`; báo cáo **KHÔNG dùng `--wait`**
  (pane kiến trúc sư luôn `working` nên `--wait` treo 10 phút), timeout thì **không gửi lại, không dò pane** —
  kiến trúc sư đọc file báo cáo trực tiếp. Kiểm context window mỗi lần agent về `idle`; quá 70% thì yêu cầu compact.
- Ghi chú `MEMORY.md` chỉ kiến trúc sư hợp nhất (tránh hai người sửa cùng lúc).

## 8. Backlog nhỏ (không chặn P1)

- **Môi trường cần sửa (ops):** container `vn-traffic-law-bot-postgres-1` đang chạy với mật khẩu KHÁC `.env`
  (container tạo 06/10, PG chỉ nhận mật khẩu lúc khởi tạo data dir) ⇒ `tests/test_db_corpus.py` **skip** vì lỗi
  xác thực chứ không phải thiếu service (test bắt mọi `Exception` là skip — nên phân biệt "từ chối kết nối" với
  "sai mật khẩu", và nên `fail` ở ca sau). Muốn dùng container hiện có: `docker compose down -v && docker compose
  up -d postgres` (mất dữ liệu PG — hiện chỉ có dữ liệu thử) hoặc sửa `.env` cho khớp. Ticket 20 đã được kiểm thật
  bằng một PostgreSQL tạm riêng (6 test pg passed), nên việc này KHÔNG chặn.
- Hai node rác `kind="footnote"` là ô bảng (58/VBHN — ô Sổ TAD ở trang errata 27/28; 62/2026 — ô bảng mẫu con dấu):
  metadata, không ảnh hưởng chunk; sửa ở parser sau đóng băng.

- Khối ký/Nơi nhận còn là `annex` ở 236/2026, 336/2025, 72/2024 (không index).
- `105/2026`: preamble chẻ 12 dòng, thiếu dòng quốc hiệu.
- Ticket 15: 2 tham chiếu bỏ sót đã phân loại (`105-Điều6.Khoản3.Điểma`, `73/2024 Điều 8` span "điểm a").
- Thống kê chunk: 5 chunk vượt trần mềm 512 đều là lá không tách được; lá gom tham lam `105/2026:Điều2~3` (bàn khi ablation).
- Bảng HTML: 15 node `table` (14/2025 ×7, 38/2024 ×3, 17/2026 ×3, 41/VBHN ×1, 158 ×1) **không cần vision**
  (HTML là text; chỉ mất cấu trúc cột) — đã đo, đừng trích thừa.
- `documents.jsonl`: sau khi thêm `sources`, mã Bản corpus vẫn nằm **từng dòng** — việc nhỏ "chuyển mã ra documents.jsonl"
  (giảm ~9.772 dòng nhiễu mỗi lần dựng lại) chưa làm.
