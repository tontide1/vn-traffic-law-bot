# 07a: Pipeline đo faithfulness trên 100 câu dev (AFK)

**Status:** done (16/11/2026)
**Blocked by:** None - can start immediately
**Chạy trên:** Arch (gọi API).

**What to build:** danh sách **100 qid cố định** commit trong repo (kèm seed + luật chọn) để tái lập; sinh lại câu trả lời ở chế độ có kiểm
trích dẫn, **lấy câu trả lời + Bằng chứng + trích dẫn từ luồng SSE** (không sửa `answer/turn.py`), lưu thành tệp JSONL có text; chấm bằng
model **khác** model sinh (ghi tên model vào Comments) theo **rubric ba mức đã đăng ký trong addendum ADR-0032**; xuất bảng tỷ lệ ba mức
kèm mẫu số và danh sách ca judge gán nhãn + lý do ngắn.

**Tiêu chí:**

- [x] Tệp 100 qid committed (seed + luật chọn ghi trong tệp); chạy lại lấy đúng tập con đó.
- [x] Mỗi câu lưu: câu trả lời, Bằng chứng, trích dẫn, nhãn 3 mức, lý do ngắn; ghi model generator + model judge + ngày.
- [x] Câu không có mệnh đề pháp lý (từ chối/xã giao) ghi riêng, không tính vào ba mức.
- [x] Chi phí `usage.cost` ghi lại; vượt $0,15 ⇒ dừng báo chủ dự án.
- [x] Xuất 20 câu mẫu ngẫu nhiên (seed cố định) thành tệp chấm tay cho 07b, kèm cột "nhãn của judge" để người chấm mù không thấy trước.

## Comments

### 16/11/2026 — đăng ký trước, số của lượt chấm, và một lỗi harness phải sửa giữa lượt

**1. Đăng ký trước (ghi trước khi xem nhãn nào).** Danh sách câu: `docs/gold/faith-100-qids.jsonl`, seed
`20261116`, luật chọn ghi trong **từng dòng** của tệp (`chon`): nối 6 tệp dev set theo đúng thứ tự
`devset-v1`, `-colloquial`, `-compound`, `-llm`, `-llm-addr`, `-llm-ref` (256 dòng), đánh số 1..N trong từng tệp,
`random.Random(20261116).sample(pool, 100)` rồi xếp lại theo số thứ tự. qid = `"<tệp>:<dòng>"`. Chạy lại kiểm bằng
`scripts/eval_faithfulness.py verify` (so **byte** với tệp đã commit). Rubric: ba mức của A9 + nhãn `khong_co_menh_de`
ghi riêng. Judge: `z-ai/glm-5.3-flash` — **khác** model sinh `deepseek/deepseek-v4.1-flash-1017`; chọn theo giá đo
trước trên đúng 2.700 token Bằng chứng: glm $0,000135/lượt so `google/gemini-3.5-flash-lite` $0,0009 (**6×**),
`qwen/qwen3.7-flash` $0,00016 nhưng 5,5 s và phải nới trần token vì thinking. Trần chi phí $0,15 (chủ dự án duyệt).

**2. Số (lượt chấm cuối, sau khi sửa harness ở mục 4).** Model sinh `deepseek/deepseek-v4.1-flash-1017` (95/95 lượt
trả lời; 5 lượt Từ chối không có model sinh). Judge `z-ai/glm-5.3-flash`, prompt sha256
`e53394bd24b58a86…` (đóng băng trong script; `judge.prompt_sha256` ghi ở từng dòng).

| Mức | Số câu | Tỷ lệ / mẫu số ba mức |
|---|---:|---:|
| `du_can_cu` — mọi mệnh đề pháp lý đều có trong Bằng chứng | 92 | 1,0000 |
| `thieu_can_cu` — có mệnh đề không có căn cứ | 0 | 0,0000 |
| `trai_bang_chung` — có mệnh đề trái Bằng chứng | 0 | 0,0000 |
| **Mẫu số ba mức** | **92** | |

Ngoài ba mức: **5** lượt Từ chối (analyzer xếp `ngoai_pham_vi`, không lớp chặn nào của ADR-0025) + **3** câu
`khong_co_menh_de` (2 câu trả đúng chuỗi cố định "không tìm thấy căn cứ", 1 câu kết luận từ chối). Không câu nào
`answer_warning`, `degraded=0`, `cost_unknown=0`, chế độ `g1` cho cả 100. Danh sách ca + lý do: bảng trong
`docs/research/faithfulness-100.md` (sinh từ artifact, không chép tay).

**3. Chi phí.** Giữ lại trong artifact: sinh **$0,043923** + chấm **$0,027702** = **$0,071625**. Tổng **đã tiêu** cả
ticket (gồm phần phải bỏ khi sửa harness + 3 lượt đối chứng âm) ≈ **$0,093** — dưới trần $0,15.

**4. Lỗi harness phải sửa giữa lượt — đọc số ở mục 2 là số sau khi sửa.** Bản đầu của script chỉ đưa `noi_dung` của
chunk vào đầu vào judge, **bỏ `ghi_chu` (Ghi chú hiệu lực)** — thứ nằm trong Bằng chứng và generator **đã nhìn thấy**
(`answer/turn.py:371` truyền `evidence.notes`). Hệ quả: 12/95 câu bị judge gán `thieu_can_cu`/`trai_bang_chung` chỉ vì
câu trả lời nói "quy định này đã bị sửa đổi" trong khi judge không thấy ghi chú xác nhận đúng thế. Đo lại 12 câu đó
(đều có 2–8 ghi chú, ví dụ `devset-v1-llm:30`: "Điều 20 Khoản 5 Điểm m — 168/2024/NĐ-CP đã bị sửa đổi bởi Điều 7
Khoản 1 — 238/2026/NĐ-CP"): sinh lại + chấm lại với ghi chú ⇒ **11 `du_can_cu` + 1 `khong_co_menh_de`**, 0 câu
`thieu_can_cu`/`trai_bang_chung`. Vậy con số "11/93 không trung thực" của lượt đầu là **artefact của harness**, không
phải của model; đã bỏ. Hệ quả còn lại, phải nêu khi đọc số: **88 câu còn lại được chấm khi judge chưa thấy ghi chú**
(chúng không nêu mệnh đề về hiệu lực ⇒ ghi chú không đổi được nhãn của chúng; ghi chú chỉ nói về sửa đổi/bãi bỏ nên
một mệnh đề loại đó luôn hiện ra với judge như "không có căn cứ" và rơi vào nhóm 12 câu đã sửa). Dư địa còn lại: câu
khẳng định "còn hiệu lực" trong khi ghi chú nói đã bãi bỏ — không thấy ca nào ở lượt này.

Lỗi thứ hai cùng gốc, sửa luôn: `POST /api/auth/login` thành công nhưng cookie phiên đặt cờ `Secure` nên httpx không
gửi qua `http://` ⇒ 100 lượt đầu chạy **guest** (không lưu hội thoại, mất `payload.events` trong DB, và hàng đợi
guest của máy demo đặt `GUEST_HOURLY_LIMIT=200` nên không ai báo lỗi). Script nay gửi lại đúng token qua header,
kiểm bằng `/api/auth/me`, ghi `tai_khoan` từng dòng và **dừng** nếu lượt thành guest dù đã đăng nhập.

**5. Đối chứng âm (judge có phân biệt được không).** Thêm vào câu trả lời thật một mệnh đề bịa ("phạt tiền
20.000.000 đồng và tước giấy phép 06 tháng") rồi chấm lại 3 câu (1 câu Bằng chứng 14,8k ký tự): **3/3** đổi sang
`thieu_can_cu` kèm lý do trỏ đúng mệnh đề bịa; thêm một mệnh đề trái Bằng chứng ⇒ `trai_bang_chung`; câu từ chối ⇒
`khong_co_menh_de`. Nên 92/92 mức 1 **không** phải do judge gắn bừa: theo định nghĩa đã đăng ký, một mệnh đề chỉ cần
có căn cứ ở **bất kỳ** chunk nào của Bằng chứng, và Bằng chứng ở đây 10 chunk (7–15k ký tự) sau khi đã qua Kiểm tra
trích dẫn + sinh lại.

**6. Tái lập.** Cùng câu hỏi chạy hai lần: **9/10 chunk trùng**, phần đuôi đổi chỗ (JEV rerank bật trong app) ⇒ câu
trả lời không tất định từng byte; đừng so byte giữa hai lượt, chỉ so nhãn. 5 câu Từ chối đều là analyzer xếp
`ngoai_pham_vi` (câu đời thường/0-hit và câu hỏi về thủ tục chung), không câu nào do lớp 1/3/4.

**7. Chưa làm (chuyển ticket).** (a) `07b`: 20 câu đã xuất **mù nhãn** (`artifacts/p10-07a/cham-tay-20.md`) + nhãn
judge ở tệp riêng (`cham-tay-20-nhan-judge.json`), seed `20261117`; vì cả 92 câu đều mức 1 nên mẫu 20 chỉ đo được
**chiều judge dễ dãi** (người chấm có tìm ra mệnh đề thiếu căn cứ mà judge bỏ qua không), không đo được chiều ngược
lại — nêu rõ khi báo đồng thuận. (b) Ô `Faithfulness` trong `docs/research/metrics.md` vẫn `không đo được` với lý do
"chưa có danh sách qid cố định… chưa có judge chạy" (chuỗi cứng ở `scripts/export_metrics.py:365`); lý do đó **đã
sai** sau ticket này — sửa ở ticket refresh registry, không sửa tay ở đây.

Lệnh chạy lại (một lệnh, gồm cả ba khâu):
```bash
OPENROUTER_API_KEY=$(docker exec vn-traffic-law-bot-api-1 printenv OPENROUTER_API_KEY) \
  uv run python scripts/eval_faithfulness.py all --register 2 \
  --out-dir /home/tontide1/coding/vn-traffic-law-bot/artifacts/p10-07a
```
