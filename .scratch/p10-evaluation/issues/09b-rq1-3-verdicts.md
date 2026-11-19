# 09b: Chốt phán quyết ba bảng RQ1/RQ2/RQ3 (HITL)

**Status:** done (19/11/2026 — chủ dự án ký `APPROVAL-2026-11-16.md`)
**Blocked by:** 09a
**Chạy trên:** không cần máy mạnh.

**What to build:** điền cột phán quyết cho ba bảng nháp của 09a theo luật đọc số đã đăng ký, và viết kết luận ngắn cho từng RQ (một đoạn cho
mỗi RQ, nêu rõ cái gì đã đo, cái gì không tách được, cái gì không đo được).

**Tiêu chí:**

- [x] Mỗi bảng có phán quyết đúng ba giá trị đã đăng ký; cặp trong nhiễu ghi `hoà — quyết định bởi trục khác` + nêu trục đã dùng.
- [x] Không tuyên bố Jev "hơn về chất lượng" ở cặp trong nhiễu; nêu rõ cặp R2 đã có p=0,002 là hậu định.
- [x] Ba đoạn kết luận RQ1/RQ2/RQ3, mỗi đoạn ≤ 8 dòng, dùng thuật ngữ `CONTEXT.md`.
- [x] Tác giả duyệt + ghi ngày — 19/11/2026, chữ ký trong `.scratch/APPROVAL-2026-11-16.md`.

## Comments

### 19/11/2026 — đóng vé

Cột `phán quyết` của `docs/research/bang-quyet-dinh-rq.md` đã điền đủ 16 ô theo ba giá trị đăng ký (ADR-0032 mục 2), và §4b
viết ba đoạn kết luận RQ1/RQ2/RQ3 (mỗi đoạn ≤ 8 dòng). Tệp đổi trạng thái từ **NHÁP** sang **ĐÃ CHỐT 19/11/2026**.

- Mọi cặp RQ1–RQ3 **không** thuộc họ Holm nào đã đăng ký ⇒ mỗi ô mang nhãn `so sánh hậu định` + p **thô** (A11.1), không
  phải phán quyết đăng ký trước.
- `b1` (dense thuần), `b2r1` (R1), `rc35`, `b2s1s3a` mang `hoà — quyết định bởi trục khác` kèm trục đã dùng (thứ tự
  độ trễ → tiền → rủi ro vận hành → năng lực riêng), không viết "A bằng B".
- Không tuyên bố Jev hơn R1 về chất lượng: ΔR@10 +0,0098 **p=0,420**; cặp `b2rj` vs `b2r2` (p=0,002) ghi rõ là **hậu định**.
- `S3b` được `chọn` nhưng **chưa** bật trong `rjs3a`; `S3a` giữ trong cấu hình ship vì **đúng đắn** dù MRR kém `b2`
  (p=0,004) — cả hai ghi rõ trong ô phán quyết và §4b.

**Còn lại (không thuộc vé này):** §2.1 phương án **(b)** mà chủ dự án chọn — đo lại dev `rj` (không `S3a`) và `rj`+`S3b` rồi
mới quyết bỏ `S3a`. **Chi phí đính chính:** bản duyệt ghi "$0, retrieval-only", nhưng `rj` gọi Jev để xếp lại nên một lượt dev
255 câu tốn **$0,0954** (số thật trong `artifacts/p6-jev-default/rjs3a-dev.json` khoá `jev.cost_usd`) ⇒ hai lượt ≈ **$0,19**,
chưa chạy vì chờ chủ dự án duyệt chi phí.
