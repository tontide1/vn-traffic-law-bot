# 08: Trích bảng / hình / ký hiệu trong corpus sang text bằng model vision

**What to build:** Thay vì hoãn hoặc bỏ (PLAN.md trước đây), chủ dự án chốt (07/10/2026) dùng model `opencode-go/muse-spark-1.3-contributor` (thinking xhigh; CLI: `opencode run -m opencode-go/muse-spark-1.3-contributor#xhigh -f <ảnh>`) để đọc bảng biểu / ký tự / hình ảnh trong các file corpus và trích sang text (giải pháp thay thế OCR tối ưu). Trọng tâm: Phụ lục dạng bảng và bảng biểu trong thân văn bản (vd: bảng tốc độ và khoảng cách ở 74-VBHN Điều 6/11, bảng khung chương trình tập huấn ở 58-p1 Điều 12, các bảng biểu trong Phụ lục của 27, 29, 65). Bỏ qua: `51-2024-TT-BGTVT.congbao-p5.pdf` (chủ dự án chốt bỏ 07/10/2026 vì chỉ mô tả hình biển báo chỉ dẫn không cần thiết); 58-p2 trang 27–28 (mẫu GMS tiếng Anh, chủ dự án chốt bỏ).

**Blocked by:** 07 (cần parser PDF cho phần text; ticket này chỉ xử lý phần bảng biểu/ảnh)

**Status:** ready-for-agent

- [ ] **Pilot trước (bắt buộc):** chọn 1–2 bảng tốc độ ở 74-VBHN (Điều 6 và 11) + 1 bảng khung chương trình ở 58-p1 (Điều 12 p21); render PNG (`pdftoppm -r 150`), chạy model, đối chiếu tay với trang gốc. Ghi tỷ lệ đúng/sai, kiểu lỗi (bịa số liệu, sót hàng/cột, sai km/h), chi phí/thời gian. Chưa đạt thì dừng, báo chủ dự án, không chạy hàng loạt.
- [ ] Chạy hàng loạt chỉ sau khi pilot đạt; kết quả lưu file text/markdown cạnh nguồn (commit theo ADR-0010), kèm prompt + tên model/variant + ngày chạy trong manifest để tái tạo.
- [ ] **Gắn nhãn nguồn gốc:** node sinh ra kind=`annex_extracted` (không phải provision gốc), có `extracted_by`, `source_page`; không trích dẫn như nguyên văn. Dùng cách hiển thị khác ở bước trích dẫn.
- [ ] Văn bản thuần (tiêu đề Thông tư, header Công báo, các điều khoản text) vẫn do parser text xử lý; model chỉ cho phần bảng biểu/ký hiệu phức tạp.
- [ ] Mỗi bảng có kiểm tự động tối thiểu: số dòng/cột khớp ảnh, số liệu (km/h, thời lượng, con số...) có trong text — nếu không khớp thì đánh dấu `needs-review`, không index.
- [ ] Quyết định lưu ý: index `annex_extracted` có vào Qdrant/BM25 v1 không — chốt sau pilot, ghi ADR nếu có.

## Comments

- Xung đột đã nêu: `PLAN.md` (rủi ro + out-of-scope) ghi "bảng và hình QCVN để sau"; chủ dự án chủ động đổi. PLAN đã sửa theo.
- Lưu ý nội dung: QCVN 51/2024 mô tả biển báo/quy tắc báo hiệu; mức xử phạt nằm ở NĐ 168, không nằm trong QCVN.
- Rủi ro: trích bằng model có thể bịa/sai số; P1 hạn 12/10 → làm pilot nhỏ trước, không để chặn đường găng.
