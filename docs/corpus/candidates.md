# Corpus — danh sách văn bản ứng viên

Phạm vi và nguyên tắc: ADR-0001, ADR-0002. Cột **Kiểm chứng** do chủ dự án điền sau khi tra vbpl.vn (✅ đúng số hiệu và còn hiệu lực, ❌ loại, ❓ chưa tra).
Nguồn ứng viên lấy từ metadata vbpl trong `reference/Agentic-RAG-Traffic-Law/data/metadata/` và bảng văn bản trong `reference/TRAFFIC_LAW_LLM_RAG_AGENTIC/source/ingestion/semantic_chunker.py`. **Các ứng viên chưa được kiểm chứng.**

## Lõi (bắt buộc)

| Số hiệu | Nội dung | Kiểm chứng |
|---|---|---|
| 35/2024/QH15 | Luật Đường bộ | ✅ |
| 36/2024/QH15 | Luật Trật tự, an toàn giao thông đường bộ | ✅ |
| 49/VBHN-VPQH | VBHN Luật Đường bộ (index thay cho 35/2024) | ✅ |
| 55/VBHN-VPQH | VBHN Luật TTATGT đường bộ (index thay cho 36/2024) | ✅ |
| 151/2024/NĐ-CP | Hướng dẫn Luật TTATGT đường bộ | ❓ |
| 158/2024/NĐ-CP | Hoạt động vận tải đường bộ | ❓ |
| 160/2024/NĐ-CP | Đào tạo và sát hạch lái xe | ❓ |
| 165/2024/NĐ-CP | Hướng dẫn Luật Đường bộ và Điều 77 Luật TTATGT | ❓ |
| 168/2024/NĐ-CP | Xử phạt VPHC giao thông đường bộ; trừ điểm, phục hồi điểm GPLX | ❓ |

## Văn bản sửa đổi các Nghị định lõi

| Số hiệu | Sửa đổi văn bản nào | Kiểm chứng |
|---|---|---|
| _cần tra_ | 168/2024/NĐ-CP. Trong hai repo tham khảo không thấy văn bản sửa đổi nào; repo 2 có nhắc NĐ 336/2025/NĐ-CP ("xử phạt KD vận tải"), cần xác minh | ❓ |
| _cần tra_ | 151, 158, 160, 165/2024/NĐ-CP | ❓ |

## Thông tư (khoảng 10–15, chọn theo nhóm câu hỏi)

| Nhóm câu hỏi | Số hiệu | Nội dung | Kiểm chứng |
|---|---|---|---|
| Biển báo, vạch kẻ đường | 51/2024/TT-BGTVT | Ban hành QCVN về báo hiệu đường bộ | ❓ |
| Tốc độ, khoảng cách | 38/2024/TT-BGTVT | Tốc độ và khoảng cách an toàn | ❓ |
| Sát hạch, cấp GPLX | 12/2025/TT-BCA | Sát hạch, cấp GPLX; GPLX quốc tế | ❓ |
| Đào tạo lái xe | 14/2025/TT-BXD | Đào tạo lái xe; bồi dưỡng kiến thức pháp luật | ❓ |
| Phục hồi điểm GPLX | 65/2024/TT-BCA | Kiểm tra kiến thức để phục hồi điểm | ❓ |
| Sức khỏe người lái | 36/2024/TT-BYT | Tiêu chuẩn và khám sức khỏe người lái xe | ❓ |
| Đăng ký xe, biển số | 79/2024/TT-BCA | Đăng ký xe (chỉ có trong bảng của repo 2) | ❓ |
| Đăng ký xe, biển số | 51/2025/TT-BCA | Sửa đổi 79/2024/TT-BCA (chỉ có trong bảng của repo 2) | ❓ |
| Tuần tra, dừng xe | 73/2024/TT-BCA | Tuần tra, kiểm soát, xử lý vi phạm của CSGT | ❓ |
| Tai nạn giao thông | 72/2024/TT-BCA | Điều tra, giải quyết TNGT của CSGT | ❓ |
| Vận tải | 36/2024/TT-BGTVT | Tổ chức, quản lý vận tải bằng ô tô; bến xe, bãi đỗ | ❓ |
| Vận tải | 72/2025/TT-BXD | Sửa đổi 36/2024/TT-BGTVT | ❓ |
| Đăng kiểm, khí thải | 47/2024/TT-BGTVT hoặc 30/2024/TT-BGTVT | Chưa rõ văn bản nào là chính | ❓ |

## Nghi vấn

- 35/2024/TT-BGTVT (đào tạo, sát hạch): có thể đã bị 12/2025/TT-BCA và 14/2025/TT-BXD thay thế. Mới là suy đoán, chưa kiểm chứng.
