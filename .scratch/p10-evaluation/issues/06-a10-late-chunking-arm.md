# 06: Arm A10 late chunking — probe token-level trước, hạ cấp nếu cần

**Status:** ready-for-agent
**Blocked by:** None - can start immediately (dùng script riêng; chỉ cần GPU trống)
**Chạy trên:** Arch (GPU, **nặng nhất** — chạy một mình).

**What to build:** probe 20 câu xem model nhúng có trả hidden state theo token. Lấy được: vector chunk = mean-pool token trong span của chunk
con + chuẩn hoá L2 (**khác CLS của A0**), đơn vị nhúng là một Điều, Điều > 2048 token cắt cửa sổ 2048, chunk vắt mốc lấy trung bình có trọng
số độ dài; không header. Không lấy được: hạ cấp thành "embedding cửa sổ 2048" và ghi rõ là biến thể yếu hơn. Viết **script riêng**
(`scripts/build_late_collection.py`); **không** sửa `embed_index.index_chunks` — thêm test khẳng định hành vi mặc định của nó không đổi.
Artifact ở `artifacts/p10-strategy/A10/` với `chunks.jsonl` copy **byte-identical** từ A0, collection riêng.

**Tiêu chí:**

- [ ] Kết quả probe (lấy được / không) ghi Comments kèm lệnh + output.
- [ ] Artifact có `late_truncated`; % Điều bị cắt cửa sổ báo trong bảng.
- [ ] `index_chunks` mặc định không đổi hành vi (có test); collection riêng, không ghi đè collection sản phẩm.
- [ ] Eval dev `b2` hai ngân sách, mẫu số 255/334/237; ghi rõ nếu là biến thể hạ cấp.
- [ ] Không đổi byte `chunks.jsonl` của A0; arm cũ không đổi byte.

## Comments
