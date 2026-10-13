# 16: Bước chuẩn hoá truy vấn

**What to build:** Nối bảng chuẩn hoá đã được chủ dự án duyệt (ticket 04) vào bộ truy hồi như bước đầu tiên của pipeline. Khi bật, bước **thêm cụm luật vào cuối câu** (giữ nguyên chữ gốc, không viết lại thành câu dài) cho **cả BM25 lẫn dense**, để người hỏi "vượt đèn đỏ", "phạt nguội", "cà vẹt", "GPLX", "xe máy" vẫn trúng chữ luật. Chỉ áp các dòng có trạng thái `đã duyệt`. **Mặc định tắt** (ADR-0019); S3b **không lọc theo nhãn loại phương tiện** rút từ cấu trúc (ADR-0004, addendum 08/10/2026).

Điểm cần đúng: "xe máy" ứng với xe mô tô và xe gắn máy nhưng **không** ứng với xe máy chuyên dùng, nên khi câu có cụm dài hơn "xe máy chuyên dùng" thì dòng "xe máy" không được áp tại vị trí đó (khớp theo cụm dài nhất trước).

Nếu trễ có thể **cắt** ticket này (thứ tự cắt: R3, rồi S3b, rồi S2): khi đó bỏ nó khỏi "Blocked by" của ticket 18 và ghi hàng S3b là "chưa đo".

**Đọc trước:** [spec](../spec.md) (mục Chuẩn hoá truy vấn), ADR-0004 (addendum), ADR-0019, `CONTEXT.md` (Chuẩn hoá truy vấn, Loại phương tiện), danh sách dòng đã duyệt từ ticket 04.

**Chạy trên:** Ubuntu cho code và phía BM25; Arch cho phía dense (nhúng truy vấn đã chuẩn hoá). Chỉ chạy test nhắm đích trên Ubuntu. **Điều kiện chạy đo hybrid:** chỉ chạy phép kiểm có dense sau khi ADR-0018, ADR-0019 và spec đã nằm trong một commit (mốc đăng ký trước, ADR-0019; xem ticket 18).

**Blocked by:** 04 (Bảng chuẩn hoá truy vấn có nguồn), 09 (Thêm dense và RRF).

**Status:** done (14/10/2026; opencode `w6:pE` làm, kiến trúc sư pi `w6:p3` kiểm chứng độc lập: 83 test dense-tắt xanh, bước `s3b` **đứng đầu** chuỗi của `b2s3b` (`("s3b","bm25","dense","rrf")`), **không** thuộc `STRUCTURAL_STEPS`, biến thể mặc định vẫn `b0`; bảng thật 11/11 dòng còn `đề xuất` nên bước là **no-op** hôm nay)

- [x] Mặc định tắt; cấu hình có tên bật S3b; câu không chứa cụm nào trong bảng được giữ **nguyên** (test). (`VARIANTS["b2s3b"] = ("s3b","bm25","dense","rrf")`; mặc định `b0` không có `s3b`; test câu không khớp cụm nào → kết quả y hệt trước.)
- [x] Khi bật, câu truy vấn gửi cho BM25 và cho dense là chữ gốc cộng các cụm luật nối cuối, mỗi cụm tối đa một lần; chữ gốc không bị sửa (test, ví dụ: câu có "vượt đèn đỏ" và "xe máy" sinh đúng cụm luật tương ứng). (`_step_s3b` sửa `state.query.parts` — hai bước nội dung đều đọc `parts` nên **cùng chuỗi** vào BM25 và dense; chữ gốc giữ nguyên, chỉ nối thêm; `raw` KHÔNG đổi để S1 vẫn đọc địa chỉ từ chữ người dùng.)
- [x] Dòng chưa `đã duyệt` không có hiệu lực (test); cụm "xe máy chuyên dùng" không kích hoạt dòng "xe máy" (test). (`load_query_normalization` chỉ lấy `status == "đã duyệt"` (hôm nay: rỗng ⇒ no-op, có test trên bảng thật); `_s3b_matches` khớp **cụm dài nhất trước**, bỏ ứng viên chồng lấn ⇒ "xe máy chuyên dùng" chiếm chỗ, dòng "xe máy" không áp tại đó.)
- [x] Vết ghi các dòng đã áp cho mỗi câu; bước chạy trước hybrid và áp cho từng Câu hỏi con. (`steps["s3b"]["applied"]` theo từng phần; `s3b` đứng đầu danh sách bước của biến thể.)
- [x] Test của bảng (từ ticket 04) vẫn xanh: mọi dòng có nguồn và cụm luật nằm nguyên văn trong Bản corpus. (`tests/test_query_normalization_table.py` **chỉ được thêm** 1 test — kiến trúc sư soát diff, không nới/sửa test cũ; cả tệp xanh.)
- [x] Kiểm nhanh trên dữ liệu thật (BM25 trên Ubuntu; dense trên Arch) với câu 0-hit tự soạn hoặc ở dev set; đọc output và ghi vào `## Comments` (tham khảo, không phải số đo ablation, ticket 18 đo chính thức). (Agent chạy BM25 trên Bản corpus chốt với 4 câu 0-hit tự soạn: bảng **thật** → 0 dòng áp, câu nguyên; bảng **tạm** `đã duyệt` (ở /tmp, không vào repo) → nối cụm và top-10 đổi ("phạt nguội" lên `168/2024/NĐ-CP:Điều4` và `Điều47.Khoản8.Điểmc`). Đây là kiểm tham khảo, không phải số đo ablation.)
- [x] `ruff check` sạch. (`All checks passed!` — kiến trúc sư chạy lại; 83 passed.)

## Comments

### Kết quả (opencode `w6:pE`, 14/10/2026, máy Arch/Omarchy)

> Không đổi `Status`, không tick ô. **Không sửa** `docs/corpus/query_normalization.toml`
> (cả 11 dòng vẫn `status = "đề xuất"`).

**7 ô**

1. ✅ Mặc định tắt: `b0`/`b2` không có bước `s3b`; biến thể có tên mới
   `b2s3b` = `("s3b","bm25","dense","rrf")` bật nó. Câu không chứa cụm nào trong
   bảng **giữ nguyên**: bảng thật chưa duyệt dòng nào nên `b2s3b` cho kết quả y hệt
   `b2` (`test_b2s3b_tren_bang_that_y_het_b2`,
   `test_s3b_mac_dinh_tat_va_bang_that_chua_duyet_dong_nao`,
   `test_s3b_co_ten_bat_va_dat_truoc_hybrid`).
2. ✅ Khi bật: câu gửi cho BM25 và dense là **chữ gốc + cụm luật nối cuối**, mỗi cụm
   tối đa một lần, chữ gốc không sửa
   (`test_s3b_them_cum_luat_giu_chu_goc_va_bo_qua_dong_de_xuat`,
   `test_s3b_moi_cum_toi_da_mot_lan_va_ap_cho_moi_cau_hoi_con`). Cùng chuỗi đi vào
   **cả hai nguồn**: `test_s3b_chay_truoc_hybrid_cung_chuoi_vao_bm25_va_dense` —
   dense nhận đúng chuỗi đã nối (bộ chấm giả ghi lại) và kết quả BM25 trùng với tra
   thẳng chuỗi đã nối.
3. ✅ Dòng chưa `đã duyệt` vô hiệu (bảng tạm có 1 dòng `đề xuất` "csgt" ⇒ không áp);
   "xe máy chuyên dùng" **không** kích hoạt dòng "xe máy"
   (`test_s3b_khop_cum_dai_nhat_truoc`).
4. ✅ Vết ghi dòng đã áp cho **mỗi câu**: `trace["steps"]["s3b"]["per_part"]` =
   `[{part, applied[{surface, legal}], normalized}, …]` + `approved_rows`; bước đặt
   **đầu** `config.steps` nên chạy trước hybrid và áp cho từng Câu hỏi con
   (`test_s3b_moi_cum_toi_da_mot_lan_va_ap_cho_moi_cau_hoi_con`).
5. ✅ Test bảng ticket 04 **giữ nguyên xanh, không sửa**; chỉ **thêm** 1 test
   (`test_bang_that_chua_duyet_dong_nao_nen_s3b_la_no_op`) khẳng định loader trả
   đúng các dòng `đã duyệt` và hôm nay danh sách đó rỗng.
6. ✅ Kiểm nhanh trên dữ liệu thật (BM25, Bản corpus `2026-10-08@bfc575b04422`) —
   số ở mục dưới; **tham khảo**, không phải số đo ablation (ticket 18).
7. ✅ `uv run ruff check src tests scripts` → **All checks passed!**

**Cách khớp cụm dài nhất trước** (`_s3b_matches`): mọi lần xuất hiện của mọi surface
**đã duyệt** (không phân biệt hoa thường) thành ứng viên `(độ dài, vị trí, chỉ số
dòng)`; sắp `-độ dài` trước rồi theo vị trí, và **bỏ mọi ứng viên chồng lấn** với
ứng viên đã nhận. Vì vậy tại vị trí "xe máy chuyên dùng", ứng viên dài hơn chiếm
chỗ và dòng "xe máy" không được áp tại đó; kết quả trả theo thứ tự xuất hiện đầu
tiên và mỗi dòng chỉ nối **một lần** cho mỗi câu. (Bảng thật hiện không có dòng
"xe máy chuyên dùng" — ghi chú của ticket 04 nói dòng đó do chủ dự án quyết; cơ chế
dài-nhất-trước đã sẵn sàng, test dùng bảng tạm có cả hai dòng.)

**Kiểm nhanh box 6** — 4 câu 0-hit tự soạn, BM25, `cap` mặc định:

| Câu | (a) bảng THẬT | (b) bảng TẠM (4 dòng `zero_hit` tạm đánh dấu `đã duyệt`) |
|---|---|---|
| vượt đèn đỏ bị phạt bao nhiêu tiền? | áp 0 dòng, câu nguyên | +"đèn tín hiệu giao thông"; top-10 đổi |
| phạt nguội là gì và xử lý thế nào? | áp 0 dòng, câu nguyên | +"thiết bị kỹ thuật nghiệp vụ"; top-5 lên `168/2024/NĐ-CP:Điều4` và `…:Điều47.Khoản8.Điểmc` |
| cà vẹt xe máy bị mất thì làm sao? | áp 0 dòng, câu nguyên | +"giấy chứng nhận đăng ký xe"; top-5 lên `41/VBHN-BCA…:Điều7.Khoản3`, `…Điều16` |
| bấm còi trong khu dân cư có bị phạt không? | áp 0 dòng, câu nguyên | +"sử dụng còi"; top-5 giữ `168/2024/NĐ-CP:Điều6.Khoản3.Điểmb` |

(a) chứng minh bảng thật là **no-op** hôm nay; (b) chứng minh cơ chế nối cụm có tác
dụng khi chủ dự án duyệt (bảng tạm ở `/tmp/opencode/p316-bang-tam.toml`, không nằm
trong repo). Harness: `--variant b2s3b` chạy được (in `cấu hình b2s3b: N=… hash=…`).

**Quyết định tự đưa**

- Bước **thay `state.query.parts`** bằng câu đã nối (không sửa `search`/`_step_bm25`/
  `_step_dense`, đúng ràng buộc "chỉ cộng thêm"): hai bước nguồn đọc
  `state.query.parts` nên cùng chuỗi đi vào BM25 và dense. `raw` (câu thô) **không
  đổi** để S1 vẫn đọc địa chỉ từ chữ người dùng. Hệ quả: rerank cũng thấy chuỗi đã
  nối (bước chạy sau, không được sửa) — chấp nhận, và đây chính là hàng S3b mà
  ticket 18 đo.
- Đọc bảng mỗi lần gọi (không cache) để duyệt dòng có hiệu lực ngay, không cần
  khởi động lại; bảng nhỏ (11 dòng) nên chi phí không đáng kể.
- Trường cấu hình mới `s3b_table` đặt **cuối** `VariantConfig` (rỗng = bảng thật) để
  test dùng bảng tạm mà không đụng repo; `s3b` **không** nằm trong `STRUCTURAL_STEPS`
  (không chiếm ô, không liên quan `promote_structural`).
- Thêm `b2s3b` vào chuỗi help `--variant` của harness (biến thể vẫn chạy được mà
  không cần sửa gì khác vì harness duyệt `VARIANTS`).
- Test `test_buoc_chua_dang_ky_thi_loi` phải đổi tên bước giả từ `s3b` sang
  `buoc-khong-ton-tai` (bước giả cũ đã trở thành bước thật) — sửa test cũ tối thiểu,
  không nới lỏng hợp đồng.

**Tệp sửa** (`git status --short`): `src/traffic_law_chatbot/retrieval/retriever.py`,
`tests/test_retriever.py`, `tests/test_query_normalization_table.py` (chỉ thêm test),
`scripts/eval_retrieval.py` (chuỗi help `--variant`). Không đụng
`docs/corpus/query_normalization.toml`, `docs/gold/**`,
`docs/corpus/artifacts/**`, `src/.../corpus/**`, `db/**`, `.scratch/**` khác,
`HANDOFF.md`, `MEMORY.md`, `docs/adr/**`. Không commit/push/git add; không thêm
dependency.

**Kiểm chứng**: `uv run --extra dev pytest tests/test_retriever.py
tests/test_query_normalization_table.py -q` → **83 passed** (test bảng ticket 04
không sửa); `uv run ruff check src tests scripts` → All checks passed. Không chạy
full suite; **không** đo hàng S3b (ticket 18).

**Chưa làm được**: chưa có dòng nào `đã duyệt` nên chưa đo được tác dụng thật (việc
của chủ dự án duyệt bảng + ticket 18 đo); phía dense chỉ kiểm bằng bộ chấm giả trong
test, chưa đo trên Qdrant thật (không cần ở ticket này).

