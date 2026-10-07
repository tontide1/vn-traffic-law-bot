# Báo cáo ticket 10 — Tracer NĐ 168: nguồn → provision sạch → chunk → BM25

Máy: **Ubuntu 24.04** (một văn bản, không chạy PDF theo AGENTS.md).
Repo: `/home/intern-pttai4/coding/traffic-law-chatbot`, base `ee4d970`, working tree sạch khi bắt đầu.
Không commit, không `git add`, không push — diff để anh review.

## Changes

| File | Nội dung |
|---|---|
| `docs/corpus/units.toml` (mới) | Registry tối thiểu, dữ liệu người duy trì: đơn vị `nd168` → nguồn `sources/168-2024-ND-CP.vbpl.html`, parser `vbpl_html`, số hiệu, loại (Nghị định), ban hành 2024-12-26, hiệu lực 2025-01-01, trạng thái, `index=true`, nhãn dùng cho header chunk |
| `src/.../corpus/registry.py` (mới) | Đọc registry bằng `tomllib` → `Unit`/`Document` (dataclass, đường dẫn nguồn tuyệt đối) |
| `src/.../corpus/build.py` (mới) | Dựng `provisions.jsonl` (13 trường, gồm `chapter/chapter_title/section/section_title` + mã Bản corpus `<ngày>@<commit12>`), nhật ký làm sạch, bản markdown xem; ghi `artifacts/corpus/` (đã `.gitignore`) |
| `src/.../corpus/embed_tokenizer.py` (mới) | Tokenizer thật của `AITeamVN/Vietnamese_Embedding` qua `tokenizers`: tải-có-kiểm-hash vào cache, `count_tokens` (tính cả `<s>`/`</s>`), assert truncation/padding off |
| `src/.../corpus/chunker.py` (mới) | Chunker ADR-0016: phân hoạch cây, header = nhãn + tiêu đề Điều + Lời dẫn các cha, `Khoản#tail`, trần 512/768/`max_len` 1024, `ChunkConfig` 7 tham số, `OversizedLeafError` cho lá quá cỡ |
| `src/.../corpus/invariants.py` (mới) | Bộ bất biến dùng lại được (ticket 12): thân = payload theo **định danh**, không mất chữ, Lời dẫn được mang, con số pháp lý, trần, footer, ID, header không bịa chữ |
| `src/.../retrieval/chunk_index.py` (mới) | Index BM25 trên chunk: `tokenize` pháp lý (ADR-0014) + `BM25` tự viết |
| `tests/test_registry.py`, `test_corpus_build.py`, `test_embed_tokenizer.py`, `test_chunker.py`, `test_chunk_invariants.py`, `test_chunk_search.py` (mới) | 31 test mới |
| `pyproject.toml`, `uv.lock` | Thêm dependency `tokenizers==0.23.2` (ghim như các dep khác) |
| `.scratch/p1-corpus/issues/10-...md` | Tick 9/9 ô + `## Comments` có bằng chứng |

## Assumptions / Blockers

- **Hồi quy PDF chưa chạy — chờ Arch.** Đã `--collect-only` cho 2 file test PDF: **26 test collected, 0 lỗi import** (không chạy parse PDF trên Ubuntu). Ticket 10 không đụng nhánh PDF.
- **File tokenizer 17.098.251 byte không commit** (đúng yêu cầu): hash + URL + cách tải nằm trong `embed_tokenizer.py`; cache `~/.cache/traffic-law-chatbot/…` (đổi bằng `TRAFFIC_LAW_EMBED_TOKENIZER`); lần chạy đầu cần mạng.
- **Tài liệu `tokenizers` đã tra bằng ctx7 trước khi viết code**: resolve `/huggingface/tokenizers` (1023 snippets, reputation High) → docs: `Tokenizer.from_file`, `encode(...).ids`, `encode_batch`, padding/truncation phải bật tay (mặc định off; file `tokenizer.json` có thể khai báo sẵn nên code assert lại).
- **Artifact ghi vào `artifacts/corpus/`** (đã bị `.gitignore`): ticket 11 mới chọn chỗ commit cho 16 văn bản HTML; bản markdown không commit theo đúng ticket.
- **Byte-identical chỉ trong cùng `(built_at, commit)`**: mã Bản corpus nằm trong mọi dòng JSONL (ADR-0009) nên hai lần dựng liên tiếp khớp; dựng sang ngày khác thì mã đổi → hash đổi (đúng chủ đích).
- Đề xuất thêm vào `MEMORY.md` (chưa sửa — ngoài phạm vi file ticket, anh tự thêm như ticket 09):
  1. "Bất biến chunk phải so theo **định danh provision**, không so chuỗi text: NĐ 168 có hai Điểm khác Điều nhưng text giống hệt (`Điều6.Khoản3.Điểmb` vs `Điều8.Khoản3.Điểmb`) — so chuỗi báo lỗi giả 70 ca."
  2. "Đếm token bằng tokenizer thật: Unigram của AITeamVN tách 'xe ô tô' thành nhiều mảnh và tính cả `<s>`/`</s>`; đoán theo từ/ký tự sai lệch lớn (trung vị chunk 168 = 178 token)."

## Validation

```
$ uv run --extra dev pytest tests/ -q --ignore=tests/test_pdf_only_units.py --ignore=tests/test_vbpl_pdf_parser.py
209 passed in 12.27s        # 31 test mới của ticket 10 + 178 test cũ
$ uv run --extra dev pytest tests/test_pdf_only_units.py tests/test_vbpl_pdf_parser.py --collect-only -q
26 tests collected in 0.67s # không chạy (Ubuntu), chỉ chứng minh không lỗi import/API
$ uv run --extra dev ruff check .
All checks passed!
$ git diff --check
(không có lỗi whitespace)
```

**Từng ô của ticket:**

1. *Registry đọc bằng `tomllib`, đối chiếu `candidates.md` (168 ✅) + file nguồn thật* — `tests/test_registry.py` (5 test): parse thẳng bằng `tomllib`, hàng `| 168/2024/NĐ-CP |` trong bảng "Đơn vị index v1" phải có ✅ và không ❌, mọi `source` khai báo phải tồn tại trong `docs/corpus/sources/`.
2. *`provisions.jsonl` dựng được và tái lập byte-identical* — `tests/test_corpus_build.py::test_two_builds_are_byte_identical` (ghi ra 2 thư mục, so bytes) + chạy thật 2 lần: `sha256sum -c` khớp cả 3 file (1340 dòng provisions, 427 KB markdown, 666 B log).
3. *Bản markdown sinh được từ `provisions.jsonl`* — `artifacts/corpus/168-2024-NĐ-CP.md` (1368 dòng), mỗi provision một mục có ID, thụt theo cây; test đếm 1296 mục có ID = số row có ID.
4. *Chunker lõi* — `tests/test_chunker.py` (9 test): Khoản 1 Điều 6 là chunk mức Khoản (422 token) và mức phạt 400.000–600.000 đồng nằm trong header; Điều 6 Khoản 3 (939 token) tách thành 8 chunk Điểm, mỗi chunk mang "3. Phạt tiền…"; header mọi chunk của Điều 6/Điều 7 chứa đúng tiêu đề Điều (xe ô tô vs xe mô tô); không chunk nào chứa tiêu đề Chương/Mục; Khoản 16 là chunk riêng và không lặp mức phạt của Khoản 1; Điều 55 (đủ ngắn) không bị tách.
5. *Bất biến trên 168* — `tests/test_chunk_invariants.py`: `violations(...) == []` trên **565 chunk**; 5 test "cổng phải cắn" (xóa thân → "mất chữ"/"thân thiếu", chèn thân chunk khác → "thân lạ", tắt `carry_lead_in` → "thiếu Lời dẫn", `n_tokens=2000` → "max_len", thêm dòng footer → "footer", header bịa → "header lạ"). Thống kê: token min 54 / trung vị 178 / p90 331 / max 499 → 0 chunk > 512, 0 > 768.
6. *Snapshot trên file thật* — Điều 6 Khoản 1, Điều 6 Khoản 16, Điều 55 (đủ ngắn) + chunk `168/2024/NĐ-CP:Điều3.Khoản4#tail` (đoạn kết của Khoản bị tách, mang Lời dẫn "4. Thủ tục thi hành biện pháp khắc phục hậu quả").
7. *Ba truy vấn BM25* — `tests/test_chunk_search.py::test_query_top5_has_correct_behaviour_and_penalty` (3 tham số hóa), mỗi ca khẳng định: top-5 có chunk đúng provision, chunk chứa **hành vi ở thân** và **mức phạt ở header** (đối chiếu nguồn):

| Truy vấn (cách nói trong văn bản) | Hạng | Điểm | Chunk | Hành vi + mức phạt |
|---|---|---|---|---|
| không chấp hành hiệu lệnh của đèn tín hiệu giao thông xe ô tô | 1/5 | 59,83 | `…:Điều6.Khoản9` (241t) | "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông" + "18.000.000 đồng" |
| nồng độ cồn xe mô tô | 1/5 | 32,11 | `…:Điều7.Khoản8` (155t) | "nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu" + "6.000.000 đồng" |
| không đội mũ bảo hiểm xe mô tô | 1/5 | 63,48 | `…:Điều7.Khoản2.Điểmh` (141t) | "Không đội “mũ bảo hiểm cho người đi mô tô, xe máy”" + "400.000 đồng" |

   Lưu ý đối chiếu nguồn: Điều 8 Khoản 7 (xe máy chuyên dùng) và Điều 7 Khoản 7 (xe mô tô) cũng có hành vi đèn tín hiệu nên xếp hạng 2 và 4 — đúng dự đoán ADR-0016 rằng chỉ tiêu đề Điều trong header mới phân biệt loại phương tiện.
8. *Tham số cấu hình* — `ChunkConfig(max_tokens, leaf_max_tokens, max_len, include_doc_label, include_article_title, carry_lead_in, include_chapter_in_text)` + test: trần 256 → nhiều chunk hơn; bật Chương/Mục → tiêu đề xuất hiện trong chữ; tắt nhãn → chữ không bắt đầu bằng nhãn; tắt `carry_lead_in` → chunk Điểm mất Lời dẫn (và bất biến bắt được).
9. *Nhẹ trên Ubuntu, pytest xanh, ruff sạch* — 209 passed trong 12,27 s; ruff `All checks passed`.

## Deviations — lệch so với ticket

1. **Truy vấn "vượt đèn đỏ"**: văn bản không dùng từ đó (dùng "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"), nên truy vấn phải theo cách nói trong nguồn mới trúng top-1. Mở rộng truy vấn/đồng nghĩa là việc P2, không xử lý ở ticket này.
2. **`carry_lead_in=False` là biến thể đã bị ADR-0016 loại** (chunk Điểm mất mức phạt ở Lời dẫn của Khoản). Giữ lại đúng vai trò trục ablation và có test chứng minh bất biến bắt được nó, nhưng **cổng "không mất chữ" chỉ chạy với cấu hình mặc định** — đã ghi rõ trong docstring.
3. **`OversizedLeafError` chưa kích hoạt trên dữ liệu thật**: 168 không có lá quá cỡ (Điểm lớn nhất < 512); ticket 12 mới gặp ở văn bản sửa đổi (184/236/13/72/105).
4. **Sửa giữa đường (có test)**: Khoản **không có Điểm** ban đầu để text ở header và thân rỗng (hợp lệ nhưng vô nghĩa cho BM25 và "thân/payload"); đã đổi thành: text của Khoản không có con nằm ở **thân** (payload), mirror sang `invariants.own_text_in_body`. Sau sửa: **0 chunk có thân rỗng**.
5. **Finding về text trùng lặp**: bất biến ban đầu so chuỗi nên báo 70 lỗi giả (Điều 6 K3.b vs Điều 8 K3.b giống hệt nhau); đã đổi sang so **đa tập theo định danh provision** (thân phải đúng bằng payload của cây con). Đây cũng là dữ liệu xác nhận quan sát "60 đoạn giống hệt nhau" trong ADR-0016.
6. **`provision_id` chưa nhân bản** (chưa có `annex_extracted`); **chưa có thống kê đầy đủ 19 đơn vị** (ticket 12/17) — đúng phạm vi ticket 10.
