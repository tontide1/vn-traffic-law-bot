# Nghiên cứu model nhúng `AITeamVN/Vietnamese_Embedding` (omp, QA/nghiên cứu, 2026-10-07)

Nguồn CHÍNH THỐNG duy nhất: model card + file cấu hình trên Hugging Face
(tải vào `/tmp/omp/embed/`, không chạy code tải về, không tải trọng số),
tài liệu BGE-M3 (FlagEmbedding/BAAI), paper VN-MTEB, file dự án (ADR-0016,
P0-08). Không trả lời theo trí nhớ; mỗi câu có URL + trích nguyên văn.

## 1. Bảng câu hỏi → trả lời → nguồn → chắc chắn

| # | Câu hỏi | Trả lời (kèm trích nguyên văn) | Nguồn | Chắc chắn |
|---|---|---|---|---|
| 1 | Base là gì, fine-tune thế nào, dữ liệu nào | Base **`BAAI/bge-m3`**: "Vietnamese_Embedding is an embedding model fine-tuned from the BGE-M3 model (https://huggingface.co/BAAI/bge-m3)"; base của BGE-M3 là **XLM-RoBERTa-large** (không phải BGE thường). "trained on approximately 300,000 triplets of queries, positive documents, and negative documents for Vietnamese" với "maximum sequence length of 2048". `config.json`: `architectures: ["XLMRobertaModel"]`, `model_type: "xlm-roberta"`, `hidden_size: 1024`, 24 layers, vocab 250002, `max_position_embeddings: 8194` | Model card (`main.README.md:17,19-20,26`), `main.config.json:3-4,12,16-17`; BGE-M3 tutorial §1 (base XLM-R-large) https://bge-model.com/tutorial/1_Embedding/1.2.4.html | Cao |
| 2 | Có phải tách từ tiếng Việt trước (pyvi/underthesea, nối `_`) không | **Không.** Bằng chứng: (a) ví dụ code duy nhất trong model card dùng **chữ thô**: `sentences_1 = ["Trí tuệ nhân tạo là gì", …]` rồi `model.encode(sentences_1)` — không có bước tách từ; (b) `tokenizer_class: "XLMRobertaTokenizer"` + vocab 250002 = SentencePiece BPE trên âm tiết thô (họ XLM-R/PhoBERT-ngược: PhoBERT mới cần tách từ trước, XLM-R **không**); (c) script `evaluation_model.py` của chính tác giả cũng encode text pháp luật thô (`article['title'] + '\n' + article['text']`), `max_length=2048`, không tách từ | `main.README.md:35-45`, `main.tokenizer_config.json` (`tokenizer_class`, vocab), `main.evaluation_model.py:38-44,79-80`; PhoBERT paper (arXiv:2003.00744) cho chiều ngược lại | Cao (cho model này; không suy ra model họ PhoBERT) |
| 3 | Độ dài tối đa thực tế; 2048 vs 8192; cắt cụt | **Mâu thuẫn thật giữa các file** (chi tiết §2). Train/max theo card: **2048** ("trained with a maximum sequence length of 2048", "Maximum Sequence Length: 2048 tokens", ví dụ `model.max_seq_length = 2048`). Nhưng `sentence_bert_config.json` ghi **`max_seq_length: 8192`**, `tokenizer_config.json` `model_max_length: 8192`, `config.json` `max_position_embeddings: 8194` — cả ba số 819x là **kế thừa nguyên từ BGE-M3** (file BGE-M3 gốc cũng `max_seq_length: 8192`; BGE-M3 được nới từ XLM-R 512 → 8192 qua RetroMAE). Chiến lược cắt cụt: cấu hình sentence-transformers/FlagEmbedding cắt **truncation phía cuối** (ví dụ reranker của cùng tác giả: `tokenizer(pairs, padding=True, truncation=True, …, max_length=MAX_LENGTH)`); `evaluation_model.py` encode doc `max_length=2048`, query `max_length=256` | Card (`main.README.md:20,27,40`), `main.sentence_bert_config.json`, `main.tokenizer_config.json`, `main.config.json:16`, `bge-m3.sentence_bert_config.json`, BGE-M3 README ("extend the max_length … to 8192", "If you don't need such a long length, you can set a smaller value"), `main.evaluation_model.py:77,80`, reranker README | Cao về dữ kiện; kết luận dùng số nào xem §2 |
| 4 | Query/passage prefix, pooling, chuẩn hoá, metric, số chiều | **Không có instruction/prefix** (kế thừa BGE-M3: "no longer requires adding instructions to the queries"; `config_sentence_transformers.json`: `"prompts": {}`, `default_prompt_name: null`). Pooling **CLS token** (`pooling_mode_cls_token: true`, mean/max false) rồi **Normalize L2** (`modules.json`: Transformer → Pooling → Normalize). Metric card: **dot product** (`query_embedding @ doc_embeddings.T`); vì đã Normalize nên dot == cosine. **1024 chiều** | `main.pooling.json`, `main.modules.json`, `main.st_config.json`, `main.README.md:28-29,44-46`, BGE-M3 README §2 | Cao |
| 5 | Giấy phép, kích thước, sparse/multi-vector, issue | License **Apache-2.0** (card front-matter + Model Details). Kích thước: XLM-R-large **~560–568M params** (VN-MTEB: 568M; config 24×1024). **Chỉ dense qua sentence-transformers** (`modules.json` 3 module, không có sparse/ColBERT head — các file `dense_vecs` chỉ xuất hiện trong `evaluation_model.py` dùng `BGEM3FlagModel`, không phải pipeline ST). Discussions: 3 (1 merged "Adding ONNX" 05/2025 — đã có `onnx/`; 1 open cùng tên 10/2025; 1 closed report nội dung). Không có cảnh báo kỹ thuật nào trên trang model | Card front-matter, VN-MTEB Table 3 (568M), `main.modules.json`, API discussions, file list (có `onnx/`) | Cao (trừ số params chính xác cần trọng số — không tải) |
| 6 | So sánh model tiếng Việt cho truy hồi pháp luật | Model card tự báo trên **Legal Zalo 2021** (không train trên đó): Vietnamese_Embedding Acc@1 **0.7274**, MRR@10 **0.8181**; Vietnamese_Embedding_v2 0.7262/0.8149; BKAI vietnamese-bi-encoder 0.7109/0.7951; **BGE-M3 gốc 0.5682/0.6822** (fine-tune +15–16 điểm). VN-MTEB (dịch máy, đa domain — KHÔNG phải pháp luật): bge-m3 Retrieval 39.84, "Vietnamese-Embebedding" [sic] 34.18; halong-embedding 34.45; vietnamese-bi-encoder 25.37 (bảng paper). **KHÔNG kết luận chọn model** | `main.README.md:56-66`, `main.evaluation_model.py` (phương pháp: FAISS dot-product, k=100, corpus title+text), VN-MTEB paper Table 3 (arXiv:2507.21500v1) | Cao về số liệu; Trung bình về suy ra pháp luật (Zalo Legal là nguồn gần nhất) |

## 2. Mâu thuẫn giữa các nguồn (đã đối chiếu file-by-file)

1. **2048 (card) vs 8192 (3 file config)**: card nói train ở 2048 và ví dụ set
   `model.max_seq_length = 2048`; config repo ghi 8192/`model_max_length: 8192`/
   `max_position_embeddings: 8194` — trùng khít BGE-M3 gốc nên là **di sản chưa sửa**,
   không phải năng lực đã kiểm chứng. Ticket 19 đã nêu đúng mâu thuẫn này.
   Khuyến nghị dữ kiện (không quyết thay): coi **2048 là trần đã train/khuyên dùng**;
   8192 chỉ là trần kiến trúc (position embedding đủ chỗ) — nhúng dài hơn 2048 là
   ngoại suy chưa được tác giả đo.
2. **`_name_or_path: "/AITeamVN/bge_vi_2048"`** trong `config.json` — tên nội bộ
   củng cố 2048 là cấu hình huấn luyện thật.
3. VN-MTEB viết "Vietnamese-Embebedding" [sic] 568M — cùng họ số với config
   (24 layers × 1024 hidden), không mâu thuẫn.

## 3. Việc này ảnh hưởng gì đến chunking và đo token

1. **Không thêm bước tách từ** (pyvi/underthesea/VnCoreNLP, nối `_`): chunk đưa chữ
   thô vào model đúng như tác giả train/đo. Thêm tách từ sẽ làm input lệch phân phối
   train (dấu `_` thành token lạ) — trái MEMORY dòng 34 (không chuẩn hoá theo cảm tính).
2. **Số token đang đo là đúng đầu vào thật**: `embed_tokenizer.py` đếm bằng chính
   `tokenizer.json` của model (SHA256 đã chốt, tính cả `<s>`/`</s>`) — đúng MEMORY
   dòng 23 (tokenizer thật, không đoán từ ký tự).
3. **Trần an toàn hiện tại (512/768, `max_len` 1024) nằm gọn dưới 2048** — không cắt
   cụt thầm lặng ở cả embed lẫn rerank (reranker train 2304 = 256 query + 2048 passage).
   Nếu sau này nâng trần chunk, **2048 mới là mốc phải kiểm**, không phải 8192.
4. Qdrant: cosine + 1024 chiều + Normalize sẵn — dot và cosine tương đương; không cần
   sparse/multi-vector (model ST này chỉ có dense).
