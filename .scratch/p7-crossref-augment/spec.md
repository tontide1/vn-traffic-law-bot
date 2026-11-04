# P7 — Nhồi nội dung provision được tham chiếu vào chunk (StrucChunk transfer)

**Trạng thái:** chốt 04/11/2026 — **chỉ ticket 02 + 03**; ticket 01 và 04 **đóng** (A4 không mở: bằng chứng nguồn gần như rỗng,
xem `TRUTH.md`). Quyết định đầy đủ: §9.

Nguồn tham khảo: paper **StrucChunk** (arXiv `2610.26313`, 19/10/2026) + source
`https://github.com/SinghSuryaDeep/legal-rag-strucchunk-1` (HEAD `a4d2e21`, 7 commit). URL ghi trong README
(`…strucchunk-1`) đúng; `…strucchunk-` trả 404. Đọc thêm `docs/adr/0016`, `docs/adr/0029`, `docs/adr/0021`.

## 1. Vì sao mở P7

Paper đo đúng trục repo đã chốt (chunk theo cấu trúc pháp lý) và — theo **đọc lại nguồn** (`TRUTH.md`) — kết luận định lượng
của nó **yếu hơn** spec này từng ghi: phép so tách được cơ chế chỉ có trên **một** corpus (Thái), bị confound với
breadcrumb, 1 seed, không p-value. Phần **duy nhất** repo chưa có là **cross-reference augmentation lúc index**: nội dung
provision được viện dẫn được tóm tắt rồi nhồi vào chunk **trước khi embed**. Repo hiện chỉ có bản **sau** truy hồi
(`retriever.py:883` `_step_s2`) — paper chỉ *mô tả* công trình trước (NitiLink) là "không nhất quán", không tự đo.

Nhưng **không** bê nguyên kết luận của paper. Bốn chỗ đọc source làm đổi cách đọc bài:

| Paper nói | Code thật | Hệ quả cho mình |
|---|---|---|
| Boundary precision 100% vs 7,7% | `chunking_quality.py:125-128`: nếu chunk có `section_id` thì trả về **tỉ lệ chunk có `section_id`**; StrucChunker luôn set, RecursiveChunker không bao giờ set | Tautology theo định nghĩa metric ⇒ **không** dùng làm bằng chứng, không cài |
| Cross-ref preservation 97,6% | `chunking_quality.py:224-235` kiểm "title **hoặc** `§N`/`Section N`/`Article N` có trong text"; augmentation (`strucchunk.py:139`) **luôn ghi** `→ §{ref}: …` ⇒ True với mọi ref được chèn. **Đính chính (TRUTH B4):** 41/42
**không** phải do `refs[:max_cross_refs]` cắt — cắt xảy ra **trước** khi dựng metadata nên text và metadata nhất quán; lệch
1/42 phải do tập ref của parser vs regex, chưa kiểm | Metric phải định nghĩa lại: **text của provision đích nằm trong
chunk**, không phải chuỗi số hiệu |
| Breadcrumb là cơ chế thắng | NitiBench breadcrumb = `[tên luật > มาตรา N]`, **không có chương** (`run_nitibench_ccl.py:152`), và chunk golden vốn đã đúng một điều. Ba chiều Table 18: hierarchy-aware 0,861 → StrucChunk 0,856 (**−0,6%**), chỉ +2,3% trên câu cross-ref, −1,8% trên câu thường (Table 19) | Cơ chế thật là "chunk == một provision" — A0 **đã** đúng. Không bỏ tiền re-index để đo breadcrumb; xem §6 |
| Trần 512 token, ngưỡng 1,5× | `strucchunk.py:142` `len(text)//4` cho **mọi** ngưỡng, cả overlap. **Đính chính (TRUTH B5):**
header/ref **không** lặp ở mọi cửa sổ (header chỉ cửa sổ đầu, khối cross-ref chỉ cửa sổ cuối — đo bằng probe); nhưng trần
1,5× **không được bảo đảm** (đo được chunk 1.163 token với `chunk_size=512`) | Mình đếm token thật
(`embed_tokenizer.count_tokens`), header tính trong trần, body rời nhau (`chunker.py`). Không port `_split_section_by_sentences` |

**Điểm cộng của paper — đã sửa theo `TRUTH.md` (SA 04/11/2026). Chỉ dùng 1 dòng đầu làm luận cứ, hai dòng sau là
trích dẫn thứ cấp có tên nguồn:**

- Chunking chiếm **73–88%** tổng gain — nhưng **chỉ tính được trên 2/5 corpus** (CrPC, CPC; GDPR ra 71%, LegalBench-RAG
  không có ablation 2×2). **Xoá** vế "12–27% của kiến trúc truy hồi": bảng ablation của chính paper cho **1,4%** (CrPC),
  **43,6%** (CPC), **−57%** (GDPR); "12–27%" chỉ là phần dư `100 − (73..88)`.
- Reranker đa dụng hại legal retrieval (LegalBench-RAG Recall@64 61,06% → 47,54%) — **trích dẫn Pipitone & Alami 2024**,
  paper không tự chạy reranker (§6.2: "We do not include a reranker").
- Dense ≥ hybrid (GDPR 0,908 vs 0,868) — **chỉ đúng 1/3 corpus**: CrPC hybrid 0,804 > dense 0,800; CPC BM25 0,269 >
  hybrid 0,259 > dense 0,198.

Số của repo tự đứng được, không cần mượn: rerank dev +0,1181 / gold −0,0000 (p=0,952), `b1` ≈ `b2` +0,0298 (p=0,370).

## 2. Hiện trạng repo

| Thành phần | Trạng thái | Vị trí |
|---|---|---|
| Chunk theo cây Điều › Khoản › Điểm, mang lời dẫn cha | có (sâu hơn paper: paper chỉ Điều) | `corpus/chunker.py:60` `_NODE_KINDS` |
| Trần 512 / lá 768 / cứng 1024, đếm token thật | có | `chunker.py` `ChunkConfig`, raise khi vượt `max_len` |
| Tách theo câu khi lá quá cỡ | có (theo khoản trích dẫn → câu → từ) | `chunker.py:split_oversized` |
| BM25 + dense + RRF k=60 | có, là biến thể mặc định `b2` | `retriever.py:1362`, `rrf_k` ở `:176` |
| Quan hệ `tham_chieu` mức provision | có, **chỉ để đọc** | `relations.jsonl` (4.947 dòng; 3.835 `tham_chieu`) |
| Mở rộng tham chiếu | có, **sau** truy hồi (S2) | `retriever.py:883` |
| Metadata tham chiếu trên chunk | **thiếu** — record chunk chỉ có `footnotes` | `chunks.jsonl` |
| Augmentation **trước** embed | **thiếu** | — |
| Ba chẩn đoán ADR-0029 | có (P6-02, `b712f03`) | `scripts/build_window_artifacts.py:591` `_diagnose_a0`, `:669` `_diagnose_windows` |

## 3. Số đo trên artifact đã commit (probe, 04/11/2026)

`docs/corpus/artifacts/` — mã Bản corpus `2026-10-08@bfc575b04422`, 3.190 chunk, 11.879 provision có `id`.

| Đại lượng | Số |
|---|---|
| Dòng `relations.jsonl` / trong đó `kind = tham_chieu`, `level = provision` | 4.947 / **3.835** |
| Tham chiếu resolve được `target_id` trong corpus | **3.517** (91,7%) |
| Provision nguồn có ≥1 tham chiếu đi ra | 1.519 / 11.879 |
| **Chunk** có `provision_id` mang ≥1 tham chiếu đi ra | **569 / 3.190 (17,8%)** — xem đính chính dưới |
| Độ dài text provision đích: p50 / p90 | **154 / 387** ký tự |
| Phân bố theo văn bản (top) | `168/2024/NĐ-CP` 170, `65/2026/VBHN-BXD` 87, `49/VBHN-VPQH` 43 |

⇒ Tóm tắt 200 ký tự (tham số paper) là vừa; chi phí ≈ +50 token cho 20% chunk.

**Đính chính 04/11/2026 (SA đo lại trên artifact `2026-10-08@bfc575b04422`).** Con số `624/3.190` ở dòng trên **không tái
lập được**: không định nghĩa nào cho ra 624. Đo lại: 569 chunk (17,8%) theo luật strict của ticket 01 (target resolve → còn
`index` → không bãi bỏ); 570 nếu bỏ điều kiện `index`/hiệu lực của đích; 676 nếu tính cả quan hệ nằm ở tổ tiên; 731 nếu tính
mọi loại quan hệ. Tương tự, 3.517 resolve là **3.498** sau khi lọc strict; provision nguồn strict = **1.413** (không phải
1.519, số đó là "resolve được, chưa lọc"). **Ticket 02 là chủ duy nhất của bảng số này** — spec không giữ số nào mà không
có script tái lập.

## 4. Quyết định thiết kế

**D1 — `ref_text` là field **riêng**, không sửa `text`.** `chunk["text"]` đang phục vụ 5 chỗ: BM25 (`chunk_index.py:149`),
dense (`embed_index.py:271`), rerank (`retriever.py:542`), payload hiển thị nguyên văn (`embed_index.py:132` →
`retriever.py:1331`), và `citation_check.extract_legal_numbers`. Nhồi text của Điều khác vào `text` ⇒ panel nguyên văn
của Điều 7 hiện lẫn chữ Điều 12, và **số hiệu pháp lý của Điều 12 lọt vào kiểm tra trích dẫn** (ADR-0021) — sai
theo hướng nguy hiểm. Tách field ⇒ mỗi consumer tự chọn.

**D2 — Bản đồ consumer cho arm A4:** dense input = `text + ref_text`; BM25 = `text` (augment vào BM25 sẽ bơm số hiệu
của văn bản đích vào chỉ mục từ vựng, lẫn với S1 tra theo địa chỉ — knob, mặc định tắt); rerank = `text`; payload/UI =
`text`. Tổng độ dài vẫn dưới trần train 2.048 của `AITeamVN/Vietnamese_Embedding` (text ≤ 1.024 + ref ≈ 150).

**D3 — Ngân sách augment:** tối đa 3 tham chiếu, mỗi cái ~200 ký tự, chỉ nhận `target_id` resolve được và đích còn hiệu
lực. Chunk `part ∈ {"split", "tail"}` nhận cùng `ref_text` của provision gốc nhưng vẫn phải ≤ `max_len` khi ghép —
chặn cứng trong hàm augment, không cắt cụt `text`.

**D4 — Không đụng mặc định sản phẩm.** Như ADR-0029: A4 là **arm đo**, không vào `b2s1s3a` trừ khi qua cổng. Cổng:
trên **dev**, cận dưới CI 95% (paired bootstrap) của ΔRecall@10 so A0 > 0 **và** không giảm `money_kept`.

**D5 — Giới hạn power phải ghi trước khi chạy.** Tầng L3/llm-ref chỉ có **39 câu** (dựng từ chính cặp `tham_chieu`);
ADR-0019 ghi cần ~800 câu mới thấy +3 điểm. Paper báo +2,3% trên 1.211 câu. Kết luận khả dĩ nhất của A4 trên dev là
**"không kết luận được"**, và phải chấp nhận trước — nếu không sẽ lặp lại lỗi rerank (dev +0,1181 → gold −0,0000).
Không chạy gold cho A4 khi dev chưa qua cổng (ADR-0009: một lượt gold).

## 5. Đăng ký trước (bắt buộc trước lượt đo đầu của A4)

Trước khi embed A4, phải có addendum ADR (kiểu ADR-0029) ghi: định nghĩa arm, tham số (3 ref × 200 ký tự), consumer
nào dùng `ref_text`, metric chính/phụ, cổng đổi mặc định, ngân sách token, và **bất biến**: `text` byte-identical với
A0, `chunk_id` không đổi, `provisions.jsonl` không đổi sha256, `ref_text` tất định (cùng `relations.jsonl` ⇒ cùng bytes).
Sau lượt đo đầu không đổi gì.

## 6. Việc **không** làm (đã kiểm, không phải phỏng đoán)

- **Breadcrumb Chương/Mục vào chữ** (`ChunkConfig.include_chapter_in_text`, `chunker.py:82`): ADR-0016:12 đã loại vì
  48 token/Điều (header-heavy 35% → 17%), ADR-0016:49 giữ làm trục ablation. Source paper cho thấy nó không phải cơ chế
  thắng (Table 18: −0,6% trên NitiBench nơi breadcrumb yếu nhất). Ghi một dòng "đã kiểm, không đổi" cho chương RQ4,
  **không** mở lượt re-index.
- Ba metric nội tại kiểu paper (`boundary_precision`, section coverage, chunk-count efficiency): hai cái đầu tautology
  (§1), cái thứ ba đã có `chunker.chunk_stats`.
- MAP@10: `nDCG@10` binary đã gần tương đương, gold đa số một provision.
- Port `_split_section_by_sentences` (đếm `len//4`, header lặp mỗi cửa sổ): chunker hiện tại tốt hơn.
- Đổi trần/overlap: đã đăng ký ở ADR-0029 (A1/A3b), không mở thêm trục.

## 7. Ticket

| # | Việc | Phụ thuộc | Trạng thái |
|---|---|---|---|
| 01 | `cross_refs` + `ref_text` trong record chunk (nền, không đổi `text`) | — | ready-for-agent |
| 02 | Metric "phủ đích tham chiếu" + bảng bất khả thi cấu trúc (tái dùng ba chẩn đoán P6-02) | — | ready-for-agent |
| 03 | Cắt nhóm câu cross-ref trong eval + đo baseline nhóm đó trên dev/gold hiện có | — | ready-for-agent |
| 04 | Arm A4: augment vào input embed, collection riêng, đăng ký trước | 01, 03 | needs-triage |

Thứ tự: 01 → 02 → 03 → (chốt) → 04. Ticket 01–03 **không** cần GPU, **không** đụng Qdrant, chạy được trên cả hai máy.

## 8. Rủi ro

| Rủi ro | Cách kiểm |
|---|---|
| `cross_references.py` chưa đo precision ⇒ tập chunk được augment bẩn, A4 fail vì lý do không liên quan ý tưởng | Ticket 02 báo **kèm** số: tỉ lệ ref resolve được, và 20 mẫu (nguồn → đích) đọc tay trước khi tin A4 |
| `ref_text` lọt vào panel nguyên văn hoặc `citation_check` | Ticket 01: test khẳng định `payload_of()["text"] == chunk["text"]` và `citation_check` không thấy số của đích |
| Thêm field phá bất biến artifact (`invariants.check_chunks`, `chunk_file._corpus_code`) | Ticket 01: `text` byte-identical với `chunks.jsonl` hiện tại; `check_chunks` xanh; chỉ thêm khoá, không đổi khoá cũ |
| Dense hạ cấp im lặng khi worktree thiếu extra ⇒ số A4 trông như "không đổi gì" | Kiểm `degraded == False` và `dense candidates > 0` trước khi đọc số (MEMORY 04/11/2026) |
| So dev↔gold hai mẫu số khác nhau (như addendum ADR-0029 03/11) | A4 dùng chính `chunks.jsonl` A0 + thêm field ⇒ mẫu số **y hệt** A0, ghi rõ trong Comments |

## Chờ chủ dự án chốt

1. **`ref_text` field riêng (D1, đề xuất) hay nhồi thẳng `text` như paper** để so sánh được với họ? Nhồi `text` làm bẩn
   panel nguyên văn + kiểm tra trích dẫn, nên đề xuất giữ D1 và ghi rõ trong báo cáo là "khác paper ở điểm này, có lý do".
2. **Có mở A4** (kèm 1 lượt embed lại + 1 collection) hay dừng ở 01–03? Nếu mở, cần chốt ngân sách thời gian trước
   freeze 20/11/2026.

## 9. Quyết định SA 04/11/2026 (đã chốt với chủ dự án)

1. **Phạm vi trước freeze: chỉ ticket 02 + 03.** Ticket 01 là hạ tầng **chỉ** A4 dùng mà lại sửa `docs/corpus/artifacts/
   chunks.jsonl` đã commit ⇒ hoãn tới khi A4 được quyết; làm sớm là ràng buộc vĩnh viễn cho artifact mà chưa có consumer.
2. **`ref_text` là field riêng (D1) — chốt**, không nhồi `text`. Ghi vào báo cáo là "khác paper ở điểm này, có lý do"
   (panel nguyên văn + `citation_check`, ADR-0021).
3. **A4 không thuộc bảng RQ4.** ADR-0029 đã đóng băng câu chữ "bốn arm"; A4 là **trục mới** (augmentation lúc index),
   đăng ký bằng ADR riêng, báo cáo tách khỏi bảng RQ4.
4. **A4 chỉ mở sau freeze**, và chỉ khi đủ cả ba: (i) 02 + 03 xong; (ii) có ≥ 1 giờ GPU rảnh; (iii) có **câu hỏi phản biện
   cụ thể** cần A4 trả lời. Không đủ ⇒ đóng, viết một mục limitations. Không mở theo kiểu "cho đủ bộ".
5. **Metric A (ticket 02) phải là hàm của cái được ghép vào:** báo hai cột — `phủ@200` (tiền tố `min(len, 200)` ký tự của
   text đích, cột **so được** A0↔A4) và `phủ@full` (nguyên văn đích, chỉ có nghĩa với A0). 36,6% cặp có text đích > 200 ký tự
   ⇒ nếu chỉ đo full-containment thì A4 bị phạt ngay từ định nghĩa.
6. **Nhóm câu (ticket 03): gold-based là luật chính**, provenance (`tier`) là chẩn đoán. Đo trên 6 tệp dev: `ref` = **105/256
   câu (41%)**, `plain` = 151; `L3/llm-ref` 39/39 vào `ref`, `L2/colloquial` 0/36. Bắt buộc in bảng chéo `ref × tier`.
7. **Chất lượng `relations.jsonl`: 60 cặp phân tầng theo văn bản + CI Wilson**, thay cho 20 mẫu của ticket 02 (20 mẫu chỉ bắt
   được lỗi 10% với xác suất ≈ 61%). Dừng và báo lại nếu precision điểm < 85% hoặc một văn bản lớn < 70%.
8. **Thứ tự thi hành:** `--drop-gold` + addendum ADR-0013 **trước** (chặn cứng RQ4), rồi ticket 03 trên code đã có cờ đó. Cả
   hai sửa cùng `scripts/eval_retrieval.py` + `retrieval/eval.py` ⇒ một agent, một file, tuần tự.
9. **Bỏ guard `≤ 2.048 token` của ticket 01 khi viết lại:** nó rỗng (`text` đã bị chặn ≤ 1.024 token ở `chunker.py:344`,
   3 ref ≈ 150–180 token ⇒ tổng ≤ ~1.204). Nếu cần ngân sách thật thì đặt theo trần A1 (1.280 token).
10. **Bảng B chạy trên cả dev và gold-100** (`--gold docs/gold/gold-100.md`), hai bảng riêng, cùng script cùng luật token;
    mẫu số đếm **theo provision**, ghi rõ. Bảng RQ4 nào cũng phải có "trần cấu trúc" để đối chiếu.
11. **Thứ tự thi hành (chốt lại):** ticket 02 chạy **song song** ngay (script mới, không conflict); ticket 03 **sau** P6-04 vì
    cùng sửa `scripts/eval_retrieval.py`.
12. **Chia việc:** dev viết code cả 02 + 03; tester QA độc lập **và tự đọc 60 cặp** (người viết metric không tự đọc mẫu để
    xác nhận metric của mình).
13. **Ticket 02 in thêm cột `phủ@tautology`** — cài lại định nghĩa của paper (chunk chứa marker `→ §N`) trên cùng artifact
    A0, ghi rõ "định nghĩa của paper, cài lại để so"; ba cột: tautology / `phủ@200` / `phủ@full`.
14. **A4 ĐÓNG (wontfix), đóng luôn ticket 01.** Bằng chứng nguồn gần như rỗng: phép so tách được cơ chế chỉ có trên một
    corpus Thái, confound breadcrumb, 1 seed, không p-value; paper không có ablation bật/tắt augmentation; cỡ mẫu repo 105
    câu < 1.211 câu của paper; hiệu ứng âm thật (−1,8% câu thường). Ghi vào chương một mục limitations nêu confound + 1 seed.
15. **`TRUTH.md` nằm trong repo** ở `.scratch/p7-crossref-augment/TRUTH.md`, commit cùng spec; ticket 02/03 và chương báo cáo
    trích nó, không trích lại paper từ ký ức.
16. **Paper chỉ có v1**, không v2; arXiv `2610.26313v1` (19/10/2026) + repo HEAD `a4d2e21` (7 commit, không test/CI).
17. **Phê bình StrucChunk là một mục trong chương RQ4** ("cùng trục, khác phép đo"), không tách chương related-work riêng;
    related-work giữ một đoạn ngắn có trích dẫn kèm cảnh báo confound (breadcrumb + augmentation đổi cùng lúc, 1 seed).
18. **Commit tách đôi:** `docs(p7)` (spec + `TRUTH.md` + 4 ticket + 1 dòng `PLAN.md`) commit ngay; addendum ADR-0013 là commit
    `docs(adr)` riêng, sau khi chủ dự án duyệt câu chữ.
19. **NitiLink chỉ dùng làm bối cảnh cho kết quả âm S2 của RQ1**, ghi rõ "nguồn thứ cấp, paper không tự đo" và **không**
    để số của nó trong bảng RQ1 (bảng chỉ chứa số repo tự đo).
20. **Truy vết paper bằng sha256, không archive:** `paper.html` arXiv-v1 sha256 `6547fd57d218…be40`, `abs.html`
    `1201a97eab52…0c70`; ghi trong `TRUTH.md`.
