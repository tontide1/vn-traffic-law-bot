# PLAN — traffic-law-chatbot

Kế hoạch từ 05/10/2026 đến lúc **freeze feature ngày 31/10/2026**. Từ 01/11 chỉ còn chạy đo trên gold set và viết báo cáo đồ án.
Thuật ngữ dùng theo `CONTEXT.md`, các quyết định nằm ở `docs/adr/`. Khi bắt tay làm, mỗi giai đoạn được tách thành ticket trong `.scratch/` (xem `docs/agents/issue-tracker.md`). Cột **Trạng thái** (⏳ chưa bắt đầu / 🔄 đang làm / ✅ xong) được cập nhật mỗi khi chuyển giai đoạn, kèm link tới thư mục ticket. Không có file `TODO.md` riêng.

## Mục tiêu

1. **Đồ án tốt nghiệp** (thay cho VinaLawRAG) với 3 câu hỏi nghiên cứu:
   - **RQ1:** Retrieval hiểu cấu trúc (tra theo địa chỉ pháp lý, mở rộng tham chiếu chéo, ghi chú và ưu tiên theo hiệu lực, chuẩn hoá truy vấn theo loại phương tiện và viết tắt) tăng Recall@k ở mức provision bao nhiêu so với hybrid BM25 + dense?
   - **RQ2:** Reranker AITeamVN gốc so với checkpoint-4500 của UIT-DSC so với bản fine-tune trên corpus giao thông, và so với decision model Jev qua API (RJ, ADR-0026).
   - **RQ3:** Kiểm tra trích dẫn tất định giảm tỷ lệ trích dẫn sai và con số pháp lý sai trong câu trả lời bao nhiêu?
2. **Sản phẩm thật**: có một bản public (guest và tài khoản) cùng gói tự host bằng docker compose, chọn được LLM qua API hoặc LLM local.

## Bảng ablation (cùng gold set, so sánh bằng paired bootstrap)

```
B0 BM25 → B1 dense → B2 hybrid RRF
 → R1 + reranker gốc → R2 + checkpoint-4500 → R3 + fine-tune traffic → RJ + Jev qua API (ADR-0026)   (RQ2)
 → S1 + tra theo địa chỉ pháp lý → S2 + mở rộng tham chiếu → S3a + hiệu lực (ghi chú, ưu tiên provision mới) → S3b + chuẩn hoá truy vấn (loại phương tiện, viết tắt)  (RQ1)
Answer: G0 generator → G1 + kiểm tra trích dẫn                                  (RQ3)
Metric: Recall@5/10, MRR, nDCG@10 theo gold provision; citation P/R; độ đúng con số pháp lý; tỷ lệ từ chối đúng; latency p50/p95; chi phí/câu
Ngân sách: mọi biến thể so ở cùng N chunk bằng chứng (ADR-0018); một bước chỉ bật trong sản phẩm khi qua quy tắc ADR-0019; S3b không lọc theo nhãn cấu trúc (ADR-0004, addendum 08/10/2026)
```

## Các giai đoạn

| Giai đoạn | Thời gian | Nội dung | Cổng qua | Trạng thái |
|---|---|---|---|---|
| **P0 Khởi tạo + spike** | 05–07/10 | Khung repo (uv, ruff, pytest, compose PG + Qdrant). Spike BM25X (ADR-0006; trượt cổng, thay bằng BM25 tự viết ở ADR-0014). Gọi thử LiteLLM với Gemini, Ollama, vLLM và llama.cpp để lấy JSON theo schema, pin phiên bản và hash (ADR-0007). Đo VRAM khi chạy embedding + reranker trên GTX 1660S | BM25X đạt, nếu không thì chuyển sang fallback (đã chuyển: ADR-0014). Model vừa VRAM | ✅ xong ([ticket](.scratch/p0-bootstrap/issues/)) |
| **P1 Corpus** | 06–12/10 | Chốt `docs/corpus/candidates.md`, tải file nguồn (HTML/DOCX để parse, kèm PDF; commit tất cả theo ADR-0010). Parser tách văn bản thành provision. Chunker thích ứng. Trích tham chiếu chéo thành quan hệ. Ghi `documents/provisions/relations.jsonl`, nạp vào PG, index vào Qdrant và BM25 tự viết (ADR-0014; không dùng BM25X) | Test parser trên mẫu NĐ 168 và Luật 36 (VBHN) | ✅ xong ([ticket](.scratch/p1-corpus/issues/); ticket 22 để backlog) |
| **P2 Đánh giá** | 09–15/10 | Gold set 100 câu (LLM viết nháp, chủ dự án duyệt). Dev set tổng hợp. Metric ở mức provision kèm paired bootstrap. Chạy B0–B2, R1, R2 | Có số baseline | ✅ xong (harness + dev set 256 câu; gold đã duyệt ở `docs/gold/gold-100.md` nhưng **chưa chạy chính thức** — ADR-0009: chạy một lần sau ticket P4-12 và P4-06) |
| **P3 Retrieval hiểu cấu trúc + fine-tune** | 13–20/10 | S1–S3b (ADR-0018, ADR-0019). Fine-tune reranker trên Kaggle T4 (R3), theo quy tắc chống rò rỉ ở ADR-0009. **Nếu trễ thì cắt theo thứ tự: fine-tune (R3), rồi S3b, rồi S2** | Có số RQ1 và RQ2 | ✅ xong ([ticket](.scratch/p3-retrieval-seam/issues/); bảng ablation + mặc định ở ADR-0020, ticket 18 chờ kiến trúc sư kiểm chứng độc lập) |
| **P4 Answer + sản phẩm** | 16–24/10 | Analyzer, generator, kiểm tra trích dẫn (G0/G1). API SSE với hàng đợi riêng cho từng request. Guest + tài khoản (JWT). Rate limit và trần ngân sách. Trace. UI React gồm chat, panel trích dẫn hiện nguyên văn provision, feedback, đổi mật khẩu. Trang admin (tài khoản, trace, feedback, chi phí theo ngày). **Lõi không cắt:** câu hỏi → truy hồi → generator → kiểm tra trích dẫn (ADR-0021) → UI chat + panel nguyên văn → trace, cùng trần ngân sách toàn cục theo ngày, giới hạn thô theo IP và lưu feedback. **Nếu trễ thì cắt theo thứ tự:** (1) phần xem feedback và chi phí của trang admin (xem tạm bằng SQL) → (2) cả trang admin → (3) hạn mức riêng cho tài khoản → (4) tài khoản JWT (chỉ còn guest). Chức năng bị cắt vẫn hiện trên UI ở trạng thái disabled, tooltip "(SẮP CÓ)" | Chạy được trọn luồng từ câu hỏi đến câu trả lời | 🔄 đang làm ([ticket](.scratch/p4-answer-product/issues/), [spec](.scratch/p4-answer-product/spec.md); 02–05, 07, 09–12, 16 xong; 08 còn chụp banner; 17, 18 đã chạy thật 29/10 (17 còn ô xếp hạng bằng chứng + câu gợi ý); 06 mới smoke 5 câu; 13, 14 chờ; còn 15) |
| **P5 Đóng gói + deploy** | 24–31/10 | Ba profile compose `cpu`/`gpu`/`local-llm`. Artifact dựng sẵn + `make bootstrap`. PC nhà + Cloudflare Tunnel. CI (ruff, unit, retrieval regression trên fixture nhỏ, build image). Nginx cho SSE: `proxy_buffering off`, `proxy_read_timeout` lớn hơn `REQUEST_TIMEOUT_SECONDS` (180 s), kiểm timeout của Cloudflare Tunnel với một lượt dài thật (ghi 16/10 sau review best practice). Lịch chạy xoá trace quá 90 ngày (spec "Trace"; câu SQL đã có ở `002_app.sql`, chưa có lịch). Nguồn LLM cho bản public + hạn mức cho buổi demo (0 code, xem ticket 01) | **Freeze 31/10** | 🔄 đang làm ([ticket](.scratch/p5-deploy/issues/); 02 CI tối thiểu xanh lần đầu 31/10 — run `41170555885`, 21m38s, đã đóng; còn 01) |

**Đường găng:** P1. Những việc chỉ chủ dự án làm được: kiểm chứng và tải văn bản (P1), duyệt gold set (P2, khoảng 4–5 giờ).

## Việc của chủ dự án (còn treo, ghi 16/10/2026)

Agent không làm thay được các việc này.

- [ ] **Rotate key Stitch** (key thật từng nằm trong `.env.example`/`.mcp.json` cục bộ, chưa vào commit; bản sao `/tmp/vntl-local-backup-1610/` đã không còn, kiểm 16/10/2026).
- [ ] **Key TypeSafe (`JEV_API_KEY`, `JEV_ENABLED`) trong `.env`** cho ticket 14 (chọn ngưỡng, Q4 trên dev) và 15.
- [ ] **Nạp credit OpenRouter + khoá `OPENROUTER_API_KEY`** (29/10/2026: bỏ CLIProxyAPI, app gọi thẳng OpenRouter — ADR-0028; `.env` app cần `OPENROUTER_API_KEY`, `LLM_MODEL` là slug OpenRouter, ghim provider chỉ khi đo: `--pin-provider`). `max_tokens` đã chốt 21/10 (analyzer 2048, generator 4096); mức thinking nay đặt bằng `LLM_<VAI>_EFFORT`, trống = không gửi — addendum ADR-0027. **Cập nhật 31/10/2026:** `MAX_TOKENS` = 8192 cả hai vai (thinking tính vào trần, trần cũ làm cắt JSON); thinking chốt **`low`** cả hai vai sau khi đo 4 mức (ADR-0022 addendum 31/10); để trống `LLM_<VAI>_EFFORT` = thinking **mặc định của provider**, không phải tắt. Cần cho ticket 06 chạy thật trên Arch.
- [ ] **Soạn 6 tệp prompt theo model** (3 model × 2 vai, ADR-0022) và duyệt **30 câu Câu trả lời dựng sẵn** (ticket 14).
- [ ] **Quyết dòng S3b "nón bảo hiểm → mũ bảo hiểm"** trong `docs/corpus/query_normalization.toml` (hiện thiếu; Arch 16/10: dense không cứu, gold `168/2024/NĐ-CP:Điều7.Khoản2.Điểmh` vẫn hạng 6 vì khác từ vựng) và/hoặc đưa câu "không đội nón bảo hiểm thì bị phạt bao nhiêu tiền" vào dev set.
- [ ] **Purge `reference/`** (91 MB, có chuỗi giống Gemini key) trước khi public repo (xem Rủi ro).
- [x] `stash@{0}` (WIP P3-18 cũ): `git stash list` rỗng, đã drop.

## Tham khảo

Mọi code của dự án được viết mới. VinaLawRAG (dự án đã dừng) và hai repo trong `reference/` chỉ được đọc để mượn ý tưởng, rút bài học, rồi đề xuất cách tốt hơn cho dự án này; không port code.

| Ý tưởng cần xem | Nguồn |
|---|---|
| Tokenizer pháp lý, RRF, union ứng viên, gọi cross-encoder | VinaLawRAG `main`: `backend/services/retrieval/` |
| Harness đo, paired bootstrap, protocol latency | VinaLawRAG `main`: `benchmarks/` |
| Khung backend (auth, session, message, source, lookup) | VinaLawRAG `main`: `backend/{api,core,db}` |
| Regex Điều/Khoản/Điểm, metadata trạng thái, sibling + tham chiếu chéo, prompt generator | `reference/TRAFFIC_LAW_LLM_RAG_AGENTIC/source/` |
| Metric (nDCG, citation P/R), bộ câu hỏi 25 câu | `reference/TRAFFIC_LAW_LLM_RAG_AGENTIC/research/` |
| SSE end-to-end, JWT, nginx proxy | `reference/Agentic-RAG-Traffic-Law/` |
| Danh sách văn bản ứng viên | Metadata của cả hai repo trong `reference/` (đã dùng cho `docs/corpus/candidates.md`) |

Artifact thực nghiệm (không phải code) vẫn được dùng: reranker checkpoint-4500 của UIT-DSC cho dòng R2 (RQ2). Nếu R2 được chọn cho sản phẩm thì phải publish checkpoint để bản tự host tải được.

## Rủi ro

| Rủi ro | Ứng phó |
|---|---|
| ~~BM25X không hỗ trợ input đã tách sẵn hoặc bigram~~ | Đã xảy ra ở spike P0-02: dùng BM25 tự viết thuần stdlib (ADR-0014) |
| QCVN báo hiệu đường bộ (TT 51/2024/TT-BGTVT) có nhiều hình và bảng | Parser lấy phần text; bảng/hình/ký hiệu trích sang text bằng model vision (muse-spark-1.3, ticket P1-08), pilot trước khi chạy hàng loạt, gắn nhãn `annex_extracted` |
| Embedding + reranker vượt 6GB VRAM | Dùng fp16 hoặc giảm số ứng viên rerank; đo ngay ở P0 |
| Fine-tune quá lâu trên Kaggle | Cắt R3, giữ R1 và R2 |
| Duyệt gold set chậm, kéo trễ P2 | LLM viết nháp sớm (ngay khi có provision), duyệt theo đợt 25 câu |
| Repo chuyển sang public mà còn `reference/` trong lịch sử git | `reference/Agentic-RAG-Traffic-Law/research/claw.ipynb` chứa một chuỗi giống Gemini API key (của tác giả gốc), và cả hai repo trong `reference/` không có LICENSE. Trước khi public phải xoá `reference/` khỏi toàn bộ lịch sử git; chỉ rewrite history khi chủ dự án yêu cầu rõ |
| 100 câu không đủ để thấy khác biệt | Paired bootstrap; báo cáo khoảng tin cậy; không kết luận từ chênh lệch dưới khoảng 5 điểm |

## Để sau v1

Những việc đã chủ động hoãn; chỉ làm sau freeze hoặc khi còn thời gian.

- Xác minh email khi đăng ký và tự đặt lại mật khẩu qua SMTP (ADR-0008). v1: chủ dự án đặt lại mật khẩu qua trang admin.
- Mở rộng dev set; mở rộng gold set cho sản phẩm sau khi bảo vệ đồ án (ADR-0009).
- Quản lý phiên bản đầy đủ theo provision (ADR-0002).
- Tối ưu deploy (VPS, cloud GPU) (ADR-0008).
- Index node `annex` thô (QCVN 41:2024 cắt từ 51/2024/TT-BGTVT, mẫu biểu 27/29/65): v1 **không index** (chủ dự án chốt 07/10/2026, làm sau). Hệ quả: nhóm câu hỏi "báo hiệu đường bộ" chưa được corpus phủ, phải ghi rõ khi soạn gold set P2. Chỉ `annex_extracted` có `auto_check: pass` được index (ADR-0015).
- Trang lược đồ quan hệ văn bản cho người dùng (tham chiếu, sửa đổi, thay thế), dựng từ view `relations_both` (chủ dự án chốt 08/10/2026).
- Trục trần chunk 1024: phải mint Bản corpus mới và so theo token (ADR-0018); không mở trước freeze.
- Tra theo địa chỉ không kèm số hiệu (ưu tiên provision thuộc văn bản "xử phạt" khi câu có từ khoá phạt hoặc trừ điểm): chỉ mở khi log thật cho thấy nhu cầu (ADR-0004, addendum 08/10/2026).
- Biến thể agentic (LangGraph hoặc vòng tool-calling tự viết): hỏi lại khi câu mơ hồ, hội thoại nhiều lượt, tự tra thêm văn bản liên quan. Chạy **song song** với pipeline tất định làm baseline, so trên cùng gold (chất lượng, latency, chi phí/câu); không thay pipeline chính. Cần ADR mới hoặc addendum ADR-0004 trước khi làm (chủ dự án nêu 21/10/2026).
- **Liên hệ luật sư** (chủ dự án chốt hướng 21/10/2026; thuyết trình là "hướng mô hình kinh doanh", không khẳng định đã hợp lệ về môi giới dịch vụ pháp lý/phí giới thiệu):
  - Mục ở sidebar + nút gợi ý dưới câu trả lời khi "không tìm thấy căn cứ", kiểm tra trích dẫn cảnh báo, hoặc câu về tai nạn/tạm giữ xe/khiếu nại. "Mô tả vụ việc" điền sẵn từ câu hỏi + provision đã trích. Lĩnh vực thu hẹp về giao thông (xử phạt, tai nạn và bồi thường, GPLX/đăng ký xe, khiếu nại).
  - Dữ liệu cá nhân (Nghị định 13/2023 — chưa kiểm chứng điều khoản cụ thể): ô đồng ý chia sẻ cho luật sư, thời hạn lưu, cách xoá.
  - Role `lawyer`: khi đăng ký nộp giấy tờ nghiệp vụ (thẻ luật sư, Đoàn luật sư) + CCCD; admin duyệt thủ công trước khi nhận yêu cầu. Ảnh giấy tờ là dữ liệu nhạy cảm: lưu ngoài repo/trace, giới hạn quyền xem.
  - Admin nhiều vai (RBAC: quản lý admin, user, luật sư, yêu cầu liên hệ) — chủ dự án chấp nhận phần mở rộng này.
  - Thứ tự: (1) form + bảng `lawyer_requests` + admin đổi trạng thái → (2) role `lawyer` có duyệt hồ sơ → (3) RBAC nhiều admin, thanh toán/phí giới thiệu.
- Nợ kỹ thuật, rút ra khi gỡ comment toàn codebase (21/10/2026). Hoãn vì đụng pipeline ingest hoặc retrieval:
  - `corpus/`: gộp helper lặp. `_strip_numbering`/`_DOCNUM_SCAN` đang lặp ở amendments, cross_references, legal_address; `FOOTER_LINES` (invariants) trùng `_NOISE_LINES` (provision_parser); `_apply_text_errata` (seam_gate) trùng `_apply_errata`; regex `_HEAD_*` và `_is_noise` chép lại trong `vbpl_pdf_parser`. Sau khi gộp phải build lại corpus trên Arch và so artifact byte-for-byte.
  - Đổi các trường str có comment liệt kê giá trị hợp lệ sang `Literal`: `jev.py:262`, `legal_address.py` (AtomicTarget), `amendments.py:46-56`, `frontend/src/lib/types.ts` (`hieu_luc`, `CheckError.kind`). Trước khi đổi cần soát serialize JSON và tập giá trị thật trong corpus.
  - Fake LLM trong `test_answer_turn.py` ghi vai trò từng lần gọi (analyzer hay generator) thay cho comment.
  - Tách `retrieval/retriever.py` (~1.400 dòng) theo các bước S1/S2/S3a/S3b; chạy lại retrieval regression trên Arch.
  - ~~Không có CLI nạp PG từ artifact (`db.load_artifacts` chỉ được test gọi)~~ — **xong 30/10/2026**: `scripts/load_pg_corpus.py` (`--artifacts`, mặc định `build.COMMITTED`), `load_artifacts` đổi sang nhận `directory` thay vì 3 đường dẫn tệp.
