# 18: Index BM25 trên chunk, áp trạng thái hiệu lực

**What to build:** Dựng index BM25 từ chunk của **toàn corpus** và cho phép tìm kiếm, để chạy được dòng **B0** của bảng ablation (PLAN). Dùng BM25 tự viết thuần stdlib (ADR-0014) và tokenizer pháp lý hiện có (giữ nguyên số hiệu và địa chỉ pháp lý); bigram do engine sinh. Index chạy in-process (ADR-0005), không cần PG hay Qdrant.

Áp **trạng thái hiệu lực** ở bước dựng index (ADR-0002 addendum): provision **bị bãi bỏ** không index; provision bị sửa đổi hoặc thay thế vẫn index, kèm Quan hệ tới Provision sửa đổi và retrieval ưu tiên provision mới (ticket 16 sinh trạng thái). Chunk của văn bản `index=false` không vào index. Index là sản phẩm dựng được, không commit; thư mục index đi vào artifact dựng sẵn của ADR-0008.

Cân nhắc tải: kiểm thời gian dựng và dung lượng trên toàn corpus, ghi lại; nếu `BM25` hiện tại không đủ nhanh cho truy vấn (quét mọi chunk), chỉ ghi nhận và đề xuất, không tối ưu sớm ở ticket này.

**Đọc trước:** `.scratch/p1-corpus/spec.md`, ADR-0014, ADR-0002 (addendum), ADR-0016, `tests/test_bm25.py` và `tests/test_tokenizer.py` (tiền lệ).

**Blocked by:** 16, 17.

**Status:** done (08/10/2026; đóng theo HANDOFF §3, xem `## Comments`)

- [x] Dựng index từ chunk của đủ 19 đơn vị; số tài liệu trong index bằng số chunk của các đơn vị `index=true` trừ chunk thuộc provision bị bãi bỏ
- [x] Provision bị bãi bỏ **không** xuất hiện trong kết quả (test trên một cặp thật, ví dụ một điểm của 168 bị 238/2026 bãi bỏ); provision bị sửa đổi vẫn tìm thấy và kèm liên kết tới provision mới
- [x] Test xếp hạng trên fixture nhỏ theo tiền lệ `test_bm25`; truy vấn bằng số hiệu văn bản (ví dụ "168/2024/NĐ-CP") ưu tiên chunk của văn bản đó trong corpus nhiều văn bản. **Tra theo địa chỉ pháp lý không phải việc của BM25** (S1, ADR-0004): ở ticket 10 đã đo "Điều 6 Nghị định 168/2024/NĐ-CP" trả các chunk chỉ *tham chiếu* Điều 6 trong thân chứ không phải Điều 6; ghi lại thực đo, không đặt làm tiêu chí
- [ ] Truy vấn thử trên toàn corpus: ít nhất 10 câu hỏi do agent chọn (đa dạng văn bản, kể cả Luật VBHN và Thông tư PDF) trả về chunk đúng trong top 5, đối chiếu nguồn và ghi vào `## Comments`
- [x] Thời gian dựng index và dung lượng trên toàn corpus ghi vào `## Comments`; chạy đủ trên máy Arch vì cần chunk của 19 đơn vị
- [x] Hai lần dựng cho cùng thứ hạng với cùng truy vấn (tất định); `ruff check` sạch

## Comments

### Đồng bộ trạng thái (08/10/2026, Ubuntu)

Ticket đã xong theo HANDOFF §3 (kiến trúc sư kiểm độc lập trên Arch); dòng Status cũ `ready-for-agent` là lỗi thời nên đã đổi. Khi đồng bộ chỉ tích ô mà chính `## Comments` (hoặc tài liệu được dẫn) có bằng chứng; `ruff check .` sạch được kiểm lại ngày 08/10/2026 trên Ubuntu (mã nguồn = HEAD `5b75249`). Đã tích thêm: ô 1 (3.190 chunk vào index, 0 provision bãi bỏ lọt: HANDOFF §2, §3 và Comments ticket 19), ô 5 (dựng BM25 toàn corpus ≈ 5,6 s, RAM đỉnh 524 MB, đã gồm chunk hoá; Ubuntu 4 nhân, đo 08/10/2026, ADR-0008 addendum). Còn trống: ô 4 (≥10 câu trên toàn corpus kể cả PDF; mới có 14 câu trên 16 văn bản HTML ở "Truy vấn thử"). Các số bên dưới (1.512 chunk) là của 16 văn bản HTML ở thời điểm viết; số của Bản corpus chốt (3.190 chunk) nằm ở HANDOFF §2.

### Đã làm (phần chạy được trên Ubuntu, 16 văn bản HTML)

`retrieval/chunk_index.py`: `ChunkIndex.build(chunks, rows=...)` áp trạng thái hiệu lực ở
bước dựng index (ADR-0002 addendum, ADR-0016: **chunker không đọc trạng thái**). Giao diện
trạng thái của ticket 16 dùng ngay: `status` ∈ `con_hieu_luc` | `bi_bai_bo` | `bi_sua_doi`,
`status_via`, `status_inherited_from`; **thiếu `status` ⇒ còn hiệu lực** (corpus hiện chưa
có trạng thái nên vẫn dựng index được). Chunk giữ lại được gắn `status`, `via`,
`repealed_payload` để bước truy hồi ưu tiên provision mới và UI ghi chú.

Quy tắc (đề xuất của agent, chờ chủ dự án duyệt — xem mục cuối):

1. chunk của văn bản `index = false` không vào index;
2. provision hoặc **tổ tiên** `bi_bai_bo` ⇒ bỏ mọi chunk của provision đó, kể cả `~n` và
   `#tail` (chúng cùng `provision_id` nên thừa hưởng trạng thái);
3. nếu **mọi** provision đóng góp phần thân đều `bi_bai_bo` (Khoản mà tất cả Điểm con bị
   bãi bỏ, hoặc Điều sửa đổi mà mọi đoạn trích bị bãi bỏ) ⇒ bỏ chunk: text của Điều/Khoản
   có con là Lời dẫn ở header, không tính là nội dung còn sống;
4. còn lại thì index; nếu provision đó, một tổ tiên, hoặc một provision đóng góp thân là
   `bi_sua_doi` ⇒ `status = bi_sua_doi` + `via` (hợp `status_via` của mọi provision liên
   quan) + `repealed_payload` (các provision bị bãi bỏ vẫn nằm trong chunk).

Test `tests/test_chunk_index.py` (11 test): fixture nhỏ cho từng luật + **ca thật trên
corpus 16 văn bản** (đánh dấu `168/2024/NĐ-CP:Điều6.Khoản9` bị bãi bỏ → chunk đó và các
chunk con biến mất khỏi index, truy vấn "Không chấp hành hiệu lệnh của đèn tín hiệu giao
thông" không trả về nó; đánh dấu `bi_sua_doi` + `status_via = ["238/2026/NĐ-CP:Điều2"]` →
vẫn tìm thấy, chunk mang `status`/`via`); chunker không đọc trạng thái (cùng tập ID chunk
khi có/không có `status`); hai lần dựng cho cùng thứ hạng.

### Số đo trên 16 văn bản HTML

| Chỉ số | Giá trị |
|---|---|
| Chunk đem index | **1.512** (= số chunk của các văn bản `index = true`; 0 provision bị bãi bỏ vì ticket 16 chưa bàn giao trạng thái) |
| Thời gian dựng index | **1,23 s** (tokenize + BM25, in-process) |
| RAM đỉnh khi dựng | 46,9 MB |
| Dung lượng chunk (JSONL tương đương) | 3,23 MB (1,23 MB ký tự đem index) |
| Một truy vấn (quét toàn bộ chunk) | **~11 ms** — chưa cần tối ưu (ghi nhận, không tối ưu sớm) |
| Một đơn vị PDF (Luật VBHN, Thông tư) | **chưa đo** — chờ máy Arch (ticket 17) |

### Truy vấn thử (14 câu, top-5 ghi ở `/tmp/p1-18-report.md`; đối chiếu nguồn)

Đúng ngay top-1: mũ bảo hiểm xe mô tô (`Điều7.Khoản2.Điểmh`); nồng độ cồn xe ô tô
(`Điều6.Khoản11`); xe máy chuyên dùng quá tốc độ (`Điều8.Khoản6.Điểma`); hành vi đèn tín
hiệu (không nêu loại xe → `Điều8.Khoản7`, cùng hành vi ở 4 Điều); cấp/thu hồi chứng nhận
đăng ký xe (5/5 chunk của `41/VBHN-BCA`); cơ sở đào tạo lái xe (`94/2026:Điều19.Khoản3`);
xe đạp vi phạm (`Điều9.Khoản1`); xử phạt trong hoạt động đường bộ (5/5 chunk `336/2025`);
trừ điểm GPLX (`Điều34.Khoản7`, `Điều50.Khoản2`); kiểm định xe cơ giới (`Điều40.Khoản1`);
điều khoản chuyển tiếp (`41/VBHN-BCA:Điều39` + `238/2026:Điều21`).

Hạn chế ghi lại (không đặt làm tiêu chí): **"phục hồi điểm giấy phép lái xe"** trả về
`73/2024:Điều23.Khoản5` và các Khoản của `168/2024` (đều liên quan), còn thông tư chủ trì
`65/2024/TT-BCA` ở **hạng 8**; **"tuần tra, kiểm soát, xử lý vi phạm của Cảnh sát giao
thông"** trả `72/2024:Điều5.Khoản2` ở #1 và `73/2024/TT-BCA` ở #2–#5. Truy vấn bằng **số
hiệu văn bản** ("168/2024/NĐ-CP") ưu tiên đúng văn bản (test ghim ≥4/5 chunk thuộc 168).
Tra theo địa chỉ pháp lý vẫn **không** phải việc của BM25 (S1, ADR-0004) — giữ nguyên kết
luận của ticket 10.

### Chưa làm / chờ

- Chạy đủ **19 đơn vị** (12 văn bản PDF: Luật VBHN 49/55, VBHN BXD 58/65/74/27/29,
  47/2024, 36-BYT, 51/2024, 62/2026, 71/2025) — **chờ máy Arch** (ticket 17 dựng
  `provisions.jsonl` đủ 19 đơn vị rồi mới đo được thời gian/dung lượng toàn corpus).
- Trạng thái hiệu lực **thật** chưa có trong `provisions.jsonl` (ticket 16 đang tích hợp ở
  `build.py`); khi bàn giao, quét lại toàn bộ 1.512 chunk để đếm tổ hợp trạng thái thật
  (kể cả ca "Khoản có một số Điểm bị bãi bỏ") rồi ghi vào đây.
- Trạng thái ở **mức văn bản** (`documents.jsonl.status`) chưa áp vào index: hiện chỉ có
  cờ `index = false`; văn bản `repealed` mà `index = true` chưa tồn tại trong corpus v1.
- Ưu tiên provision mới khi `bi_sua_doi` mới là **metadata** (`status`, `via`); chưa
  re-rank — việc của P2 (tune trên dev set).

### Vòng 2 — quy tắc trạng thái đã chốt + cắt nguyên văn điều đã bãi bỏ

Chủ dự án duyệt quy tắc 3 ("bỏ chunk khi **mọi** provision đóng góp thân đều bị bãi bỏ")
và **không duyệt** quy tắc 4 cũ ("giữ chunk + `repealed_payload` khi chỉ một phần"), vì
giữ nguyên văn Điểm đã bãi bỏ trong BM25/embedding đúng là lỗi ADR-0002 addendum muốn
tránh. Quy tắc 4 mới: chunk giữ lại mà thân có provision `bi_bai_bo` thì **cắt đúng các
dòng của provision đó** khỏi `body`/`text` trước khi token hoá — khớp **nguyên dòng** theo
`rows` (không so chuỗi mờ, có đếm số lần), dòng cần cắt không tìm thấy ⇒ `raise`; cắt xong
mà thân rỗng thì bỏ chunk; `repealed_payload` giữ danh sách ID đã cắt làm metadata;
`stats` thêm `trimmed`, `trimmed_lines`, `dropped_empty_after_trim`. `status` của chunk
chỉ còn `bi_sua_doi` khi **bản thân/tổ tiên/provision còn sống trong thân** bị sửa đổi
(provision bị bãi bỏ đã bị cắt nên không còn làm chunk thành "bị sửa đổi"); `via` hợp cả
`status_via` của các provision còn sống trong thân.

Test trên **trạng thái thật** suy từ ticket 16 (`extract_amendment_relations` +
`infer_provision_status` trên 238→168 và 236/184→151): 168 có 4 provision bị bãi bỏ
(Điều 32 Khoản 17 Điểm d, đ, e, g) → chunk `168/2024/NĐ-CP:Điều32.Khoản17` giữ Điểm a, b,
c + Lời dẫn, cắt 4 Điểm kia (`repealed_payload` = 4 ID, `trimmed` = 1); truy vấn bằng
chính câu của Điểm e không trả chunk đó; 151 có 20 provision bị 236/2026 bãi bỏ (riêng
Điều 18 mất **toàn bộ**) → chunk `151/2024/NĐ-CP:Điều17` cắt Khoản 4 và truy vấn cụm chỉ
có ở Khoản 4 ("bảo đảm điều kiện về an ninh, trật tự đối với một số") không trả chunk này;
mọi chunk của Điều 18 không vào index (quy tắc 3, `dropped_repealed` = 6 cho 151);
168 có 175 provision `bi_sua_doi` → chunk giữ `status` + `via` (ví dụ
`168/2024/NĐ-CP:Điều41.Khoản5.Điểmb` với `via = ["238/2026/NĐ-CP:Điều12.Khoản3"]`).

**Số đo lại sau cả hai bản sửa** (chunker lá + cắt trạng thái): index 16 văn bản HTML vẫn
**1.512 chunk**; dựng index **0,81–0,92 s** (3 lần), RAM đỉnh 45,1 MB, chunk JSONL tương
đương **3,12 MB** (trước 3,23), một truy vấn **10,5–12,5 ms** (5 lần); chữ đem index
1,126 MB ký tự (trước 1,227 — bớt phần lặp của Khoản lá). Trên 168 có trạng thái thật:
565 chunk vào index, 1 chunk bị cắt, 0 chunk bỏ, 95 chunk `bi_sua_doi`.

Top-5 của 14 truy vấn thử không đổi ở top-1 sau hai bản sửa (mũ bảo hiểm →
`168:Điều7.Khoản2.Điểmh`; nồng độ cồn xe ô tô → `168:Điều6.Khoản11`; đèn tín hiệu (không
nêu loại xe) → `168:Điều8.Khoản7`; xe máy chuyên dùng quá tốc độ → `168:Điều8.Khoản6.Điểma`;
cấp/thu hồi chứng nhận đăng ký xe → 5/5 chunk `41/VBHN-BCA`; 336/2025 → 5/5 chunk của nó).

- **Review chéo độc lập của omp cho `apply_status` (08/10/2026, báo cáo `/tmp/omp/status-review.md`, không commit):** code đúng từng quy tắc đã chốt (văn bản `index=false` bỏ; provision hoặc tổ tiên `bi_bai_bo` bỏ cả `~n`/`#tail`; mọi payload bãi bỏ thì bỏ chunk; cắt đúng dòng, thiếu thì raise, thân rỗng thì bỏ; quyết định theo `provision_id` có memo nên tất định). Dựng trạng thái thật độc lập: 28 provision bãi bỏ, 8 chunk bỏ, 2 chunk cắt (168:Điều32.Khoản17 mất Điểm d, đ, e, g; 151:Điều17 mất Khoản 4), Điều 18 của 151 mất sạch, `via` 0 dangling trên 684 chunk giữ, không chunk nào bị bỏ oan; 5 ca đọc nguồn pháp lý đúng. Trùng khớp với phép đo của tôi. **Việc nhẹ chưa làm (đã ghi HANDOFF):** (1) `doc_indexed` đang OR-ghép khi một văn bản có cả dòng `index=true` lẫn `false`: nên `raise` thay vì im lặng; (2) `via` của chunk bị cắt không giữ liên kết bãi bỏ (có `repealed_payload` nhưng không có "ai bãi bỏ"): thêm khi UI P4 cần ghi chú nguồn bãi bỏ, chưa cần; (3) test còn thiếu: provision bãi bỏ NHIỀU DÒNG nằm trong chunk `~n`, trùng text giữa điểm bãi bỏ và điểm còn sống (151 Điều12.Khoản3.Điểmb trùng chữ Điểm Điều12.Khoản9.Điểmb: đúng, không phải sót), cây ba tầng. **Ghi nhận cho P2/S1:** văn bản trùng chữ giữa điểm đã bãi bỏ và điểm còn sống vẫn truy hồi được qua điểm còn sống, với địa chỉ pháp lý đúng.
