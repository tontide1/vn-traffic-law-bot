# 10: Tracer: NĐ 168 từ nguồn đến tìm kiếm BM25

**What to build:** Một lát cắt mỏng chạy **trọn đường ống trên một văn bản**: file nguồn NĐ 168/2024/NĐ-CP → provision sạch (ticket 09) → chunk → tìm kiếm BM25 trả chunk đúng. Mục đích: lộ lỗi đường ống sớm, trước khi nhân ra 16 văn bản. Gồm:

- **Registry tối thiểu** (TOML, do người duy trì) với một đơn vị (168); định dạng này sẽ được mở rộng ở ticket 11, nên giữ gọn nhưng đúng hướng (đơn vị → nguồn → số hiệu → loại → ngày → hiệu lực → cờ index).
- **`provisions.jsonl`** của 168 (có mã Bản corpus: ngày build + commit), cùng **bản markdown xem** sinh từ nó (mỗi provision một mục có ID; không commit).
- **Chunker lõi** theo ADR-0016: phân hoạch theo cây, mang Lời dẫn cha, header = nhãn ngắn của văn bản + tiêu đề Điều + Lời dẫn các cha (tiêu đề Chương/Mục là metadata), trần 512 token tính cả header (lá không tách được tới 768), `max_len` 1024, chunk `Khoản#tail` cho đoạn kết của Khoản. Đếm token bằng tokenizer thật của `AITeamVN/Vietnamese_Embedding` đọc bằng thư viện `tokenizers`; **tra tài liệu `tokenizers` bằng `ctx7` trước khi viết**; không commit file tokenizer (17 MB), chỉ ghi hash và cách tải, test dùng cache.
- **Tìm kiếm BM25** trên chunk bằng BM25 tự viết và tokenizer pháp lý hiện có (ADR-0014).
- **Bộ bất biến** chạy được trên 168.

Chưa gồm: Qdrant, PG, quan hệ, văn bản khác, đoạn lá sửa đổi quá cỡ (không có ở 168).

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0016, ADR-0017, ADR-0013, ADR-0014, `CONTEXT.md` (Lời dẫn, Chunk).

**Blocked by:** 09.

**Status:** ready-for-agent

- [ ] Registry tối thiểu đọc được bằng thư viện chuẩn (`tomllib`), có test đối chiếu với `docs/corpus/candidates.md` (168 phải là ✅) và với file nguồn thật
- [ ] `provisions.jsonl` của 168 dựng được và tái lập: hai lần dựng cho kết quả byte-identical
- [ ] Bản markdown sinh được từ `provisions.jsonl` (không commit)
- [ ] Chunker lõi: chunk Điểm mang Lời dẫn của Khoản (chunk `Điều6.Khoản1.Điểmb` hoặc cha của nó chứa "Phạt tiền từ 400.000 đồng đến 600.000 đồng" nhờ Lời dẫn mang theo), tiêu đề Điều trong header (Điều 6 xe ô tô phân biệt với Điều 7 xe mô tô), không còn tiêu đề Chương/Mục trong chữ để embed
- [ ] Bất biến chạy trên 168 và xanh: không mất chữ, không lặp phần thân; mọi con số pháp lý của provision (tiền, điểm trừ, thời hạn) có trong ít nhất một chunk của nó; không chunk nào vượt `max_len`; không chunk chứa footer; ID chunk duy nhất; `provision_id` luôn có trong `provisions.jsonl`
- [ ] Test snapshot trên file thật: `Điều6.Khoản1` (Lời dẫn mức phạt), `Điều6.Khoản16` (điểm trừ điểm chỉ là tham chiếu), một Điều đủ ngắn không bị tách
- [ ] Ít nhất ba truy vấn do agent chọn từ nội dung 168 (ví dụ đèn tín hiệu giao thông với xe ô tô, nồng độ cồn với xe mô tô, mũ bảo hiểm) trả về trong top 5 một chunk chứa đúng hành vi kèm mức phạt, đối chiếu với nguồn và ghi vào `## Comments` (chunk id, điểm, nội dung chunk)
- [ ] Trần, header và việc có Chương/Mục là tham số cấu hình (không hard-code), vì sẽ là trục ablation ở P2/P3
- [ ] Việc chạy nhẹ trên Ubuntu (một văn bản); `uv run --extra dev pytest` các test mới xanh, `ruff check` sạch

## Comments
