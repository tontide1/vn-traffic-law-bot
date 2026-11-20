---
status: accepted
date: 2026-10-14
---

# Cấu hình mặc định của sản phẩm là hybrid + S1 + S3a (không rerank); rerank là tuỳ chọn của profile `rerank`

Cấu hình mặc định của sản phẩm là biến thể có tên `b2s1s3a` (`bm25 → dense → rrf → s1 → s3a`), tức **hybrid + Tra theo địa chỉ + Hiệu lực**, **không rerank**. Rerank R1 (và R2) chỉ chạy khi bật **profile `rerank`** (`r1s3a`, `bm25 → dense → rrf → rerank → s1 → s3a`). Hai profile được khai báo tường minh trong `retrieval/retriever.py` (`PROFILES`, `DEFAULT_VARIANT = PROFILES["none_rerank"]`); việc chọn profile bằng cấu hình/bootstrap thuộc P4, ADR này chỉ chốt **cái gì là mặc định**.

Đây là **ngoại lệ có chủ đích** với ADR-0019, và chỉ áp cho *mặc định của sản phẩm*: R1 **qua** quy tắc chất lượng của ADR-0019 trên dev hợp nhất 127 câu (R@5 **+.1181** [+.0551, +.1811], p=.000 so `b2`; MRR +.0736, p=.004; đo lại 14/10/2026 sau khi sửa hai lỗi của bộ chấm — xem ticket P3-12), nhưng **p50 ~8,9 s/câu** khi pool 20 (HANDOFF §A) — quá chậm cho hỏi–đáp tương tác. Vì vậy ADR này bổ sung **độ trễ là cổng thứ tư** cho *mặc định của sản phẩm*, không phải cớ để xoá bước: số của R1 vẫn được báo cáo đầy đủ ở RQ2 và hàng R1 vẫn nằm trong bảng ablation, chỉ không phải cấu hình mặc định.

S1 bật theo mặc định dựa trên số dev (`b2s1` **.6373** vs `b2` **.3725** R@5 — `artifacts/p3-ablation/norerank-b2s1.json`
 và `norerank-b2.json`; đính chính 19/11/2026: bản cũ ghi .6378/.2677 là số trước khi sửa bộ chấm); ticket P3-18 **vẫn phải xác nhận S1 qua quy tắc ADR-0019 trên tầng câu nêu địa chỉ**. Nếu S1 không qua, quyết định này được mở lại. S3a là bước vì **đúng đắn** (không trích provision đã bãi bỏ; ghi chú khi bị sửa đổi hoặc chưa có hiệu lực) nên xét bằng **test tất định** (ticket P3-14), không theo Recall — đúng ADR-0019.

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
- Bảng ablation đăng ký trước (`docs/note/p3-ablation-registration.md`) giữ nguyên số và thứ tự cắt (R3 → S3b → S2); ADR-0020 chỉ chốt **cấu hình mặc định**, không đổi quy tắc nào của ADR-0019.

## Amendment 30/10/2026 — đổi tên hai profile

Đổi nhãn profile, **không** đổi biến thể, số đo hay quyết định nào ở trên: `mac_dinh` → `none_rerank`, `gpu` →
`rerank`. Lý do: tên cũ gợi ý hai profile khác nhau về thiết bị, trong khi **cả hai** đều chạy dense trên GPU — khác
nhau đúng bước `rerank` (R1). Giá trị env `RETRIEVAL_PROFILE` cũ không còn hợp lệ ⇒ `ValueError` lúc khởi động (đúng
hành vi "profile lạ không im lặng rơi về mặc định", ticket P4-05); `.env` hiện tại không đặt biến này nên không phải sửa.
Tên tệp ADR giữ nguyên để không gãy liên kết.

## Addendum 01/11/2026: giá của S3a đã đo được — giữ mặc định, tách "ghi chú" khỏi "đổi thứ tự" để sau v1

ADR này miễn S3a khỏi cổng Recall của ADR-0019 vì nó là bước **đúng đắn** (không trích provision đã bãi
bỏ/hết hiệu lực), không phải bước tăng chất lượng. Điều chưa từng được ghi là **cái giá**. Nay đo được, hai
lần độc lập, cùng Bản corpus `2026-10-08@bfc575b04422` và cùng luật trúng (ADR-0013):

| so sánh | tầng | ΔR@5 | ΔR@10 | ΔMRR |
|---|---|---|---|---|
| `b2s1s3a` − `b2s1`, dev 255 câu | toàn bộ | −0.0627 [−0.0980,−0.0333] p=0.000 | −0.0020 p=0.805 | −0.1978 [−0.2362,−0.1601] p=0.000 |
| `b2s1s3a` − `b2s1`, gold 95 câu | toàn bộ | −0.0649 [−0.1263,−0.0088] p=0.027 | −0.0053 p=0.737 | −0.2790 [−0.3554,−0.2074] p=0.000 |
| `b2s1s3a` − `b2s1`, gold | `S1/*` (12 câu nêu địa chỉ) | +0.0000 p=1.000 | +0.0000 | −0.4750 [−0.6639,−0.2750] p=0.000 |

Đọc: S3a **không làm mất độ phủ** (R@10 gần như không đổi; trên tầng địa chỉ R@5 và R@10 vẫn 1,0), nhưng
**đảo thứ hạng** — nó đẩy provision mới lên trước, đúng thứ tự mà S1 vừa xếp đúng. Ngân sách bằng chứng của
sản phẩm là N=10 chunk (ADR-0018) và R@10 không đổi, nên tác động thực tế nhỏ hơn con số R@5; nhưng thứ tự
trong 10 chunk là thứ generator đọc.

Quyết định: **giữ `b2s1s3a`**. Trước freeze không đổi được vì cấu hình này đã sinh Bằng chứng cho lượt gold
của RQ3 (mã băm `0f505b39d692ef31`): đổi thì số người dùng thấy lệch số trong báo cáo (ADR-0022), mà
ADR-0009 không cho chạy lại gold và ngân sách cũng không có. Nghi phạm chính là phần **"ưu tiên provision
mới"**, không phải phần **ghi chú hiệu lực** — tách hai phần, giữ ghi chú, bỏ đảo thứ tự, rồi đo lại ⇒ ghi
vào "Để sau v1" của `PLAN.md`; P6 chỉ đo, không đổi feature.

## Addendum 08/11/2026 — mặc định đổi sang Jev

ADR-0030 thay **cấu hình mặc định của sản phẩm**: profile `jev` (`rjs3a` = `b2s1s3a` + bước xếp lại bằng Jev,
`bm25 → dense → rrf → rerank(Jev) → s1 → s3a`), đo 08/11/2026 trên gold 95 câu: R@10 0,8825 so 0,8000 và
MRR 0,4630 so 0,3797 (p=0,000). Những gì ADR này chốt về `b2s1s3a` **vẫn đúng** và biến thể đó vẫn giữ nguyên
để tái lập số đã công bố — chỉ khác: nó không còn là mặc định. Lý do và hệ quả: `docs/adr/0030-…md`.

## Addendum 13/11/2026 — vé 17 đóng theo chuẩn "gold trong top-10 + trích đúng"; đổi thứ tự chèn hoãn có đăng ký

Ô cuối vé `p4/17` từng được đánh giá bằng một câu gõ tay ngày 29/10 trên `b2s1s3a` (kết quả: hạng 3, không có artifact).
Đo lại từ artifact trên biến thể **đang ship** `rjs3a` (ADR-0030) và trên `b2s1s3a`, 12 câu tầng `S1/*` của gold 95:

| biến thể | hạng của gold | MRR = 1,0 | R@10 | MRR |
|---|---|---:|---:|---:|
| `b2s1` | 1×12 | 12/12 | 1,0000 | 1,0000 |
| `b2s1s3a` | 1,1,1,1,2,3,3,3,5,5,5,5 | 4/12 | 1,0000 | 0,5250 |
| `rjs3a` (ship) | y hệt `b2s1s3a` | 4/12 | 1,0000 | 0,5250 |

`rerank` chạy **trước** `s1` (`retriever.py:1466`) nên Jev không chạm khối cấu trúc ⇒ hai biến thể trùng khít trên tầng
địa chỉ. Vì R@10 = 1,0000 và không đổi, chuẩn đạt của vé là **gold provision nằm trong 10 chunk + câu trả lời trích
đúng**; điều kiện "bằng chứng **đầu**" bỏ khỏi định nghĩa xong của vé đó. 8/12 câu không ở hạng 1 — 7 ca do chèn đầu
(`retriever.py:280-283`), 1 ca `bi_bai_bo` là chủ ý của S3a — tức đây là **cái giá của S3a** đã ghi ở addendum 01/11,
không phải lỗi mới.

Quyết định của addendum 01/11 (**giữ `b2s1s3a`, hoãn "bỏ đảo thứ tự" tới sau v1**) **không đổi**. Phần thi công nay có
vé `.scratch/p3-retrieval-seam/issues/19-structural-insert-order.md`, kèm ba yêu cầu: field `structural_insert` ⇒
`config_hash` mới (không sửa lặng lẽ trong code), `code_rev` trong artifact để hash quy được về code, và test đỏ trước ở
biên retriever (hiện `tests/test_retriever.py:1176-1178` chỉ khẳng định ngân sách, trần và tập nhãn, **không** khẳng định thứ tự).
