# PLAN — traffic-law-chatbot

Kế hoạch từ 05/10/2026 đến lúc **freeze feature ngày 20/11/2026** — dời từ 31/10 (+2 tuần, chốt 31/10/2026; dùng làm đệm rủi ro, không mở lại việc đã cắt). **P6 đo bổ sung chạy song song** 01–20/11 (không đổi feature nên không phải chờ freeze). Từ 01/11 chỉ còn đóng nốt P4/P5, **chạy đo bổ sung** (RQ4 chunking, lưới pool của RQ2 — P6), rồi viết báo cáo đồ án sau freeze.
Thuật ngữ dùng theo `CONTEXT.md`, các quyết định nằm ở `docs/adr/`. Khi bắt tay làm, mỗi giai đoạn được tách thành ticket trong `.scratch/` (xem `docs/agents/issue-tracker.md`). Cột **Trạng thái** (⏳ chưa bắt đầu / 🔄 đang làm / ✅ xong) được cập nhật mỗi khi chuyển giai đoạn, kèm link tới thư mục ticket. `TODO.md` chỉ giữ **thứ tự đầu việc ngắn hạn**, không đổi phạm vi hay đăng ký trước nào của file này.

## Mục tiêu

1. **Đồ án tốt nghiệp** (thay cho VinaLawRAG) với 4 câu hỏi nghiên cứu:
   - **RQ1:** Retrieval hiểu cấu trúc (tra theo địa chỉ pháp lý, mở rộng tham chiếu chéo, ghi chú và ưu tiên theo hiệu lực, chuẩn hoá truy vấn theo loại phương tiện và viết tắt) tăng Recall@k ở mức provision bao nhiêu so với hybrid BM25 + dense?
   - **RQ2:** Rerank có thật sự cần cho chatbot pháp luật không — và nếu cần thì mua được bao nhiêu Recall@10 trên mỗi 100 ms và mỗi $/1.000 câu? So không rerank / R1 (AITeamVN gốc) / R2 (checkpoint-4500) / R3 (fine-tune, nếu kịp) / RJ (decision model Jev qua API, ADR-0026) trên **cùng một trục chi phí** để kết quả là **đường cong** chứ không phải một điểm — *đăng ký 31/10 là lưới hybrid pool
20/50/100; lượt chạy 04–07/11 dùng trục thật `--rerank-candidates` 10/20/35 vì mở hybrid pool không mua Recall@10
(`.scratch/p6-measurement/issues/07-rq2-rj-row.md:60-65`), đính chính 19/11/2026*
   - **RQ3:** Kiểm tra trích dẫn tất định giảm tỷ lệ trích dẫn sai và con số pháp lý sai trong câu trả lời bao nhiêu?
   - **RQ4:** Chunking ở đơn vị provision (phân hoạch cây Điều › Khoản › Điểm, mang lời dẫn cha — ADR-0016) giữ được bao nhiêu Recall@10 ở mức provision so với cửa sổ trượt cố định, và ưu thế (nếu có) của cửa sổ trượt đến từ **ranh giới cắt** hay từ **mất địa chỉ pháp lý**? Mười chiến lược chia chunk — **12 cấu hình đo** (A0–A3b, A4–A10) — đăng ký trước ở `docs/adr/0029-chunking-arm-rq4-registration.md` (viết trước lượt đo đầu) và mở rộng ở `docs/adr/0033-chunking-grid-ten-strategies.md` (ADR-0033, chốt 16/11/2026).
2. **Sản phẩm thật**: có một bản public (guest và tài khoản) cùng gói tự host bằng docker compose, chọn được LLM qua API hoặc LLM local. **Đánh giá production-ready** trình bày thành một chương **12 nhóm** tiêu chí (**ADR-0032**: data, chunking, embedding, retrieval, reranking, context, generation, citation & legal accuracy, safety & security, performance, cost & resources, operational — `robustness` và `ops` của bảng nhãn 07/11 nằm trong operational) với **ba nhãn trạng thái** — `đã đo` / `có instrumentation, chưa chạy` / `không đo được (nêu lý do)` — không phải RQ, vì checklist không có giả thuyết và phép so. Số đã có dùng lại từ gold-100 (`.scratch/p4-answer-product/gold-100/RESULTS.md`).

## Bảng ablation (cùng gold set, so sánh bằng paired bootstrap)

```
B0 BM25 → B1 dense → B2 hybrid RRF
 → R1 + reranker gốc → R2 + checkpoint-4500 → R3 + fine-tune traffic → RJ + Jev qua API (ADR-0026)   (RQ2, trục `--rerank-candidates` 10/20/35)
 → S1 + tra theo địa chỉ pháp lý → S2 + mở rộng tham chiếu → S3a + hiệu lực (ghi chú, ưu tiên provision mới) → S3b + chuẩn hoá truy vấn (loại phương tiện, viết tắt)  (RQ1)
Answer: G0 generator → G1 + kiểm tra trích dẫn                                  (RQ3)
Chunk: A0 provision-tree 512 → A1 provision-tree 1024 → A2 fixed 512 thô → A3 fixed 512 + header/lời dẫn (+ A3b: header tính trong trần — lượt nhạy cảm của A3) → A4 fixed-size chồng 0 → A5 recursive character splitting → A6 sentence-based → A7 semantic (cắt tại Q90) → A8 parent-child (xếp hạng theo parent) → A9 contextual (bồi cảnh bằng LLM) → A10 late chunking (vector = mean-pool token)   (RQ4, ADR-0029 + ADR-0033)
Metric: Recall@5/10, MRR, nDCG@10 theo gold provision; citation P/R; độ đúng con số pháp lý; tỷ lệ từ chối đúng; latency p50/p95; chi phí/câu
Metric RQ4: Recall@10/MRR/nDCG@10 mức provision theo **span phủ** gold (100% và ≥50%) hoặc chunk nằm trọn trong nhánh gold (ADR-0029), báo cả hai mức X; ba chẩn đoán — % chunk cắt giữa provision, % chunk mất lời dẫn Khoản, tỷ lệ số tiền ở lời dẫn Khoản được bảo toàn (phép đếm 214/2.863 của ADR-0016, số đếm bằng `extract_legal_numbers`); hai ngân sách — N=10 chunk (ADR-0018) và equal-token ~2.000 (ADR-0018 yêu cầu so theo token khi đổi trần). **12 cấu hình** chạy **cùng một biến thể `b2`**, **retrieval-only** (S1/S3a cần địa chỉ provision nên không áp dụng cho A2/A3; ADR-0021 cũng không áp dụng được); ADR-0033 ghi rõ mỗi hàng đổi cái gì — **A8** đổi đơn vị xếp hạng (theo parent), **A9** đổi nội dung (bồi cảnh), **A10** đổi cách tạo vector (late chunking)
Ngân sách: mọi biến thể so ở cùng N chunk bằng chứng (ADR-0018); một bước chỉ bật trong sản phẩm khi qua quy tắc ADR-0019; S3b không lọc theo nhãn cấu trúc (ADR-0004, addendum 08/10/2026)
```

**Sản phẩm đang chạy khác mốc đo:** bước xếp lại mặc định = Jev `rjs3a`, cổng **Q1 tắt (1,01) / Q2 = 0,90 / Q4 = 0,7**
(`src/traffic_law_chatbot/answer/jev.py:105-109`; ADR-0030). Mốc so của RQ2 vẫn là `b2s1s3a`.

## Các giai đoạn

| Giai đoạn | Thời gian | Nội dung | Cổng qua | Trạng thái |
|---|---|---|---|---|
| **P0 Khởi tạo + spike** | 05–07/10 | Khung repo (uv, ruff, pytest, compose PG + Qdrant). Spike BM25X (ADR-0006; trượt cổng, thay bằng BM25 tự viết ở ADR-0014). Gọi thử LiteLLM với Gemini, Ollama, vLLM và llama.cpp để lấy JSON theo schema, pin phiên bản và hash (ADR-0007). Đo VRAM khi chạy embedding + reranker trên GTX 1660S | BM25X đạt, nếu không thì chuyển sang fallback (đã chuyển: ADR-0014). Model vừa VRAM | ✅ xong ([ticket](.scratch/p0-bootstrap/issues/)) |
| **P1 Corpus** | 06–12/10 | Chốt `docs/corpus/candidates.md`, tải file nguồn (HTML/DOCX để parse, kèm PDF; commit tất cả theo ADR-0010). Parser tách văn bản thành provision. Chunker thích ứng. Trích tham chiếu chéo thành quan hệ. Ghi `documents/provisions/relations.jsonl`, nạp vào PG, index vào Qdrant và BM25 tự viết (ADR-0014; không dùng BM25X) | Test parser trên mẫu NĐ 168 và Luật 36 (VBHN) | ✅ xong ([ticket](.scratch/p1-corpus/issues/); ticket 22 để backlog) |
| **P2 Đánh giá** | 09–15/10 | Gold set 100 câu (LLM viết nháp, chủ dự án duyệt). Dev set tổng hợp. Metric ở mức provision kèm paired bootstrap. Chạy B0–B2, R1, R2 | Có số baseline | ✅ xong (harness + dev set 256 câu; gold đã duyệt ở `docs/gold/gold-100.md` và **đã chạy chính thức** 31/10 — `.scratch/p4-answer-product/gold-100/RESULTS.md`, ADR-0009: một lượt duy nhất) |
| **P3 Retrieval hiểu cấu trúc + fine-tune** | 13–20/10 | S1–S3b (ADR-0018, ADR-0019). Fine-tune reranker trên Kaggle T4 (R3), theo quy tắc chống rò rỉ ở ADR-0009. **Nếu trễ thì cắt theo thứ tự: fine-tune (R3), rồi S3b, rồi S2** | Có số RQ1 và RQ2 | ✅ xong ([ticket](.scratch/p3-retrieval-seam/issues/); bảng ablation + mặc định cấu hình tra cứu ở ADR-0020; **bước xếp lại mặc định của sản phẩm = `rjs3a`**, ADR-0030; ticket 18 `done` 11/11) |
| **P4 Answer + sản phẩm** | 16–24/10 | Analyzer, generator, kiểm tra trích dẫn (G0/G1). API SSE với hàng đợi riêng cho từng request. Guest + tài khoản (JWT). Rate limit và trần ngân sách. Trace. UI React gồm chat, panel trích dẫn hiện nguyên văn provision, feedback, đổi mật khẩu. Trang admin (tài khoản, trace, feedback, chi phí theo ngày). **Lõi không cắt:** câu hỏi → truy hồi → generator → kiểm tra trích dẫn (ADR-0021) → UI chat + panel nguyên văn → trace, cùng trần ngân sách toàn cục theo ngày, giới hạn thô theo IP và lưu feedback. **Nếu trễ thì cắt theo thứ tự:** (1) phần xem feedback và chi phí của trang admin (xem tạm bằng SQL) → (2) cả trang admin → (3) hạn mức riêng cho tài khoản → (4) tài khoản JWT (chỉ còn guest). Chức năng bị cắt vẫn hiện trên UI ở trạng thái disabled, tooltip "(SẮP CÓ)" | Chạy được trọn luồng từ câu hỏi đến câu trả lời | 🔄 đang làm ([ticket](.scratch/p4-answer-product/issues/), [spec](.scratch/p4-answer-product/spec.md); 02–05, 07, 09–12, 16, 18, 19, 20 `done`; 14 `done` 09/11 — Q1 = 1,01 / Q2 = 0,90 / Q4 = 0,7 đã vào default; 15 `done` — RJ vào code, số ở P6-07; 30/30 câu dựng sẵn đã duyệt (11/11); còn mở: 06 (harness đã merge, chưa có số), 08 (chụp banner), 13 (`ready-for-agent`, Arch xong 07/11); 17 `done` 13/11 — chuẩn đạt = gold trong top-10 + trích đúng) |
| **P5 Đóng gói + deploy** | 24/10–20/11 | Ba profile compose `cpu`/`gpu`/`local-llm`. Artifact dựng sẵn + `make bootstrap`. PC nhà + Cloudflare Tunnel. CI (ruff, unit, retrieval regression trên fixture nhỏ, build image). Nginx cho SSE: `proxy_buffering off`, `proxy_read_timeout` lớn hơn `REQUEST_TIMEOUT_SECONDS` (180 s), kiểm timeout của Cloudflare Tunnel với một lượt dài thật (ghi 16/10 sau review best practice). Lịch chạy xoá trace quá 90 ngày (spec "Trace"; câu SQL đã có ở `002_app.sql`, chưa có lịch). Nguồn LLM cho bản public + hạn mức cho buổi demo (0 code, xem ticket 01) | **Freeze 20/11** | 🔄 đang làm ([ticket](.scratch/p5-deploy/issues/); 02 CI tối thiểu xanh lần đầu 31/10 — run `41170555885`, 21m38s, đã đóng; 01 `resolved` 14/11 — chủ dự án duyệt chi phí, egress máy thứ 2 chưa đo) |
| **P6 Đo bổ sung (song song P5)** | 01–20/11 | Chỉ đo, **không đổi feature** (ràng buộc kỹ thuật đã kiểm trong code: xem gạch đầu dòng dưới bảng). RQ4: dựng A1–A10 (+ A3b), eval dev **12 cấu hình**, gold retrieval-only một lượt cho cả 12 (không tune trên gold) — ADR-0033. RQ2: cùng trục `--rerank-candidates` cho không rerank/R1/R2/RJ, báo ΔRecall theo 100 ms và $/1.000 câu. Chương **12 nhóm** (ADR-0032): gán ba nhãn trạng thái, **TTFT gắn nhãn `không đo được`** (kiến trúc chưa stream token, P6-08) và bảng injection pass/fail | Có số RQ4 + bảng trạng thái **12 nhóm** **trước** khi viết chương | 🔄 10 ticket ở [`.scratch/p6-measurement/issues/`](.scratch/p6-measurement/issues/); A1 mở lại theo quyết định 01/11; **08 đã chốt (TTFT = `không đo được`)**, **01/02/03/06 xong** (`1a5258e`, `b712f03`, `3e67c7a`, `8fa8d06`; **01 đóng hẳn 19/11/2026**), **04/05 xong** (`f60b3a2`, `3958758` — bảng RQ4 dev + gold), **07 xong 06/11** (hàng RJ, $0,7012) và **09 xong 07/11** (bảng nhãn duyệt 07/11, chủ dự án chốt — bảng **12 nhóm** thay thế ở P10: `.scratch/p10-evaluation/issues/10a-twelve-group-table.md`, sinh lại ở `docs/research/metrics.md`)  |
| **P7 Phê bình StrucChunk + metric cross-ref** | 04–20/11 | Chỉ **đo**, không đổi feature: `scripts/crossref_metrics.py` (metric "phủ đích" trung thực, 3 cột tautology/`@200`/`@full`, cộng bảng "trần cấu trúc" trên dev **và** gold-100) và cờ `--group` chia nhóm `ref`/`plain` cho eval. Arm A4 (nhồi `ref_text` vào input embed) **đóng** — đọc `.scratch/p7-crossref-augment/TRUTH.md` (nguồn: arXiv 2610.26313v1 + repo `a4d2e21`). | Hai bảng số + tầng nhóm **trước** khi viết chương RQ4 | ✅ xong (`scripts/crossref_metrics.py` 02 done 06/11, QA 4/4; 03 done 06/11 — `06fd8c3`/`0689170`); 01/04 `wontfix` ([ticket](.scratch/p7-crossref-augment/issues/), [spec](.scratch/p7-crossref-augment/spec.md), [TRUTH](.scratch/p7-crossref-augment/TRUTH.md)) |
| **P8 MVP ship** | 14/11 | Sáu luồng đưa sản phẩm chạy được thật: settings seam (khoá OpenRouter trong PG, hiệu lực không cần restart), container hoá + **một origin** (`api` GPU + `web`/`web-admin` nginx + SSE, `make up`/`make bootstrap`), quản lý người dùng ở admin (cấp/thu quyền, xoá + ẩn danh, usage 30 ngày, CSRF), đóng deviation ADR-0008 (xoá trace 90 ngày, giới hạn đăng ký/đăng nhập theo IP, copy "ẩn danh"), heartbeat SSE `: ping`, đo + diễn tập demo ([spec](.scratch/p8-mvp-ship/spec.md)) | `make up` một origin, 5 service healthy, `GET /api/health`; diễn tập 150 lượt không 429, không chạm trần; named tunnel là stretch, không phải tiêu chí freeze | ✅ xong 14/11 ([ticket](.scratch/p8-mvp-ship/issues/), PR #1–#7; 10/10 `resolved` — vé `07` đóng 21/11 vì tiêu chí đã đạt ở tệp chủ số: `p5/01` `resolved` 14/11 + addendum ADR-0008 14/11 (b) + `p4/13` 24/40 chặn lớp 4, không chạy lại lượt đo nào) |
| **P9 Admin thành ứng dụng riêng** | 15–18/11 | `/admin/` tách khỏi chat: màn đăng nhập + sidebar riêng, 5 tab (Tài khoản, Trace, Feedback, Chi phí, Cấu hình), phiên quản trị riêng (cookie `path=/api/admin`, 8 giờ, claim `typ`), container `web-admin` cùng origin; chat bỏ hết mã/nút admin; composer chat cao dần theo nội dung; **phân vai** `user`/`admin` (chỉ đọc)/`super_admin` ([spec](.scratch/p9-admin-app/spec.md)) | `/admin/` chạy thật một origin; QA 6/6 tiêu chí bằng trình duyệt thật; bundle chat không còn mã admin | ✅ xong 18/11 (9/9 vé `done`: PR #8 15/11 + phân vai merge `7623c75` 18/11, ADR-0034; **known gap**: race hai `super_admin` xoá/khoá nhau không có test tái hiện, chỉ chứng minh bằng đọc code) |
| **P10 Bốn RQ thành bốn phần đánh giá** | 15–19/11 | Khung **12 nhóm** metric sinh từ registry, mỗi ô một con trỏ ([ADR-0032](docs/adr/0032-evaluation-framing-rq-as-sections.md)); lưới chunking **12 cấu hình** A0–A10/A3b, so **mọi cặp** với hiệu chỉnh Holm ([ADR-0033](docs/adr/0033-chunking-grid-ten-strategies.md)); faithfulness 100 câu + chấm tay 20 câu; bảng quyết định sáu cột cho RQ1–RQ4. Mở rộng **sau chốt** (19/11): `R@1`/`R@3`/`R@20`/`hit@k` + 4 họ Holm mới ([spec](.scratch/p10-evaluation/spec.md)) | Mỗi RQ có bảng quyết định + số; registry sinh hai lần byte-identical trên clone sạch | ✅ xong 19/11 (15/15 vé `done`: PR #9 15/11; `08b` chốt 19/11 — bảng ở `docs/research/rq4-ma-tran.md` §6b; K12-1…4 xong 19/11 — §6c/§6d/§6e) |

**Đường găng:** P1. Những việc chỉ chủ dự án làm được: kiểm chứng và tải văn bản (P1), duyệt gold set (P2, khoảng 4–5 giờ).

**P6 — ràng buộc kỹ thuật (đã kiểm trong code; mỗi dòng là nửa ngày nếu quên):**

- **A1 không cần sửa `src/`**: `corpus/chunker.py:184` `chunk_document(rows, label, *, config=...)` nhận `ChunkConfig`, còn `retrieval/chunk_file.py:32` `prepare_chunks` thì không. Script của P6 gọi thẳng `chunk_document(..., config=ChunkConfig(1024, 768, 1024))` → `apply_status` (`retrieval/chunk_index.py:159`) → `write_chunks`, giữ nguyên `provisions.jsonl`.
- **Dùng chung `provisions.jsonl`**: mọi arm phải có `sha256(provisions.jsonl)` trùng bản `2026-10-08@bfc575b04422`, chỉ `chunks.jsonl` khác — nếu provisions đổi thì phép so A0↔A1 vô hiệu (ADR-0009).
- **Luật trúng theo span đã vào đường đo** (ticket 01): `RankedItem = tuple[tuple[str, float], …]` (`retrieval/eval.py:56`),
  `hits_of(min_coverage=…)` (`eval.py:188,193`) xét độ phủ của cửa sổ trên từng mục hạng; `scripts/eval_retrieval.py:166,325`
  dựng span map từ artifact, A0/A1 giữ `(provision_id, 1.0)`. `branch_hit` (`eval.py:177`) vẫn là luật một provision.
  **Không** bung một cửa sổ thành nhiều mục hạng (thổi Recall theo kích thước cửa sổ) và không đụng
  `Retriever.search()` của sản phẩm. Ticket 01 **đóng 19/11/2026**: bất biến A0 + dev đã chạy lại, tái lập từng chữ số.
- **Index + eval một arm**: `python -m traffic_law_chatbot.retrieval.embed_index --artifacts <dir> --collection <arm> index --recreate` (cờ `--artifacts`/`--collection` **toàn cục**, phải đứng trước subcommand `index`), rồi `scripts/eval_retrieval.py --artifacts <dir> --collection <arm>` (cùng `--variant b2`). Mọi arm dùng **chung** một mã corpus (`2026-10-08@bfc575b04422`, ADR-0029 addendum 01/11/2026) nên `Retriever.build()` không cần `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH=1`; thấy lệch mã là dấu hiệu artifact bị dựng lại từ nguồn ⇒ dừng, không bỏ qua bằng cờ. RQ4 **không** đụng PG.
- **RQ2 lưới pool**: `--pool` đã có (`scripts/eval_retrieval.py:610`, ticket 06 done 04/11); `VariantConfig.pool` mặc định
  20 (`retriever.py:176`), `--rerank-candidates` mặc định 20 (P0 đã đo 12/20/50). Hàng **RJ đã có trong code**:
  `b2rj`/`rj`/`rjs3a` (`retriever.py:1423,1428,1465`); `rjs3a` là **mặc định sản phẩm** (ADR-0030), số đo ở P6-07
  ($0,7012).
- **Thứ tự P6 (chốt 31/10/2026, sửa 01/11/2026):** chốt hướng RQ3 trước (bảng số gold-100 + limitations), rồi dựng + index **12 cấu hình** A0–A3b và A4–A10 (ADR-0033). **A1 mở lại ngày 01/11** (trước đó hoãn): A1 hiện mới có `chunks.jsonl` tạm ở `/tmp/a1-probe/artifacts` (1.676 chunk, số đo đã ghi trong ADR-0029), rebuild mất ~2 s vì `provisions.jsonl` đã commit. Việc mở lại vẫn hợp lệ vì **chưa có số truy hồi nào** của arm (ADR-0029 addendum 01/11).

## Việc của chủ dự án (còn treo, ghi 16/10/2026)

Agent không làm thay được các việc này.

- [x] **Rotate key Stitch** (key thật từng nằm trong `.env.example`/`.mcp.json` cục bộ, chưa vào commit; bản sao `/tmp/vntl-local-backup-1610/` đã không còn, kiểm 16/10/2026).
- [x] **Khoá Jev** cho ticket 14 (chọn ngưỡng, Q4 trên dev) và 15 — **không cần `JEV_API_KEY` riêng**: Jev đi qua OpenRouter
  bằng `OPENROUTER_API_KEY` đã có (ADR-0024 addendum 01/11/2026). Đã gọi thật 16 lượt, tổng $0,0084.
- [x] **Nạp credit OpenRouter + khoá `OPENROUTER_API_KEY`** (29/10/2026: bỏ CLIProxyAPI, app gọi thẳng OpenRouter — ADR-0028; `.env` app cần `OPENROUTER_API_KEY`, `LLM_MODEL` là slug OpenRouter, ghim provider chỉ khi đo: `--pin-provider`). `max_tokens` đã chốt 21/10 (analyzer 2048, generator 4096); mức thinking nay đặt bằng `LLM_<VAI>_EFFORT`, trống = không gửi — addendum ADR-0027. **Cập nhật 31/10/2026:** `MAX_TOKENS` = 8192 cả hai vai (thinking tính vào trần, trần cũ làm cắt JSON); thinking chốt **`low`** cả hai vai sau khi đo 4 mức (ADR-0022 addendum 31/10); để trống `LLM_<VAI>_EFFORT` = thinking **mặc định của provider**, không phải tắt. Cần cho ticket 06 chạy thật trên Arch.
- [x] **Soạn 6 tệp prompt theo model** (3 model × 2 vai, ADR-0022).
- [x] **30 câu Câu trả lời dựng sẵn** (ticket 14): `data/prebuilt/questions-30.jsonl` (30 câu, đã kiểm rời gold/dev);
  `data/prebuilt/answers.jsonl` **30/30 `approved = true`** (kiểm 13/11/2026) ⇒ `PrebuiltBank` nạp được.
- [x] **Duyệt dòng S3b "nón bảo hiểm → mũ bảo hiểm"** (chủ dự án duyệt 06/11/2026): đã thêm vào `docs/corpus/query_normalization.toml` với `status = "đã duyệt"` — 11 provision có id chứa "mũ bảo hiểm", 0 chứa "nón bảo hiểm". Hệ quả ghi ở dòng dưới: `b2s3b` đo trước 06/11/2026 không có hiệu lực của dòng này.
- [x] **Đo lại S3b sau khi thêm dòng "nón bảo hiểm"** — đo 07/11: `b2s3b` no-op (dense không cứu, gold
  `168/2024/NĐ-CP:Điều7.Khoản2.Điểmh` vẫn hạng 6). Còn mở: có đưa câu "không đội nón bảo hiểm thì bị phạt bao nhiêu tiền"
  vào dev set hay không (quyết định của chủ dự án, `TODO.md` §Việc nhỏ đang treo).
- [ ] **Purge `reference/`** (257 MB, 397 tệp đang được git track, có chuỗi giống Gemini key) trước khi public repo (xem Rủi ro).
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
| RQ4 mapping span sai làm Recall giả | Bảng map dựng lúc cắt, không so chuỗi (NĐ 168 có 60 đoạn trùng nội dung dưới 166 provision — ADR-0016; so chuỗi từng sinh 70 ca báo lỗi giả); kiểm bằng 2 bất biến — mọi gold provision phải có ít nhất một chunk phủ ≥50%, và mỗi chunk khai đúng span của mình trên text đã ghép |
| Ngân sách OpenRouter không đủ cho hàng RJ | Hàng RJ ước **≈ $0,67** (đo 01/11/2026: 128 câu dev × 3 pool × 2 lượt ≈ $0,48 + gold ≈ $0,19); nếu ngân sách xuống dưới mức đó thì cắt **lượt thứ hai** của dev (ghi rõ đã cắt), rồi mới cắt hàng RJ |

## Để sau v1

Những việc đã chủ động hoãn; chỉ làm sau freeze hoặc khi còn thời gian.

- **Tách S3a: giữ ghi chú hiệu lực, bỏ phần "ưu tiên provision mới"** (ADR-0020 addendum 01/11/2026). Hai lần đo
  độc lập (dev 255 câu, gold 95 câu) cho thấy S3a không mất độ phủ nhưng đảo thứ hạng: ΔR@5 −6,3/−6,5 điểm,
  ΔMRR −0.198/−0.279, riêng tầng câu nêu địa chỉ ΔMRR −0.475 (p=0.000). Không làm trước freeze vì cấu hình này
  đã sinh Bằng chứng cho RQ3; đo lại sau khi tách. Trên biến thể đang ship (`rjs3a`, 08/11) tầng `S1/*` gold là
  **4/12 câu ở hạng 1**, R@10 1,0000, MRR 0,5250 — Jev không đổi vì `rerank` chạy trước `s1`. Thi công có vé riêng
  `.scratch/p3-retrieval-seam/issues/19-structural-insert-order.md`: field `structural_insert` ⇒ `config_hash` mới,
  `code_rev` trong artifact, test đỏ trước; mặc định giữ `head` cho tới khi đạt tiêu chí đã đăng ký.
- Xác minh email khi đăng ký và tự đặt lại mật khẩu qua SMTP (ADR-0008). v1: chủ dự án đặt lại mật khẩu qua trang admin.
- Mở rộng dev set; mở rộng gold set cho sản phẩm sau khi bảo vệ đồ án (ADR-0009).
- Quản lý phiên bản đầy đủ theo provision (ADR-0002).
- Tối ưu deploy (VPS, cloud GPU) (ADR-0008).
- Index node `annex` thô (QCVN 41:2024 cắt từ 51/2024/TT-BGTVT, mẫu biểu 27/29/65): v1 **không index** (chủ dự án chốt 07/10/2026, làm sau). Hệ quả: nhóm câu hỏi "báo hiệu đường bộ" chưa được corpus phủ, phải ghi rõ khi soạn gold set P2. Chỉ `annex_extracted` có `auto_check: pass` được index (ADR-0015).
- Trang lược đồ quan hệ văn bản cho người dùng (tham chiếu, sửa đổi, thay thế), dựng từ view `relations_both` (chủ dự án chốt 08/10/2026).
- ~~Trục trần chunk 1024: không mở trước freeze~~ — **mở thành arm A1 của RQ4 ở P6** (01/11): **không** mint Bản corpus mới (giữ
  `provisions.jsonl` byte-identical, ADR-0029 addendum 01/11/2026), nhưng vẫn phải so theo token (ADR-0018).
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


## Chốt 14/11/2026 (P8): model + hạn mức demo

- `LLM_MODEL=deepseek/deepseek-v4.1-flash-1017`; `LLM_FALLBACK_MODELS=z-ai/glm-5.3-flash` (một model); loại MiMo (p95 188,5 s) và qwen (429 upstream).
- `GUEST_HOURLY_LIMIT=200`, `DAILY_BUDGET_USD=1.0`, `ACCOUNT_DAILY_LIMIT=100`, `MAX_CONCURRENT_REQUESTS=6`, `APP_PROFILE=demo`, effort analyzer/generator `low`.
- B3 150 lượt: 150 HTTP 200, 145 answer + 5 refusal lớp 1, không 429/budget, $0,098988, p50 7.505 ms / p95 17.754 ms; fallback GLM thật; lớp 4 Jev 24/40 chặn ($0,013807). Nguồn: `.scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md` + `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md`.
