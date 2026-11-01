# 02: Artifact cửa sổ trượt A2/A3/A3b + ba chẩn đoán (ADR-0029)

**What to build:** script dựng 3 artifact chunking cửa sổ từ `provisions.jsonl` **đã commit** (không parse lại nguồn), rồi tính
ba chẩn đoán ngay lúc cắt. Không đụng `src/` — script gọi thẳng vào lớp dựng chunk sẵn có.

**Tập dòng cắt:** đúng phần text A0 chunk hoá — văn bản `index = true`, dòng `kind ∈ {article, clause, item}`, text **sau**
`apply_status`; **không** vượt ranh giới `doc_id` (mỗi cửa sổ nằm trong một văn bản). Cần vì `provisions.jsonl` có 32.040 dòng
nhưng 20.161 dòng **không có `id`** và 15.573 dòng `kind = annex` (không index, ADR-0015), trong khi A0 chỉ sinh 3.190 chunk:
nối "mọi provision theo `order`" sẽ nhét annex vào index và phá phép so.

| arm | cửa sổ | chồng | header |
|---|---|---|---|
| **A2** | 512 token | 50 | không |
| **A3** | 512 | 50 | nhãn văn bản + tiêu đề Điều + lời dẫn của provision chứa **token đầu** — **ngoài** trần 512 |
| **A3b** | 512 | 50 | như A3 nhưng header tính **trong** 512 (cùng ngân sách token với A0/A1) |

Token đếm bằng `corpus/embed_tokenizer.count_tokens` (cùng tokenizer của `AITeamVN/Vietnamese_Embedding`), không đoán từ ký tự.

**Trường của chunk cửa sổ** (để `payload_of`/`apply_status`/`indexed_provisions` chạy được): `provision_id` = provision chứa
**token đầu** của cửa sổ; `status` = live khi **mọi** provision trong cửa sổ còn hiệu lực, ngược lại mang trạng thái của provision
bị sửa/bãi bỏ tương ứng (dòng bị bãi bỏ một phần bị **cắt khỏi text** cửa sổ theo cùng luật `apply_status`); `via` = hợp `via`
của các provision được phủ; `chunk_id` tất định `<doc_id>:w<start>-<end>` (điểm Qdrant là `uuid5(chunk_id)`).

**Bản đồ độ phủ** `[(provision_id, start, end)]` dựng **lúc cắt**, không suy bằng so chuỗi (NĐ 168 có 60 đoạn trùng nội dung dưới
166 provision — ADR-0016 — và so chuỗi từng sinh 70 ca báo lỗi giả).

**Bất biến dữ liệu:** sha256(`provisions.jsonl`) phải trùng bản `2026-10-08@bfc575b04422` (`ce1e0f43…d494`); guard **abort**
nếu khác. Giữa các arm chỉ `chunks.jsonl` được khác.

**Ba chẩn đoán:** `cat_provision` (% chunk có ranh giới rơi vào giữa một provision), `missing_lead_in` (% chunk phủ ít nhất một
Điểm mà không mang lời dẫn của Khoản cha), `money_kept` (tỷ lệ con số tiền nằm trong text một Khoản mà các Điểm con không nhắc
lại được bảo toàn trong ≥ 1 chunk của arm; đếm bằng `answer/citation_check.extract_legal_numbers`). Baseline `money_kept` phải
tính trên **artifact A0 hiện tại** (28 văn bản index, 3.190 chunk) — con số 214/2.863 của ADR-0016 là mô phỏng trên 25 file HTML,
chỉ dùng tham chiếu.

**Không commit artifact** (`/artifacts/` gitignored).

**Đọc trước:** ADR-0029, ADR-0016, ADR-0015, ADR-0013, ADR-0021; `corpus/chunker.py`, `retrieval/chunk_index.py`,
`retrieval/chunk_file.py`.

**Tiêu chí:**

- [ ] 3 artifact dir (A2, A3, A3b), mỗi dir có `chunks.jsonl` + metadata Bản corpus
- [ ] Guard sha256 `provisions.jsonl` chạy và đã chứng minh **đỏ** (đổi 1 byte ⇒ abort)
- [ ] `chunk_id` tất định: chạy script hai lần ra file giống nhau từng byte
- [ ] Bảng ba chẩn đoán của A0 + 3 arm → Comments (kèm số chunk và token trung vị/p90/max mỗi arm)
- [ ] Không có chunk nào > 512 token ở A3b (kiểm bằng test, không bằng mắt)

**Chạy trên:** dựng được ở cả hai máy (không cần Qdrant); đo lần thật nên chạy trên Arch.

**Status:** ready-for-agent

## Comments
