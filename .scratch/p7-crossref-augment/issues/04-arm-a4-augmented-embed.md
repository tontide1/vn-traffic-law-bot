# 04: Arm A4 — nhồi `ref_text` vào input embed (chờ chủ dự án chốt)

**What to build:** arm thứ năm của họ chunking: **A0 + cross-reference augmentation lúc index**. Nội dung provision
được viện dẫn (tối đa 3, mỗi cái ~200 ký tự, đã dựng ở ticket 01) được ghép **chỉ vào input của dense encoder**, không vào
`text`, không vào BM25, không vào payload. Đây là cơ chế duy nhất của paper StrucChunk mà repo chưa có; bản đang có (`S2`,
`retriever.py:883`) là **sau** truy hồi, đúng bản paper đo là không hiệu quả (NitiLink).

**Trạng thái: `wontfix` — ĐÓNG 04/11/2026 (spec §9.14).** Lý do, đọc `TRUTH.md`: bằng chứng nguồn cho đúng cơ chế gần như
bằng 0 (phép so tách được cơ chế chỉ có trên **một** corpus Thái, bị confound với breadcrumb, **1 seed**, không p-value);
paper **không** có ablation bật/tắt augmentation; cơ chế của họ nhồi thẳng vào `text` (C1), không tách field; không báo chi
phí token; cỡ mẫu repo 105 câu so với 1.211 câu của paper ⇒ kết luận chắc chắn là "không kết luận được"; và có hiệu ứng
âm thật (−1,8% trên câu thường). Đóng cùng ticket 01. Phần còn lại của P7 là **hồ sơ phê bình + limitations**, không phải
arm đo.

Hai điều đã chốt và giữ nguyên để khỏi mở lại: `ref_text` là field riêng (D1); A4 **không** vào bảng RQ4 (ADR-0029 đóng
băng "bốn arm").

1. Có mở arm này không, hay dừng ở ticket 01–03? Mở ⇒ 1 lượt embed lại (3.190 chunk) + 1 lần chạy dev; gold **chỉ** chạy
   nếu dev qua cổng (ADR-0009: gold một lượt).
2. `ref_text` là field riêng (spec §4 D1, đề xuất) hay nhồi thẳng `text` như paper? Nhồi `text` làm panel nguyên văn hiện
   lẫn chữ Điều khác và bơm số hiệu lạ vào `citation_check` (ADR-0021) ⇒ đề xuất giữ D1, và ghi vào báo cáo là "khác
   paper ở điểm này, có lý do".

**Đăng ký trước — bắt buộc, viết trước lượt đo đầu** (kiểu ADR-0029, addendum vào ADR-0029 hoặc ADR mới): định nghĩa arm,
tham số (3 ref × 200 ký tự, chỉ đích resolve được và còn hiệu lực), consumer nào dùng `ref_text` (chỉ dense), biến thể
đo (`b2`, retrieval-only, N = 10), metric chính `recall@10` + phụ `recall@5`, `mrr`, `ndcg@10`, chia nhóm theo ticket 03,
cổng đổi mặc định (cận dưới CI 95% của ΔRecall@10 trên dev > 0 **và** `money_kept` không giảm), và **bất biến**:
`text` byte-identical với A0, `chunk_id` không đổi, `sha256(provisions.jsonl)` không đổi, `ref_text` tất định (cùng
`relations.jsonl` ⇒ cùng bytes). Sau lượt đo đầu không đổi gì.

**Chỗ đụng — một chỗ (cộng một chỗ parity):** `retrieval/embed_index.py:271` `texts = [chunk["text"] for chunk in chunks]`
trong `index_chunks` (đường nạp arm, đọc `chunks.jsonl`) đổi thành hàm thuần `embed_input(chunk) -> str` = `text` hoặc
`text + "\n" + ref_text` theo cờ `--with-ref-text`. Chỗ thứ hai là `_cmd_report` (`:340`, đường bằng chứng ticket 19) —
nó **chunk hoá lại** từ `provisions.jsonl` bằng `prepare_chunks` thay vì đọc `chunks.jsonl`; nếu bỏ qua thì báo cáo của
lượt đó nhúng text khác đường nạp thật, nên phải dùng cùng `embed_input` (và ghi rõ trong Comments).
`payload_of` (`:127`) **giữ nguyên** `text`. `chunk_index.py:149` (BM25) giữ `text`. Rerank (`retriever.py:542`) giữ `text`
— augment vào BM25/rerank là **knob tắt mặc định**, chỉ mở nếu A4 thắng và có lý do riêng (bơm số hiệu văn bản đích vào
chỉ mục từ vựng sẽ lẫn với S1 tra theo địa chỉ).

**Artifact:** dùng `chunks.jsonl` của A0 **đã có `ref_text`** (ticket 01), không dựng artifact mới ⇒ `chunk_id` và mẫu số
y hệt A0, không lặp lại lỗ hổng mẫu số của addendum ADR-0029 03/11/2026. Collection riêng (`a4`), `--recreate`.

**Lệnh dự kiến:**

```
uv run python -m traffic_law_chatbot.retrieval.embed_index index \
  --artifacts docs/corpus/artifacts --collection a4 --recreate --with-ref-text
uv run python scripts/eval_retrieval.py --gold <6 tệp dev> --variant b2 --group \
  --collection a4 --artifacts docs/corpus/artifacts
```

**Đọc trước:** spec P7 §4–§5, ADR-0029 (+2 addendum), ADR-0019 (cỡ mẫu: ~800 câu cho +3 điểm), ADR-0009 (gold một lượt),
ADR-0021, `retrieval/embed_index.py`, `scripts/eval_retrieval.py`.

**Tiêu chí:**

- [ ] Addendum đăng ký trước đã commit **trước** lượt đo đầu (commit riêng, ghi ngày trong ticket này)
- [ ] `--with-ref-text` chỉ đổi input của dense: test khẳng định payload `text` == `chunk["text"]`, và BM25 vẫn tokenize
      `text` (không có `ref_text`)
- [ ] Trước khi đọc số: `degraded == False` và `dense candidates > 0` (bẫy `uv sync` thiếu extra ⇒ dense hạ cấp im lặng,
      ra đúng số của `b0`)
- [ ] Bảng dev: `all` + nhóm `ref` + nhóm `plain`, ΔRecall@10 so A0 với CI 95% paired bootstrap, kèm `n` từng nhóm
- [ ] Kết luận ghi đúng cỡ mẫu: nếu nhóm `ref` < 100 câu thì câu kết luận là **"không kết luận được"**, không được viết
      "A4 không giúp" hay "A4 giúp"
- [ ] `money_kept` của A4 không giảm so A0 (tái dùng số của P6-02, không chép logic)
- [ ] Nếu dev qua cổng: chạy **một** lượt gold, báo cáo cùng bảng; nếu không qua: dừng, ghi kết quả âm (ADR-0019)
- [ ] `Retriever.search()` của sản phẩm không đổi trừ khi cổng đổi mặc định được thông qua

**Chạy trên:** Arch bắt buộc (dense thật + Qdrant).

**Status:** wontfix — A4 đóng 04/11/2026 (spec §9.14, `TRUTH.md`)
