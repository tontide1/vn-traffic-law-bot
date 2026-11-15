# 04: Arm A7 semantic chunking (ngưỡng Q90 đăng ký trước)

**Status:** ready-for-agent
**Blocked by:** 03 (cùng sở hữu `scripts/build_window_artifacts.py`)
**Chạy trên:** Arch (GPU). Chỉ một job nhúng tại một thời điểm.

**What to build:** arm semantic: nhúng từng câu (model corpus, không prefix), cắt khi khoảng cách `1 − cos` **≥ Q90** của phân bố khoảng
cách cặp câu liền kề **trong cùng văn bản**; Q90 lấy bằng hàm phân vị nội suy tuyến tính đã có trong script đo; gom tới 512 token; câu quá
cỡ chia đôi; không header. Dựng artifact + index + eval dev hai ngân sách.

**Tiêu chí:**

- [ ] Artifact: không vắt qua `doc_id`, mọi chunk phủ ≥1 provision, `chunk_id` tất định, mọi mảnh ≤ 512 token (trừ ca chia đôi).
- [ ] Hàm chọn điểm cắt dùng đúng `_pct(distances, 0.90)`; test trên fixture nhỏ khẳng định hai lần chạy ra cùng kết quả.
- [ ] Eval dev `b2` hai ngân sách với `--drop-gold`, mẫu số 255/334/237; ghi `config_hash` + bảng vào Comments.
- [ ] Ghi số mảnh phải chia đôi (tỷ lệ cắt giữa từ) để chương trích được.
- [ ] Arm cũ không đổi byte (dựng lại A2 so sha256).

## Comments
