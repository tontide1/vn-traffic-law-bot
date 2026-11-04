# TRUTH.md — kiểm chứng StrucChunk (paper + source) so với `spec.md` P7

**Đọc ngày:** 2026-11-04 (UTC). **Read-only**: không sửa gì trong `vn-traffic-law-bot`.
**Truy vết bản đã đọc** (không archive file, chốt SA 04/11/2026): `paper.html` = HTML của **v1** sha256
`6547fd57d218a570a867a1e409213e1f704a7ab8f65fbb601eb5bfb4c33ebe40`; `abs.html` sha256
`1201a97eab5227d222256432942ca4ad2e81827cdade7db0a55387e4562d0c70`.

## Nguồn đã đọc

| Nguồn | Định danh thật | Ghi chú |
|---|---|---|
| Paper | arXiv **2610.26313v1** `[cs.AI] 19 Oct 2026`, "StrucChunk: Structure-Aware Retrieval for Legal Document RAG" (S. D. Singh, A. Tripathi, G. D. Singh) | `abs` 200, `html` 200. Chỉ **v1**, không có v2. Bản HTML đầy đủ (8 chương, 22 bảng) — dùng làm nguồn chính, không cần PDF |
| Source | `github.com/SinghSuryaDeep/legal-rag-strucchunk-1`, HEAD `a4d2e210c129172c9f6b96aa56d3368e9882ea70`, **7 commit**, nhánh `main`, commit cuối `2026-09-05` | Clone sạch, `git status` trống. 4.456 dòng Python |

Bản địa phương: `/tmp/p7-paper/{paper.html,paper.txt,abs.html,src/,probe_chunker.py}`. Mọi `path:line` dưới đây trỏ vào `src/` của bản clone.

**Lưu ý chung về trọng số bằng chứng:** mọi so sánh "StrucChunk vs baseline" trong paper đều dùng **1 seed** (42), và **không** có test thống kê nào cho các so sánh NitiBench (Table 18/19) — tức các số mà spec dựa vào nhiều nhất (+2,3% / −1,8% / −0,6%) là số điểm, không có CI, không có p-value.

---

## A. Paper / kết quả định lượng

| # | Khẳng định trong spec | Verdict | Trích dẫn / đối chiếu |
|---|---|---|---|
| A1 | Chunking **73–88%** tổng gain; kiến trúc truy hồi **12–27%** | **ĐÚNG (nửa đầu) / SAI (nửa sau)** | 73–88%: Table 13 "Chunking accounts for 0.248/0.283=88%", Table 15 "0.102/0.140=73%". Nhưng "12–27%" chỉ là câu chữ ở §2.5: *"the retrieval architecture … (contributing 12–27% of total gain)"* — **mâu thuẫn chính bảng ablation của họ**: retrieval effect = **1,4%** trên CrPC (Table 13: `+0.004`), **43,6%** trên CPC (Table 15: `+0.061/0.140`), **−57%** trên GDPR (Table 17: `−0.040`). "12–27%" đúng bằng phần dư `100 − (73..88)`, tức gồm cả số hạng interaction, không phải đóng góp của retriever |
| A2 | Reranker đa dụng **hại** retrieval pháp lý: LegalBench-RAG Recall@64 **61,06% → 47,54%** với Cohere | **ĐÚNG (nguyên văn) — nhưng là trích dẫn, không phải thí nghiệm của paper** | §2.5: *"The LegalBench-RAG study Pipitone and Alami (2024) found that a general-purpose Cohere reranker hurt performance on legal text (Recall@64 dropped from 61.06% to 47.54%)"*. §6.2 nhắc lại "13.5 percentage points". Paper **không tự chạy reranker**: §6.2 *"We do not include a reranker in our pipeline"* |
| A3 | Dense-only ≥ hybrid trên văn bản pháp lý hẹp: GDPR **0,908 vs 0,868** | **ĐÚNG cho GDPR, SAI nếu tổng quát hoá** | Table 16/17: `StrucChunk + Dense 0.908` vs `StrucChunk+Hybrid 0.868`, "Retrieval effect is negative". Nhưng ngược lại ở 2/3 corpus còn lại: CrPC hybrid 0,804 > dense 0,800 (Table 13); CPC **BM25 0,269 > hybrid 0,259 > dense 0,198** (Table 15). Câu "dense-only ≥ hybrid" chỉ đúng 1/3 corpus |
| A4 | Mở rộng tham chiếu **sau** truy hồi ("NitiLink") **không hiệu quả** | **ĐÚNG (paper nói) — nhưng là mô tả công trình trước** | §2.2: *"NitiLink does not consistently improve end-to-end performance"*; §6.1: *"NitiLink's post-retrieval approach was ineffective"*. Paper không tự chạy NitiLink. Lưu ý: nguồn gốc nói "not consistently", paper nâng thành "ineffective" |
| A5 | **+2,3%** câu cross-ref, **−1,8%** câu thường (Table 19); hierarchy-aware **0,861 → 0,856** = **−0,6%** (Table 18) | **ĐÚNG** | Table 18: `Hierarchy-Aware 0.861` → `StrucChunk 0.856`, `Δ HR@5 −0.005 (−0.6%)`. Table 19: cross-ref `+0.019 (+2.3%)`, plain `−0.016 (−1.8%)`. Khớp cả 4 số |
| A6 | Bộ cross-ref eval **1.211 câu**; cross-ref preservation **97,6% = 41/42** | **ĐÚNG (số có trong paper) — mẫu số 42 tự mâu thuẫn** | 1.211: §4.4 *"Cross-reference queries are identified as queries whose expected section has non-empty reference annotations (n=1,211, 32% of queries)"*; Table 19. 41/42: Table 7 `Cross-Ref Preservation (CrPC) 0.0% (0/42) → 97.6% (41/42)`. Nhưng §5.1 lại viết metric này đo *"the 1,131 CrPC cross-references"*, và Table 3 ghi CrPC có **1.131** cross-ref ⇒ mẫu số 42 không khớp 1.131 ở đâu cả |
| A7 | Ngưỡng **512 token**, hệ số **1,5×**, `max_cross_refs` mặc định **3** | **ĐÚNG** | Table 6: `Chunk Parameters max_tokens=512, overlap=0.15`. §3.3 + Algorithm 1 (dòng 13–14): `τ=|t|/4`, `if τ ≤ 1.5L`. Algorithm 1 dòng 1: `maximum cross-references r_max=3; summary length ℓ=200 characters`. Trong code: `strucchunk.py:92-97` (512 / 0.15 / 3 / 200); `1.5` **hardcode** ở `:162`, không phải tham số |
| A8 | Breadcrumb NitiBench chỉ `[tên luật > มาตรา N]`, **không có chương** | **ĐÚNG** | §3.3: *"[law_name > mātrā N] (Thai)"*; §4.4 liệt kê StrucChunk = *"Section text + hierarchical breadcrumb [law_name > mātrā N] + pre-embedded cross-reference summaries"*. Code `run_nitibench_ccl.py:152`. (Ngược lại §2.3 nói chung breadcrumb là `[Law > Chapter > Section N]` — chỉ đúng cho CrPC/GDPR) |
| A9 | Có báo **ý nghĩa thống kê / CI / số seed**? | **CÓ test + CI, KHÔNG có nhiều seed, KHÔNG có test cho NitiBench** | Table 22: Wilcoxon signed-rank + Benjamini–Hochberg, Cohen's d, *"CIs are 95% bootstrap intervals (n=1000) on ΔRecall@5"*. Seed: Table 6 chỉ ghi `Random Seed 42` — **một** seed, không có phương sai giữa lần chạy. Table 22 **không có dòng NitiBench** ⇒ Table 18/19 (−0,6% / +2,3% / −1,8%) không có p-value, không có CI. Ngoài ra Table 22 so **StrucChunk vs baseline**, không có dòng StrucChunk vs Hierarchy-Aware |
| A10 | Dataset / ngôn ngữ / cỡ test / có phải mọi kết luận từ **một** corpus? | **5 corpus, 2 ngôn ngữ, KHÔNG có tiếng Việt; không phải một corpus** | CrPC 501 + CPC 501 (Ấn Độ, tiếng Anh), GDPR 501 (EU, Anh), LegalBench-RAG 776 (hợp đồng, Anh), NitiBench-CCL 3.730 (luật tài chính Thái, tiếng Thái) — Table 2. Tổng theo danh sách = **6.009**, trong khi abstract nói *"5,256 evaluation queries"* ⇒ paper tự lệch 753 câu. Điểm quan trọng: phép so sánh **tách được** cơ chế (StrucChunk vs Hierarchy-Aware, cùng chunk==provision) chỉ có **duy nhất** trên NitiBench-CCL (Thái) |

---

## B. Source repo — các dòng code spec đã trích

| # | Khẳng định | Verdict | Trích dẫn |
|---|---|---|---|
| B1 | `chunking_quality.py:125-128`: boundary precision = tỉ lệ chunk có `section_id` ⇒ tautology | **ĐÚNG, khớp chính xác dòng** | `:123-128` `# StrucChunk always sets section_id; RecursiveChunker never does` → `has_section_id = any(...)`; `aligned = sum(...)`; `return aligned / max(len(chunks),1)`. Đường vào: `boundary_precision()` (`:95-108`) chọn nhánh này khi mọi section có `char_offset`; `RecursiveChunker` không set `section_id` ⇒ rơi xuống fingerprint ⇒ 7,7%. Vậy 100% vs 7,7% là **định nghĩa**, không phải đo |
| B2 | `:224-235`: preservation chỉ kiểm "title **hoặc** `§N`/`Section N` trong text" | **ĐÚNG, thiếu 1 nhánh regex** | `:224-227` `title_present`; `:228-233` `num_pattern` gồm `Section\s+N`, `§\s*N` **và `Article\s+N`** (spec bỏ sót); `:235` `if title_present or num_present`. Metric còn lọc `∩ doc_pairs` ở `:242-244` nên không "luôn True tuyệt đối" — nhưng với ref **đã chèn vào text** thì `num_present` luôn True |
| B3 | `strucchunk.py:137-138`: augmentation **luôn** ghi `→ §{ref}: …` | **ĐÚNG về hành vi, lệch dòng** | Dòng ghi thật là `strucchunk.py:139`: `parts.append(f"  \u2192 \u00a7{ref['section']}: {ref['summary']}")`; `:137` là `"[CROSS-REFERENCES:]"`, `:138` là vòng `for`. Chạy `probe_chunker.py` xác nhận output `→ §168: …` cho mọi ref |
| B4 | `:193` `refs[:max_cross_refs]` cắt bớt tham chiếu | **ĐÚNG dòng — SAI hệ quả spec suy ra** | `:193` `return refs[:self.max_cross_refs]` đúng. Nhưng cắt xảy ra **trước** khi dựng metadata (`:155` dùng cùng list đã cắt) và trước khi ghép text (`:138`) ⇒ **không** có ref nào "có trong metadata mà thiếu trong text". Vì vậy 41/42 **không thể** là "1 ref bị cắt": lệch phải do `doc_pairs` (parser `section.cross_references`, `pdf_parser.py:249-255`) khác tập ref regex của chunker |
| B5 | `:142` `len(text)//4` cho **mọi** ngưỡng; header+ref nằm trong `full_content` rồi cắt cửa sổ ⇒ header/ref **lặp ở mọi cửa sổ** | **ĐÚNG (nửa đầu) / SAI (nửa sau)** | `len//4`: `:142` (cổng 1,5×), `:223` (unit), `:235` (overlap), `:263`+`:266` (hạn paragraph). **Nhưng** header là paragraph đầu, khối cross-ref là paragraph cuối (`:130-141`), `_split_section_by_sentences` cắt theo `"\n\n"` (`:261`) ⇒ header chỉ ở cửa sổ **đầu**, ref chỉ ở cửa sổ **cuối**. Đo bằng `probe_chunker.py`: 6 cửa sổ, `breadcrumb` chỉ ở idx 0, `CROSS-REFERENCES` chỉ ở idx 5; chỉ **metadata** lặp. Thêm: trần 1,5× **không được bảo đảm** — cùng probe cho ra 1 chunk 4.652 ký tự ≈ **1.163 token** với `chunk_size=512` (unit không tách được thì không bị cắt, `:225-245`) |
| B6 | `run_nitibench_ccl.py:152` format breadcrumb như A8 | **ĐÚNG, khớp chính xác dòng** | `:152` `breadcrumb = f"[{sec['law_name']} > มาตรา {sec['section_num']}]"`. Đây là breadcrumb của **StrucChunk**; baseline Hierarchy-Aware (`:137`) là `{"text": n["text"], "section_id": ...}` — **không** breadcrumb, **không** augment |
| B7 | Source **không** test/CI/seed cố định; repo **7 commit**, HEAD `a4d2e21` | **ĐÚNG (test/CI, commit, HEAD) / SAI (seed)** | `find` không có `tests/`, `.github/`, `*test*` (chỉ `statistical_tests.py`); không workflow. `git rev-list --count HEAD` = **7**; HEAD = `a4d2e210c129172c9f6b96aa56d3368e9882ea70`. Nhưng **có** seed cố định 42: `statistical_tests.py:163,217,285`, `run_experiments.py:67,81,548`, `run_legalbench_rag.py:74-77` |

---

## C. Câu hỏi mở

| # | Câu hỏi | Trả lời | Dẫn chứng |
|---|---|---|---|
| C1 | Augment vào **input embed** hay **text lưu trữ**? Có tách field? | **Cả hai là một**: ghép thẳng vào `text`, embed chính `text` đó, **không tách field** | `run_nitibench_ccl.py:160-163` dựng `full_text` rồi `chunks.append({"text": full_text, "section_id": sec_id})`; `:174` `texts = [c["text"] for c in chunks]`. Đường class: `strucchunk.py:141` `full_content = "\n".join(parts)` → `:163` `{"text": full_content}` → `run_experiments.py:137` `struc_texts = [c["text"] …]`. Không có key phụ nào cho phần augment ⇒ **D1 của spec (field `ref_text` riêng) là khác paper, không phải bê từ paper** |
| C2 | Có **ablation riêng** cho augmentation (bật/tắt)? | **Không có.** `add_breadcrumbs=True` / `resolve_cross_refs=True` hardcode ở **mọi** call site; không lần chạy nào tắt | `run_experiments.py:112-113`, `legalbench_rag_evaluator.py:361-362`, `chunking_quality.py:507-508`. Delta duy nhất chạm augmentation là Table 18/19, và nó **gộp breadcrumb + augmentation** — chính §6.1 viết *"adding breadcrumb + cross-reference augmentation produces a smaller overall change of −0.6%"*, trong khi caption Table 19 lại quy riêng cho augmentation ⇒ **paper tự mâu thuẫn**; +2,3% **không** phải bằng chứng riêng cho augmentation |
| C3 | Có báo **chi phí token** / độ dài chunk sau augment? | **Không** | Paper chỉ nêu tóm tắt 200 ký tự (§3.3, Algorithm 1) và số chunk (503 CrPC / 126 GDPR, §4.7). Không có bảng độ dài chunk sau augment, không có ngân sách token. Code có `breadcrumb_stats()` (docstring `strucchunk.py:25-28`) nhưng paper không báo số nào từ nó |
| C4 | Có chỗ nào nói augmentation giúp **chunk của provision nguồn** khớp câu hỏi **về nội dung provision đích**? | **Không.** Cơ chế họ nêu là *tính đầy đủ ngữ nghĩa của chunk nguồn* + *điều kiện biên về cách diễn đạt câu hỏi*, không phải "câu hỏi về provision đích" | §3.1: *"Cross-reference co-location: if s\* semantically depends on a cross-referenced provision s′, and f does not co-locate s′'s content in s\*'s chunk, the embedding of s\*'s chunk is incomplete"*; §6.1: *"the dense similarity score itself reflects cross-reference content"*; §5.7 nêu điều kiện biên: lợi nhất *"when queries use semantic rather than citation-based formulations"*. Tập cross-ref của họ = câu hỏi mà **section kỳ vọng** có tham chiếu (§4.4; `run_nitibench_ccl.py:97` `bool(corpus.get(eid,{}).get("cross_refs"))`) — tức câu hỏi vẫn **về provision nguồn**. Không có thí nghiệm nào lấy provision đích làm gold cho chunk được augment |

---

## Danh sách khẳng định trong spec KHÔNG được nguồn ủng hộ

1. **"Kiến trúc truy hồi 12–27% tổng gain"** — câu chữ có ở §2.5, nhưng bảng ablation của chính paper cho 1,4% (CrPC), 43,6% (CPC), −57% (GDPR). Đây là **số sai**, không dùng làm luận cứ.
2. **"header/ref lặp ở mọi cửa sổ"** — sai; đo trực tiếp: header chỉ ở cửa sổ đầu, khối cross-ref chỉ ở cửa sổ cuối. Chỉ *metadata* lặp.
3. **"41/42 thực chất là 1 ref bị cắt bởi `refs[:max_cross_refs]`"** — không suy ra được: cắt xảy ra trước khi dựng metadata, nên metadata và text nhất quán. Nguyên nhân lệch 1/42 phải là chỗ khác (parser refs vs regex refs), chưa kiểm được (cần chạy parser CrPC).
4. **"Reranker hại 61,06 → 47,54"** như bằng chứng của paper — là **trích dẫn** Pipitone & Alami (2024); paper không tự chạy reranker. Dùng được, nhưng phải ghi là nguồn thứ cấp.
5. **"NitiLink không hiệu quả"** như kết quả của paper — là mô tả công trình trước; nguồn gốc nói "not consistently improve", paper nâng thành "ineffective".
6. **"Dense-only ≥ hybrid trên văn bản pháp lý hẹp"** như quy luật — chỉ đúng GDPR; CrPC ngược (hybrid > dense), CPC ngược mạnh (BM25 > hybrid > dense).
7. **"+2,3% trên câu cross-ref là nhờ augmentation"** — delta gộp breadcrumb + augmentation (chính §6.1 nói vậy), không tách; và không có p-value/CI.
8. **"Chunking 73–88% tổng gain"** như quy luật 5 corpus — chỉ tính được trên 2 corpus (CrPC, CPC); GDPR ra 71%, LBR không có ablation 2×2.
9. **B2 "chỉ kiểm title hoặc §N/Section N"** — thiếu nhánh `Article N` (`:231`).
10. **B7 "không có seed cố định"** — có seed 42 ở mọi entry point; đúng phần "không test/không CI".
11. **A6 mẫu số 42** — spec không nêu rằng paper tự mâu thuẫn: §5.1 nói metric đo trên 1.131 cross-ref, Table 3 ghi 1.131, Table 7 lại báo 41/42.
12. **"5.256 câu eval"** — cộng các thành phần trong Table 2 ra 6.009.

## Rủi ro nếu repo mượn cơ chế này

- **Bằng chứng cho đúng cơ chế gần như bằng 0.** Thứ duy nhất tách được "chunk == một provision" khỏi phần còn lại là Table 18/19 trên **một** corpus Thái, nơi breadcrumb cũng đổi cùng lúc, không test thống kê, 1 seed. Arm A4 không có "kết quả paper" để so — chỉ có một giả thuyết.
- **Hiệu ứng âm có thật**: −1,8% HR@5 trên câu thường. A4 phải đo **cả** nhóm không cross-ref, không chỉ nhóm cross-ref, nếu không sẽ lặp lại kiểu rerank (dev +0,1181 → gold −0,0000).
- **Không học được gì về tách field.** Paper nhồi thẳng vào `text` và embed chính text đó (C1) — tức đúng cái D1 của spec muốn tránh. Nếu bê nguyên, panel nguyên văn của Điều 7 sẽ hiện chữ Điều 12 và `citation_check` sẽ bắt số hiệu của đích (ADR-0021). Paper không có consumer nào để tham chiếu cách xử lý.
- **Không có chuẩn ngân sách token.** Paper không báo chi phí sau augment, và code không bảo đảm trần (đo được chunk 1.163 token với `chunk_size=512`). Đừng lấy 512/1,5× của paper làm mốc.
- **Đừng port metric nội tại.** `boundary_precision` (B1) và `cross_ref_preservation` (B2+B3) sẽ in ra "100% / 97,6%" trên gần như mọi cấu hình — port vào sẽ tạo cảm giác đã kiểm chứng mà không đo gì.
- **Power**: paper cần 1.211 câu để thấy +2,3% **không có CI**; repo có 39 câu ở tầng L3 ⇒ gần như chắc chắn kết luận là "không kết luận được". Phải ghi trước, như D5 của spec đã làm.
