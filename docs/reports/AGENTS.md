# AGENTS — báo cáo tiến độ 10/11/2026 và video cập nhật

Đặc tả cho hai deliverable của đợt này. Đọc hết trước khi viết một dòng nào. Quy ước gốc của repo vẫn giữ:
`AGENTS.md` ở gốc repo, `CONTEXT.md` (thuật ngữ), `docs/adr/` (quyết định đã chốt), `.scratch/` (ticket).

Cấu trúc tài liệu đã chốt 08/11/2026 (**giữ nguyên, không di chuyển**):

| thư mục | chứa gì |
|---|---|
| `docs/reports/` | báo cáo theo đợt: `weekly-2026-10-10/` (md + docx + pdf), đợt này `tien-do-10-11/`; cộng `diagrams/` và tệp này |
| `docs/research/` | bản nghiên cứu dài: `chuong-rq3.md`, `chuong-rq3-slides.html`, `aitracuuluat.md` |
| `docs/note/` | ghi chú nội bộ: `ghi-chu-ha-cap-rj.md`, `p3-ablation-registration.md` |

## 1. Hai deliverable

1. **Báo cáo tiến độ** → LaTeX biên dịch ra PDF, **đúng 6 trang**, ở `docs/reports/tien-do-10-11/`.
   Tự đứng một mình: người chỉ cầm tệp PDF vẫn hiểu đồ án, dữ liệu, kiến trúc và kết quả.
2. **Video cập nhật** ~**5–6 phút**, 1920×1080, lời bình tiếng Việt (VieNeu-TTS), dựng bằng Remotion, năm mục ở §5.

Người nhận: GVHD **ThS. Trần Tấn Thành**. Người thực hiện: **Phan Tấn Tài — 22684181 — DHKHDL18A**.
Hạn nộp **10/11/2026**. Freeze feature **20/11/2026**.

### `main.tex` là bản chủ dự án đã tinh chỉnh — **không phải nguồn sự thật**

`docs/reports/tien-do-10-11/main.tex` được chủ dự án **sửa tay** cho hợp bối cảnh gửi giảng viên: đã bỏ các
ngưỡng chưa chốt, các thiếu sót của dự án và những nhận định còn yếu. Coi nó là **bản đã biên tập**, không
phải bản mô tả đầy đủ hệ thống.

- **Nguồn sự thật**: `src/`, `docs/adr/`, ticket trong `.scratch/`, `nguon-so.md` (§6). Câu nào trong PDF
trái với code thì tin code.
- **Không tự khôi phục** thứ đã bị bỏ khỏi `main.tex` (ngưỡng, tỷ lệ, mục "chưa chốt được", chi tiết vận
hành) khi viết video, hình hay chương — trừ khi chủ dự án bảo đưa lại.
- **Không suy ra trạng thái dự án từ PDF**: tiến độ, việc còn lại, danh sách mô hình trong PDF là bản lược,
có thể lệch `HANDOFF.md` / `TODO.md`.
- Cần một thông tin hay một quyết định mà code/docs không có: **hỏi chủ dự án**, đừng tự chọn rồi viết vào PDF.

## 2. Giọng văn — áp cho PDF, hình và lời bình

Người nhận là giảng viên, **không đọc code**. Họ cần quá trình và kết quả, không cần cách làm.

- Tiếng Việt, câu ngắn. Không emoji, không từ hoa mỹ, không sáo ngữ, không câu đệm.
- **Số đứng cạnh nghĩa, cùng một dòng**: `R@10 0,4667` · `p50 904,3 ms` · `$0,37/1.000 câu` ·
  `77/84 đầu việc`. Không viết "đạt 0,4667" rồi giải nghĩa ở câu sau.
- **Không** đưa ngôn ngữ nội bộ vào PDF, hình, lời bình: không `ADR`, `PLAN`, ticket, mã việc, tên nhánh,
  tên biến, `path:line`. Nguồn số để ở `nguon-so.md` (§6) — tệp nội bộ, không in vào PDF, không đọc trong video.
- **Không footnote, không ghi chú dưới hình, không câu "chú thích" ở chân slide.** Điều gì người đọc phải
  hiểu thì nói trong câu văn, hoặc vẽ thẳng vào hình bằng chữ to. Không đẩy xuống dưới bằng cỡ chữ nhỏ.
- Mỗi đoạn phải trả lời một câu hỏi của người đọc. Bỏ câu chỉ để dẫn nhập.

**Nói bằng ngôn ngữ tự nhiên, không nói bằng từ của mã nguồn.** Giảng viên cần hiểu *anh đã làm gì* và
*đạt được gì*, không cần biết tên tệp, tên hàm, mã biến thể. Mọi cụm kỹ thuật trong tệp này là để tra số —
**dịch trước khi viết**:

| trong mã nguồn | viết cho giảng viên |
|---|---|
| provision, chunk | điều khoản (Điều/Khoản/Điểm), đoạn trích |
| corpus | kho văn bản pháp luật |
| R@5, R@10 | tỷ lệ câu hỏi tìm được điều khoản đúng trong 5 (10) kết quả đầu — nói đầy đủ lần đầu, sau đó dùng R@5/R@10 |
| MRR | thứ hạng trung bình của điều khoản đúng, càng cao càng tốt |
| nDCG@10 | chất lượng xếp hạng 10 kết quả đầu |
| ablation, arm, biến thể, `b2s1s3a` | từng bước cải tiến, phương án, **cấu hình đang dùng** |
| BM25 + dense, hybrid | tìm theo từ khoá, song song với tìm theo ngữ nghĩa |
| rerank, rerank_pool, pool 20 | xếp lại thứ tự ứng viên, 20 ứng viên đưa vào bước xếp lại |
| harness, metric, dev set, gold | bộ đo, bộ thử 255 câu, bộ câu hỏi chuẩn (95 câu tính điểm) |
| p50, p95 | thời gian trả lời trung vị, thời gian trả lời ở 95% câu chậm nhất |
| degraded, TTFT, equal-token | lượt chạy hạ cấp, thời gian tới chữ đầu tiên, khi hai phương án được đọc cùng số chữ |
| P3-18, ADR, ticket, `config_hash` | bỏ hẳn — không có chỗ nào trong PDF, hình hay lời bình |

Giữ tên công nghệ khi nó là thứ giảng viên ngành CNTT biết (FastAPI, React, PostgreSQL 16.15, Qdrant,
embedding 1024 chiều), nhưng **mỗi tên phải kèm vai trò**: "PostgreSQL 16.15 lưu quan hệ và trạng thái hiệu lực".

Hai số thống kê được giữ nguyên dạng, vì chúng là chuẩn ngành và giảng viên đọc được: **CI 95%** và **p**.
Khi nói ra miệng thì nói nghĩa: "chênh lệch có ý nghĩa thống kê, p nhỏ hơn 0,05".

## 3. Báo cáo LaTeX (6 trang, tự đứng một mình)

Vị trí: `docs/reports/tien-do-10-11/main.tex` + `hinh/` (3 hình PNG) + `nguon-so.md`; bản nộp giảng viên là
`báo-cáo-đồ-án-chatbot-luật-2026-11-10.pdf` (đổi tên từ `main.pdf`, nội dung không đổi).

| khối | trang | nội dung |
|---|---|---|
| 1 | 0,75 | **Bối cảnh & mục tiêu**: bài toán (số hiệu sửa đổi liên tục, một quy định rải nhiều văn bản, câu đời thường khác từ ngữ luật) → sản phẩm → bốn câu hỏi nghiên cứu, mỗi câu một dòng |
| 2 | 0,5 | **Dữ liệu**: H1 + 3–4 dòng (50 văn bản, 28 đánh chỉ mục, 32.040 điều khoản, 4.947 quan hệ, 3.190 đoạn) |
| 3 | 1,75 | **Kiến trúc đang chạy**: H2 (pipeline RAG hai chặng, 2 ngưỡng chặn) + 5–6 dòng về cổng quyết định Jev và bước kiểm tra trích dẫn tất định |
| 4 | 2,0 | **Bốn RQ**, mỗi RQ 0,5 trang: câu hỏi → nó quyết định gì trong sản phẩm → **một bảng** → kết luận + chỗ **chưa kết luận được** |
| 5 | 0,5 | **Tiến độ**: H3 + 4 gạch đầu dòng (benchmark UIT-DSC 0,9440; kiểm chứng độc lập 08/11; ba mốc; việc còn lại) + 20/11 đóng băng tính năng. **Không** ghi số vé trong PDF — số vé tra ở `nguon-so.md` §Tiến độ kèm mốc ngày |
| 6 | 0,5 | **Việc còn lại & rủi ro**: ba chương RQ1/RQ2/RQ4 viết sau đóng băng · bản deploy **chưa có** · việc chờ chủ dự án |

Khuôn chữ: `fontspec` + **Arial**, máy không có Arial thì **Liberation Sans** (metric-compatible với Arial, có sẵn
mọi bản Ubuntu): `\IfFontExistsTF{Arial}{\setmainfont{Arial}}{\setmainfont{Liberation Sans}}`. PDF in ra từ
hai máy trông khác nhau không đáng kể; chữ `;` trong lớp văn bản lại đúng hơn ở bản Liberation. `booktabs`
cho bảng, `geometry` margin 2 cm. Không màu mè, không icon, không khung trang trí.

Luật cho bảng:

- **Mỗi RQ đúng một bảng**, hàng chỉ giữ cái trả lời đúng câu hỏi RQ đó. Hàng phụ để trong câu văn.
- Caption **một dòng**, mẫu số nằm ngay trong caption: `Bảng 1. Bốn bước truy hồi trên 95 câu gold.`
  Không dòng ghi chú riêng dưới bảng, không ký hiệu footnote (`*`, `†`).
- Số: thập phân bằng dấu phẩy (`0,4667`), hàng nghìn bằng dấu chấm (`32.040`).
- Δ luôn đi kèm CI 95% và p, không bao giờ đứng một mình.
- Chỗ chưa kết luận được phải nằm **ngay trong mục RQ đó**, không dồn xuống mục cuối.

## 4. Ba hình

Dựng bằng HTML + SVG inline (10/11/2026): nguồn `docs/reports/tien-do-10-11/hinh/nguon/ban-b/*.html`, một họ chữ
**Arial**, máy không có Arial thì `Liberation Sans` (font hệ thống, không gọi mạng), canvas 1600 px, chữ 36–44 px; render
`chromium --headless=new --hide-scrollbars --no-sandbox --force-device-scale-factor=2 --window-size=1600,<H>
--screenshot=… file://…/nguon/ban-b/<hình>.html` ⇒ PNG 3200 px rộng. Số từ, cỡ chữ và lệnh render từng hình ghi ở
`hinh/nguon/ban-b/README.md`. Thư mục `nguon/` **chỉ còn** `ban-b/`; `.excalidraw` bản 09/11 và 3 HTML bản 08/11 đã
xoá 10/11/2026 (lấy lại bằng `git show d0fb5ce:<đường dẫn>`) — **không dựng lại hình bằng Excalidraw**. Cũng
**không** dùng lại 4 PNG trong `diagrams/` (chưa có RQ4, chưa có hàng Jev).

Hình phải tự nói, chữ to, ít chữ:

| luật | ngưỡng |
|---|---|
| chữ nhỏ nhất trong hình | **≥ 35 px** trên canvas rộng 1600 px |
| chữ trong một hình | **≤ 60 từ** tổng cộng |
| một khối | **≤ 3 chữ**; tên lớp **≤ 2 chữ** |
| dạng trình bày | khối + mũi tên + đường chảy; không bảng chữ, không danh sách gạch đầu dòng |
| màu | 1 màu nhấn + xám; phân biệt trạng thái bằng nét đậm/nét đứt, không bằng 5 màu |
| caption | **một dòng**, chỉ gọi tên hình: `Hình 2. Kiến trúc hệ thống.` Không mô tả lại hình |
| cấm | footnote, ghi chú dưới hình, legend, khung "chú thích", ngoặc giải thích thuật ngữ |

Ngưỡng **35 px** đặt cao hơn mức in cần thiết (16 cm ⇒ ≈ 11 pt) là có chủ ý: **H2 và H3 dùng lại trong video**.
Cảnh video rộng 1280 px nên tệp PNG 1600 px bị co ×0,8 ⇒ 35 × 0,8 = **28 px**, đúng ngưỡng chữ nhỏ nhất của
`DESIGN.md` §3. Đừng hạ về 32 px (ra 25,6 px, trượt video).

| hình | nội dung (chỉ là ý, chữ trong hình theo ngưỡng trên) | trạng thái |
|---|---|---|
| H1 `h1-pipeline` | 5 bước: văn bản nguồn → 32.040 điều khoản → 4.947 quan hệ + hiệu lực → 3.190 đoạn → PostgreSQL + Qdrant | đã dựng (sketch) |
| H2 `h2-pipeline-rag` | **Pipeline RAG hai chặng (gộp H2+H3 cũ), kiểu sketch**: (1) *Bước 1 — đánh chỉ mục*: 50 văn bản → 3.190 đoạn trích → `Vietnamese Embedding` → Qdrant, nhánh 3.190 → Quan hệ/hiệu lực → PostgreSQL. (2) *Bước 2 — trả lời*: Câu hỏi → Cổng Jev → Phân tích câu (`DeepSeek`) → BM25 ∥ Ngữ nghĩa → Gộp RRF → Jev xếp lại 20 → Tra cấu trúc → 10 đoạn trích → Sinh trả lời (`DeepSeek V4.1 Flash`) → Kiểm trích dẫn (nét đứt) → Trả lời; ghi chú “trượt: sinh lại 1 lần” | đã dựng |
| H3 `h3-tien-do` | 8 giai đoạn: thanh khoảng dự kiến, màu theo trạng thái, mốc 08/11 và 20/11 | đã dựng |

- Jev vẽ nhãn **“đang bật”** ngay trong khối: từ ADR-0030 (08/11/2026) nó là **bước xếp lại mặc định**
  của truy hồi và cả cổng quyết định đầu lượt. Không còn nét đứt "mặc định tắt".
  video, **không** ghi dưới hình.
- **Không** vẽ deploy (repo chưa có tệp nào), **không** vẽ ảnh giao diện.
- **Không** nhắc kho 30 câu trả lời dựng sẵn.

## 5. Video (5–6 phút)

| # | mục | thời lượng | nội dung chốt |
|---|---|---|---|
| 1 | **Tổng quan đồ án** | 0:00–0:45 | Bài toán (tra luật giao thông khó: số hiệu sửa đổi liên tục, một quy định rải nhiều văn bản, câu đời thường không khớp từ ngữ luật) → sản phẩm (chatbot trả lời **kèm trích dẫn nguyên văn điều khoản**) → mục tiêu bốn RQ |
| 2 | **Quá trình làm đồ án** | 0:45–1:55 | Mốc ở §7, mỗi mốc một dòng trên hình: 14–22/09 baseline cuộc thi → 05–07/10 P0 → 06–12/10 P1 corpus → 09–15/10 P2 → 13–20/10 P3 (chốt mặc định) → 31/10 gold một lượt → 01–07/11 P6 → 08/11 kiểm chứng độc lập → 20/11 freeze |
| 3 | **Bốn RQ** | 1:55–4:25 | Mỗi RQ ~35 s: câu hỏi → quyết định gì → **1 số chính + 1 hạn chế**. RQ1 nói giá của S3a (MRR 0,3797 so 0,5362, p=0,004); RQ2 nói Jev là bước xếp lại mặc định (R@10 0,8825 so 0,8000 trên 95 câu gold, p=0,000); RQ3 nói **chưa kết luận được**; RQ4 nói **equal-token Δ≈0** |
| 4 | **Kiến trúc đang chạy** | 4:25–5:15 | H2 (pipeline RAG hai chặng, 2 ngưỡng). Nói rõ: FastAPI + React, PostgreSQL 16.15 (8 bảng), Qdrant 1.19.2 (3.190 điểm), BM25 tự viết, embedding 1024 chiều, LLM qua API, Jev **đang bật: bước xếp lại mặc định + cổng quyết định**, 1.075 test. **Không** quay giao diện, **không** nói deploy |
| 5 | **Tiến độ so với kế hoạch** | 5:15–6:00 | H3: 4/4 RQ có số · 1/4 chương · **77/84** đầu việc đã đóng (số tại lúc dựng video; PDF đã nộp 10/11 giữ 72/83) · ba chương RQ1/RQ2/RQ4 viết sau đóng băng · việc chờ chủ dự án (nguồn LLM cho bản public, dọn `reference/` 257 MB đang được git theo dõi) |

Mã phương án trong các bảng của tệp này (`S3a`, `b2s1s3a`, `rc20`, A3…) **chỉ để tra số**: không đọc lên,
không in vào hình, không viết vào lời bình. Dịch theo bảng quy đổi ở §2 trước khi viết.

Luật riêng của video:

- **Chữ trên hình ≤ 12 từ mỗi cảnh**, tiêu đề cảnh ≤ 6 từ, cỡ chữ lớn đọc được trên điện thoại. Không footnote,
  không chân slide ghi chú, không dòng mẫu số ở đáy. Mẫu số và ngày đo nói trong lời bình khi cần.
- Lời bình **không đọc lại bảng**: mỗi cảnh tối đa **2 số**; số còn lại để trên hình cho người xem tự đọc.
- Không cảnh nào dài quá 40 s.
- **Nêu đủ số "chưa đủ lực"**, kèm **một cảnh ngắn ≤ 25 s về đính chính P3-18** trong mục 3: hàng R2 từng chạy
  20 ứng viên thay vì 10 như đăng ký, đã sửa code, kết luận "R2 không qua" không đổi. Đây là điểm mạnh — nhóm tự
  bắt lỗi của mình.
- Dùng lại **cấu trúc** của `slide-video/` (Remotion 4.0.541, `Deck.tsx` + `src/data/narration.json` +
  `scripts/tts.py` ghi `src/data/audio.json`) nhưng **trong thư mục mới**, không sửa `slide-video/`.

## 6. Bảng nguồn số (đọc đúng tệp, đừng chép từ trí nhớ)

| số | giá trị | nguồn |
|---|---|---|
| RQ1 gold: `b2` / `b2s1` / `b2s1s3a` | R@10 0,7000 / 0,8053 / 0,8000; MRR 0,5362 / 0,6587 / 0,3797 | `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:105-135` |
| RQ1 giá của S3a | ΔMRR −0,1565, p=0,004 | cùng bảng trên, hàng `S1+S3a` |
| RQ1 đính chính P3-18 | R2 pool 10: R@5 0,4196 · R@10 0,4804 · MRR 0,3673 | `.scratch/p3-retrieval-seam/issues/18-…md` §"Đính chính 08/11/2026" |
| RQ2 dev (255 câu, pool 20) | R@10 `b2` 0,4667 · `b2r1` 0,5255 · `b2r2` 0,4882; p50 `b2r1` 11 147 ms | `.scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md:42-48` |
| RQ2 hàng Jev | `rc20` R@10 0,5353 · $0,37/1.000 câu · p50 cả lượt 904,3 ms · `degraded` 0 | `.scratch/p6-measurement/issues/07-rq2-rj-row.md:228` |
| RQ2 mặc định mới (08/11) | dev 255: R@10 0,7314 so 0,7020 (+0,0294 p=0,016) · gold 95: R@10 **0,8825 so 0,8000** (+0,0825 p=0,000), MRR **0,4630 so 0,3797** (+0,0833 p=0,000) · hạ cấp 0/255 và 0/95 · $0,374 và $0,337/1.000 câu | `docs/adr/0030-jev-default-on-and-rerank-replacement.md:29-52` (raw: `artifacts/p6-jev-default/`) |
| RQ3 | số ngoài chunk 0,025→0,000; số đúng 0,610→0,583; +0,0229 [−0,0044;+0,0618] p=0,132 | `.scratch/p4-answer-product/gold-100/RESULTS.md:26-36` |
| RQ4 dev | A3−A0 R@10 +0,1549 [+0,1039;+0,2118] | `.scratch/p6-measurement/issues/04-dev-ablation-5-arms.md:265` |
| RQ4 gold | +0,0632 [−0,0246;+0,1421]; equal-token Δ≈0 | `.scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md:92,118,141` |
| Bảng 8 nhóm × ba nhãn | 7/8 `đã đo`; `ops` có instrumentation; TTFT `không đo được` | `.scratch/p6-measurement/issues/09-eight-group-status-table.md` |
| Corpus | 50 văn bản · 32.040 provision · 4.947 quan hệ · 3.190 chunk · mã `2026-10-08@bfc575b04422` | `docs/corpus/artifacts/{documents,provisions,relations,chunks}.jsonl` |
| Sản phẩm | **1.075** test · 55 tệp `.py` / 15.047 dòng | `uv run --extra dev pytest --collect-only -q` (13/11/2026); `src/` — bản nộp 10/11 ghi 1.073 |
| Nội bộ, **không đưa vào báo cáo/video** | 30/30 câu trả lời dựng sẵn đã duyệt (đường đi tắt của backend) | `data/prebuilt/answers.jsonl` |
| Ticket | 84 = 74 `done` + 3 `wontfix` (77 đóng) + 7 mở (5 `ready-for-agent`, 2 `ready-for-human`) — **11/11**; hình H3 và PDF đã gửi giữ **72/83** (đúng tại thời điểm nộp 10/11) | `.scratch/*/issues/*.md`, dòng `**Status:**` |
| Chi phí đã tiêu cho đo | P6-07 $0,511/$0,65 · hàng Jev tổng $0,7012 · red-team $0,029 | ticket 07, `TODO.md` §Đã chốt 06/11, `p4-…/13-…md:67` |

## 7. Mốc thời gian (cho mục 2 của video)

| ngày | mốc |
|---|---|
| 14–22/09 | Baseline cuộc thi UIT-DSC 2026: Recall 0,9440 public · 0,9353 private (2 080 câu), hạng 8 — `weekly-2026-10-10.md` §5.1 |
| 05–07/10 | P0: BM25X trượt 3 cổng ⇒ tự viết BM25; VRAM fp16 đỉnh 2 174 MB |
| 06–12/10 | P1: corpus chốt — 50 văn bản / 32.040 provision / 4.947 quan hệ / 3.190 chunk |
| 09–15/10 | P2: harness metric + dev set 255 câu, gold 100 câu |
| 13–20/10 | P3: 10 hàng ablation, chốt mặc định `b2s1s3a` (ADR-0020) |
| 31/10 | gold-100 chạy một lượt duy nhất (ADR-0009) |
| 01–07/11 | P6: RQ4 5 arm · lưới `rc` · hàng Jev ($0,7012) · bảng 8 nhóm duyệt 07/11 |
| 08/11 | Kiểm chứng độc lập P3-18: 4/4 ĐẠT, bắt lỗi R2 chạy pool 20 |
| 20/11 | Freeze feature |

## 8. Môi trường & lệnh

- **Engine LaTeX**: `fontspec` bắt buộc XeTeX/LuaTeX, **không** dùng `pdflatex`.
  - Máy Arch: `~/.local/bin/tectonic -X compile main.tex` (0.17.0, bản tĩnh); font Arial có sẵn (`ttf-ms-fonts`).
  - Máy Ubuntu: `latexmk -xelatex -synctex=1 -interaction=nonstopmode -file-line-error -outdir=. main.tex`
    (TeX Live có sẵn `xelatex`/`latexmk`; recipe đã ghim ở `.vscode/settings.json`). Không có Arial thì `main.tex`
    tự rơi về `Liberation Sans`; `pdffonts` ra `LiberationSans*`, vẫn đúng 6 trang, 0 tràn bảng.
  `scripts/export_report.py` (Markdown → docx → PDF) **tạm ngưng dùng** cho đợt này.
- Có sẵn: `node v26.13.0`, `chromium` (`/usr/bin/chromium`), `ffmpeg n9.0.2`, GPU GTX 1660 SUPER 6 GB,
  VieNeu-TTS ở `~/coding/VieNeu-TTS/.venv`.
- TTS: `~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py` (mẫu ở `slide-video/scripts/tts.py` — **đọc**,
  không sửa).
- Render: `npx remotion render <Composition> out/<ten>.mp4 --scale=1.5` (1920×1080 từ 1280×720).
- Kiểm PDF: `pdfinfo` (số trang), `pdffonts` (font nhúng: `ArialMT*` hoặc `LiberationSans*`, đều `emb=yes`),
  `pdftoppm -r 110 -png` (soi 6 trang).

## 9. Định nghĩa "xong"

- [ ] `main.pdf` **đúng 6 trang**, font **nhúng** (`ArialMT*`, hoặc `LiberationSans*` khi máy không có Arial),
      không tràn bảng, không chữ tiếng Việt mất dấu.
- [ ] Mỗi bảng: caption một dòng có mẫu số, không footnote, không dòng ghi chú dưới bảng.
- [ ] Đủ **3 hình** H1–H3: mỗi hình ≤ 60 từ, chữ ≥ 35 px, không footnote, không legend, không ghi chú dưới hình.
- [ ] Không còn cụm kỹ thuật nào đọc lên được: đã dịch hết theo bảng quy đổi ở §2 (không `provision`, `chunk`,
      `ablation`, `biến thể`, mã phương án).
- [ ] Mỗi con số trong báo cáo và trong lời bình tra ngược được về `nguon-so.md`; **không** có `ADR`/`PLAN`/ticket/
      `path:line` trong PDF và lời bình.
- [ ] 4 RQ đều có: câu hỏi · quyết định gì · một bảng · một câu kết luận · chỗ chưa kết luận được.
- [ ] Video 5–6 phút, lời bình tiếng Việt nghe được, 1920×1080, không quay giao diện.
- [ ] Mỗi cảnh video: ≤ 12 từ chữ trên hình, tiêu đề ≤ 6 từ, ≤ 2 số trong lời bình, dài ≤ 40 s, cỡ chữ
      ≥ 64/40/28 px (`DESIGN.md` §3). Kiểm bằng cách xem lại trên màn hình điện thoại.
- [ ] Không tệp nào bị đổi tên/di chuyển (trừ tệp PDF nộp); `git status` chỉ thêm tệp mới trong `docs/reports/` và
      thư mục video.
- [ ] Không có `.env`, key, token trong bất kỳ tệp nào được tạo.
