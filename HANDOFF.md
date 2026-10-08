# HANDOFF — 08/10/2026 (bàn giao sang máy **Ubuntu**)

Phiên trước chạy trên **Arch/Omarchy** (`vn-traffic-law-bot`, workspace Herdr `w6`). Kiến trúc sư: pi `w6:p1`;
agent viết code: pi `w6:p5`, opencode `w6:p7`, pi thứ hai `w6:pA` (worktree `.worktrees/t13`); QA/vision: omp `w6:p3`.
Đọc file này trước, rồi `MEMORY.md`, rồi ticket trong `.scratch/p1-corpus/issues/`.

## 1. Trạng thái một câu

**P1 Corpus đã ĐÓNG và đã kiểm độc lập** (đủ 19 đơn vị, Bản corpus chốt đã commit, quan hệ + trạng thái chấm chéo
99/99, trần chunk đóng băng, BM25 + Qdrant + PostgreSQL đã chạy thật). **P2 đã có đủ đầu vào** (harness đo metric +
paired bootstrap, dev set 127+14 câu, gold nháp 100 câu chờ chủ dự án duyệt). **P3 đã mở màn**: S1 tra theo địa chỉ
pháp lý đã có và vừa được sửa một kết quả âm quan trọng; reranker R1 đo được, **R2 chưa vì thiếu trọng số checkpoint-4500**.

## 2. Số chốt của Bản corpus (dùng cho báo cáo — ĐỪNG đổi nếu không mint bản mới)

Mã Bản corpus: **`2026-10-08@bfc575b04422`** — `docs/corpus/artifacts/` (đã commit ở `28da2d9`).

| Đại lượng | Số |
|---|---|
| Đơn vị index | **19** (28 văn bản `index = true`; 38 hàng `loaded`; 50 hàng `documents.jsonl`) |
| Provision | **32.040** (11.879 ID duy nhất, 0 trùng) |
| Quan hệ | **4.947** = 53 cấp văn bản + 1.059 sửa đổi + 3.835 tham chiếu (3.517 có `target_id`) |
| Trạng thái | 31.181 `con_hieu_luc` / 821 `bi_sua_doi` / 38 `bi_bai_bo` |
| Chunk (đóng băng 512/768/1024) | **3.199**; trung vị 164; p90 377; p99 497; max 763; header > 2× thân 10,2%; 108 Khoản bị tách |
| Vào index | **3.190** chunk (bỏ 9 chunk bãi bỏ, cắt đúng dòng 9 chunk/12 dòng; 418 chunk có `via`) |
| Qdrant | `traffic_law_chunks`, cosine 1024, **3.190 điểm**, idempotent bằng `uuid5` |
| PostgreSQL | 3 bảng, **50 / 32.040 / 4.947** hàng, quan hệ hai chiều qua view `relations_both` |

Cổng chất lượng đã qua: HTML↔PDF (4 văn bản qua cổng provision với **0 provision khác số**), cổng "không mất chữ"
mức dòng cho PDF (**22 part / 59.908 dòng → 0 vi phạm**), chấm chéo quan hệ **99/99 đúng**, footnote **10/10 mốc gắn đúng**.

## 3. Đã làm gì (theo ticket)

| Ticket | Trạng thái | Ghi chú |
|---|---|---|
| 01–12 | done | parser HTML/PDF, registry, chunker, tracer, vision-extract |
| 13 đối chiếu HTML↔PDF | ✅ | công cụ `corpus/crosscheck.py` + CLI; 4 văn bản qua cổng 0 khác số; 5 văn bản hạ cổng (có nguyên nhân gốc); 3 PDF scan |
| 14 bộ phân tích địa chỉ | ✅ | `corpus/legal_address.py` |
| 15/16 quan hệ + trạng thái | ✅ | nối vào bộ dựng; 3 lỗi dữ liệu lớn do kiến trúc sư tìm ra đã sửa (số hiệu cụt, ID tiền tố `#pN`, danh sách điểm "khoản này") |
| 17 đủ 19 đơn vị + đóng băng | ✅ | ADR-0016 cập nhật số mới; audit từ vựng 19 đơn vị; footnote 1:1 |
| 18 BM25 áp trạng thái | ✅ | 3.190 chunk; 0 provision bãi bỏ lọt; `scripts/bm25_status_report.py` |
| 19 nhúng + Qdrant | ✅ | `retrieval/embed_index.py`; nhúng 3.190 chunk 830–849 s, peak VRAM 1.714 MB |
| 20 PostgreSQL | ✅ | `db/` (psycopg 3, SQL migration, view `relations_both`); đã nạp thật |
| 21 cổng block PDF | ✅ | `seam_gate.pdf_block_violations` |
| 22 lỗ parser PDF | ⏸️ backlog | 5 ca, 3/5 sửa được nhưng **bản vá làm mất 1.054 ID** ⇒ để vòng sau; bằng chứng ở `reports/pi-ticket22-parser-fixes.patch` |

**P2/P3 đã làm thêm (ngoài ticket):**
- `retrieval/eval.py` + `scripts/eval_retrieval.py`: Recall@5/10, MRR, nDCG@10 **mức provision** (ADR-0003), `branch_hit`
  theo ADR-0013, **paired bootstrap theo câu**, RRF, `--variant b0|b1|b2|s1|b2s1|r1|r2|b2r1|b2r2`, `--s1-mode
  first|fuse|auto|auto-boost`, `--rrf-k`, `--rerank-candidates`, `--r2-weights`, `--tier`. Tách riêng số "gold KHÔNG
  THỂ trúng" (bãi bỏ/annex/index=false).
- Dev set: `docs/gold/devset-v1.jsonl` (89 câu template, tất định theo seed) + `docs/gold/devset-v1-llm.jsonl` (38 câu
  LLM, không nêu địa chỉ) + `docs/gold/devset-v1-llm-addr.jsonl` (14 câu LLM **có** địa chỉ) + 2 tệp `-raw` giữ bằng
  chứng sinh. Union 127 câu (template + LLM).
- `docs/gold/gold-100-draft.md`: **gold nháp 100 câu** (chờ chủ dự án duyệt) + mục "Kiểm máy của kiến trúc sư".
- `retrieval/address_lookup.py` (**S1**) + `retrieval/rerank.py` (**R1/R2**).

## 4. Số đo đã có (đều là **số thăm dò**, chỉ báo cáo sau khi gold chốt)

**Trên gold NHÁP (100 câu)** — dense/hybrid thắng BM25 có ý nghĩa: b0 R@5 .375/MRR .263/nDCG .2989 → b1 .455/.344/.3861
→ b2 .445/.370/.4057; **b2s1 .575/.4947/.5296** (b2s1−b0: R@5 +0,2000 [+0,1150,+0,2900] p=.000). Riêng 13 câu S1:
S1 = 1,0000 mọi chỉ số (b0 .3077).

**Trên dev set (127 câu union)**: b0 R@5 .2992/MRR .1994/nDCG .2430; b2 .2992/.1994/.2430 (BM25 và hybrid bằng nhau
trên bộ này); **auto-boost .6220/.5780/.5995** (p=.000).

**Tune (dev set, không dùng gold):** RRF `k` **không đáng tune** (metric giống hệt ở k=20/60/100; p=0,73–0,82) → giữ 60.
`s1-mode`: `auto-boost` là **mặc định mới** (auto-boost > auto > fuse trên mọi bộ). Ngân sách ứng viên rerank: trần
Recall@N của b2s1 = .7165 (N=10) / .8031 (N=20) / .8583 (N=30); độ trễ 4,9 / 9,8 / 14,7 s ⇒ đề xuất **N=20 cho R1,
N=10 cho R2**.

**Kết quả âm đã sửa (đáng nhớ):** S1-first từng **làm hại** trên câu chỉ nêu số hiệu văn bản (R@5 0,7857 → 0,3571,
p=0,016) vì `emit(article=None)` nhồi toàn bộ Điều của văn bản lên đầu. Đã sửa (`van_ban` không sinh ứng viên +
`auto-boost` phân hoạch ổn định) ⇒ trên bộ LLM-có-địa-chỉ: b2 .7857/.5738 → **auto-boost .8571/.7321** (không kém b2,
hơn trên nửa địa chỉ chính xác .7143 vs .5714).

**Rerank R1 (chưa fine-tune) làm HẠI**: union b2 .2992/.1994 → b2r1 .2520/.1492 (R@10 đứng yên); độ trễ 9,5 s cho 20
ứng viên, peak VRAM 1.177 MB. ⇒ cần R2/R3 đã fine-tune mới kỳ vọng tăng (đúng dự đoán PLAN).

## 5. TEST ĐỎ cần biết (chủ dự án yêu cầu ghi lại, KHÔNG chạy lại để xác nhận)

Suite trên cây sạch ở commit `0f304bd` (trước 2 commit cuối): **2 failed, 635 passed, 1 skipped** (13m10s):

```
FAILED tests/test_address_lookup.py::test_cli_variant_s1_chay_tren_corpus_chot
FAILED tests/test_eval_retrieval.py::test_cli_b0_tren_corpus_chot
       ImportError: cannot import name 'rerank' from 'traffic_law_chatbot.retrieval'
       (scripts/eval_retrieval.py:35)
```

**Nguyên nhân (đã xác định, không cần đoán):** ở `0f304bd`, `scripts/eval_retrieval.py` đã import
`retrieval/rerank.py` trong khi tệp đó **còn untracked** (chưa commit) ⇒ 2 test smoke của CLI nổ `ImportError`.
**Đã hết về mặt nguyên nhân** vì commit `ead1dca` đã đưa `rerank.py` vào repo. **Việc của phiên Ubuntu: chạy lại suite
một lần để xác nhận xanh** (không cần GPU; nhớ `env -u POSTGRES_*` nếu muốn test `pg` dùng mật khẩu mặc định của
container, hoặc export `.env` — xem mục 7). Ngoài 2 test này, không có test đỏ nào khác.

## 6. CHẶN + CẦN NGƯỜI QUYẾT

1. **R2 thiếu trọng số checkpoint-4500** (chặn dòng R2 của RQ2): thư mục
   `~/coding/UIT-DSC-2026/results/M5-13_reranker_finetune/checkpoint-4500/` chỉ còn config/tokenizer, **không có trọng số**;
   không có trên Hub. `.env` **CÓ `KAGGLE_API_TOKEN`** nhưng máy không có `~/.kaggle/kaggle.json` ⇒ nếu checkpoint được
   publish trên Kaggle, cần **tên dataset/model**; nếu không thì cần chủ dự án đưa trọng số. Harness nổ rõ ràng
   (`ModelUnavailable`) chứ không bịa số.
2. **Duyệt gold set** (đường găng P2): `docs/gold/gold-100-draft.md`. 4 điểm cần quyết: (a) câu 11 "phạt nguội" —
   gold `73/2024 Điều 16` hay `168/2024`; (b) câu 95 bỏ để nhóm S3 đúng 8 câu bãi bỏ thuần; (c) **5 gold "không thể
   trúng"** (bãi bỏ toàn bộ/annex/`index=false`) — đề nghị **giữ làm nhóm đo "tỷ lệ từ chối đúng"**; (d) **2 câu S1
   lệch độ sâu gold** (câu 76 hỏi cả Điều 60 nhưng gold `Điều60.Khoản4`; câu 94 tương tự) — sửa gold hay chấp nhận
   luật nhánh ADR-0013.
3. **PostgreSQL dev lệch `.env`**: container tạo 06/10 với mật khẩu mặc định, `.env` dùng user `traffic-law-chatbot`.
   Cách gỡ: `docker compose down -v postgres && docker compose up -d postgres` rồi nạp lại (4 giây; volume chỉ có
   corpus vừa nạp + dữ liệu thử) — hoặc sửa `.env` cho khớp container. Kiến trúc sư **không tự làm vì nó xoá volume**.
4. **Trục ablation**: (a) trần chunk **1024** (−47% số chunk: 3.199 → 1.680; trung vị 164 → 254) — mở hay không;
   (b) **chuẩn hoá truy vấn** — mở rộng viết tắt (GPLX, CSGT), bảng đồng nghĩa nhỏ **có nguồn** cho 4 cụm 0 hit
   ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi"), **không** viết lại truy vấn thành câu luật dài.
5. **3 ca null của 218/2026** (`12/6/b`, `21/3/a`, `45/4/b`): địa chỉ chỉ tồn tại ở bản gốc `158/2024` (`index=false`);
   khuyến nghị giữ null + note.
6. **Hai hạn chế quan hệ** (Comments ticket 16, cố ý không sửa để không phá số đóng băng): note rỗng khi `target_doc`
   ngoài corpus mà địa chỉ không giải được (`09/2025:Điều1.Khoản2`); tham chiếu **tương đối trong khối văn bản trích
   thay thế** bị gán cho chính văn bản sửa đổi khi văn bản bị sửa ở **ngoài corpus** (`65/2026 Điều 67`, 1 ca SAI).
7. **3 errata nguồn vbpl** (ticket 13, `manifest.md` lưu ý 15, chưa áp `_ERRATA`): `336/2025` số hiệu `56/202`
   (Công báo `56/2024`), "không **dùng**" (Công báo "không dừng"), ký tự Kirin `а` thay `a` Latin.
8. **Việc nhỏ đã ghi**: mở rộng danh sách điểm `"điểm b c"` trong `legal_address` (hiện chỉ lấy Điểm b);
   provenance trang cho cổng block PDF (3 giới hạn trong docstring ticket 21); chuyển mã Bản corpus ra khỏi từng dòng
   `provisions/relations/cleaning_log` (~9.772 dòng nhiễu mỗi lần dựng lại); 2 node rác `kind="footnote"` là ô bảng
   (58/VBHN, 62/2026); `105/2026` preamble chẻ 12 dòng; ghi chú `#n` trong ADR-0012; phạm vi P1-08 (không trích Phụ lục
   mẫu biểu 27/29/65); purge `reference/` (91MB, có chuỗi giống Gemini API key của tác giả gốc) **trước khi public**.

## 7. Máy Ubuntu — làm được gì

- **Không chạy việc nặng** (AGENTS.md): parse đủ 19 đơn vị (~1 phút 34 giây), nhúng/Qdrant, rerank, và mọi test cần
  GPU/PDF lớn đều **chỉ trên Arch**. Trên Ubuntu: viết code, đọc tài liệu, chạy test nhẹ, sửa HANDOFF/ticket/ADR.
- Marker pytest: `integration` (cần Qdrant/GPU), `pg` (cần PostgreSQL). Bỏ qua khi cần:
  `uv run --extra dev pytest tests/ -q -m "not integration"` (các test cần PDF vẫn chạy được nhưng chậm).
- `uv run --extra dev …` cho dev; `uv run --extra embed …` chỉ trên máy có GPU (torch 2.14.1, sentence-transformers
  6.1.0, transformers 5.18.0, qdrant-client 1.19.1, sentencepiece 0.2.2).
- Docker Compose (`postgres` 16.15 + `qdrant` v1.19.2) đã chạy sẵn trên máy Arch; trên Ubuntu cần dựng lại nếu muốn
  chạy test `pg`/`integration`.

## 8. Cách làm việc (giữ nguyên — đã trả giá để rút ra)

- **Không agent nào commit/push**; kiến trúc sư commit bằng **pathspec**: `git commit -F <msg> -- <paths>`
  (KHÔNG `git add` + `git commit` — agent có thể đã staged file khác; đã xảy ra một lần). Tệp **mới** phải
  `git add <path>` trước, nếu không pathspec báo "did not match".
- **Kiểm độc lập bằng cây sạch** `.worktrees/verify`: `git -C .worktrees/verify merge --ff-only main` rồi chạy ở đó
  (**kiểm `rev-parse` sau mỗi lần merge** — ff im lặng không tiến nếu cây bẩn). `grep -r`/`find` thô **thấy** bản sao
  trong `.worktrees/` → dùng `git grep` hoặc `--exclude-dir=.worktrees`.
- Ticket cần chạy song song mà cùng đụng parser/bộ dựng thì làm trong **worktree riêng** (đã dùng `.worktrees/t13`,
  nhánh `t13`, commit trên nhánh rồi `git merge --no-ff t13`).
- **Giao thức Herdr**: phong bì `[herdr-orch] from pi <pane>` + `TASK` + `REPORT BACK`; báo cáo **KHÔNG dùng `--wait`**
  (pane kiến trúc sư luôn `working` nên `--wait` treo ~10 phút); timeout thì **không gửi lại, không dò pane** — đọc
  file báo cáo. Kiểm context khi agent về `idle`; **quá 70% thì yêu cầu compact** (pi đã chạm 70,8% ở cuối phiên).
  Spawn agent mới: `git worktree add -b <nh> .worktrees/<nh> main` + `herdr tab create --cwd … --label …`
  + `herdr agent start <tên> --kind pi --pane <id>`.
- Chỉ kiến trúc sư hợp nhất `MEMORY.md` (tránh hai người sửa cùng lúc).

## 9. Việc tiếp theo (thứ tự đề xuất)

1. Chạy suite trên Ubuntu để xác nhận 2 test đỏ ở mục 5 đã hết (không cần GPU).
2. Chủ dự án **duyệt gold set** (mục 6.2) — xong là chạy bảng chính thức: `uv run python scripts/eval_retrieval.py
   --gold docs/gold/gold-100.md --variant b0,b1,b2,s1,b2s1 --k 5,10 --baseline b0 --bootstrap` (chạy trên Arch).
3. **Lấy trọng số R2** (mục 6.1) rồi đo dòng R2 của RQ2 (R1 đã đo: làm hại, cần R2/R3 fine-tune).
4. Quyết trục ablation (mục 6.4) rồi chạy ablation trên dev set ở ngân sách bằng chứng cố định (ADR-0013).
5. S2 (mở rộng tham chiếu chéo) và S3 (lọc hiệu lực/loại phương tiện) — hai trục còn lại của RQ1.
6. Sau đó: P4 (answer + kiểm tra trích dẫn, RQ3) và P5 (đóng gói, freeze 31/10).
