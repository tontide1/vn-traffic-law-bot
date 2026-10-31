---
status: accepted
date: 2026-10-14
---

# Cấu hình mặc định của sản phẩm là hybrid + S1 + S3a (không rerank); rerank là tuỳ chọn của profile `rerank`

Cấu hình mặc định của sản phẩm là biến thể có tên `b2s1s3a` (`bm25 → dense → rrf → s1 → s3a`), tức **hybrid + Tra theo địa chỉ + Hiệu lực**, **không rerank**. Rerank R1 (và R2) chỉ chạy khi bật **profile `rerank`** (`r1s3a`, `bm25 → dense → rrf → rerank → s1 → s3a`). Hai profile được khai báo tường minh trong `retrieval/retriever.py` (`PROFILES`, `DEFAULT_VARIANT = PROFILES["none_rerank"]`); việc chọn profile bằng cấu hình/bootstrap thuộc P4, ADR này chỉ chốt **cái gì là mặc định**.

Đây là **ngoại lệ có chủ đích** với ADR-0019, và chỉ áp cho *mặc định của sản phẩm*: R1 **qua** quy tắc chất lượng của ADR-0019 trên dev hợp nhất 127 câu (R@5 **+.1181** [+.0551, +.1811], p=.000 so `b2`; MRR +.0736, p=.004; đo lại 14/10/2026 sau khi sửa hai lỗi của bộ chấm — xem ticket P3-12), nhưng **p50 ~8,9 s/câu** khi pool 20 (HANDOFF §A) — quá chậm cho hỏi–đáp tương tác. Vì vậy ADR này bổ sung **độ trễ là cổng thứ tư** cho *mặc định của sản phẩm*, không phải cớ để xoá bước: số của R1 vẫn được báo cáo đầy đủ ở RQ2 và hàng R1 vẫn nằm trong bảng ablation, chỉ không phải cấu hình mặc định.

S1 bật theo mặc định dựa trên số dev (`b2s1` .6378 vs `b2` .2677 R@5); ticket P3-18 **vẫn phải xác nhận S1 qua quy tắc ADR-0019 trên tầng câu nêu địa chỉ**. Nếu S1 không qua, quyết định này được mở lại. S3a là bước vì **đúng đắn** (không trích provision đã bãi bỏ; ghi chú khi bị sửa đổi hoặc chưa có hiệu lực) nên xét bằng **test tất định** (ticket P3-14), không theo Recall — đúng ADR-0019.

Sau khi xong MVP, chủ dự án sẽ đánh giá thêm các phương pháp (fine-tune reranker R3, trần chunk, chuẩn hoá truy vấn…), tìm phiên bản tối ưu rồi mới đổi mặc định; ADR này không chốt mặc định vĩnh viễn.

## Considered Options

- **Bật R1 làm mặc định vì đã qua ADR-0019**: bị loại vì ~8,9 s/câu biến hỏi–đáp thành thao tác hàng loạt; chất lượng tăng không bù được việc người dùng không chờ được. Số chất lượng vẫn được giữ nguyên trong báo cáo, nên không mất thông tin.
- **Bỏ R1 khỏi sản phẩm và RQ2**: bị loại vì R1 là một phần của RQ2 (rerank có ích hay không) — cần đo và báo cáo, chỉ không đặt làm mặc định.
- **Chờ ticket P3-18 xong rồi mới chốt mặc định**: bị loại vì P4 (tầng trả lời) cần một mặc định để gọi, và pha B của ticket 18 bị treo; chốt trước, kèm điều kiện xác nhận lại số của S1.
- **Mặc định `b2s1` (không S3a)**: bị loại vì S3a không phải bước tăng chất lượng mà là bước tránh dẫn người dùng tới quy định đã bãi bỏ/hết hiệu lực — không bật là chấp nhận trả lời sai về hiệu lực.

## Consequences

- `DEFAULT_VARIANT` đổi từ `b0` (đơn vị đo baseline) sang `b2s1s3a`; mọi chỗ gọi `search(query)` không truyền cấu hình đều **cần dense** và **hạ cấp** khi thiếu Qdrant/extra (chế độ hạn chế, ticket P3-11). Test nào có hợp đồng là BM25 thì phải truyền tường minh `VARIANTS["b0"]`, nếu không là mượn hành vi của mặc định.
- Hợp đồng "cấu hình mặc định" do **một** test sở hữu (`tests/test_retriever.py`, test `test_cau_hinh_mac_dinh_chi_bat_buoc_da_dang_ky`): mặc định = `b2s1s3a`, không có `rerank`/`s2`/`s3b`, và `PROFILES["rerank"]` có `rerank` = `r1`.
- Hàng S3b của bảng ablation vẫn chỉ đo được sau khi chủ dự án duyệt dòng bảng chuẩn hoá (ADR-0004 addendum) — ADR này không duyệt giúp.
- Bảng ablation đăng ký trước (`docs/p3-ablation-registration.md`) giữ nguyên số và thứ tự cắt (R3 → S3b → S2); ADR-0020 chỉ chốt **cấu hình mặc định**, không đổi quy tắc nào của ADR-0019.

## Amendment 30/10/2026 — đổi tên hai profile

Đổi nhãn profile, **không** đổi biến thể, số đo hay quyết định nào ở trên: `mac_dinh` → `none_rerank`, `gpu` →
`rerank`. Lý do: tên cũ gợi ý hai profile khác nhau về thiết bị, trong khi **cả hai** đều chạy dense trên GPU — khác
nhau đúng bước `rerank` (R1). Giá trị env `RETRIEVAL_PROFILE` cũ không còn hợp lệ ⇒ `ValueError` lúc khởi động (đúng
hành vi "profile lạ không im lặng rơi về mặc định", ticket P4-05); `.env` hiện tại không đặt biến này nên không phải sửa.
Tên tệp ADR giữ nguyên để không gãy liên kết.
