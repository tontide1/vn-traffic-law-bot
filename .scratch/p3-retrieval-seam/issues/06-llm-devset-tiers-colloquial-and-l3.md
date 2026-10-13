# 06: Tầng dev set do LLM sinh: L3 liên quan và đời thường/0-hit

**What to build:** ADR-0019 đòi cận dưới khoảng tin cậy trên **tầng câu hỏi mà bước nhắm tới**, nhưng hai tầng đó đang thiếu hoặc quá nhỏ: dev set chưa có tầng 0-hit (đời thường), còn tầng L3 template chỉ 19 câu và neo gold vào provision **nguồn** (câu cần cả hai provision nhưng gold chỉ có một), nên S2 không bao giờ được thưởng khi lấy đúng provision đích. Thêm hai tầng do LLM sinh, theo đúng quy trình dev set LLM hiện có (seed riêng, tệp `-raw` giữ prompt, model, ngày, phản hồi thô; lọc lại từ raw phải ra byte-identical):

1. **L3 liên quan:** sinh từ cặp provision nối với nhau bằng Tham chiếu chéo; câu hỏi cần cả hai; **gold gồm cả hai provision**.
2. **Đời thường / 0-hit:** câu dùng từ đời thường ("vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi", "GPLX", "xe máy"…) mà gold là provision mang cụm luật tương ứng. Câu không được chứa nguyên cụm luật (nếu không thì không còn là 0-hit). Provision lấy mẫu chọn theo cụm luật nằm nguyên văn trong Bản corpus.

**Đọc trước:** [spec](../spec.md) (Rủi ro số 3; Further Notes), ADR-0009, ADR-0019 (Consequences), báo cáo dev set hiện có (`docs/gold/devset-v1-report.md`) và kịch bản sinh dev set hiện có.

**Chạy trên:** máy có `.env` với khoá LLM (Arch, hoặc Ubuntu — Ubuntu đã có `.env` từ 12/10/2026). Không cần GPU: bộ lọc gần trùng của dev set dùng Jaccard, không dùng embedding.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Hai tầng có `tier` riêng (ví dụ `L3/llm-ref` và `L2/colloquial`) để `--tier` chọn được; cỡ tương đương các bộ LLM hiện có (khoảng 40 câu mỗi tầng, ghi số thực tế); ghi rõ rằng cỡ vẫn nhỏ và không nới quy tắc ADR-0019.
- [ ] Tầng L3 liên quan: mỗi dòng có gold gồm hai provision và cặp provision đó nối nhau bằng một Tham chiếu chéo có thật trong Bản corpus (test kiểm quan hệ tồn tại).
- [ ] Tầng đời thường: mỗi câu không chứa nguyên cụm luật của gold (test), và gold chứa cụm luật tương ứng.
- [ ] Bằng chứng sinh nằm trong repo (tệp `-raw` có prompt, model, nhiệt độ, ngày, phản hồi thô); có lệnh lọc lại từ raw cho kết quả byte-identical (như `--verify-llm-addr` hiện có).
- [ ] Lọc: bỏ câu nêu địa chỉ pháp lý ngoài ý (S1 sẽ bắt), bỏ gần trùng các bộ dev hiện có và gold set nháp (Jaccard 0,8), bỏ tự trùng; báo cáo dev set có thêm mục cho hai tầng (seed, model, số giữ/bỏ).
- [ ] Không dùng gold set để chọn provision hay chỉnh prompt (ADR-0009); harness hiện có đọc được và in số theo tầng; `ruff check` sạch.
