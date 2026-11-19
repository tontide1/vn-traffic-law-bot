# 02: Registry 12 nhóm + script sinh idempotent (kèm `--table`)

**Status:** done (16/11/2026)
**Blocked by:** None - can start immediately
**Chạy trên:** không cần GPU.

**What to build:** script sinh `docs/research/metrics.md` từ nguồn: `artifacts/` **khi có**, và các `RESULTS.md`/ticket `Comments` **đã commit**.
Mỗi ô `đã đo`/`chưa chạy` một con trỏ (tệp + mục); ô `không đo được` trỏ **lý do**. Không số nào thiếu nguồn. Nhận `--date` để test
idempotent. Chạy trên clone sạch (không có `artifacts/`) vẫn ra tệp hợp lệ: ô thiếu nguồn mang nhãn + lý do, **không bịa số**. Thêm chế độ
`--table` in bảng Markdown đúng khuôn của ticket P6-09 (`| nhóm | nhãn | con trỏ nguồn số | ghi chú |`) để ticket 10a dán vào ticket đó.

**Tiêu chí:**

- [x] Registry đủ 12 nhóm đúng tên/thứ tự đã chốt, kèm ánh xạ 8 → 12 và alias (`Context Recall` ≡ `Recall@K`, `Recall@K` 03≡04,
      `Precision@K` 05≡04, `Citation Accuracy` mức câu trả lời = không đo được).
      *Bằng chứng:* `docs/research/metrics.md` §Bảng hiển thị in đủ 12 nhóm + dòng alias; `tests/test_export_metrics.py` ghim
      ánh xạ/alias (xanh 19/11/2026).
- [x] `--table` in bảng Markdown 4 cột đúng khuôn P6-09, `--date` đi vào cả hai output.
      *Bằng chứng:* `export_metrics.py` dùng **một** hàm dựng bảng cho cả tệp và `--table`; `--date` vào header tệp + dòng mở
      đầu bảng in ra (Comments 16/11/2026); test "hai lần chạy cùng `--date` byte-identical" ghim điều này.
- [x] Chạy hai lần với cùng `--date` ⇒ byte-identical.
      *Bằng chứng (owner chạy lại 19/11/2026):* `sha256(docs/research/metrics.md)` =
      `231ab9dc84b32d9a7377e7758d9d5891ea98f320dd9bc29441bae64bab79d73c` ở **cả hai** lần `--date 2026-11-19`.
- [x] Chạy khi `artifacts/` không tồn tại ⇒ vẫn sinh tệp, ô thiếu nguồn mang nhãn + lý do.
      *Bằng chứng:* `validate()` **từ chối** con trỏ vào `artifacts/` (ADR-0032 A4), nên nội dung tệp không phụ thuộc artifact;
      test "clone sạch vẫn sinh tệp + ô hạ nhãn kèm lý do" xanh.
- [x] Test: mọi dòng có số đều chứa đường dẫn nguồn; ô `không đo được` không chứa số.
      *Bằng chứng:* `tests/test_export_metrics.py` (8 ca) + `tests/test_pairwise_matrix.py` chạy 19/11/2026: **17 passed**;
      `ruff check .` sạch.
- [x] Ghi ngày sinh + danh sách nguồn đã quét ở đầu tệp.
      *Bằng chứng:* `docs/research/metrics.md` header có `Ngày sinh` (2026-11-19) + `Nguồn 24 tệp đã commit` + §Nguồn đã quét.

## Comments

### 16/11/2026 — registry sinh bằng script, kèm `--table` (p10-02, xong)

- `scripts/export_metrics.py` sinh `docs/research/metrics.md`: **12 nhóm** đúng tên/thứ tự ADR-0032 §4, ánh xạ **8 → 12**
  (A6), **bốn alias** (§5 + A3) khai thành bảng riêng + ô alias trong nhóm để không đếm hai lần; **48 ô + 4 ô alias**,
  mỗi ô **một** con trỏ `tệp:dòng`. Ô `không đo được` trỏ **lý do** (không trỏ số) và bị cấm mang số đo.
- `--table` in bảng 4 cột đúng khuôn P6-09 (`| nhóm | nhãn | con trỏ nguồn số | ghi chú |`) + dòng mở rộng 8 → 12;
  bảng trong tệp và bảng in ra dùng **cùng một hàm dựng** nên không lệch nhau. `--date` vào cả hai output.
- **Neo thay số dòng**: con trỏ khai bằng một chuỗi neo trong tệp nguồn, script phân giải ra `tệp:dòng`. Tệp **có**
  mà không có neo ⇒ `RegistryError` (không âm thầm hạ nhãn ô xuống `không đo được`); tệp thiếu ⇒ ô hạ nhãn + nêu lý do.
- **`artifacts/` không là nguồn** (ADR-0032 A4 + ticket 10a cấm trỏ tệp gitignored): `validate()` từ chối con trỏ vào
  `artifacts/`; artifact chỉ dùng để **đối chiếu** (`--check-artifacts`, in ra stderr, không vào tệp) nên clone sạch
  sinh ra **cùng một tệp**. "Đọc `artifacts/` khi có" được hiện thực ở tầng đối chiếu, không ở nội dung registry —
  nếu để artifact quyết định nội dung thì diff đổi theo máy và tiêu chí idempotent/clone-sạch mâu thuẫn nhau.
- Nhãn nhóm suy từ ô (có ô `đã đo` ⇒ nhóm `đã đo`, cột `ghi chú` liệt kê ô chưa đo); riêng nhóm 12 giữ
  `có instrumentation, chưa chạy` đã duyệt 07/11/2026 (A6) vì các ô Reproducibility/Degraded Mode/Offline đo được
  **không** thay cho số vận hành thật (lượt/ngày, uptime).
- Test `tests/test_export_metrics.py` (8 ca): 12 nhóm + mọi con trỏ phân giải được; ánh xạ/alias; hai lần chạy cùng
  `--date` byte-identical; `--table` khớp khối bảng trong tệp; ô lý do không mang số đo; clone sạch vẫn sinh tệp và
  **không** ô nào giữ `đã đo`; từ chối con trỏ vào `artifacts/`; neo sai ⇒ lỗi. Mutation 8/8 ca đỏ.
- `uv run ruff check .` sạch; `uv run pytest tests/test_export_metrics.py -q` **8 passed**.
- Còn lại cho ticket 11: chạy lại registry sau 08/09/10a (số dòng con trỏ phải sinh lại sau khi sửa tệp nguồn).
