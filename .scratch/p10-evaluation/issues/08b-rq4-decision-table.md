# 08b: Bảng quyết định RQ4 (HITL — tác giả chốt phán quyết)

**Status:** done (19/11/2026 — bảng ở `docs/research/rq4-ma-tran.md` §6b)
**Blocked by:** 08a
**Chạy trên:** không cần máy mạnh.

**What to build:** từ hai ma trận + bảng chẩn đoán của 08a, viết **bảng quyết định** sáu cột cho RQ4 (lựa chọn · đổi cái gì · chất lượng + p
Holm · độ trễ · tiền · phán quyết), kèm kết luận cho từng họ chiến lược và ghi chú "không tách được" ở các cặp trong nhiễu.

**Tiêu chí:**

- [x] Bảng đủ sáu cột, mỗi hàng có "đổi cái gì" (cắt/nội dung/vector/đơn vị xếp hạng) và mẫu số 255/334/237.
- [x] Cột phán quyết chỉ dùng `chọn` / `không chọn` / `hoà — quyết định bởi trục khác`.
- [x] Kết luận không suy nhân quả từ cặp trong nhiễu (ví dụ A5 vs A2 lệch 1,77 điểm).
- [x] Số ghi vào đúng một chủ (tệp chủ RQ4); registry chỉ trỏ tới đó.
- [x] Tác giả duyệt và ghi ngày (HITL) — 19/11/2026, `.scratch/APPROVAL-2026-11-16.md` §3.

## Comments

### 19/11/2026 — đóng vé

Bảng quyết định RQ4 sáu cột nằm ở **`docs/research/rq4-ma-tran.md` §6b** (tệp chủ RQ4; registry chỉ trỏ tới đây):
hai bảng — `N = 10` (11 cấu hình, A8 vắng vì đơn vị parent) và equal-token (12 cấu hình) — mỗi hàng đủ `lựa chọn` · `đổi cái gì` ·
`chất lượng (mean · Δ = arm − A0 · p Holm)` · `độ trễ p50/p95` · `tiền` · `phán quyết`.

- Cột `phán quyết` chỉ dùng ba giá trị đăng ký; `A9` (p Holm 0,074) và `A10` (p Holm 0,572) mang `hoà — quyết định bởi trục khác`
  kèm lý do, không gọi là hơn/kém.
- Mẫu số ghi đầu bảng: **255 câu / 334 gold tuple / 237 provision gold duy nhất**.
- Độ trễ tính lại từ `latency_ms` của chính lượt đo (cùng hàm `pct` ở §0), ghi rõ p95 là **cận trên**.
- Tiền **$0** ở mọi arm (truy hồi offline); A9 chỉ tốn một lần khi dựng artifact.
- Bốn câu định hướng của chủ dự án (`.scratch/APPROVAL-2026-11-16.md` §3, duyệt 19/11/2026) nằm ở `### Kết luận` của §6b:
  không đổi mặc định trong P10 · A10 là kết quả âm có giá trị · A9 `không tách được ở n = 255` · A8 tách riêng.
