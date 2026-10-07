# HANDOFF — 08/10/2026 (P1 Corpus ĐÃ ĐÓNG, phiên trên máy Arch/Omarchy)

Bàn giao phiên điều phối. Kiến trúc sư: pi `w6:p1`; agent: pi `w6:p5`, opencode `w6:p7`, omp `w6:p3`,
và pi thứ hai `w6:pA` (worktree `.worktrees/t13`).
Đọc file này trước, rồi `MEMORY.md`, rồi ticket trong `.scratch/p1-corpus/issues/`.

## 1. Trạng thái một câu

**P1 Corpus đã đóng**: đủ 19 đơn vị, Bản corpus chốt đã commit, quan hệ + trạng thái hiệu lực đã nối vào bộ dựng
và **chấm chéo độc lập 99/99 đúng**, tham số chunk **đã đóng băng**, BM25 áp trạng thái + nhúng/Qdrant + PostgreSQL
đều đã chạy thật trên 19 đơn vị, cổng đối chiếu HTML↔PDF và cổng "không mất chữ" mức dòng cho PDF đã có.
Cổng nghiệm thu cuối trên **cây sạch**: **572 passed, 1 skipped**; `ruff check .` sạch.
Việc tiếp theo là **P2** (gold set 100 câu — chủ dự án duyệt; dev set; baseline B0–B2/R1/R2) và các trục ablation.

`main` = `e9045fc`, **20 commit chưa push** (origin/main vẫn `297c423`).

## 2. Số chốt của Bản corpus (dùng cho báo cáo)

Mã Bản corpus: **`2026-10-08@bfc575b04422`** (`docs/corpus/artifacts/`).

| Đại lượng | Số |
|---|---|
| Đơn vị index | **19** (28 văn bản `index = true`; 38 hàng `loaded`; 50 hàng `documents.jsonl`) |
| Provision | **32.040** (11.879 ID duy nhất, 0 trùng) |
| Quan hệ | **4.947** = 53 cấp văn bản + 1.059 sửa đổi + 3.835 tham chiếu (3.517 có `target_id`) |
| Trạng thái | 31.181 `con_hieu_luc` / 821 `bi_sua_doi` / 38 `bi_bai_bo` |
| Chunk (đóng băng 512/768/1024) | **3.199**; trung vị 164; p90 377; p99 497; max 763; header > 2× thân 10,2%; 108 Khoản bị tách |
| Chunk đã vào index | **3.190** (bỏ 9 chunk bãi bỏ, cắt đúng dòng 9 chunk / 12 dòng; 418 chunk có `via`) |
| Qdrant | collection `traffic_law_chunks`, cosine 1024 chiều, **3.190 điểm**, idempotent bằng `uuid5` |
| PostgreSQL | 3 bảng, **50 / 32.040 / 4.947** hàng, quan hệ hai chiều qua view `relations_both` |

Đo hiệu năng trên máy này (GTX 1660 SUPER, fp16): nhúng 3.190 chunk **830–849 s**, peak VRAM 1.714 MB;
rerank 20 ứng viên chunk thật **9,85 s** (0,49 s/ứng viên), peak 2.484 MB — chậm ~1,9× mốc P0-08, sẽ giảm ứng viên
khi tune. 14 truy vấn thăm dò: dense top-1 7 câu, BM25 1 câu, trùng 6; dense sửa đúng ca "cấp lại GPLX bị mất"
mà BM25 trượt (0/5 trùng).

**Bốn lỗi thật do kiến trúc sư tìm ra** (không agent nào tự nêu): parser PDF chưa nối vào bộ dựng; số hiệu cụt
`36/2024/TT-` do vbpl ngắt dòng (81 quan hệ mất link); **ID tiền tố part `#pN` không khớp khi phân giải đích**
(đơn vị 4 — 58/VBHN, 4.973 provision — mất sạch nhãn trạng thái, 195 địa chỉ có thật mà không giải được);
danh sách điểm kiểu "điểm b, c, d, đ, e, g khoản này" ra null kèm note sai. Cộng hai lỗi cổng: điểm mù
`auto_check` với "Bảng số N", và test `pg` nuốt lỗi cấu hình thành `skip`.

## 3. Commit của phiên (20, chưa push)

`a2d7435` ignore `.worktrees/` · `2724e81` chốt 05/07/09 · `bdcc673`,`297c423` kế hoạch + worktree ·
`2c322dc` nối parser PDF + quan hệ/trạng thái + hết cụt số hiệu · `5cbf2a0` phân giải theo đuôi địa chỉ ·
`9bb78fd` nạp 19 đơn vị + tiêu đề Mục sạch + `chunk_stats.py` · `62e2185` cổng nhãn "Bảng số N" ·
`fce10fb` ADR-0016 số 19 đơn vị + đóng băng trần · `4bcd149` điểm trần "khoản này" ·
`378f8a5` HANDOFF + sổ chấm chéo · `bfc575b` trích lại 27-Đ7 + `sources` · `28da2d9` **Bản corpus chốt** ·
`31911c3` BM25 áp trạng thái · `af3936c` audit từ vựng · `d1b13fb` footnote 1:1 + môi trường ·
`2c82a8f` PostgreSQL · `bc1d7ab` deps · `c2dfa1d` test pg skip/fail · `50649c0`+`26980cf` ticket 13 ·
`c8b05a8` nhúng + Qdrant · `2669d25`+`e9045fc` cổng block PDF.

## 4. Đang chạy khi bàn giao (P2 + backlog)

| Pane | Việc | Ghi chú |
|---|---|---|
| `w6:p3` omp | **soạn NHÁP gold set 100 câu** vào `docs/gold/gold-100-draft.md` | theo ADR-0009: câu ngôn ngữ đời thường, gold = provision sinh ra câu; phân tầng L1/L2/L3 + ≥10 câu S1 (địa chỉ pháp lý) + 8 câu S3 (đã sửa/bãi bỏ) + ≥10 câu chứa cụm 0-hit + ≥10 câu có đáp án là con số; **không xem kết quả BM25/dense** |
| `w6:p7` opencode | **dev set v1** (`scripts/make_devset.py`, `docs/gold/devset-v1.jsonl`) | theo ADR-0009: 80 câu L1–L2 phân tầng theo văn bản + 20 câu L3 từ cặp provision có quan hệ; bộ lọc gần trùng với gold (lọc sau khi gold nháp có) |
| `w6:p5` pi | **5 lỗ parser PDF** mà ticket 13 phơi ra (ticket 22) | 184/2025 (vùng trích nội dung), biểu mẫu ở 13/2025, 72/2024, 72/2025, thứ tự Điểm ở 168/2024; **Bản corpus chốt phải không đổi** (cmp 4 tệp) |
| `w6:pA` pi | rảnh (đã xong ticket 13 + ticket 21) | worktree `.worktrees/t13` đã merge; muốn dùng lại thì `git -C .worktrees/t13 merge --ff-only main` |

## 5. Việc tiếp theo (P2 — PLAN ghi 09–15/10, đã trễ so với PLAN)

1. **Chủ dự án duyệt gold set** (việc chỉ bạn làm được, ~4–5 giờ): đọc `docs/gold/gold-100-draft.md`, viết lại câu
   theo cách người dùng thật hỏi, chốt gold. Đây là đường găng của P2/P3.
2. Dev set v1 + bộ lọc gần trùng (opencode đang làm).
3. **Baseline**: B0 BM25 → B1 dense → B2 hybrid RRF trên bản corpus đã khoá; metric Recall@5/10, MRR, nDCG@10
   ở mức provision + paired bootstrap (ADR-0003, ADR-0009).
4. R1/R2 rerank (đo lại độ trễ với chunk thật: trung vị 9,85 s cho 20 ứng viên — cần bàn ngân sách ứng viên).
5. S1–S3 (tra theo địa chỉ pháp lý, mở rộng tham chiếu chéo, lọc hiệu lực/loại phương tiện) — RQ1.
6. Các trục ablation đã có dữ kiện: trần chunk 1024 (−47% số chunk), chuẩn hoá truy vấn (mở rộng viết tắt +
   đồng nghĩa có nguồn), header Chương/Mục trong chữ embed.

## 6. CẦN NGƯỜI QUYẾT

1. **Push**: 20 commit đang ở máy này. Kiến trúc sư **không tự push** theo luật dự án.
2. **PostgreSQL dev lệch `.env`**: container tạo 06/10 với mật khẩu mặc định, `.env` dùng user `traffic-law-chatbot`.
   Sau khi sửa test cho `fail` thay vì `skip` im lặng (đúng ý), chạy suite với `.env` sẽ đỏ đúng lý do. Cách gỡ:
   `docker compose down -v postgres && docker compose up -d postgres` rồi nạp lại (4 giây; volume chỉ có corpus
   vừa nạp + dữ liệu thử) — hoặc sửa `.env` cho khớp container. **Cần bạn cho phép vì nó xoá volume.**
3. **Gold set**: duyệt + viết lại (mục 5.1). Nháp đang được omp soạn.
4. **Trục ablation trần chunk 1024**: 512 → 3.199 chunk; 1024 → 1.680 (−47%, trung vị 254); 2048 → 1.167.
   Mở trục hay không là quyết định thiết kế (ADR-0016 đã ghi số).
5. **Chuẩn hoá truy vấn**: mở rộng viết tắt (GPLX→giấy phép lái xe, CSGT→cảnh sát giao thông — 2 ca chứng minh),
   bảng đồng nghĩa nhỏ **có nguồn** cho 4 cụm 0 hit ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"),
   **không** viết lại truy vấn thành câu luật dài.
6. **3 ca null của 218/2026** (`12/6/b`, `21/3/a`, `45/4/b`): địa chỉ chỉ tồn tại ở bản gốc `158/2024` (`index=false`),
   VBHN không có. Khuyến nghị giữ null + note (không neo vào tổ tiên).
7. **Hai hạn chế quan hệ** (Comments ticket 16): (a) note rỗng khi `target_doc` ngoài corpus mà địa chỉ không giải
   được (ca `09/2025:Điều1.Khoản2`); (b) tham chiếu **tương đối trong khối văn bản trích thay thế** bị gán cho chính
   văn bản sửa đổi khi văn bản bị sửa ở **ngoài corpus** (`65/2026 Điều 67`, 1 ca thành `65/2026:Điều1.Khoản2` — SAI).
   Đối chứng đúng: `238/2026 Điều12.Khoản1` → gán đúng cho 168. **Sửa sau đóng băng** (khuyến nghị) hay sửa ngay
   (phải dựng lại Bản corpus + chấm chéo lại)?
8. **3 errata nguồn vbpl** do ticket 13 đề xuất (`manifest.md` lưu ý 15), chưa áp `_ERRATA`: `336/2025` số hiệu
   `56/202` (Công báo `56/2024`), "không **dùng**" (Công báo "không dừng"), ký tự Kirin `а` thay `a` Latin.
9. **Cổng "không mất chữ" mức dòng cho PDF** đã có (ticket 21, 22 part / 59.908 dòng → 0 vi phạm) nhưng còn 3 giới
   hạn ghi trong docstring: một chiều; node không mang số trang (muốn theo trang phải cho parser mang provenance →
   đổi Bản corpus); trang có khoá `_PAGE_ERRATA` được bỏ qua. Có mở việc "provenance trang" không?
10. Cũ, vẫn mở: ghi chú `#n` trong ADR-0012 đủ chưa hay tách ADR riêng; phạm vi P1-08 chủ động **không** trích
    Phụ lục mẫu biểu của 27/29/65 (v1 không index annex thô).

## 7. Môi trường & cách làm việc (giữ nguyên cho phiên sau)

- `uv` cho mọi lệnh Python; `ruff` + `pytest`; việc nặng chỉ trên **Arch/Omarchy**; `poppler-utils` cho nhánh PDF;
  `opencode` CLI cho vision (ADR-0015); Docker Compose đã chạy sẵn `postgres` và `qdrant`.
- Thư viện tuỳ chọn: nhóm `embed` (torch 2.14.1, sentence-transformers 6.1.0, transformers 5.18.0,
  qdrant-client 1.19.1, sentencepiece 0.2.2) — chỉ cài trên máy có GPU: `uv run --extra embed …`.
  Marker pytest: `integration` (cần Qdrant/GPU), `pg` (cần PostgreSQL).
- **Không agent nào commit/push.** Kiến trúc sư commit bằng **pathspec**: `git commit -F <msg> -- <paths>`
  (KHÔNG `git add` + `git commit`, vì agent có thể đã staged file khác — đã xảy ra một lần). Tệp **mới** phải
  `git add <đường dẫn>` trước, nếu không pathspec báo "did not match".
- **Kiểm độc lập** bằng `.worktrees/verify` (cây sạch = commit + đúng tập file của ticket):
  `git -C .worktrees/verify merge --ff-only main` để làm mới (**kiểm `rev-parse` sau mỗi lần merge** — ff im lặng
  không tiến nếu cây bẩn, đã xảy ra một lần). `grep -r`/`find` thô **thấy** bản sao trong `.worktrees/` → dùng
  `git grep` hoặc `--exclude-dir=.worktrees`.
- Ticket 13/21 làm trong **worktree riêng** `.worktrees/t13` (nhánh `t13`), kiến trúc sư commit trên nhánh rồi
  `git merge --no-ff t13`. Đây là cách chạy song song an toàn khi hai ticket cùng đụng parser/bộ dựng.
- **Giao thức herdr**: phong bì `[herdr-orch] from pi <pane>` + `TASK` + `REPORT BACK`; báo cáo **KHÔNG dùng
  `--wait`** (pane kiến trúc sư luôn `working` nên `--wait` treo ~10 phút); timeout thì **không gửi lại, không dò
  pane** — kiến trúc sư đọc file báo cáo. Kiểm context window khi agent về `idle`; quá 70% thì yêu cầu compact.
  Spawn agent mới: `git worktree add -b <nh> .worktrees/<nh> main` + `herdr tab create --cwd … --label …`
  + `herdr agent start <tên> --kind pi --pane <id>` (không cướp focus).
- Chỉ kiến trúc sư hợp nhất `MEMORY.md` (tránh hai người sửa cùng lúc).

## 8. Backlog nhỏ (không chặn P2)

- Node rác `kind="footnote"` là ô bảng: `58/VBHN` (ô Sổ TAD ở trang errata 27/28) và `62/2026` (ô bảng mẫu con dấu);
  metadata, không ảnh hưởng chunk; sửa ở parser sau đóng băng.
- Mã Bản corpus nằm **từng dòng** `provisions/relations/cleaning_log` → mỗi lần dựng lại đổi ~9.772 dòng;
  chuyển về `documents.jsonl` (đã có `sources`) là việc nhỏ nhưng đổi schema artifact.
- `105/2026`: preamble chẻ 12 dòng, thiếu dòng quốc hiệu; khối ký/Nơi nhận còn là `annex` ở 236/2026, 336/2025,
  72/2024 (không index).
- Ticket 15: 2 tham chiếu bỏ sót đã phân loại (`105-Điều6.Khoản3.Điểma`, `73/2024 Điều 8` span "điểm a").
- Bảng HTML (15 node `table` ở 14/2025, 38/2024, 17/2026, 41/VBHN, 158) **không cần vision** (HTML là text; chỉ mất
  cấu trúc cột) — đã đo, đừng trích thừa.
- 9 part PDF chưa áp được cổng block (parser raise hoặc PDF scan): 184/2025, 13/2025#p1/#p2, 72/2024, 72/2025,
  168/2024, 94/2026, 236/2026, 238/2026 — pi đang sửa 5 ca parser (ticket 22), 3 ca scan là giới hạn của nguồn.
