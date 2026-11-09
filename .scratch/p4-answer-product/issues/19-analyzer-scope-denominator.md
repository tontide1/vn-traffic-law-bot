# 19: Đo quy mô lỗi phạm vi của analyzer (chỉ đo, không sửa analyzer)

Nối tiếp ticket 14 mục "09/11/2026 — SA kiểm lại: Q1 sai **định nghĩa phạm vi**". Lượt đo Jev Q1 cho thấy tầng LLM phân
loại ý định (`answer/analyzer.py` → `y_dinh`) hiểu "phạm vi" = **luật giao thông**, còn phạm vi sản phẩm là **50 văn bản
của corpus** (có cả văn bản Bộ Xây dựng / Bộ Y tế). Hệ quả: `answer/turn.py:290-303` chặn lượt (`refusal`/`xa_giao`)
**trước** truy hồi, trừ khi `turn._co_dia_chi` (`turn.py:100`, ADR-0004) cứu được câu có địa chỉ pháp lý.

Ticket này **chỉ đo quy mô** để chủ dự án chọn hướng (b) sửa parser địa chỉ hay (c) thu hẹp phạm vi. Không sửa analyzer,
không sửa prompt, không chọn ngưỡng, không đổi default nào.

**Đăng ký trước (ghi trước khi chạy, commit trước lượt đo):**

- **Mẫu số: 256 câu dev**, đúng 6 tệp của tuple `DEV` trong `scripts/jev_q12_threshold.py:31-38`
  (`devset-v1`, `-colloquial`, `-compound`, `-llm`, `-llm-addr`, `-llm-ref`). Không lọc, không bỏ câu nào; câu lỗi gọi
  API bị **huỷ và chạy lại**, không thu nhỏ mẫu số.
- **Nhóm BXD/BYT:** 79/256 câu có `gold_doc_id` hoặc một phần tử của `gold_doc_ids` thuộc 8 văn bản
  (`24/2026/TT-BXD`, `27/VBHN-BXD@2026-06-12`, `29/VBHN-BXD@2026-06-12`, `36/2024/TT-BYT`, `58/VBHN-BXD@2026-07-02`,
  `65/2026/VBHN-BXD@2026-08-27`, `71/2025/TT-BXD`, `74/2026/VBHN-TT-BXD@2026-09-15`). Đếm lại bằng lệnh trong
  `scripts/analyzer_scope.py`.
- **Cách đo:** `analyzer.analyze(question)` **đúng một lần** mỗi câu, **không lịch sử** (đường sản phẩm: lượt đầu, một
  lượt). Ghi `intent`, `fallback_reason`, `model`, `cost`, `ms`. Song song tính `turn._co_dia_chi(retriever, question)`
  với `Retriever.build()` thật (Qdrant + Postgres đang chạy).
- **Phân nhóm (loại trừ nhau, cộng lại = 256):** `intent_dung` (analyzer trả `hoi_luat`) · `duoc_dia_chi_cuu`
  (`intent != hoi_luat` nhưng `_co_dia_chi` = True) · `bi_chan_that` (`intent != hoi_luat` và không có địa chỉ phân giải
  được). "Bị chặn thật" = lượt khách nhận `refusal`/`xa_giao` dù câu có gold trong corpus.
- **Báo cáo:** (i) số câu `intent != hoi_luat`; (ii) giao với 79 câu BXD/BYT; (iii) ba nhóm trên; (iv) phân bố theo 6 tệp
  và theo 8 văn bản; (v) chi phí + model thật; (vi) số câu bị chặn thật mà gold **không** thuộc BXD/BYT (= chặn nhầm câu
  luật giao thông, con số nặng hơn (ii)).
- **Trần chi phí: $0,10.** Chạy `--limit 3` (probe) trước; vượt trần thì dừng, ghi `aborted`, không chạy tiếp.
- **Model:** `deepseek/deepseek-v4.1-flash-1017` + `LLM_ANALYZER_EFFORT=low` (model chính theo ADR-0022), ghim để lượt
  sau so được.
- **Tiêu chí:** đây là **đo quy mô**, **không** phải lượt chọn ngưỡng hay chọn hướng. Không có ngưỡng nào được chốt,
  không có default nào được đổi. Kết quả dùng để chủ dự án chọn (b)/(c); script không tự chọn.

**Chạy trên:** Arch (Omarchy), có khoá `OPENROUTER_API_KEY` sẵn trong môi trường.

**Status:** ready-for-agent (đăng ký trước, chưa chạy)

## Comments

### 09/11/2026 — Đăng ký trước, commit trước lượt đo

Đăng ký ở trên được commit **trước** khi chạy 256 lượt. Mẫu số, cách đo, trần $0,10 và tiêu chí "chỉ đo, không chọn
ngưỡng" không được sửa sau khi thấy số; nếu phải sửa thì ghi thành mục "Đính chính" kèm lý do, không sửa số đã công bố.

### 09/11/2026 — Đính chính (trước khi chạy lượt đo): trần nâng lên **$0,30**, giữ nguyên 256 câu

Probe `--limit 3` bằng model đã đăng ký (`deepseek/deepseek-v4.1-flash-1017`, effort `low`): **$0,002009 / 3 câu** ⇒
**$0,00067/câu**, tức 256 câu ≈ **$0,17 — vượt trần $0,10 đã đăng ký**. Đo thêm 6 câu rải rác (cùng model và
`google/gemini-3.5-flash-lite`): $0,00052–0,00100/câu, sàn lý thuyết ≈ $0,0005/câu ⇒ không model nào trong hai model đã
chốt (ADR-0022) chạy nổi 256 câu dưới $0,10. Chi phí do prompt analyzer cố định (~1.100 token đầu vào/câu) chi phối,
không do câu hỏi dài.

**Chủ dự án chốt 09/11/2026:** trần việc A nâng lên **$0,30**; **giữ nguyên mẫu số đã đăng ký 256 câu** và **đúng model
analyzer của sản phẩm** (`deepseek/deepseek-v4.1-flash-1017` + `LLM_ANALYZER_EFFORT=low`, ADR-0022). Không đổi model rẻ
hơn, không cắt mẫu. Mọi mục khác của đăng ký trước (cách đo, ba nhóm, 8 văn bản, "chỉ đo, không chọn ngưỡng") giữ nguyên;
trần việc B vẫn $0,10, tổng hai việc $0,40.
