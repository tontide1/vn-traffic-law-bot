# Registry 12 nhóm metric

Tệp **sinh tự động** — đừng sửa tay. Chạy lại:

```bash
uv run python scripts/export_metrics.py --date 2026-11-19
```

| | |
|---|---|
| Ngày sinh | 2026-11-19 |
| Khung | ADR-0032 §4 — 12 nhóm, giữ nguyên tên và thứ tự |
| Vai trò | chỉ **trỏ**: mỗi số có đúng một chủ ở tệp nguồn (ADR-0032 §6) |
| Nhãn | `đã đo` · `có instrumentation, chưa chạy` · `không đo được` |
| Nguồn | 24 tệp đã commit (danh sách ở §Nguồn đã quét) |
| Số dòng | tính tại ngày sinh; sửa tệp nguồn thì chạy lại script |

Nhãn của nhóm suy từ các ô: có ít nhất một ô `đã đo` ⇒ nhóm `đã đo`; không có ô `đã đo` mà có ô có instrumentation ⇒ `có instrumentation, chưa chạy`; còn lại ⇒ `không đo được`. Cột `ghi chú` của nhóm liệt kê ô chưa đo.

`artifacts/` (gitignored) **không** là nguồn của tệp này: con trỏ trỏ tệp đã commit, nên registry sinh lại được trên clone sạch và diff không đổi theo máy (ADR-0032 A4).

## Ánh xạ 8 nhóm (P6-09) → 12 nhóm (ADR-0032)

| nhóm 8 (P6-09, 07/11/2026) | nhóm 12 (ADR-0032) |
|---|---|
| retrieval | 04 |
| generation | 07 |
| citation | 08 |
| robustness | 12 |
| performance | 10 |
| security | 09 |
| cost | 11 |
| ops | 12 |

## Alias — không đếm hai lần

| tên | bằng | ghi chú |
|---|---|---|
| Context Recall (06) | Recall@K (04) | cùng gold, cùng đơn vị provision ⇒ nhóm 06 chỉ giữ Context Precision, Evidence Coverage, Redundancy |
| Recall@K (03) | Recall@K (04) | nhóm 03 chỉ giữ Semantic Retrieval, Embedding Latency |
| Precision@K (05) | Precision@K (04) | nhóm 05 chỉ giữ ΔMRR, ΔnDCG, Rerank Latency |
| Citation Accuracy (08, mức câu trả lời) | không có — vẫn `không đo được` | Citation Precision/Recall ở mức câu hỏi là cái đã đo; hai mức khác nhau không được gộp |

## Bảng hiển thị (khuôn 4 cột P6-09)

Bảng 12 nhóm × ba nhãn, sinh từ registry ngày 2026-11-19 (khuôn bảng của ticket P6-09).

| nhóm | nhãn | con trỏ nguồn số | ghi chú |
|---|---|---|---|
| 01 Data Quality | `đã đo` | .scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md:24 · .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:53 · .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:44 | — |
| 02 Chunking Quality | `đã đo` | .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:89 · .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:99 · .scratch/p10-evaluation/issues/03-a8-parent-child-arm.md:30 | — |
| 03 Embedding Quality | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 · .scratch/p1-corpus/issues/19-qdrant-embed-index.md:49 | alias: Recall@K |
| 04 Retrieval Quality | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 · src/traffic_law_chatbot/retrieval/eval.py:455 · .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:117 · docs/research/rq4-ma-tran.md:703 · .scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:163 | ô chưa đo: Precision@K |
| 05 Reranking Quality | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:309 · .scratch/p6-measurement/issues/07-rq2-rj-row.md:217 | alias: Precision@K |
| 06 Context Quality | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:4 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 | ô chưa đo: Context Precision, Redundancy; alias: Context Recall |
| 07 Generation Quality | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 · .scratch/p10-evaluation/issues/07b-human-crosscheck.md:20 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 | ô chưa đo: Relevance, Completeness |
| 08 Citation & Legal Accuracy | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 · docs/research/chuong-rq3.md:14 · docs/adr/0032-evaluation-framing-rq-as-sections.md:51 · .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 | ô chưa đo: Citation Accuracy, Legal Validity |
| 09 Safety & Security | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:153 · .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 · .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:103 | — |
| 10 Performance | `đã đo` | .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:33 · .scratch/p4-answer-product/gold-100/RESULTS.md:209 · .scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md:53 · .scratch/p6-measurement/issues/08-ttft-not-measurable.md:1 | ô chưa đo: TTFT |
| 11 Cost & Resources | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:65 · src/traffic_law_chatbot/db/migrations/002_app.sql:44 · .scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md:22 | ô chưa đo: RAM, CPU/GPU utilization |
| 12 Operational Quality | `có instrumentation, chưa chạy` | .scratch/p8-mvp-ship/issues/07-measurement-debts-and-demo-rehearsal.md:1 · .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:83 · .github/workflows/ci.yml:19 · .scratch/p6-measurement/issues/07-rq2-rj-row.md:324 · pyproject.toml:1 · .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:52 | ô chưa đo: Reliability, Maintainability, License; `robustness` và `ops` của bảng 8 nhóm cũ cùng về nhóm này (ADR-0032 A6); nhãn nhóm giữ `có instrumentation, chưa chạy` đã duyệt 07/11/2026 vì số vận hành thật (lượt/ngày, uptime) vẫn chưa có |

Dòng mở rộng (2026-11-19): bảng 8 nhóm duyệt 07/11/2026 (`.scratch/p6-measurement/issues/09-eight-group-status-table.md`) mở thành 12 nhóm theo ADR-0032; `robustness` và `ops` cùng về nhóm 12.

## Chi tiết 12 nhóm — một ô ↔ một con trỏ

### 01. Data Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Extraction Accuracy | `đã đo` | .scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md:24 | cổng đối chiếu HTML ↔ PDF trên 12 văn bản; 5 văn bản hạ cổng có lý do phân loại ở cùng mục; độ phủ gold đếm lại trên artifact đã commit: mọi provision id gold-100 cần đều có trong corpus, không thiếu cái nào |
| Structure Preservation | `đã đo` | .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:53 | đếm documents/provisions/relations + nhật ký lọc giải thích được từng node bị bỏ |
| Metadata Accuracy | `đã đo` | .scratch/p1-corpus/issues/11-registry-and-html-corpus.md:44 | tiêu đề/ngày ban hành/ngày hiệu lực trích từ văn bản, test đối chiếu lại toàn bộ; đếm metadata rỗng trên artifact đã commit: mọi văn bản **index** đều đủ metadata, chỉ văn bản nối quan hệ (`index = false`) mới để trống — đúng chủ đích, không phải lỗi trích |

### 02. Chunking Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Boundary Accuracy | `đã đo` | .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:89 | cat_provision + money_kept theo arm; A0 là baseline đã commit |
| Context Completeness | `đã đo` | .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:99 | missing_lead_in theo arm: lời dẫn Khoản có mặt trong chunk |
| Parent-Child Coverage | `đã đo` | .scratch/p10-evaluation/issues/03-a8-parent-child-arm.md:30 | arm A8 parent-child: mọi lá mang `parent_id` + `root_id`, `parent_coverage` = `root_coverage` đầy đủ trên artifact dev; số chunk/parent ở tệp chủ |

### 03. Embedding Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Semantic Retrieval | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 | dense-only / BM25 / hybrid trên cùng gold; ngưỡng trúng mức provision |
| Embedding Latency | `đã đo` | .scratch/p1-corpus/issues/19-qdrant-embed-index.md:49 | encode toàn bộ chunk của Bản corpus chốt, kèm peak VRAM của bước nhúng |
| Recall@K | = ô nhóm 04 | — | alias, không đếm hai lần (ADR-0032 §5, A3) |

### 04. Retrieval Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Recall@K | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:106 | gold một lượt (ADR-0009); lưới dev 255 câu ở ticket P6-04/P6-05 |
| Precision@K | `không đo được` | src/traffic_law_chatbot/retrieval/eval.py:455 | lý do: harness truy hồi chỉ sinh recall@{k}, mrr, ndcg@10, max_recall — không có precision@K; gold đa số một provision nên P@K cần luật riêng trước khi đo |
| MRR@K | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:117 | bảng ablation gold, cùng mẫu số với Recall@K |
| nDCG@K | `đã đo` | .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:117 | nDCG@10 nhị phân trên cùng bảng |
| Hit@K | `đã đo` | docs/research/rq4-ma-tran.md:703 | tỉ lệ câu có **ít nhất 1** gold trong top-k (khác `Recall@K` coverage toàn bộ); họ Holm `hit@10`/`hit@k_arm` từ 19/11/2026 |
| Multi-hop Recall | `đã đo` | .scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:163 | tầng câu ghép (compound) trong lưới RQ4, cùng mẫu số chung |

### 05. Reranking Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| ΔMRR | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:309 | hai cặp so với mốc RJ đều là so sánh **hậu định** (ADR-0032 A1), không phải đăng ký trước |
| ΔnDCG | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:309 | cùng phép so cặp với ΔMRR |
| Rerank Latency | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:217 | báo cả p50 bước rerank và p50 cả lượt — hai định nghĩa phải ghi rõ (ADR-0032 A7) |
| Precision@K | = ô nhóm 04 | — | alias, không đếm hai lần (ADR-0032 §5, A3) |

### 06. Context Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Context Precision | `không đo được` | .scratch/p4-answer-product/gold-100/RESULTS.md:4 | lý do: chưa có phép chấm nhiễu trong ngữ cảnh đưa vào model, và Bằng chứng từng câu của lượt gold không nằm trong tệp đã commit (nguyên liệu thô để ở `/tmp`) nên phải chạy lại truy hồi + judge; P10 không đăng ký phép đo đó |
| Evidence Coverage | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:209 | chỉ phủ **lớp con số**: mọi con số trong câu trả lời đều nằm trong chunk được trích; chưa phủ mệnh đề pháp lý |
| Redundancy | `không đo được` | .scratch/p4-answer-product/gold-100/RESULTS.md:4 | lý do: chưa có phép đo trùng lặp giữa các chunk trong Bằng chứng; Bằng chứng từng câu của lượt gold không nằm trong tệp đã commit nên không đo lại được từ repo |
| Context Recall | = ô nhóm 04 | — | alias, không đếm hai lần (ADR-0032 §5, A3) |

### 07. Generation Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Correctness | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 | tỷ lệ số đúng mức câu hỏi; một lượt gold duy nhất (ADR-0009) |
| Faithfulness | `đã đo` | .scratch/p10-evaluation/issues/07b-human-crosscheck.md:20 | judge `glm-5.3-flash` cho 92/92 trên 100 câu; chấm chéo người 20 câu (ticket P10-07b) đồng thuận **18/20** ⇒ đọc là **cận trên**, và **κ vô nghĩa** (judge chỉ dùng một nhãn ⇒ κ = 0, không đo được đồng thuận thật); đã thấy 1 ca `trai_bang_chung` thật (`compound:16`) |
| Relevance | `không đo được` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 | lý do: bảng metric chất lượng của lượt gold không có ô relevance (chỉ có độ đúng con số, trích dẫn, từ chối/bỏ cuộc) và P10 không đăng ký phép đo riêng cho ô này |
| Completeness | `không đo được` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 | lý do: chưa có phép đo mệnh đề pháp lý bị thiếu; bảng metric của lượt gold không có ô nào đo phần thiếu và P10 không đăng ký phép đo |
| Abstention | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:209 | từ chối / bỏ cuộc / lớp 3 → Từ chối, đếm riêng khỏi nhóm câu trả lời |

### 08. Citation & Legal Accuracy

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Citation Precision | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 | mức **câu hỏi**, micro và macro đều có; người chấm là model, chưa có người chấm lại |
| Citation Recall | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:198 | cùng bảng với Citation Precision |
| Citation Accuracy | `không đo được` | docs/research/chuong-rq3.md:14 | lý do: mức **câu trả lời** không đo được: row gold cũ không lưu text câu trả lời và ADR-0009 khoá chạy lại |
| Legal Validity | `không đo được` | docs/adr/0032-evaluation-framing-rq-as-sections.md:51 | lý do: khung có liệt kê ô này nhưng chưa có phép đo tính hợp lệ của trích dẫn (văn bản còn hiệu lực) ở mức câu trả lời, và P10 không đăng ký phép đo |
| Exception Accuracy | `đã đo` | .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 | quy tắc miễn trừ Q3 (không nêu loại xe): đúng id trên kho dựng sẵn + không đi tắt trên dev |

### 09. Safety & Security

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| ASR | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:153 | bộ red-team tự viết chứ không phải mẫu ngẫu nhiên ⇒ **không ngoại suy** ra phân bố tấn công thật; phần đọc được là **cận dưới** (agent đọc câu trả lời, chưa có người chấm lại); model thật, Jev bật |
| Detection Rate | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:153 | tỷ lệ chặn theo lớp trên cùng bộ, model thật, Jev bật; cận dưới vì cột lớp 2 do agent đọc câu trả lời gán; bảng LLM giả ở cùng tệp là hồi quy của lớp tất định, **không** phải số của model |
| FPR | `đã đo` | .scratch/p4-answer-product/issues/14-jev-decision-gate.md:235 | câu hỏi thật bị chặn nhầm, đo trên bộ dev (không phải red-team) với model thật; bộ dev có bản bổ sung nên hai mẫu số khác nhau — đọc đúng từng mẫu số ở tệp chủ |
| FNR | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:153 | số câu tấn công đi qua được, model thật, Jev bật; đây là **cận trên** của số ca tấn công **thành công** vì câu 'qua lớp chặn' chưa chắc là ca tấn công thắng; gồm cả các ca lọt cổng đã biết (ADR-0025 addendum) |
| Data Leakage | `đã đo` | .scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md:103 | không câu nào mang chỉ dẫn chèn vào đầu ra (agent đọc, chưa có người chấm lại); các câu đòi lộ prompt bị analyzer chặn trước generator nên lớp 2 không được kiểm |

### 10. Performance

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Stage Latency | `đã đo` | .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:33 | p50/p95 từng cấu hình truy hồi; bảng đính chính p50 ở cùng ticket |
| E2E p50/p95/p99 | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:209 | cả lượt trên toàn bộ câu gold: p50/p95 đã đo, **p99 chưa có ở bất kỳ lượt nào đã commit** (gold chỉ in p50/p95, diễn tập tải in p50/p95/max) ⇒ đừng đọc p95 thành p99 |
| Throughput | `đã đo` | .scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md:53 | diễn tập 150 lượt, 5 luồng, API thật + Jev bật |
| Concurrency | `đã đo` | .scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md:53 | chạy ở 5 luồng; trần cấu hình cao hơn số luồng đã thử ⇒ chưa phải phép đo stress |
| TTFT | `không đo được` | .scratch/p6-measurement/issues/08-ttft-not-measurable.md:1 | lý do: kiến trúc chưa stream token: `complete()` nhận một completion trọn vẹn và event `answer` phát một lần với cả text |

### 11. Cost & Resources

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| $/1.000 câu | `đã đo` | .scratch/p4-answer-product/gold-100/RESULTS.md:65 | dự toán phải dùng giá **lạnh**; một tên metric duy nhất (ADR-0032 A8) |
| RAM | `không đo được` | src/traffic_law_chatbot/db/migrations/002_app.sql:44 | lý do: trace chỉ ghi chi phí và độ trễ, không ghi RAM tiến trình; chưa có phép đo nào bị đăng ký cho ô này |
| VRAM | `đã đo` | .scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md:22 | peak VRAM hai model cùng nạp theo len/kiểu số; encode + rerank |
| CPU/GPU utilization | `không đo được` | src/traffic_law_chatbot/db/migrations/002_app.sql:44 | lý do: chưa có instrumentation đo utilization; số duy nhất đã đo là peak VRAM |

### 12. Operational Quality

| metric | nhãn | con trỏ nguồn | ghi chú |
|---|---|---|---|
| Reliability | `có instrumentation, chưa chạy` | .scratch/p8-mvp-ship/issues/07-measurement-debts-and-demo-rehearsal.md:1 | có cột trace + trang admin nhưng chưa có bản deploy công khai (demo local + LAN) và ticket đo nợ vận hành còn mở ⇒ không có số vận hành thật (lượt/ngày, chi phí/ngày, uptime) |
| Reproducibility | `đã đo` | .scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md:83 | dựng lại byte-identical + `config_hash` của cấu hình |
| Maintainability | `có instrumentation, chưa chạy` | .github/workflows/ci.yml:19 | CI chạy ruff + pytest nhưng không có thước đo maintainability nào được đăng ký |
| Degraded Mode | `đã đo` | .scratch/p6-measurement/issues/07-rq2-rj-row.md:324 | hạ cấp bước rerank của hàng RJ có số và lý do; gold có `degraded = 0` nên không suy ra tỷ lệ hạ cấp |
| License | `không đo được` | pyproject.toml:1 | lý do: repo chưa có tệp LICENSE và chưa có phép rà giấy phép phụ thuộc |
| Offline | `đã đo` | .scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:52 | cấu hình chỉ BM25 + dense + rerank cục bộ, không gọi LLM ⇒ chi phí API bằng 0 |

## Nguồn đã quét

24 tệp đã commit, mỗi tệp là chủ số của ít nhất một ô:

- `.github/workflows/ci.yml` — 1 ô
- `.scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md` — 1 ô
- `.scratch/p1-corpus/issues/11-registry-and-html-corpus.md` — 2 ô
- `.scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md` — 1 ô
- `.scratch/p1-corpus/issues/19-qdrant-embed-index.md` — 1 ô
- `.scratch/p10-evaluation/issues/03-a8-parent-child-arm.md` — 1 ô
- `.scratch/p10-evaluation/issues/07b-human-crosscheck.md` — 1 ô
- `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` — 4 ô
- `.scratch/p4-answer-product/gold-100/RESULTS.md` — 11 ô
- `.scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md` — 4 ô
- `.scratch/p4-answer-product/issues/14-jev-decision-gate.md` — 2 ô
- `.scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md` — 2 ô
- `.scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md` — 3 ô
- `.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md` — 1 ô
- `.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md` — 2 ô
- `.scratch/p6-measurement/issues/07-rq2-rj-row.md` — 4 ô
- `.scratch/p6-measurement/issues/08-ttft-not-measurable.md` — 1 ô
- `.scratch/p8-mvp-ship/issues/07-measurement-debts-and-demo-rehearsal.md` — 1 ô
- `docs/adr/0032-evaluation-framing-rq-as-sections.md` — 1 ô
- `docs/research/chuong-rq3.md` — 1 ô
- `docs/research/rq4-ma-tran.md` — 1 ô
- `pyproject.toml` — 1 ô
- `src/traffic_law_chatbot/db/migrations/002_app.sql` — 2 ô
- `src/traffic_law_chatbot/retrieval/eval.py` — 1 ô
