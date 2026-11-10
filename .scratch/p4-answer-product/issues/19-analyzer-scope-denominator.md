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

**Status:** done (09/11/2026 — 256/256 câu, $0,077478; sửa `turn._co_dia_chi` cứu thêm 3 ca, chặn thật 21 → 18/256;
đo lại bằng `--recheck-dia-chi` phí $0. Khuyến nghị "đổi câu hỏi định nghĩa của analyzer" là **lượt đo mới**, phải đăng ký
trước ở vé riêng — không thuộc vé này)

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

### 09/11/2026 — Kết quả đo (256/256, model sản phẩm)

Lệnh: `LLM_ANALYZER_EFFORT=low uv run python scripts/analyzer_scope.py --model deepseek/deepseek-v4.1-flash-1017
--out artifacts/p4-analyzer/scope.json` (probe `--limit 3` trước: $0,000675). **256 lượt, 256 ok, 0 lỗi**; model API trả
`deepseek/deepseek-v4.1-flash-1017`; ms p50 **2 590** / p95 **8 505**; **phí thật $0,077478** (trần $0,30). Dựng lại bảng
không tốn tiền: `uv run python scripts/analyzer_scope.py --from-json artifacts/p4-analyzer/scope.json`.

| | số câu | % dev |
|---|---:|---:|
| (i) `intent != hoi_luat` | **29/256** | 11,3 % |
| — trong đó là `ngoai_pham_vi` (không có `xa_giao`) | 29 | |
| (ii) giao với 79 câu gold BXD/BYT | **15/29** (19 % của 79) | |
| (iii) `intent_dung` | **227/256** | 88,7 % |
| (iii) `duoc_dia_chi_cuu` (ADR-0004 cứu) | **8/256** | 3,1 % |
| (iii) `bi_chan_that` | **21/256** | **8,2 %** (CI95 Wilson 5,4–12,2 %) |
| (vi) `bi_chan_that` mà gold **không** thuộc BXD/BYT (chặn nhầm câu luật GT) | **12/21** | 4,7 % |

**(iv) theo 6 tệp**

| tệp | n | != `hoi_luat` | `_co_dia_chi` cứu | chặn thật |
|---|---:|---:|---:|---:|
| `devset-v1.jsonl` | 89 | 8 | 6 | 2 |
| `devset-v1-colloquial.jsonl` | 36 | 0 | 0 | 0 |
| `devset-v1-compound.jsonl` | 40 | 2 | 2 | 0 |
| `devset-v1-llm.jsonl` | 38 | 16 | 0 | **16** |
| `devset-v1-llm-addr.jsonl` | 14 | 1 | 0 | 1 |
| `devset-v1-llm-ref.jsonl` | 39 | 2 | 0 | 2 |

**Cỡ mẫu B — theo 8 văn bản BXD/BYT** (câu nhiều văn bản đếm ở mỗi văn bản)

| văn bản | n | != `hoi_luat` | cứu | chặn thật |
|---|---:|---:|---:|---:|
| 24/2026/TT-BXD | 6 | 2 | 0 | 2 |
| 27/VBHN-BXD@2026-06-12 | 9 | 4 | 2 | 2 |
| 29/VBHN-BXD@2026-06-12 | 10 | 0 | 0 | 0 |
| 36/2024/TT-BYT | 3 | 2 | 1 | 1 |
| 58/VBHN-BXD@2026-07-02 | 20 | 2 | 1 | 1 |
| 65/2026/VBHN-BXD@2026-08-27 | 16 | 1 | 0 | 1 |
| 71/2025/TT-BXD | 11 | 4 | 2 | 2 |
| 74/2026/VBHN-TT-BXD@2026-09-15 | 5 | 0 | 0 | 0 |

Không lượt nào rơi fallback (`fallback_reason` rỗng cho cả 256).

### 09/11/2026 — Đọc số: 21 ca chặn thật chia làm ba loại, không phải một

- **14/21 câu không có tiền ngữ**: không nêu số hiệu văn bản, không nêu Điều/Khoản ("Quy định mới này sửa đổi nội dung cụ
  thể nào vậy?", "Tôi làm sai quy định thì bị xử phạt như thế nào?", "Thủ tục hành chính này thì cơ quan nào có thẩm quyền
  giải quyết vậy ạ?"). 16/21 ca nằm ở `devset-v1-llm` — bộ do LLM viết lại từ câu gold và **làm mất tiền ngữ**. Đây là
  **dị tật của dev set**, không phải câu khách hàng hỏi: analyzer xếp ngoài phạm vi là **hợp lý**, và pipeline cũng không
  truy hồi nổi câu không có referent.
- **3/21 câu có số hiệu văn bản mà parser địa chỉ không phân giải được**: `devset-v1:26` (`Thông tư 14/2025/TT-BXD` — đúng
  ca HANDOFF §1.4 đã ghi), `devset-v1:59` (`thông tư số 10/2018/tt-b…`), `devset-v1-llm-addr:8` (`Thông tư 24/2026/TT-BXD
  sửa đổi khoản 4 điều 24`). Cả ba **đều là câu hỏi thật, gold trong corpus** ⇒ đây là ca ADR-0004 đáng lẽ phải cứu.
- **4/21 còn lại** nêu Điều/Khoản hoặc loại văn bản nhưng không có số hiệu → parser theo cấu trúc không có gì để bám.

### 09/11/2026 — Khuyến nghị (chủ dự án chọn; ticket này không tự làm (b)/(c))

Số đo không ủng hộ chọn (b) hay (c) một mình. (b) sửa parser địa chỉ chỉ cứu được **tối đa 3/256 câu** (1,2 % dev) vì 18/21
ca chặn thật không có địa chỉ nào để phân giải — nhưng 3 ca đó là câu hỏi thật và là hợp đồng ADR-0004, nên vẫn đáng sửa,
chỉ đừng coi nó là fix lỗi phạm vi. (c) thu hẹp phạm vi = loại câu BXD/BYT khỏi dev/gold là **không làm được** sau khi đã
công bố số RQ (HANDOFF §2.3), mà cũng không đúng chỗ: 12/21 ca chặn thật có gold là **luật giao thông**, không phải BXD/BYT.
Đường đúng là đường ticket 14 đã kết luận cho Q1: **đổi câu hỏi định nghĩa** của analyzer sang "câu này có nằm trong 50 văn
bản của corpus không" (đổi câu chữ = đổi hợp đồng ⇒ đăng ký lượt đo mới), và **đo lại trên câu hỏi thật của khách** (bộ A3 +
câu colloquial: 0/36 câu colloquial bị chặn) trước khi kết luận quy mô lỗi sản phẩm. Nếu chủ dự án cần một con số "lỗi phạm vi
trên câu khách thật" ngay thì dùng **0/36 colloquial + 0/40 compound** và **14/38 `llm` là dị tật dev set** làm căn cứ, chứ
không dùng 8,2 % của cả 256.

### 09/11/2026 — Sửa `_co_dia_chi` theo 3 ca này (chủ dự án chốt), đo lại bằng code mới không tốn phí

Chủ dự án chốt: sửa phần địa chỉ pháp lý dù chỉ cứu ~1 % câu dev, vì đó là hợp đồng **ADR-0004** ("tra theo cấu trúc
không phụ thuộc ý định"). Root cause không nằm ở parser: `AddressIndex` **đã** nhận ra văn bản của cả 3 ca
(`resolution` = `van_ban` cho `devset-v1:26`/`:59`, `provision_khong_co` cho `devset-v1-llm-addr:8`), nhưng
`turn._co_dia_chi` chỉ nhìn `provision_ids` — mà `AddressIndex.emit` **cố ý** không sinh ứng viên provision cho câu chỉ
nêu số hiệu (nhồi cả danh sách Điều đã đo là có hại). Nay `_co_dia_chi` nhận thêm hai mức `van_ban` và
`provision_khong_co` (văn bản **có trong corpus**), vẫn chặn `ngoai_corpus`/`khong_phan_giai`; **không** đổi ứng viên nào
đưa vào xếp hạng nên không ảnh hưởng recall. Test: `tests/test_answer_turn.py` (ca dương `Thông tư 71/2025/TT-BXD quy định
gì?` + ca âm `Nghị định 100/2019/NĐ-CP Điều 5 …` vẫn `refusal`; mutation: hoàn nguyên ⇒ ca dương đỏ).

Đo lại **không gọi lại model** (dùng đúng ý định analyzer đã lưu):
`uv run python scripts/analyzer_scope.py --from-json artifacts/p4-analyzer/scope.json --recheck-dia-chi` (phí $0):

| | trước | sau |
|---|---:|---:|
| `duoc_dia_chi_cuu` | 8/256 | **11/256** (+`devset-v1:26`, `devset-v1:59`, `devset-v1-llm-addr:8`) |
| `bi_chan_that` | 21/256 (8,2 %) | **18/256 (7,0 %)** |
| trong đó gold BXD/BYT | 9 | **6** |
| trong đó gold là luật GT | 12 | 12 (không đổi) |

Ba ca mới cứu đúng là ba ca dự đoán ở mục "Đọc số" ở trên ⇒ 15/21 ca còn lại vẫn không có gì để phân giải (mục "Đọc số"
không đổi: 14 ca không tiền ngữ, 4 ca chỉ nêu Điều/Khoản). Khuyến nghị ở trên vì vậy **giữ nguyên**: (b) đã làm và chỉ cứu
1,2 % dev; lỗi phạm vi thật vẫn phải sửa ở câu hỏi định nghĩa của analyzer.

### 11/11/2026 — Đã làm theo "Khuyến nghị": ticket 20 (đổi định nghĩa phạm vi, đo lại)

Chủ dự án chốt 10/11/2026 đi đường "đổi câu hỏi định nghĩa" ⇒ vé mới
`.scratch/p4-answer-product/issues/20-analyzer-scope-definition.md` (đăng ký trước, commit `60e1d56`; prompt + ADR-0031 ở
`7a3ac24`; kết quả đo ở mục "Kết quả đo" của vé đó). Định nghĩa mới = **corpus 50 văn bản theo nhóm chủ đề**.
Kết quả trên **đúng 256 câu dev**: chặn thật **18/256 (7,0 %) → 6/256 (2,3 %)**, 40/40 câu ngoài corpus vẫn bị chặn.

Số ở vé này **không đổi** — nó là số của prompt cũ (`analyzer_prompt.md` sha `310a1f91…`, bản DeepSeek `00cfdcda…`); từ
11/11/2026 prompt đổi mã băm (ADR-0031) nên đừng trộn hai bộ số.

