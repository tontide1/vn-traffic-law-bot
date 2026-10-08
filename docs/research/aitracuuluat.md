> **Tài liệu lịch sử, mang từ dự án VinaLawRAG (đã dừng).** Báo cáo khảo sát `aitracuuluat.vn` ngày 04/10/2026; được giữ trong repo này để tham khảo, **không phải đặc tả hay quyết định của traffic-law-chatbot**. Quyết định của dự án này nằm ở `docs/adr/` và `PLAN.md`, thuật ngữ ở `CONTEXT.md`; VinaLawRAG chỉ để đọc ý tưởng (`AGENTS.md`).
>
> - **Còn áp dụng:** Phụ lục B (§47, ranh giới pháp lý: không sao chép tên, thương hiệu, corpus, nội dung giao diện hay claim hiệu năng 90% của họ). Các mục §1–§45 là dữ kiện khảo sát tại 04/10/2026 về sản phẩm bên ngoài; một số suy luận trong đó là giả thuyết, không phải sự thật đã xác nhận (xem §14, §40, §43).
> - **Đã lỗi thời với dự án này:** Phụ lục A (§46: so khớp tính năng cho VinaLawRAG, nói về ticket, repo và số liệu của VinaLawRAG) và đoạn "Corpus của đồ án" ở cuối Phụ lục B (UIT-DSC-2026 làm benchmark chính). Dự án này có corpus riêng (ADR-0001, ADR-0010), gold set và dev set tự dựng (ADR-0009), và không dùng số đo của champion UIT-DSC làm baseline (ADR-0003).
> - **Không dùng cho sản phẩm hay đồ án này:** các tên `AI Tra Cứu Luật`, `VERA`, `SIFAI` (tên của bên thứ ba).

# BÁO CÁO KỸ THUẬT CHUYÊN SÂU

## Reverse Engineering hệ thống AI Tra Cứu Luật (aitracuuluat.vn)

**Mục đích:** Lập hồ sơ kỹ thuật về **AI Tra Cứu Luật** dựa trên thông tin công khai, tập trung vào kiến trúc hệ thống, legal knowledge base, data pipeline, retrieval, evidence grounding, LLM reasoning, integration, deployment, security và các thành phần kỹ thuật có thể suy ra.

**Thời điểm khảo sát:** 04/10/2026

---

# 1. Phạm vi và nguyên tắc reverse engineering

Báo cáo này không xem AI Tra Cứu Luật như một chatbot thông thường mà phân tích nó như một **Legal AI platform** gồm nhiều tầng:

```text
Product Layer
      ↓
Application Layer
      ↓
Legal Knowledge Layer
      ↓
Retrieval / Evidence Layer
      ↓
LLM Reasoning Layer
      ↓
Safety / Integrity Layer
      ↓
Infrastructure / Deployment Layer
```

Nguồn chính được sử dụng gồm:

* website `aitracuuluat.vn`;
* tài liệu trợ giúp chính thức;
* Cổng thông tin điện tử và cơ sở dữ liệu quốc gia về AI;
* Terms of Use và Privacy Policy;
* các thông tin công khai từ Decom Stars/ABAII;
* external technical fingerprints;
* tài liệu khảo sát bổ sung do người nghiên cứu cung cấp — **không định danh được URL/ngày truy cập**, nên mọi claim chỉ dựa vào nguồn này được đánh dấu `[nguồn không định danh — chưa verify]`.

Để tránh biến suy luận thành fact, mỗi phát hiện được phân thành bốn cấp:

| Mức           | Ý nghĩa                                                     |
| ------------- | ----------------------------------------------------------- |
| **Confirmed** | Có nguồn chính thức xác nhận                                |
| **Observed**  | Quan sát được trực tiếp từ website/hạ tầng/dấu vết kỹ thuật |
| **Inferred**  | Suy luận kỹ thuật hợp lý từ behavior/capability             |
| **Unknown**   | Chưa đủ bằng chứng công khai                                |

Đây là điểm đặc biệt quan trọng với reverse engineering hệ thống đóng.

---

# 2. System profile

AI Tra Cứu Luật là hệ thống **domain-specific AI dành cho pháp luật Việt Nam**. Dự án do **Viện Công nghệ Blockchain và Trí tuệ Nhân tạo (ABAII)** phát triển dưới sự định hướng của Hiệp hội Blockchain và Tài sản số Việt Nam (VBA); **Công ty Cổ phần Decom Stars** là đơn vị vận hành/phát triển công nghệ (GitBook chính thức: *"dự án xã hội được phát triển bởi Viện ABAII và vận hành công nghệ bởi Đơn vị Decom Stars"*; footer website: *"Đơn vị vận hành công nghệ: CÔNG TY CỔ PHẦN DECOM STARS"*). Tên tiếng Anh **AI Legal Lookup** được dùng trên trang tiếng Anh của Decom Stars. Phiên bản **AI Tra Cứu Luật Pro** ra mắt ngày **12/11/2025**, với hai công nghệ lõi được công bố là **VERA** và **SIFAI**.

> ⚠️ **Đính chính về "Cổng AI quốc gia" (kiểm chứng 04/10/2026).** Bản khảo sát trước ghi *"Cổng AI quốc gia ghi nhận hệ thống dưới tên AI Legal Lookup, mã `VN-79-0000064-OTH-001-9`, ra mắt chính thức ngày 01/01/2024"*. Tra cứu nguồn mở **không tìm thấy mã này ở bất kỳ đâu** → giữ ở mức **chưa verify**. Cổng thật là `ai.dda.gov.vn` — *Cổng thông tin điện tử và cơ sở dữ liệu quốc gia về trí tuệ nhân tạo*, do **Bộ Khoa học và Công nghệ (Cục Công nghệ số và Trí tuệ nhân tạo)** quản lý, **chính thức vận hành 29/08/2026**; khung pháp lý là Luật Trí tuệ nhân tạo `134/2025/QH15` + Nghị định `142/2026/NĐ-CP` (hiệu lực 01/05/2026). Vì cổng chỉ vận hành từ 29/08/2026, mốc `01/01/2024` chỉ có thể là **ngày ra mắt khai trong hồ sơ đăng ký**, không phải mốc cổng ghi nhận. Mốc *"đưa vào sử dụng từ năm 2024"* thì có nguồn báo chí xác nhận.

Ở cấp kỹ thuật, hệ thống được mô tả là:

```text
Domain-specific AI
        +
Large Language Model
        +
VERA
        +
SIFAI
        +
Legal Knowledge Base
```

Cổng AI quốc gia xác nhận hệ thống hỗ trợ:

* semantic analysis;
* evidence retrieval;
* legal citation;
* multi-step reasoning;
* deployment web;
* on-premise/internal deployment.

---

# 3. Kiến trúc chức năng tổng thể

Từ các capability được công bố, architecture ở mức logic có thể biểu diễn:

```text
                         ┌──────────────┐
                         │     User     │
                         └──────┬───────┘
                                │
                                ▼
                    ┌──────────────────────┐
                    │ Application / API    │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Query Processing     │
                    └──────────┬───────────┘
                               │
                       ┌───────▼───────┐
                       │    SIFAI      │
                       │ Integrity     │
                       │ / Filtering   │
                       └───────┬───────┘
                               │
                       ┌───────▼───────┐
                       │     VERA      │
                       │ Evidence      │
                       │ Retrieval     │
                       └───────┬───────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
        Legal Corpus       Relations        Validity
              │                │                │
              └────────────────┼────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │       LLM            │
                    │ Multi-step Reasoning │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Answer + Citation    │
                    └──────────────────────┘
```

**Lưu ý:** đây là **functional reconstruction**, không phải architecture diagram chính thức của Decom Stars. Public documentation xác nhận sự tồn tại và vai trò của VERA/SIFAI/LLM/retrieval/reasoning, nhưng không công khai thứ tự nội bộ chính xác của từng module.

---

# 4. Legal Knowledge Base

## 4.1. Quy mô corpus

Đây là thành phần có quy mô lớn nhất được công khai.

Tài liệu chính thức của hệ thống từng mô tả cơ sở dữ liệu hơn **350.000 văn bản pháp luật chính thức**, được cập nhật liên tục.

Phiên bản Pro năm 2025 tiếp tục công bố khả năng truy xuất hơn **350.000 văn bản pháp luật hiện hành**.

Website hiện tại quảng bá quy mô **380.000+ văn bản** — đã xác nhận trực tiếp trên trang chủ (04/10/2026): *"380.000+ Văn bản pháp luật gốc và trích dẫn"*. Mốc **350.000** được GitBook chính thức ghi nhận, và các bài công bố ngày 12/11/2025 đều dùng *"hơn 350.000 văn bản pháp luật hiện hành"*.

Có thể mô tả tiến trình:

```text
2024 / early system
        ↓
350K+ legal documents
        ↓
Pro 2025
        ↓
380K+ current product claim
```

Điểm cần lưu ý: Cổng AI quốc gia sử dụng trường "Quy mô dữ liệu huấn luyện" để ghi hơn 350.000 văn bản, nhưng đồng thời mô tả VERA là hệ thống truy xuất trên hàng trăm nghìn điều khoản. Vì vậy không nên tự động hiểu rằng **toàn bộ 350K documents là training examples của LLM**. Public evidence phù hợp hơn với cách gọi **legal knowledge/retrieval corpus**.

---

# 5. Nguồn và lifecycle của legal data

Tài liệu chính thức xác nhận corpus được xây dựng từ hơn 350.000 văn bản pháp luật và **được cập nhật liên tục**.

Cổng AI quốc gia cho biết dữ liệu của hệ thống được kiểm chuẩn với dữ liệu thực tế từ chuyên trang **“Xây dựng Chính sách, Pháp luật” của Cổng Thông tin điện tử Chính phủ**.

Functional data lifecycle có thể mô tả:

```text
Official Legal Sources
        ↓
Data Acquisition
        ↓
Parsing / Normalization
        ↓
Legal Structure Extraction
        ↓
Metadata / Relationship Processing
        ↓
Indexing
        ↓
VERA Retrieval
```

### Trạng thái bằng chứng

| Thành phần                            | Status    |
| ------------------------------------- | --------- |
| Large official legal corpus           | Confirmed |
| Continuous update                     | Confirmed |
| Government source used for validation | Confirmed |
| Exact crawler                         | Unknown   |
| Exact acquisition API                 | Unknown   |
| Sync frequency                        | Unknown   |
| Webhook/change feed                   | Unknown   |
| Incremental indexing implementation   | Unknown   |

Do đó có thể xác nhận **data freshness là một requirement của hệ thống**, nhưng chưa thể xác định implementation của data ingestion pipeline.

---

# 6. Legal document representation

Một Legal RAG lớn khác biệt RAG tài liệu thông thường ở **cấu trúc pháp lý**.

Dựa trên chức năng citation, document relationship và status/validity được công bố, logical representation có thể được mô tả:

```text
Document
│
├── Metadata
│
├── Legal Structure
│     ├── Chapter
│     ├── Section
│     ├── Article
│     ├── Clause
│     └── Point
│
├── Validity
│
└── Relationships
      ├── Reference
      ├── Amendment
      ├── Supplement
      ├── Replacement
      └── Repeal
```

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát cung cấp reconstruction chi tiết hơn ở cấp `Document → Chapter → Section → Article → Clause → Point`, nhưng đây là **Inferred**, không phải schema được nhà phát triển công bố.

---

# 7. Metadata model

Từ các capability public, một legal document cần ít nhất có logical metadata tương ứng với:

```text
document_id
document_number
title / summary
document_type
issuing_authority
issued_at
effective_from
effective_to
validity_status
related_documents
```

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát bổ sung cũng nhận diện các nhóm metadata:

* định danh văn bản;
* thông tin thời gian;
* trạng thái hiệu lực;
* relationship edges.

**Tuy nhiên:** không có public database schema chính thức nên những tên field trên chỉ nên hiểu là **logical entities**, không phải tên column thực tế.

---

# 8. Legal relationship graph

Đây là một trong những đặc điểm kỹ thuật đáng chú ý nhất.

Website Pro hiện có:

> **Lược đồ quan hệ văn bản**

và:

> **Phân tích tham chiếu, sửa đổi, bổ sung, thay thế của văn bản.**

Về mặt data model:

```text
                 ┌──────────────┐
                 │  Document A  │
                 └──────┬───────┘
                        │
        ┌───────────────┼────────────────┐
        │               │                │
        ▼               ▼                ▼
   REFERENCES        AMENDS          REPLACES
        │               │                │
        ▼               ▼                ▼
   Document B       Document C       Document D
```

Điều này có nghĩa legal retrieval của hệ thống có một nguồn thông tin bổ sung ngoài text similarity:

```text
Text relevance
      +
Document relationship
      +
Validity / status
```

**Exact graph implementation chưa được công khai.**

Chưa thể xác định sử dụng:

* Neo4j;
* Apache AGE;
* PostgreSQL relation tables;
* RDF/triplestore;
* graph index nội bộ.

---

# 9. Temporal validity

Đối với Legal AI, `semantic similarity` đơn thuần không đủ bởi cùng một quy định có thể tồn tại qua nhiều phiên bản.

Một văn bản có thể:

```text
Issued
   ↓
Effective
   ↓
Amended
   ↓
Partially repealed
   ↓
Fully repealed
```

AI Tra Cứu Luật Pro công bố VERA có khả năng xác thực nguồn dẫn phù hợp với **ngữ cảnh và hiệu lực hiện hành**.

Do đó có bằng chứng đủ để xác nhận:

> **Validity/effectivity là một thuộc tính quan trọng trong evidence retrieval.**

Nhưng chưa đủ để xác nhận implementation cụ thể:

```text
effective_from / effective_to
```

hay:

```text
version graph
```

hoặc một temporal index riêng.

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát sử dụng khái niệm **temporal validity filtering**, nhưng đây nên được giữ ở mức **Inferred**.

---

# 10. VERA — Evidence Retrieval Layer

## 10.1. Vai trò

**VERA = Verified Evidence Retrieval AI**

Đây là layer AI quan trọng nhất được công khai.

Theo Cổng AI quốc gia, VERA:

* tự động tìm kiếm;
* đối chiếu;
* trích dẫn;
* phân tích ngữ nghĩa;
* xác thực nguồn dẫn;
* làm việc trên hàng trăm nghìn điều khoản pháp lý.

Functional abstraction:

```text
Query
  ↓
Candidate retrieval
  ↓
Evidence comparison
  ↓
Source verification
  ↓
Relevant evidence
  ↓
Citation
```

---

# 11. VERA và semantic retrieval

Cổng AI quốc gia mô tả rõ VERA có:

> **khả năng phân tích ngữ nghĩa**

và hệ thống không chỉ trả lời theo từ khóa mà có thể phân tích tình huống theo ngữ cảnh.

Điều này cho phép xác nhận rằng retrieval layer có ít nhất một thành phần **semantic/context-aware**, nhưng:

> **Không đủ bằng chứng để xác định semantic retrieval được cài đặt bằng model nào.**

Chưa thể kết luận:

```text
BGE
E5
PhoBERT
Sentence-BERT
custom embedding
```

---

# 12. VERA và evidence verification

Khác với retrieval thuần túy:

```text
Query → Similar documents
```

VERA được mô tả bằng chuỗi:

```text
Retrieve
   ↓
Compare
   ↓
Verify
   ↓
Cite
```

Đây là lý do "Evidence Retrieval" phù hợp hơn "Vector Search" khi mô tả architecture public.

Public documentation không giải thích:

* verification có phải một model riêng không;
* verification có dựa trên metadata không;
* có claim-level entailment không;
* có deterministic rules không;
* có LLM judge không.

Vì vậy implementation nội bộ của VERA vẫn là **Unknown**.

---

# 13. SIFAI — Integrity Layer

**SIFAI = Smart Integrity Filter for AI**

Cổng AI quốc gia mô tả SIFAI là:

* lớp kiểm duyệt thông minh;
* nhận diện và loại trừ truy vấn ngoài phạm vi;
* xử lý truy vấn có yếu tố nhạy cảm;
* hạn chế sai lệch thông tin;
* duy trì chuẩn mực chuyên môn.

Logical role:

```text
             Input Query
                  │
                  ▼
         ┌─────────────────┐
         │     SIFAI       │
         │ Scope / Safety  │
         └────────┬────────┘
                  │
         Valid legal query
                  │
                  ▼
               VERA
```

Tuy nhiên **public sources không xác nhận SIFAI nằm đúng ở đầu pipeline**. Đây chỉ là một architecture interpretation hợp lý.

---

# 14. SIFAI: cái gì biết và cái gì chưa biết

### Confirmed

```text
Out-of-domain filtering
Sensitive query handling
Integrity / safety purpose
Risk reduction
```

### Unknown

```text
Classifier architecture
Rule engine
Policy engine
Moderation model
LLM judge
Threshold
Input/output placement
```

Đặc biệt không có bằng chứng public đủ để kết luận:

> “SIFAI là một model classifier độc lập.”

Nó có thể là một orchestration/policy layer kết hợp nhiều cơ chế.

---

# 15. LLM layer

Cổng AI quốc gia xác nhận hệ thống là:

> **Domain-specific AI dựa trên Large Language Model**

và có **multi-step reasoning**.

Do đó có thể xác nhận tầng:

```text
Evidence
   ↓
LLM
   ↓
Legal synthesis / explanation
```

Tuy nhiên:

| Thành phần                  | Status    |
| --------------------------- | --------- |
| LLM-based system            | Confirmed |
| Multi-step reasoning        | Confirmed |
| Exact model                 | Unknown   |
| Parameter count             | Unknown   |
| Context architecture        | Unknown   |
| Fine-tuning                 | Unknown   |
| RLHF/DPO/etc.               | Unknown   |
| Prompt architecture         | Unknown   |
| Tool-calling implementation | Unknown   |

Không có cơ sở công khai để kết luận hệ thống sử dụng GPT, Claude, Gemini, Llama, Qwen hay một model custom nào.

---

# 16. Retrieval → Reasoning boundary

Điểm có thể xác định về mặt conceptual là hệ thống tách:

```text
Knowledge Retrieval
        ↓
Legal Evidence
        ↓
LLM Reasoning
```

Đây là một architecture rất khác với:

```text
Question → LLM → Answer
```

Trong public description, retrieval và citation được đặt trước/sát với reasoning, còn VERA chịu trách nhiệm về evidence.

Tuy nhiên exact context construction — ví dụ số lượng evidence, token budget, ordering — không được công bố.

---

# 17. Citation architecture

Citation là một output requirement cốt lõi.

Documentation mô tả hệ thống:

> phân tích ngữ nghĩa và cung cấp kết quả theo ngữ cảnh, đồng thời trích dẫn căn cứ pháp lý cụ thể và nội dung để tham chiếu.

Conceptually:

```text
Answer
 ├── Claim A
 │     └── Citation
 │           └── Legal Article
 │
 ├── Claim B
 │     └── Citation
 │           └── Legal Clause
 │
 └── Claim C
       └── Citation
             └── Legal Document
```

Nhưng public evidence không cho biết citation được lưu ở mức:

```text
Document
Article
Clause
Text span
Token span
```

hay combination của các cấp trên.

---

# 18. RAG pipeline: mức chắc chắn

Từ public evidence, pipeline có thể khẳng định ở mức high-level:

```text
User Query
    ↓
Semantic / contextual processing
    ↓
Evidence retrieval (VERA)
    ↓
Cross-check / verification
    ↓
LLM reasoning
    ↓
Answer + citation
```

Một pipeline chi tiết hơn:

```text
Query Expansion
    ↓
BM25
    ↓
Dense Retrieval
    ↓
RRF
    ↓
Cross Encoder
    ↓
Graph Expansion
    ↓
Temporal Filtering
    ↓
LLM
```

**không thể xác nhận từ tài liệu công khai.**

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát do người nghiên cứu cung cấp có một số suy luận về hybrid retrieval, hierarchical chunking và metadata filtering, nhưng những phần này phải được giữ ở mức **Inferred**.

---

# 19. Embedding layer

**Status: Unknown.**

Không có model card hoặc technical documentation public xác định:

```text
Embedding model
Embedding dimension
Pooling
Normalization
Training corpus
Vietnamese specialization
Fine-tuning
```

Điều này có nghĩa không thể kết luận VERA sử dụng BGE, E5, PhoBERT hoặc một embedding model custom.

---

# 20. Vector storage

**Status: Unknown.**

Không có nguồn public xác nhận hệ thống dùng:

```text
Qdrant
Milvus
FAISS
pgvector
Elasticsearch
OpenSearch
Vespa
Custom vector index
```

Do đó:

> **“VERA dùng vector database X” là một claim không có bằng chứng công khai hiện tại.**

---

# 21. Lexical retrieval

Tương tự, chưa có bằng chứng public xác định:

```text
BM25
TF-IDF
Lucene
OpenSearch
Elasticsearch
SQL full-text search
Custom lexical engine
```

Có thể suy luận rằng hệ thống cần một mechanism để xử lý document number, article number, legal terms, entity names và exact references, nhưng **cách implement chưa được công bố**.

---

# 22. Reranking

Reranker không được mô tả cụ thể trong public architecture.

Do đó chưa xác định:

```text
Cross Encoder
Bi Encoder
LLM Reranker
Pairwise Ranker
Learning-to-Rank
Rule-based ranking
```

Một số tài liệu khảo sát đề cập tới reranking như một thành phần có khả năng tồn tại trong hệ thống, nhưng đây vẫn là **Unknown** ở implementation level.

---

# 23. Hierarchical retrieval

Với legal data, hierarchical representation là một logical requirement hợp lý:

```text
Document
  ↓
Chapter
  ↓
Section
  ↓
Article
  ↓
Clause
  ↓
Point
```

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát của người nghiên cứu nhận định hệ thống có khả năng sử dụng hierarchical chunking ở cấp Điều/Khoản dựa trên citation và document relations.

Tuy nhiên:

> **Không có tài liệu chính thức mô tả exact chunking algorithm.**

Chưa xác định được hệ thống dùng:

```text
Article-level chunk
Clause-level chunk
Parent-child retrieval
Sliding window
Token-based chunking
Hybrid hierarchy
```

---

# 24. File-based retrieval

Website hiện hỗ trợ upload file trong các câu hỏi và có các giới hạn theo gói — đã xác nhận trực tiếp trên bảng giá (04/10/2026), mức:

```text
Free → 10 MB
Pro/Max → 50 MB
```

và input length tăng từ 4K lên 16K/32K tùy gói.

Điều này cho thấy hệ thống ngoài corpus pháp luật còn có một **user-provided knowledge path**:

```text
User File
    ↓
Document Processing
    ↓
Temporary / Workspace Context
    ↓
Question
    ↓
AI Retrieval / Analysis
```

Nhưng public documentation chưa xác định:

* parser;
* OCR;
* local index;
* persistent index;
* embedding pipeline;
* file isolation mechanism.

---

# 25. Workspace architecture

Website hiện có workspace và storage.

Logical architecture có thể mô tả:

```text
User
 │
 ├── Workspace A
 │      ├── Files
 │      ├── Conversations
 │      └── Storage
 │
 └── Workspace B
        ├── Files
        ├── Conversations
        └── Storage
```

Website hiện tại xác nhận workspace/storage là feature phân cấp theo subscription.

Terms of Use xác nhận tài khoản có thể do administrator cấp và administrator có thể truy cập/vô hiệu hóa tài khoản trong một số trường hợp.

Điều này cho thấy hệ thống có **multi-user / organizational model**, nhưng tenant isolation implementation chưa được công khai.

---

# 26. Developer API architecture

API layer được xác nhận qua tính năng:

> Developer API / API Key.

([aitracuuluat.vn](https://aitracuuluat.vn))

Logical architecture:

```text
External Application
       ↓
API Key
       ↓
API Gateway
       ↓
Legal AI Backend
       ↓
VERA / SIFAI / LLM
```

Tuy nhiên chưa biết:

* REST hay GraphQL;
* streaming;
* endpoint design;
* request/response schema;
* rate limit;
* quota service;
* authentication architecture;
* tenant isolation;
* API versioning.

---

# 27. MCP architecture

MCP được cung cấp như một integration protocol cho các AI client/agent.

Logical model:

```text
External AI Agent
       ↓
      MCP
       ↓
AI Tra Cứu Luật
       ↓
Legal Knowledge / Retrieval
```

Website xác nhận MCP trong các gói trả phí; một hồ sơ của CTO cũng mô tả MCP gateway cho external LLM clients. ([aitracuuluat.vn](https://aitracuuluat.vn/login); [vn.linkedin.com](https://vn.linkedin.com/in/toanvtt?utm_source=chatgpt.com))

Nhưng chưa có public protocol documentation đủ để xác định:

```text
Tools
Resources
Prompts
Transport
Auth
Tool schemas
Context limits
```

---

# 28. Infrastructure

## 28.1. Edge

`[nguồn không định danh — chưa verify]` Tài liệu khảo sát bổ sung ghi nhận Cloudflare IPv6 range và network fingerprints; đây là **Observed** evidence.

Một technical snapshot năm 2024 từng ghi nhận:

* Cloudflare DNS/network;
* Vercel response headers;
* `x-vercel-cache`;
* `x-vercel-id`.

Nguồn này có timestamp 2024 nên chỉ có giá trị lịch sử, không đủ để khẳng định current stack 2026.

---

# 29. Frontend / backend framework

**Frontend — Observed: Next.js.** Quan sát trực tiếp bằng cách render `aitracuuluat.vn` (04/10/2026): toàn bộ asset của trang là `/_next/static/chunks/*.js` và `/_next/static/chunks/*.css` — dấu vết đặc trưng của Next.js (App Router). Đây là quan sát trực tiếp, không phải suy luận.

**Backend — Unknown.** Không có public documentation đủ để xác định backend sử dụng:

```text
NestJS
FastAPI
Django
Go
Node.js
```

Các dấu vết hosting có thể cho biết hosting/platform fingerprint nhưng không đủ để kết luận backend framework.

---

# 30. Database architecture

Ở implementation level, hiện chưa xác định được:

```text
Primary SQL DB
Search engine
Vector DB
Graph DB
Cache
Object storage
```

Có thể xác định về mặt **logical data domains** rằng hệ thống cần xử lý:

```text
Legal Documents
Document Metadata
Legal Relations
Users
Accounts
Workspaces
Files
Conversations
Subscriptions
API Keys
```

nhưng physical database topology vẫn là **Unknown**.

---

# 31. Judicial On-Premise Architecture

Đây là phần infrastructure có bằng chứng mạnh nhất.

AI Hỗ trợ nghiên cứu và xét xử được công bố là hệ thống kế thừa VERA + SIFAI và chạy:

* on-premise;
* trong môi trường nội bộ;
* không cần Internet;
* mỗi vụ án trong môi trường AI riêng;
* dữ liệu được mã hóa.

Logical topology:

```text
                 PRIVATE NETWORK
                       │
              ┌────────▼────────┐
              │ Judicial AI     │
              │ Infrastructure  │
              └────────┬────────┘
                       │
           ┌───────────┼───────────┐
           │           │           │
           ▼           ▼           ▼
        Case A      Case B      Case C
        Sandbox     Sandbox     Sandbox
           │           │           │
           └───────────┼───────────┘
                       │
                  Local AI Stack
```

Cần lưu ý đây là architecture logic dựa trên mô tả “môi trường AI riêng biệt cho từng vụ án”; source không công khai infrastructure-level diagram.

---

# 32. Judicial knowledge architecture

Hệ thống judicial bổ sung các nguồn:

```text
350K+ legal documents
        +
72 precedents
        +
300 TAND guidance documents
        +
~2M judgments
```

Nguồn quốc gia xác nhận kho khoảng 2 triệu bản án đã được:

* sàng lọc;
* chuẩn hóa ngôn ngữ;
* gắn nhãn nghiệp vụ pháp lý.

Đây cho thấy cùng một core platform có thể mở rộng knowledge representation từ:

```text
Normative Law
```

sang:

```text
Case Law
+
Judicial Guidance
+
Judgments
```

---

# 33. Security architecture

Có thể chia security thành hai lớp:

```text
┌───────────────────────────────┐
│ Traditional Security          │
│ Authentication               │
│ Authorization                │
│ Privacy                      │
│ Encryption                   │
│ Tenant / file isolation      │
└───────────────────────────────┘

┌───────────────────────────────┐
│ AI Reliability               │
│ SIFAI                        │
│ Evidence grounding           │
│ Source verification          │
│ Legal citation               │
│ Out-of-domain handling       │
└───────────────────────────────┘
```

Privacy Policy xác nhận hệ thống thu thập personal data và usage/diagnostic data như IP, browser, device identifiers, access time và account information.

Terms of Use xác nhận user-uploaded content thuộc quyền sở hữu của người dùng nhưng khi upload, người dùng cấp quyền sử dụng/copy/adjust/distribute cho mục đích cung cấp dịch vụ.

---

# 34. Authentication / account model

Website có tài khoản người dùng và account model cho tổ chức.

Terms of Use xác nhận:

```text
User account
      +
Administrator-created account
```

và administrator có thể truy cập hoặc vô hiệu hóa account được cấp trong bối cảnh tổ chức.

Đây là evidence cho một **organization-aware account architecture**.

Nhưng:

```text
IAM provider
OAuth implementation
RBAC schema
SSO
SCIM
MFA
```

chưa được công khai.

---

# 35. AI Safety và hallucination control

AI Tra Cứu Luật đặt trọng tâm vào giảm sai lệch vì pháp luật có yêu cầu cao hơn chatbot tổng quát.

Architecture được công bố có hai thành phần:

```text
SIFAI
   ↓
Integrity / safety
```

và:

```text
VERA
   ↓
Evidence retrieval / verification / citation
```

Cổng AI quốc gia mô tả VERA nhằm bảo đảm câu trả lời có nguồn dẫn rõ ràng, phù hợp context và hiệu lực hiện hành, trong khi SIFAI nhằm nhận diện và loại trừ truy vấn ngoài phạm vi hoặc nhạy cảm.

Đây là **grounding-oriented architecture** thay vì chỉ dựa vào model parameters.

---

# 36. Out-of-domain handling

SIFAI được xác nhận có khả năng:

> nhận diện và loại trừ những truy vấn nằm ngoài phạm vi pháp luật hoặc có yếu tố nhạy cảm.

Về functional behavior:

```text
Query
 ├── In-domain → Legal AI pipeline
 └── Out-of-domain → Filter / reject
```

Public sources chưa mô tả:

* taxonomy;
* threshold;
* classifier;
* fallback message;
* adversarial detection;
* jailbreak detection.

---

# 37. Evidence grounding và citation grounding

Một trong những design principles rõ nhất của hệ thống là:

```text
LLM should not be the sole source of legal facts.
```

Thay vào đó:

```text
Legal Corpus
     ↓
VERA
     ↓
Evidence
     ↓
LLM
     ↓
Citation
```

Tài liệu chính thức nhấn mạnh kết quả phải có **căn cứ pháp lý cụ thể và nội dung để tham chiếu**, còn VERA được mô tả là hệ thống tìm kiếm–đối chiếu–trích dẫn.

---

# 38. Performance claim và giới hạn đánh giá

Hệ thống Pro công bố:

> **90% accuracy**, tăng 35% so với phiên bản trước.

Tuy nhiên technical report public không cung cấp:

```text
Dataset size
Question distribution
Train/test split
Metric formula
Ground-truth creation
Human evaluator protocol
Confidence interval
Error categories
```

Do đó không thể map chính xác:

```text
90%
```

sang:

```text
Recall@K
MRR
NDCG
Answer Accuracy
Citation Accuracy
Faithfulness
```

Điều có thể khẳng định là:

> **Đây là một performance claim chính thức của nhà phát triển, không phải một benchmark methodology có thể tái lập đầy đủ từ public documentation.**

---

# 39. Production scale và operational evidence

Public sources xác nhận:

```text
50,000+ users
~1,000,000 queries
~3,000 queries/day
```

Cổng AI quốc gia cũng ghi nhận hệ thống đã được thử nghiệm tại TAND TP.HCM với 730 tài khoản demo, 580 người dùng thực tế và 524 hồ sơ.

Điều này là bằng chứng rằng hệ thống đã vượt mức prototype/research demo và có **real-world operational deployment**.

---

# 40. Technical evidence matrix

| Thành phần                        | Evidence                 | Mức                       |
| --------------------------------- | ------------------------ | ------------------------- |
| Domain-specific Legal AI          | DDA                      | **Confirmed**             |
| LLM                               | DDA                      | **Confirmed**             |
| VERA                              | DDA                      | **Confirmed**             |
| SIFAI                             | DDA                      | **Confirmed**             |
| Multi-step reasoning              | DDA                      | **Confirmed**             |
| Semantic retrieval                | DDA                      | **Confirmed**             |
| Legal citation                    | DDA/GitBook              | **Confirmed**             |
| 350K+ corpus                      | DDA/GitBook              | **Confirmed**             |
| 380K+ current product claim       | Website                  | **Confirmed**             |
| Continuous update                 | GitBook                  | **Confirmed**             |
| Document relationships            | Website/GitBook          | **Confirmed**             |
| Validity-aware evidence           | DDA                      | **Confirmed**             |
| MCP                               | Product surface          | **Confirmed**             |
| Developer API                     | Product surface          | **Confirmed**             |
| Workspace/storage                 | Product surface          | **Confirmed**             |
| On-premise                        | DDA                      | **Confirmed**             |
| Offline judicial deployment       | DDA                      | **Confirmed**             |
| Cloudflare edge                   | Network observation      | **Observed**              |
| Vercel                            | 2024 fingerprint         | **Observed / Historical** |
| Hierarchical legal representation | Behavior/reconstruction  | **Inferred**              |
| Hybrid retrieval                  | Technical interpretation | **Inferred**              |
| Temporal graph filtering          | Technical interpretation | **Inferred**              |
| Base LLM                          | —                        | **Unknown**               |
| Embedding model                   | —                        | **Unknown**               |
| Vector DB                         | —                        | **Unknown**               |
| Search engine                     | —                        | **Unknown**               |
| Reranker                          | —                        | **Unknown**               |
| Exact chunking                    | —                        | **Unknown**               |
| Exact VERA implementation         | —                        | **Unknown**               |
| Exact SIFAI implementation        | —                        | **Unknown**               |

---

# 41. Reconstructed technical architecture

Từ toàn bộ evidence, có thể xây dựng một **architecture envelope** cho AI Tra Cứu Luật như sau:

```text
                         ┌────────────────────┐
                         │      Clients       │
                         │                    │
                         │ Web / API / MCP    │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │ Application Layer  │
                         │ Auth / Workspace   │
                         │ Conversation       │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │ Query Processing   │
                         │                    │
                         │ Context / Intent   │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │       SIFAI        │
                         │ Integrity / Safety │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │        VERA        │
                         │ Evidence Retrieval │
                         └─────────┬──────────┘
                                   │
                 ┌─────────────────┼─────────────────┐
                 │                 │                 │
                 ▼                 ▼                 ▼
          Legal Documents     Relationships       Validity
                 │                 │                 │
                 └─────────────────┼─────────────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │ Context Builder    │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │        LLM         │
                         │ Multi-step Reason. │
                         └─────────┬──────────┘
                                   │
                                   ▼
                         ┌────────────────────┐
                         │ Citation / Answer  │
                         └────────────────────┘
```

Bên dưới architecture này vẫn còn một **implementation black box**:

```text
             ┌────────────────────────────┐
             │     NOT PUBLICLY KNOWN     │
             │                            │
             │ Embedding                  │
             │ Vector DB                  │
             │ Lexical Search             │
             │ Reranker                   │
             │ Base LLM                   │
             │ Prompt stack               │
             │ Exact indexing             │
             │ VERA internals             │
             │ SIFAI internals            │
             └────────────────────────────┘
```

Đây là mức reverse-engineering sâu nhất có thể đạt được **mà không tự tạo giả định về proprietary implementation**.

---

# 42. Những thành phần kỹ thuật được xác nhận mạnh nhất

Nếu chỉ giữ lại những điểm có bằng chứng tốt nhất, architecture của AI Tra Cứu Luật có năm trụ cột:

## 42.1. Large legal corpus

```text
350K+ → 380K+
```

## 42.2. Evidence retrieval

```text
VERA
```

## 42.3. Integrity filtering

```text
SIFAI
```

## 42.4. LLM reasoning

```text
Multi-step contextual reasoning
```

## 42.5. Citation

```text
Legal evidence + source citation
```

---

# 43. Những phần chưa thể reverse-engineer đến implementation level

Có thể chia black box thành bốn nhóm.

### Retrieval black box

```text
Embedding
Vector DB
Lexical search
Reranking
Fusion
```

### Data pipeline black box

```text
Crawler
Parser
Normalizer
Change detection
Incremental indexing
```

### LLM black box

```text
Model
Prompt
Fine-tuning
Reasoning
Inference stack
```

### Infrastructure black box

```text
Backend framework
Primary DB
Cache
Object storage
GPU cluster
Observability
Autoscaling
```

Không có bằng chứng công khai đủ để lấp các vùng này.

---

# 44. Đánh giá kỹ thuật tổng hợp

## 44.1. Architectural characteristics

Hệ thống có các đặc điểm nổi bật:

```text
Large-scale legal corpus
        +
Domain-specific retrieval
        +
Evidence verification
        +
Citation
        +
LLM reasoning
        +
Integrity filtering
        +
Relationship-aware legal knowledge
        +
Public API / MCP
        +
On-premise deployment
```

Đây là một architecture tương đối hoàn chỉnh cho **production-oriented Legal AI**, ít nhất ở cấp functional design.

## 44.2. Technical differentiation

Điểm khác biệt lớn nhất trong public positioning không phải base model mà là:

```text
Evidence
Verification
Citation
Integrity
Legal-specific knowledge
```

Đặc biệt VERA/SIFAI được đưa lên thành tên công nghệ lõi của sản phẩm.

## 44.3. Proprietary boundary

Phần implementation sâu của retrieval/LLM vẫn được giữ kín.

Do đó sản phẩm có cấu trúc:

```text
Open / Public Surface
        ↓
Product Features
        ↓
Functional Architecture
        ↓
        │
        │ proprietary boundary
        ▼
Core Retrieval Implementation
Core Model Stack
Infrastructure
```

---

# 45. Kết luận kỹ thuật

Ở góc nhìn reverse-engineering, **AI Tra Cứu Luật không nên được mô hình hóa đơn giản là “LLM + vector database”**.

Hệ thống được công bố có architecture xoay quanh:

```text
                    LEGAL AI PLATFORM
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
   Legal Corpus        Integration       User Data
        │              API / MCP          Workspace
        │
        ▼
      VERA
 Evidence Retrieval
 Verification
 Citation
        │
        ▼
      LLM
 Multi-step Reasoning
        │
        ▼
      SIFAI
 Integrity / Safety
        │
        ▼
 Final Legal Answer
```

Trong đó:

* **Legal corpus** là knowledge foundation;
* **VERA** là evidence retrieval/verification layer;
* **LLM** là reasoning/generation layer;
* **SIFAI** là integrity/safety layer;
* **citation** là output-grounding mechanism;
* **document relationships/validity** là metadata/knowledge structure;
* **API/MCP** là integration layer;
* **on-premise/offline** là deployment mode cho môi trường có yêu cầu bảo mật cao.

Các thành phần implementation như embedding, vector database, reranker, lexical search engine, base LLM và pipeline nội bộ của VERA/SIFAI **chưa được công khai đủ để xác định**. Đây là giới hạn quan trọng nhất của reverse-engineering dựa trên nguồn mở.

Do đó, hồ sơ kỹ thuật có độ chắc chắn cao nhất hiện nay là:

```text
                 CONFIRMED
                     │
      ┌──────────────┼──────────────┐
      │              │              │
   Corpus          VERA          SIFAI
      │              │              │
      └──────────────┼──────────────┘
                     │
                    LLM
                     │
                  Citation
                     │
              Multi-step Reasoning
                     │
            API / MCP / On-Premise


                 UNKNOWN
                     │
      ┌──────────────┼──────────────┐
      │              │              │
  Embedding       Vector DB      Reranker
      │              │              │
      └──────────────┼──────────────┘
                     │
                 Base LLM
                     │
              Search Engine
```

Về mặt technical profiling, **đây là ranh giới hiện tại giữa những gì có thể khẳng định về AI Tra Cứu Luật và những gì chỉ có thể giả thuyết**. Các nguồn chính thức hiện đủ để reverse-engineer **functional architecture và knowledge/retrieval architecture ở mức cao**, nhưng chưa đủ để reverse-engineer **implementation stack** của core AI.

---

# 46. Phụ lục A — Feature parity & scope cho VinaLawRAG

> **Lỗi thời với traffic-law-chatbot** (xem ghi chú đầu tài liệu): phụ lục này nói về VinaLawRAG (ticket, repo và số liệu của dự án cũ), không phải dự án này.

Mục tiêu của VinaLawRAG là **clone tương đối kiến trúc chức năng**, không phải sao chép sản phẩm. Bảng dưới đây chốt từng tính năng thành ba nhóm quyết định. Cột "VinaLawRAG" phản ánh trạng thái tại 04/10/2026.

### A.1. Clone — rẻ, giá trị cao (làm)

| Tính năng | AI Tra Cứu Luật | VinaLawRAG hiện tại | Ghi chú |
| --- | --- | --- | --- |
| Chat + nguồn có marker `[n]` | ✅ (§17, §37) | ✅ đã có (ticket 06) | Đã clone: marker `[n]`, `display_name`, link thật, abstention bằng rule prompt |
| Lịch sử phiên + auth | ✅ (§34) | ✅ đã có | Session lưu `Source` nguyên dict |
| Tra cứu văn bản (lookup) | ✅ | ⚠️ có trang nhưng phục vụ corpus vbpl prototype | Việc cần làm: nối LookupPage về corpus chính |
| Trích dẫn cấp Điều/Khoản | không công bố cấp citation | ❌ (corpus thi C0 không có phân cấp) | Enabler là corpus Điều-chunking — xem `docs/research/traffic_legal_corpus.md` |
| Lược đồ quan hệ văn bản | ✅ (§8) | ❌ | Chỉ khả thi ở mức document-level và **chỉ khi** corpus mới có quan hệ (Phần II của spec corpus) |
| Tra cứu thủ tục hành chính | ✅ | ❌ | Cần nguồn TTHC **ngoài** corpus văn bản luật → chi phí trung bình, không thuộc critical path |

### A.2. Đắt — hoãn có điều kiện

| Tính năng | AI Tra Cứu Luật | Quyết định |
| --- | --- | --- |
| Upload file trong câu hỏi | ✅ 10MB (Free) / 50MB (Pro·Max), input 4K→16K/32K ký tự | Hoãn — cần parser + index tạm, không có trong 2 tháng |
| Multi-step reasoning | ✅ công bố (§15) | Hoãn — thuộc nhóm "nâng cao retrieval"; `AgenticRAGPipeline` của repo đã là prototype đối chứng định tính |
| Document grading / query rewriting | không công bố | Giữ `AgenticRAGPipeline` làm đối chứng định tính, không đưa vào production |

### A.3. Ngoài scope luận văn (không làm)

| Tính năng | Lý do |
| --- | --- |
| Workspace + storage tier (1/20/không giới hạn, 20GB/50GB) | Hạ tầng SaaS, không phải bài toán retrieval/generation |
| MCP (Model Context Protocol) | Integration layer, chỉ có nghĩa khi đã có API ổn định |
| Developer API + API key | Như trên |
| Tổ chức / org-admin / admin vô hiệu hóa tài khoản | RBAC đã được đưa ra khỏi scope từ đầu |
| Sandbox per-case + on-premise offline (judicial) | Yêu cầu hạ tầng riêng, không demo được trên PC cá nhân |
| 380K văn bản đa ngành | Không thu thập được trong 2 tháng; xem A.4 |

### A.4. Khoảng cách không thu hẹp được — dùng làm luận điểm bảo vệ

| Trục | AI Tra Cứu Luật | VinaLawRAG |
| --- | --- | --- |
| Bao phủ corpus | 380.000+ văn bản, đa ngành, có quan hệ + hiệu lực | 8.532 văn bản / 327.840 chunk (UIT-DSC), một số domain |
| Đo lường được | chỉ có claim 90% (§38) — không tái lập được | qrels UIT-DSC 1.399 query, Recall@5 + ablation 7 hàng + paired bootstrap CI |
| Trích dẫn | căn cứ pháp lý (cấp không công bố) | cấp văn bản + chunk index (C0) |
| Kết luận | thắng về **bao phủ** | thắng về **khả năng kiểm chứng** |

Nói thẳng khoảng cách này trong luận văn tốt hơn để người chấm tự phát hiện: sản phẩm thương mại có dữ liệu lớn hơn, đồ án có **số đo tái lập được** — hai thứ khác nhau, không so trực tiếp.

---

# 47. Phụ lục B — Ranh giới pháp lý khi clone

Bản reverse-engineering này dùng cho mục đích học thuật. Khi build đồ án, các ranh giới sau là **ràng buộc**, không phải khuyến nghị:

| Không clone | Căn cứ |
| --- | --- |
| Tên/logo/thương hiệu (`AI Tra Cứu Luật`, `AI Legal Lookup`, `VERA`, `SIFAI`) | Tên sản phẩm và tên công nghệ thuộc Decom Stars/ABAII; đặt tên khác cho đồ án |
| Corpus của họ | Terms of Use §3: *"Tất cả nội dung, dữ liệu và thông tin trong Ứng dụng AI Tra Cứu Luật là tài sản của AI Tra Cứu Luật"*, cấm sao chép/sửa/phân phối khi không có văn bản cho phép |
| UI copy, nhãn gói, bảng giá, asset hình ảnh | Không cần thiết cho mục tiêu học thuật; tự viết copy tiếng Việt |
| Claim hiệu năng của họ (90%) | Không tái lập được (§38) — không được dùng làm mốc so sánh hay tuyên bố ngang bằng |

Ghi chú: nội dung do người dùng upload mới thuộc người dùng (Terms of Use §5) — điều khoản đó không liên quan tới đồ án vì đồ án không lấy dữ liệu người dùng của họ.

> **Lỗi thời** (xem ghi chú đầu tài liệu): đoạn dưới nói về corpus của VinaLawRAG. Corpus của dự án này ở `docs/corpus/` (ADR-0001, ADR-0010).

Corpus của đồ án có nguồn riêng và phải ghi rõ trong luận văn:

```text
UIT-DSC-2026 (dữ liệu cuộc thi)  → benchmark chính, có qrels
vbpl.vn (Cổng thông tin điện tử Chính phủ) → crawl bổ sung, ghi ngày crawl
```
