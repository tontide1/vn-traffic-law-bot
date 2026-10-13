# 17: Câu hỏi con và hạn mức trong Bằng chứng

**What to build:** Câu hỏi ghép (phạt tiền kèm trừ điểm, hai hành vi) hiện bị một vế lấn mất chỗ của vế kia. Bộ truy hồi nhận **1..n phần** (Câu hỏi con); mỗi phần chạy hybrid (và rerank nếu có) **riêng**; bước gộp lấy theo **hạn mức mỗi phần** và khử trùng theo chunk trong cùng N; các bước cấu trúc (S1, S3a, S2) áp trên danh sách đã gộp. Một phần chính là pipeline đơn nên số đo cũ giữ nguyên. Hạn mức khởi đầu chia đều N cho các phần, ô một phần không dùng hết được phần khác dùng (luôn đủ N); giá trị tune trên dev set ở ticket 18 (giả định khởi đầu, ghi lại nếu đổi).

Harness phải truyền được các phần: dòng dev set có thể mang danh sách câu thành phần (ticket 05 sinh chúng) và harness đưa chúng làm Câu hỏi con thay cho analyzer (chủ đề 2, chưa có). Câu ghép chưa tách (một phần) là baseline.

**Đọc trước:** [spec](../spec.md) (mục Câu hỏi con; user story 6), ADR-0004 (hạn mức Câu hỏi con), ADR-0018, `CONTEXT.md` (Câu hỏi con).

**Chạy trên:** Ubuntu (fixture, dense tắt); chỉ chạy test nhắm đích. Số đo trên tầng câu ghép do ticket 18 làm trên Arch.

**Blocked by:** 13 (Tra theo địa chỉ mức chunk và phân bổ ô).

**Status:** done (14/10/2026; agent `w6:p5` làm ở cây chính, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: 67 test dense-tắt xanh, `integration` parity b2/b2s1 **pass** (⇒ hành vi một phần không đổi), b0 trên dev hợp nhất giữ nguyên tuyệt đối `.3150/.4173/.2142/.2621`, ruff sạch)

- [x] Truy vấn nhận 1..n phần; mỗi phần chạy pipeline riêng; hạn mức mỗi phần nằm trong cấu hình. (`VariantConfig.part_quota` (cuối dataclass, để merge sạch với ticket 14/15), `0` ⇒ chia đều N = `ceil(budget/số phần)`; `_merge_by_quota` gộp weighted round-robin theo hạn mức + khử trùng + spillover.)
- [x] Một phần cho kết quả **y hệt** truy vấn đơn (test so Bằng chứng từng chunk và hạng). (`test_mot_phan_y_het_truy_van_don_tung_chunk_va_hang` cho b0 và b2s1; kiến trúc sư xác nhận thêm bằng test `integration` parity b2/b2s1 → **1 passed**, tức hành vi một phần không đổi.)
- [x] Khử trùng theo chunk trong cùng N; ô một phần không dùng hết được phần khác dùng; Bằng chứng vẫn đúng N khi còn ứng viên. (`test_hai_phan_chia_deu_N_va_ve_yeu_khong_bi_lan`: `len(chunks) == BUDGET`; vế yếu giữ 3 chunk VBHN khi tách hai phần, gộp một câu chỉ còn 1 ⇒ có spillover.)
- [x] Test fixture (mở rộng fixture dùng chung): hai phần có gold ở hai văn bản khác nhau, mỗi phần có ít nhất số chunk bằng hạn mức khi đủ ứng viên; so với gộp thành một câu thì có ca một vế lấn vế kia (ghi lại ca chứng minh). (**Không thêm dòng fixture — quyết định có lý do:** fixture hiện có đã đủ hai văn bản cho hai vế (`168/2024/NĐ-CP` vs `58/VBHN-BXD@2026-07-02`), mỗi vế đủ chunk theo hạn mức; thêm dòng sẽ **đổi IDF** của BM25 làm dịch chuyển số của mọi test khác, trong khi ticket 14/15 đang mở rộng cùng fixture ở worktree khác. Ca chứng minh đã ghi: vế yếu **3** chunk khi tách hai phần vs **1** khi gộp một câu.)
- [x] Các bước cấu trúc áp trên danh sách đã gộp, vẫn tuân trần ⌊N/2⌋ và ưu tiên S1 > S3a > S2 (test kết hợp S1 và hai phần). (Test S1 + hai phần: Điều 20 mang nhãn `s1` lên đầu, tổng cấu trúc ≤ ⌊N/2⌋, cả hai văn bản vẫn có mặt; `promote_structural` không bị sửa.)
- [x] Harness đọc danh sách câu thành phần của một dòng dev set và truyền làm Câu hỏi con; câu không có danh sách chạy như một phần (test với tệp nhỏ tự dựng; không phụ thuộc tệp của ticket 05). (`_parts_by_qid` đọc khoá `parts` trực tiếp từ jsonl của `--gold` vì `GoldQuestion` không mang `parts`; test dùng tệp compound-mini 2 dòng + spy `Retriever.search`; không đọc tệp của ticket 05.)
- [x] `ruff check` sạch. (`All checks passed!` — kiến trúc sư chạy lại.)

## Comments

### Kết quả (w6:p5, Arch/Omarchy, cây chính HEAD `aab507d`)

- Mỗi phần chạy pipeline riêng: `_step_bm25`/`_step_dense` search từng phần rồi
  gộp `_merge_by_quota`; `_step_rrf` fuse RRF **riêng từng phần** rồi gộp quota;
  `_step_rerank` chấm từng phần với câu của phần đó (qua `_group_by_part`) rồi
  gộp quota. Hạn mức `part_quota` ở **cuối** `VariantConfig`, `0` = chia đều N
  (`ceil(budget / số phần)`); không sửa `promote_structural`, không đổi thứ tự bước.
- Cách gộp: weighted round-robin (mỗi lượt lấy tới `quota` chunk/phần theo hạng,
  chunk trùng không tốn ô, phần hết trước thì phần khác lấp tiếp) + khử trùng
  `chunk_id` toàn cục; `search` cắt N như cũ nên luôn đủ N khi còn ứng viên.
  Một phần ⇒ y hệt truy vấn đơn (round-robin 1 phần = quota-merge 1 phần; đã đối
  chiếu old/new bằng stash trên fixture: b0 + b2s1 giống từng chunk/hạng).
- Harness: `_parts_by_qid(gold)` đọc khoá `parts` từ tệp gold jsonl (đa tệp gắn
  tiền tố stem như `load_gold`), `_query_of` dựng `Query(parts, raw=question)`;
  dòng không có danh sách chạy một phần. Không sửa `eval.py`, không đụng
  `docs/gold`, không phụ thuộc tệp ticket 05.
- Số thật trên Bản corpus chốt: b0 dev hợp nhất 127 câu giữ nguyên tuyệt đối
  (.3150/.4173/.2142/.2621 so với P3-09) — không có `parts` nên mọi dòng một phần.

### Kiểm chứng

- `pytest tests/test_retriever.py tests/test_eval_retrieval.py -q -k "not
  integration"` → **67 passed** (thêm 5 test: 1-phần-y-hệt b0+b2s1, quota 5-5 +
  ca lấn VBHN 3-vs-1, spillover/dedupe, S1+2phần, harness parts).
- `ruff check src tests scripts` → **All checks passed!**
- Test cũ `test_mot_phan_…_phu_ca_hai_ve` nới từ "vế yếu trong 2 đầu" thành "vế yếu
  có mặt trong N" (contract round-robin 1-1 đổi thành quota 5-5 theo ticket).

### Quyết định tự đưa (lý do)

1. **Không thêm dòng fixture**: fixture hiện có đã thỏa cả hai điều kiện ô 4
   (168: 13 chunk, 35: 5 chunk ≥ quota 5; hai văn bản khác nhau; ca lấn chứng minh
   được). Thêm dòng đổi IDF → rủi ro vỡ test của 2 agent song song (14/15).
2. Quota mặc định chia đều N (`part_quota = 0` → auto), không đổi giá trị khởi đầu;
   tune ở ticket 18.
3. Rerank mỗi phần chấm tới `rerank_pool` (giữ nguyên ý nghĩa pool, nhân theo phần)
   thay vì chia pool — đơn giản, ticket 18 tune hiệu năng sau.
4. RRF fuse per-part thay vì fuse bảng gộp: đúng chữ "mỗi phần chạy hybrid riêng";
   một phần cho kết quả y hệt (đã đối chiếu).

### Chưa làm

- Số đo tầng câu ghép do ticket 18 làm trên Arch (ngoài phạm vi: chỉ fixture + harness).
- Ô checkbox và `Status:` giữ nguyên cho kiến trúc sư duyệt. Không commit/push.
