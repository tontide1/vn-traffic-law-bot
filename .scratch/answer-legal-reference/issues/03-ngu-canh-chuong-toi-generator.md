# 03: Ngữ cảnh Chương/Mục tới chỗ model đọc — hai tầng, cả hai đều **sau freeze**

**Status:** ready-for-human
**Type:** task (đổi artifact corpus/prompt + phải đo lại số; cần chủ dự án duyệt)
**Blocked by:** vé `01`, `02` (là bằng chứng cho nhu cầu) · **freeze feature 20/11/2026** (`PLAN.md:3`)
**Chạy trên:** tầng A: main tree + API (không GPU để nhúng lại) · tầng B: Arch + GPU (re-embed).
**Nguồn:** `docs/corpus/artifacts/chunks.jsonl` · `docs/adr/0016-…md` · `docs/adr/0033-…md` · `.scratch/p7-crossref-augment/spec.md` · vé `01`, `02`.

## Vấn đề

Chunk đã mang `chapter` + `chapter_title` nhưng **không chỗ nào** đưa hai trường đó tới model: `payload_of`
(`src/traffic_law_chatbot/retrieval/embed_index.py:127-141`) không ghi chúng vào Qdrant, `EvidenceChunk`
(`src/traffic_law_chatbot/retrieval/retriever.py:133-144`) không có trường, `build_payload`
(`src/traffic_law_chatbot/answer/generator.py:54-64`) chỉ gửi `text` + `dia_chi`. Hệ quả: câu như
*"Bãi bỏ Điều 13, 14, 15, 16 của Chương IV"* tới model mà không có "Chương IV **của văn bản nào**" ⇒ vé `01`.

Retrieval **không** phải chỗ hỏng: cả `[9]` (Điều 63 TT 71) lẫn `[3]` (Điều 14 TT 71) đều đã có trong Bằng chứng.

## Hai tầng, chọn một (hoặc cả hai, có thứ tự)

### Tầng A — mang `chapter_title` vào Bằng chứng model đọc (rẻ, không re-embed)

Phải sửa **4 chỗ trong một mạch**: `payload_of` (ghi `chapter`, `chapter_title`) → nạp lại payload Qdrant (không cần
vector mới; phải kiểm `startup_corpus_code_check` của vé `p3/10` có coi là lệch không) → `EvidenceChunk` + mapping ở
retriever → `build_payload`/`generator_prompt.md` (dạng trình bày, ví dụ đưa vào `dia_chi`:
`Điều 63 TT 71/2025/TT-BXD (Chương XI — sửa đổi TT 29/2024/TT-BGTVT)`).

- Không đụng chữ chunk ⇒ **số truy hồi RQ1/RQ2/RQ4 giữ nguyên**.
- Đổi `prompt_sha256` ⇒ **phải đo lại** số phía sinh: RQ3 (micro/macro), gold-100 answer metrics, faithfulness 100.
  Ước tính ≈ **$0,1** API (dựa trên lượt 07a: sinh $0,044 + chấm $0,028 cho 100 câu).
- Thời gian: một buổi (không GPU).

### Tầng B — `include_chapter_in_text` (đắt, đã từng bị bác bằng số)

Cờ **đã tồn tại**: `ChunkConfig.include_chapter_in_text` (`src/traffic_law_chatbot/corpus/chunker.py:82`, dùng ở
`:262`, mặc định `False`). Nhưng nó bị loại có chủ đích: tiêu đề Chương/Mục tốn **48 token mỗi Điều**, header-heavy
35 % → 17 % (`docs/adr/0016-…md:12`), và ADR-0016:49 giữ nó "làm một trục ablation".
`.scratch/p7-crossref-augment/spec.md:118-121` đã ghi *"đã kiểm, không đổi … **không** mở lượt re-index"*.

⇒ Mở lại tầng này là **lật một quyết định có số**, không phải chỉnh nhỏ: cần **addendum ADR-0016** (hoặc ADR mới), dựng
lại `chunks.jsonl`, re-embed Qdrant (**GPU**, một job nhúng tại một thời điểm — 6 GB VRAM), rồi đo lại **RQ1/RQ2/RQ4 +
RQ3 + faithfulness**.

## Vì sao phải sau freeze

`ADR-0033:43`: *"Không đổi tên cũ: A0–A3b giữ nguyên để mọi số đã công bố còn đối chiếu được."*
Hai tầng trên đều đổi thứ đã dùng để đo (tầng A: prompt; tầng B: chữ chunk). Làm trước 20/11 là biến mọi số trong
`docs/research/` thành "đo trên cấu hình cũ" mà không còn thời gian đo lại.

## Tiêu chí đạt

- [ ] Chọn tầng, ghi lý do bằng số (số token thêm, số metric phải đo lại, $ và giờ-GPU).
- [ ] Nếu tầng A: `prompt_sha256` mới được ghi vào trace; faithfulness + RQ3 + gold-100 đo lại, số cũ giữ nguyên có
      nhãn "trước thay đổi".
- [ ] Nếu tầng B: addendum ADR-0016 trước khi chạy; `config_hash` mới; mọi bảng RQ1/RQ2/RQ4 sinh lại từ cùng commit.
- [ ] Kiểm lại đúng hai ca của vé `01`, `02` + 1 ca đối chứng (không được làm xấu ca đang đúng).
- [ ] Ghi vào Comments: commit, `config_hash`, chi phí, và số trước/sau.

## Điều gì sẽ khiến đổi ý (tăng ưu tiên)

Một lượt quét **$0** trên 100 câu faithfulness: đếm câu trả lời có mệnh đề phụ thuộc "của văn bản nào" (bãi bỏ, sửa đổi,
dẫn chiếu chéo). Nếu **>1 ca** (hiện đã biết 2: `devset-v1-compound:16`, và `devset-v1:59` — **chưa kiểm**), thì tầng A
nên là việc đầu tiên sau freeze và đáng đo lại ngay.

## Comments
