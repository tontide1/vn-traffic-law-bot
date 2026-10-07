# Review trạng thái hiệu lực ở bước dựng index, ticket 18 (omp, QA chỉ-đọc, 2026-10-07)

Code: `chunk_index.py` commit 048ba74 (`apply_status`, `_payload_ids`, `_lines_to_cut`,
`_cut_lines`, `_ancestors`, `decide`), test `test_chunk_index.py`. Đã đọc ticket 16
(cách suy trạng thái), ticket 18 + vòng 2 (quy tắc đã chốt), ADR-0002 addendum,
ADR-0016, ADR-0013. Không sửa repo. Số liệu dưới đây chạy trên code đã commit
(lưu ý kernel `eval` giữ module cũ — đã `importlib.reload`, file đúng:
`/tmp/omp/status_chunks2.json`).

## 1. Review code (`decide` + cắt): đúng quy tắc đã chốt, 1 phát hiện nhẹ + 1 quan sát

Đối chiếu từng quy tắc chốt: (1) văn bản `index=false` → bỏ: đúng (`doc_indexed`);
(2) provision/tổ tiên `bi_bai_bo` → bỏ cả `~n`/`#tail` (cùng `provision_id`):
đúng (nhánh `STATUS_REPEALED in statuses` trước mọi xét payload);
(3) mọi payload bị bãi bỏ → bỏ: đúng (`judged` + `all repealed`), kèm phân biệt
tinh tế `root_is_payload` (text Điều/Khoản có con chỉ là Lời dẫn ở header, không
"cứu" chunk — đúng ADR-0016);
(4) cắt đúng dòng + raise khi thiếu + bỏ khi rỗng: đúng (`_lines_to_cut` khớp
nguyên dòng, `missing → ValueError`; `_cut_lines` gỡ đúng 1 lần/dòng, tỉa trắng
đầu/cuối). `decide` có memo theo `provision_id` (không phụ thuộc thứ tự chunk —
tất định); `via` khử trùng giữ thứ tự; `_ancestors` capped 50 — cây provision sâu
nhất 3 bậc nên cap không che vòng (vòng parent đã bị parser cấm từ trước).
`#n` (09/2025): ID đi qua `by_id` nguyên chuỗi nên không lẫn; 09/2025 không có
trạng thái nên không ảnh hưởng. `annex_extracted`: `provision_id` = cha nên thừa
hưởng đúng quyết định của cha (cha bị bãi bỏ → bảng theo — đúng ý đồ).

**Phát hiện [nhẹ, đúng-by-design nhưng đáng ghi]: `via` của chunk KHÔNG chứa liên
kết của provision bị bãi bỏ đã cắt** (dòng 251-258 chỉ hợp `status_via` của
`live_payload`). VD chunk 168-Đ32.K17: `repealed_payload` = 4 ID (238-Đ19.K17) nhưng
`via` = [] và `status` = `con_hieu_luc` (a/b/c còn sống, không bị sửa). Hậu quả:
UI/P2 biết "đã cắt 4 Điểm" nhưng không biết "ai cắt" để ghi chú "bị bãi bỏ bởi
Khoản 17 Điều 19 NĐ 238/2026" — phải tra `repealed_payload` + relations riêng.
Không sai quy tắc (quy tắc chỉ yêu cầu `via` cho `bi_sua_doi`), nhưng nếu UI cần
ghi chú nguồn bãi bỏ thì phải mở rộng.

**Quan sát (không phải lỗi): `_lines_to_cut` khớp theo dòng body đã join** — chunk
`~n`/`#tail` không chứa dòng đó thì `wanted ∩ body = ∅ → return []` (bỏ qua, không
raise). Đúng vì cùng `provision_id` nhưng thân khác nhau; raise chỉ khi khớp dở
dang (một phần dòng có, một phần không).

## 2. Kiểm độc lập trên trạng thái thật: XÁC NHẬN 28 / 8 / 2 (+ Điều 18 mất sạch)

Tự dựng: `extract_amendment_relations` + `infer_provision_status` (238→168,
236+184→151 hợp nhất bãi-bỏ-thắng, 105→65; known_docs + tập ID từ artifact).
Kết quả khớp tuyệt đối: 168: 4 `bi_bai_bo` (Đ32.K17 d/đ/e/g) + 175 `bi_sua_doi`;
151: 24 (11 từ 236 gồm Điều 18 + 8 con + Đ11.K7, Đ12.K3(+2 con), Đ17.K4, Đ25.K1/K3
(+3 con)/K6; 4 từ 184-Đ27 gồm Đ6.K3, Đ8(+2 con)) + 77 sửa đổi; 65: 0 bãi bỏ + 34
sửa đổi. Tổng bãi bỏ **28**. `apply_status` trên 692 chunk (565+101+26):
**8 chunk bị bỏ** (6 chunk Điều 18 của 151 + Đ11.K7 + Đ12.K3 — toàn bộ payload bãi
bỏ), **2 chunk bị cắt** (168-Đ32.K17 cắt 4 Điểm d/đ/e/g; 151-Điều17 cắt Khoản 4),
Điều 18 mất sạch khỏi index. `trimmed_lines` = 5 (4 + 1). Không chunk nào bị bỏ
oan (mọi chunk bị bỏ đều có toàn payload bãi bỏ — đã duyệt). `via` trỏ ID tồn tại
100% (0 dangling trên 684 chunk giữ). `bi_sua_doi` + `via` rỗng = 0 trên bản đúng
(bản sai trước reload có 45 — xem §4).

Duyệt leftover: 27/28 provision bãi bỏ không còn chữ trong index; 1 ca còn lại là
**trùng text thật** (§3), không phải sót cắt.

Đọc nguồn pháp lý 5 ca (chỉ thị + đích): (1) 238-Đ19.K17 "Bãi bỏ điểm d, đ, e, g
khoản 17 Điều 32" → 4 Điểm `bi_bai_bo` đúng; Điểm a/b/c sát nó (`bi_bai_bo`?
không — `con_hieu_luc`, đúng vì không bị nêu); (2) 236-Đ16.K4 bãi bỏ "khoản 7
Điều 11, khoản 3 Điều 12, khoản 4 Điều 17, Điều 18, khoản 1, 3 và 6 Điều 25" → 11
provision + con đúng; (3) 184-Đ27.K7.Đb "Bãi bỏ khoản 3 Điều 6 và Điều 8" → Đ6.K3
+ Đ8(+2 con) đúng; (4) 238-Đ19.K4 "Bổ sung cụm từ…dải dừng xe khẩn cấp" → Đ6.K7.Đc
`bi_sua_doi` đúng (không phải bãi bỏ); (5) 238-Đ19.K11 "Thay thế cụm từ…" (28 đích)
→ `bi_sua_doi` đúng loại. Không tra thuật ngữ nào thêm (động từ bãi bỏ/bổ sung/
thay thế rõ theo MEMORY dòng 34).

## 3. Phát hiện duy nhất đáng nêu [nhẹ]: trùng text che sót cắt (không phải lỗi cắt)

`151-Đ12.Khoản3.Điểmb` (bị bãi bỏ, text "Cơ sở dữ liệu về sức khỏe…Bộ Y tế…") còn
nguyên câu trong chunk `151-Đ12.Khoản9` — nhưng đó là text của **Đ12.K9.Đb còn hiệu
lực, trùng từng chữ** với điểm bị bãi bỏ. Code cắt theo `provision_id` nên không
đụng chunk K9 (đúng — K9 còn sống). Hệ quả: câu chữ của điểm đã bãi bỏ vẫn检索 được
qua chunk K9, nhưng với địa chỉ pháp lý đúng (K9.Đb) — không phải trích sai luật,
chỉ là trùng văn bản. Ghi nhận để P2/S1 biết, không yêu cầu sửa.

## 4. Cảnh báo phương pháp (quan trọng hơn mọi phát hiện trên)

Lần dựng đầu của tôi (quên reload, kernel giữ `chunk_index` cũ trước commit cắt)
cho kết quả SAI mà vẫn "khớp số chunk": cắt không xảy ra (D32K17 giữ nguyên 4 Điểm
bãi bỏ, D17 giữ Khoản 4), 45 chunk `bi_sua_doi` + `via` rỗng. Bài học: script QA
chạy lại logic repo trong kernel `eval` dài phải `importlib.reload` (hoặc tiến
trình mới) sau mỗi lần repo đổi — nếu không sẽ xác nhận số cũ cho code mới.
Đã dựng lại đúng và mọi số §2 là của bản đúng.

## 5. 5 ca biên chưa phủ (có provision thật)

1. **Cắt khớp nguyên dòng nhưng body chunker join bằng `\n` trong khi `rows` text
   có thể nhiều dòng**: `_lines_to_cut` cắt theo `node["text"].splitlines()` —
   provision nhiều dòng mà chunker đã gộp/normalize khác đi (VD Điểm dài bị
   `sentence_pieces` ở `~n`) thì khớp dở → raise đúng (thà lộ). Chưa có test
   provision bãi bỏ NHIỀU DÒNG trong chunk `~n` (hiện chỉ có test 1 dòng).
2. **Trùng text như §3 nhưng theo hướng ngược**: provision còn sống có text trùng
   provision bãi bỏ ở Điều khác — cắt theo ID nên an toàn; nhưng cổng "số thiếu"
   của ticket 12 kiểm theo chuỗi có thể báo giả. Chưa có test cặp trùng.
3. **`status_via` trỏ provision sửa đổi KHÔNG nằm trong corpus** (VD 236-Đ16.K5
   bãi bỏ khoản 3, 4 Điều 27 của 184/2025 — ngoài tập ID 151): `via` giữ ID lạ,
   P2/S1 phải chịu được via-dangling-ngoài-corpus (khác via-dangling-trong-corpus
   đã kiểm = 0). Chưa có test.
4. **Tổ tiên `bi_sua_doi` + con `bi_bai_bo`**: con bị cắt, cha giữ `bi_sua_doi` —
   đúng hiện tại (D17). Nhưng cháu của con bị bãi bỏ (nếu có) không có chunk riêng
   thì chữ nó nằm trong chunk con-bị-bỏ → mất theo đúng quy tắc 2. Chưa có test
   3 tầng (hiện Điều 18 của 151 là 2 tầng).
5. **`doc_indexed` OR-ghép khi dữ liệu hỗn hợp** (dòng 171-177): một văn bản có cả
   dòng `index=true` lẫn `false` thì coi như index — ghi chú code gọi là "lỗi người
   khai". Chưa có test báo động khi hỗn hợp (fail-loud thay vì OR thầm lặng).
