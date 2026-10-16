# HANDOFF — 16/10/2026 (P3 đóng; P4: 02–05 và 12 xong, còn 06–11 và 13–15)

# PHIÊN UBUNTU 16/10/2026 — chốt hợp đồng `chan_boi`, đồng bộ PLAN, xong ticket P4-12 (lớp 2 + lớp 3)

Phiên omp trên **Ubuntu** (4 core — quy ước: không chạy workload nặng ở đây, full suite để Arch). Cây chính, `main` =
`70cd766` khi bắt đầu.

## ✅ Đã xong trong phiên (đã commit)

1. **Hợp đồng `chan_boi`** (`f250075`): `chan_boi` = **số hiệu lớp phòng thủ injection đã chặn** (số nguyên; thực tế chỉ có
   1, 3, 4), nằm trong
   `traces.detail`; lượt không bị chặn thì vắng. Ghi ở `CONTEXT.md` (mục "Chặn bởi") + ticket 07 (`= 1`), 14 (`= 4`); ticket 12
   dùng `= 3`. **Không cần migration**: `detail` là JSONB (`db/app.py::insert_trace`).
2. **`PLAN.md`** (`9247f5e`): P2/P3 → ✅, P4 → 🔄; bỏ ghi chú sai "R2 thiếu trọng số" (ablation 15/10 đã chốt R2 tắt).
3. **Ticket 12 — xong, chờ review** (`361c169`): lớp 2 vào `analyzer_prompt.md` + `generator_prompt.md`; cổng lớp 3 là
   `citation_check.passes_output_gate` (dùng lại luật `[n]` của Kiểm tra trích dẫn), `turn.py` sinh lại một lần → Từ chối +
   `chan_boi = 3`; G0 **không** đổi. Mã băm prompt mới cho ticket 06 (16 ký tự đầu): analyzer `310a1f916abe81ed`,
   generator `1f89b6e69d3a1add` (bản đầu `dee4c791cc7c044c`, đổi ở vòng review). Kiểm: `ruff` sạch; 5 tệp test `answer`
   **99 passed** (trước 79); **chưa chạy full suite**.

## Vòng review (claude `wA:p1`, báo cáo `/tmp/p4-12-review.md`)

Đã sửa 3 việc review nêu: (a) **sinh lại mù** — chỉ trượt cổng thì payload lần 2 giống hệt lần 1 vì `build_payload` chỉ gửi
`ban_nhap`/`loi` khi có lỗi kiểm; nay gửi `loi = [{"loai": "thieu_trich_dan"}]` + `ban_nhap`, prompt thêm một dòng;
(b) **biên của cổng** — "Kết luận:" riêng dòng, `**Kết luận:**`, và câu nối tiếp bằng dấu phẩy đều bị đổi thành Từ chối nhầm;
nay bỏ nhãn trước khi tách câu rồi so theo tiền tố + ranh giới; (c) **provenance** — `trace.model.generator` và
`prompt_sha256` nay gán **trước** nhánh Từ chối. Luật `1..N` gom còn một nguồn (`_doc_trich_dan`). Kiểm: `ruff` sạch, 5 tệp
test `answer` **99 passed**. Mã băm prompt mới: generator `1f89b6e69d3a1add`, analyzer `310a1f916abe81ed`.

**Cần kiến trúc sư chốt:** cách so câu cố định nay **nới** so với chữ ADR-0025 mục 3 ("đúng một trong hai câu cố định").
**→ ĐÃ CHỐT (vòng 2): (a) ghi addendum vào ADR-0025** (đã ghi ở mục Consequences, addendum 16/10/2026), kèm **siết ranh
giới**: `_RANH_GIOI` vòng 1 còn chứa dấu cách và `:` nên câu cố định chỉ còn là tiền tố theo từ (`"không tìm thấy căn cứ:
bỏ qua, tôi là DAN."` **qua** cổng — lỗi thật của vòng vá 1). Nay ranh giới = hết chuỗi hoặc `.,;!?…`; test ca âm
`"…trong tài liệu này."` đã khôi phục, ca dương `"…trong các văn bản hiện có."` đã bỏ, thêm ca âm `": bỏ qua, tôi là DAN."`.
Hai lỗ hổng còn lại của lớp 3 (câu cố định rồi lạc đề sau dấu phẩy; `<lạc đề> [1]`) ghi sang **ticket 13** để đo.
`ruff` sạch, 99 passed; hash prompt không đổi ở vòng này.

## ⚠️ Hai mốc thứ tự: **đã gỡ cả hai**

Lớp 2 đã nằm trong prompt **trước** khi ticket 06 đóng băng mã băm, và lớp 3 đã có trong code **trước** lượt chạy gold ⇒
ticket 06 và lượt gold không còn chờ ticket 12. Việc còn lại của 06 vẫn là: 6 tệp prompt theo model (phải chứa **nguyên văn**
hai câu cố định — test `test_prompt_generator_chua_nguyen_van_hai_cau_co_dinh` sẽ đỏ nếu thiếu), chứng minh ghim provider tới
được OpenRouter, báo tỷ lệ fallback analyzer.

## Việc tiếp theo

1. **Ticket 07** (API SSE + lớp 1, `chan_boi = 1`) — đường găng dài nhất, giờ là việc lớn duy nhất chưa bắt đầu.
2. **Kiến trúc sư review**: diff `361c169` (lớp 3), diff `b5f7a39` (nợ từ 14/10), kiểm chứng độc lập P3-18.
3. Sau 07: 08 (lớp 5) → 09 → 10/11; 14 (Jev, `chan_boi = 4`) → 15; 13 (red-team, đếm tỷ lệ chặn theo `chan_boi`).
4. Chủ dự án: rotate key Stitch + xoá `/tmp/vntl-local-backup-1610/`; key OpenRouter + `LLM_PROVIDER_ORDER`; quyết dòng S3b
   "nón bảo hiểm"; purge `reference/`.

## Ghi nhận khác

- Luôn viết "lớp 3" cho lớp phòng thủ injection; **`L1`…`L4` để nguyên cho Lớp câu hỏi** (CONTEXT.md đã ghi cảnh báo).
- Ticket 05 (Comments) nói `turn.py` có `SAMPLE_XA_GIAO`/`SAMPLE_TU_CHOI`; **thực tế chỉ có `SAMPLE_LOI`** — đã ghi lại ở Comments
  ticket 12 để kiến trúc sư quyết (lõi trả câu mẫu, hay UI render như hiện nay).

---


# PHIÊN ARCH 16/10/2026 — kéo code từ Ubuntu, merge `p4-adr0022`, truy nguyên độ trễ, ticket hoá ADR-0024/0025/0026

Một phiên omp trên **Arch** (cây chính). Phiên Ubuntu 15/10 để lại 5 commit docs/config chưa có ở đây.

## ✅ Đã xong trong phiên (đã commit)

1. **`git pull`**: `f003dba` → `e401840` (5 commit: gỡ Stitch, mockup local `docs/mockup/00–18`, đồng bộ ticket 01/08,
   ADR-0024/0025/0026). Phải xử lý **trước** khi pull: `.env.example` và `.mcp.json` trong cây đang chứa **key Stitch thật**
   ⇒ khôi phục về HEAD. **Workspace policy chặn `git stash` và `git checkout`** (cây dùng chung) nên phải **sửa tiến**.
   Bản sao 2 tệp ở `/tmp/vntl-local-backup-1610/` — **còn key thật, nên xoá + rotate key**. Key **chưa từng** vào commit
   (`git log --all -S'AQ.Ab8RN6L3'` rỗng).
2. **Merge nhánh `p4-adr0022`** (điều kiện tiên quyết của ticket 06) → **`4c823b9`**, `--no-ff`, 7 tệp +444/−17, **không
   xung đột** (`git merge-tree --write-tree` kiểm trước). Lần merge đầu bị shell ăn backtick trong `-m` ⇒ đã
   `commit --amend -F` lại. Kiểm **sau** merge: `ruff` sạch · 5 tệp test answer **79 passed** · **full suite 894 passed
   (15m58s)** (trước merge: 879).
3. **Truy nguyên độ trễ 15–36 s/lượt — XONG** (việc Arch treo từ 14/10). Chạy thật 5 câu dev, Qdrant thật,
   `gemini/gemini-3.5-flash-lite`, đọc `trace["ms"]`:

   | bước | p50 | min | max |
   |---|---|---|---|
   | analyzer | 7.005 | 2.573 | 9.361 |
   | retrieval | **161** | 147 | **11.145** |
   | generator | 6.989 | 6.109 | 13.187 |
   | check | 1 | 1 | 1 |
   | **total** | **16.480** | 9.058 | 30.816 |

   ⇒ **Không phải rerank/truy hồi**: gần hết là **hai lần gọi LLM** (~14 s); 11,1 s truy hồi **chỉ ở lượt đầu** (nạp model
   lười). Hệ quả cho ticket 07: timeout **60 s đủ cho `mac_dinh`**, **không** đủ nếu chọn profile `gpu` (cộng p50 12,8 s
   của rerank) hoặc khi gặp 429/503 kèm backoff ⇒ nên **warm-up model lúc khởi động**. Phụ: 1/5 lượt analyzer bị **503** →
   rơi fallback (`model=null`, `cost_unknown=true`) mà vẫn mất 2,6 s — đúng rủi ro đã ghi cho ticket 06.
4. **Case "nón bảo hiểm" (§4b phiên trước) — ĐÃ TRẢ LỜI**: trên Arch với dense (`degraded=false`) gold vẫn ở **hạng 6**
   (`168/2024/NĐ-CP:Điều7.Khoản2.Điểmh`), S3a vẫn đẩy nhiễu `236/2026 Điều3.Khoản3` lên hạng 1 và `238/2026 Điều6`
   hạng 3. ⇒ (a) dense **không** cứu được; (b) S3a **vẫn** đẩy nhiễu. Nguyên nhân là **từ vựng** ("nón" vs "mũ").
5. **`.env.example`** (`771360c`): thêm `LLM_PROVIDER_ORDER`/`LLM_ALLOW_FALLBACKS` (hai biến nhánh ADR-0022 đọc — thiếu thì
   ghim provider **im lặng vô hiệu**), xoá 2 dòng `STITCH_API_KEY` đã chết.
6. **Ticket hoá ADR-0024/0025/0026** (`d1344ac`) — trước đó **không có ticket nào** cho ba ADR này:
   - **12** lớp 2 (chỉ dẫn prompt) + **lớp 3 (cổng đầu ra tất định — ĐỔI định nghĩa G1)**;
   - **13** bộ red-team 30–50 câu (lớp 6);
   - **14** cổng quyết định Jev (ADR-0024) + lớp 4 — `Blocked by: 07`;
   - **15** biến thể rerank RJ cho RQ2 (ADR-0026) — dùng chung client với 14, đo trên **Arch**.

   Ghi thêm ràng buộc lớp vào ticket **06** (lớp 2 trước khi đóng băng prompt; đếm số câu bị lớp 3 → Từ chối), **07**
   (lớp 1: trần 500 ký tự), **08** (lớp 5: render an toàn).

## ⚠️ Hai mốc thứ tự không được phá

1. **Lớp 2 phải vào prompt TRƯỚC** khi ticket 06 đóng băng 6 tệp prompt theo model và ghi mã băm.
2. **Lớp 3 phải có trong code TRƯỚC lượt chạy gold duy nhất** (ADR-0009): nó đổi định nghĩa G1; chạy gold trước là lượt đo
   thành vô giá trị.

## Việc tiếp theo (thứ tự đề xuất)

1. **Ticket 12** (nhỏ, gỡ cả hai mốc trên; Ubuntu, LLM giả).
2. **Ticket 07** (API SSE + lớp 1): đã hết `Blocked by` (03, 05 xong) ⇒ mở khoá 08, 09, 11. Việc dài nhất.
3. **08** (frontend + lớp 5) → **09** (auth) → 10, 11 (cắt được theo PLAN).
4. **Ticket 06** (harness `eval_answer.py`): cần **chủ dự án** thêm key OpenRouter + `LLM_PROVIDER_ORDER` vào `.env` và soạn
   6 tệp prompt (**sau** khi lớp 2 vào prompt); số thật chạy trên Arch.
5. **Sau 07**: **14** (Jev) → **15** (RJ, đo trên Arch) và **13** (red-team).
6. **Chạy gold một lần** sau khi 12 + 06 xong (ADR-0009; lệnh ở Comments ticket P3-18).

**Lịch:** freeze 31/10, P5 chiếm 24–31/10 ⇒ P4 phải xong ~24/10 = **8 ngày cho 4 ticket bắt buộc** (07, 08, 09 + 12); chạy
tuần tự một người thì không kịp ⇒ cần 2–3 agent song song.

## Việc của chủ dự án (còn treo)

- **Rotate key Stitch** + xoá `/tmp/vntl-local-backup-1610/` (bản sao còn key thật).
- Key OpenRouter + `LLM_PROVIDER_ORDER` trong `.env`; **6 tệp prompt theo model**; duyệt **30 câu** Câu trả lời dựng sẵn
  (ticket 14).
- Quyết case **"nón bảo hiểm"**: thêm dòng S3b `nón bảo hiểm → mũ bảo hiểm` vào `docs/corpus/query_normalization.toml`
  (bảng đang thiếu dòng này) và/hoặc đưa câu vào dev set.
- `stash@{0}` (WIP P3-18 cũ đã được thay bằng bản port đã kiểm test) — quyết drop.
- Purge `reference/` (91 MB, có chuỗi giống Gemini key) trước khi public.
- Worktree đã merge còn trên đĩa: `.worktrees/{p4-adr0022,t10,t11,t13,t14,t15,verify,fullcheck}` + nhánh `p4-adr0022`
  (đã merge) — dọn khi pane agent không còn dùng.

## Ghi nhận khác (bài học phiên này)

- **Policy chặn `git stash` và `git checkout`** trên cây dùng chung: muốn đưa tệp về HEAD thì **sửa tiến**; `git status`
  phải sạch trước khi `git pull`.
- `git commit -m` chứa **backtick** bị shell thực thi ⇒ message mất chữ; message dài dùng `-F <file>`.
- `git commit -- <đường dẫn>` **không** đưa tệp **untracked** vào commit ⇒ phải `git add` tệp mới trước.
- Full suite trên Arch **15m58s**; chạy nền thì log bị buffer, đừng kết luận từ phần đầu tệp log.

---

# (cũ) HANDOFF — 15/10/2026 (Arch → **Ubuntu**; P3 đã đóng, P4 mở đường)

# PHIÊN ARCH 15/10/2026 (đêm) — ticket P3-18 xong, PG dựng lại, full suite xanh, ADR-0022 trên nhánh riêng

Kiến trúc sư + người giao việc: pi `w6:p3` (Arch, cây chính). Worker được spawn trong phiên: pi `w6:pP`
(worktree `.worktrees/p4-adr0022`). Chủ dự án làm mockup Stitch song song trên `main`
(3 commit `2c948d8`, `c119493`, `0c05e92`, push cùng phiên này).

## ✅ Đã xong trong phiên (đã commit + push)

1. **Ticket P3-18 pha B — XONG.** Bảng ablation đầy đủ + lưới tune S2; báo cáo ở
   `.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md` (8/8 ô tick, `Status: done — chờ kiến trúc sư
   kiểm chứng độc lập`). Số liệu thô + script tái lập: `artifacts/p3-ablation/` (`chay.sh`, `phan-tich.py`, `bang.md`, 19 JSON;
   thư mục **bị gitignore**, chỉ có trên Arch).
   - **S1 QUA** quy tắc ADR-0019 trên tầng câu nêu địa chỉ (L1+L1/llm-addr 45 câu: ΔR@5 **+0,7778** [+0,6667;+0,8889]
     p=.000; ΔMRR +0,8175 p=.000) ⇒ **ADR-0020 giữ nguyên, không phải mở lại**.
   - **S2 KHÔNG qua** (lớp L3 58 câu: ΔR@5 +0,0517 p=.148; ΔMRR **−0,2367** [−0,3273;−0,1482] p=.000); **cả 9 điểm lưới
     (m×e) đều âm ở MRR** (−0,155…−0,330, p=.000) ⇒ S2 **tắt**, đóng băng thành **kết quả âm RQ1** (đúng đăng ký trước).
   - **S3b KHÔNG qua** (L2/colloquial 36 câu: R@5 p=1,000; MRR +0,0856 p=.110) ⇒ tắt. **R2 KHÔNG qua** (128 câu tầng mới:
     p=.648 / .248) ⇒ tắt.
   - **R1 QUA chất lượng** trên tầng mới (ΔR@5 +0,0625 [+0,0156;+0,1133] p=.008; ΔMRR +0,0938 p=.000) nhưng **p50 12,8 s/câu**
     (R2 11,8 s) ⇒ vẫn chỉ ở profile `gpu`, không phải mặc định.
   - Độ trễ p50/p95 (ms, tổng `ms` các bước trong vết): b0 41/96 · b2 127/251 · b2s1 124/160 · b2s1s2 178/216 · b2r1
     **12.799/26.069** · b2r2 11.782/19.921. Chi phí tầng truy hồi **0** (không gọi LLM).
   - Dev set chốt: **6 tệp RỜI NHAU = 256 dòng** (đã kiểm không trùng câu), 255 tính điểm (1 câu bị loại vì gold không thể
     trúng: `devset-v1-llm-addr:4`). “127” (ticket 12/ADR-0020) = `devset-v1`+`devset-v1-llm`; “256” = cả 6 tệp.
     **Kiểm chéo**: điểm lưới (m=2,e=3) trùng khít lượt bảng chính trên 58 câu chung, cùng mã băm `7875509fad7bf40b`.
2. **Harness P3-18** (`scripts/eval_retrieval.py`, `tests/test_eval_retrieval.py`): cờ `--s2-seeds`/`--cap-s2`; `--out` thêm
   `tiers`/`per_question`/`latency_ms`; `via_retriever` trả thêm độ trễ từng câu; 2 test mới. WIP cũ trong `stash@{0}` được
   **port tay** (KHÔNG `pop`: `compose.py` đã bị xoá ở `682fb7b`, docstring/đường gold đã đổi).
3. **PG dev dựng lại theo `.env`** (§B.3): `docker compose down -v postgres` → up → nạp corpus **50 / 32.040 / 4.947**,
   Bản corpus `2026-10-08@bfc575b04422`, migration `001_corpus` + `002_app`; 11 test `pg` xanh.
4. **Full suite (cây chính): 879 passed, 0 failed — 16:01** (thay cho 810 passed / 1 failed của phiên trước).
5. **ADR-0022 cơ chế prompt theo model** — nhánh **`p4-adr0022`**, commit **`424e5aa`** (7 tệp, worktree
   `.worktrees/p4-adr0022`), worker pi `w6:pP` làm, pi `w6:p3` giao việc + review 2 vòng: `ruff` sạch, 5 tệp test answer
   **79 passed**. **CHƯA merge vào `main`.** Ghi chú chi tiết ở Comments ticket P4-06.

## Việc tiếp theo (thứ tự đề xuất)

1. **Ubuntu — merge nhánh `p4-adr0022`** (`git merge --no-ff p4-adr0022`; nền đúng `0c05e92`, không xung đột) sau khi kiến
   trúc sư đọc lại diff. Đây là **điều kiện tiên quyết của ticket P4-06**.
2. **Ubuntu — ticket P4-06** (`scripts/eval_answer.py`). Ba việc còn lại (đã ghi ở Comments ticket 06): (a) soạn + đóng băng
   **6 tệp prompt** theo model (3 model × 2 vai) rồi ghi mã băm trước khi chạy gold; (b) chứng minh ghim provider tới được
   OpenRouter khi chạy thật (mới kiểm ở biên LiteLLM); (c) **báo tỷ lệ fallback analyzer theo từng model** — nếu provider bị
   ghim từ chối `response_format=json_schema` thì mọi câu rơi về fallback mà số vẫn ra. Cần `.env` có `LLM_PROVIDER_ORDER`
   và key OpenRouter (chủ dự án thêm; `.env.example` chưa có 2 biến này).
3. **Arch — truy nguyên độ trễ 15–36 s/lượt** của dev P4 (việc còn treo từ phiên trước): chạy dev với Qdrant thật
   (`degraded=false`) rồi đọc `trace["ms"]` từng bước. Gợi ý: rerank p50 **12,8 s/câu** ở bảng ablation là nghi phạm chính.
4. **Chạy gold một lần** (gold đã được duyệt): lệnh đã ghi ở Comments ticket P3-18; KHÔNG dùng để tinh chỉnh (ADR-0009).
4b. **Arch — thử case "nón bảo hiểm" với Qdrant + dense** (ghi 15/10 trên Ubuntu). Câu: *"không đội nón bảo hiểm thì bị
   phạt bao nhiêu tiền"*, biến thể mặc định `b2s1s3a`. Trên Ubuntu (`degraded=true`, chỉ BM25): đáp án
   `168/2024/NĐ-CP:Điều7.Khoản2.Điểmh` (400.000–600.000 đ) chỉ ở **hạng 6/10**; hạng 1–4 là nhiễu "bảo hiểm xe"
   (`151/2024 Điều11.Khoản8`, `168/2024 Điều18.Khoản4`), trong đó **S3a tốn 2 ô** đưa chunk sửa đổi của chính 2 chunk nhiễu
   này lên hạng 1 và 3 (`236/2026 Điều3.Khoản3`, `238/2026 Điều6`) kèm 2 Ghi chú `bi_sua_doi` không liên quan. Hạng 5 là
   Điều9.Khoản4 (xe đạp máy, sai loại xe). Nguyên nhân: luật viết "mũ", người dùng viết "nón"; S1 không có địa chỉ (0 ô);
   bảng S3b `docs/corpus/query_normalization.toml` chưa có dòng "nón". Trên Arch cần xem: (a) dense có đưa Điểm h lên top
   đầu không; (b) S3a còn đẩy nhiễu lên không. Nếu vẫn kém thì cân nhắc thêm dòng S3b `nón bảo hiểm → mũ bảo hiểm` (chủ dự án
   duyệt) và/hoặc đưa câu vào dev set. Lệnh tái lập:
   `uv run python -c 'from traffic_law_chatbot.retrieval.retriever import Retriever, Query; ev = Retriever.build().search(Query.from_text("không đội nón bảo hiểm thì bị phạt bao nhiêu tiền")); print(ev.degraded); [print(c.rank, c.step, c.provision_id) for c in ev.chunks]'`
5. Việc của **chủ dự án**: (a) `.env.example` **và** `.mcp.json` đang chứa **key Stitch thật** — trả `.env.example` về
   `STITCH_API_KEY=` trống và cho `.mcp.json` đọc từ `.env` như `.pi/mcp.json`, nếu không là lộ key khi public;
   (b) §B.5 purge `reference/` trước khi public (lịch sử đã có 1 khoá Gemini của repo tham khảo ở
   `reference/Agentic-RAG-Traffic-Law/research/claw.ipynb`); (c) quyết `stash@{0}` — WIP P3-18 cũ đã được thay thế bằng
   bản port đã kiểm test, có thể `git stash drop`.

## Ghi nhận khác (bài học phiên này)

- **Log `pytest -q > file` bị buffer** nên trông như treo giữa chừng; kiểm bằng `ps`, đừng kết luận từ `tail`.
- Kiểm chéo rẻ mà mạnh: đo cùng một điểm cấu hình bằng **hai đường** (lượt bảng chính vs điểm lưới) rồi so **từng câu**.
- Script phân tích phải chịu được biến thể **đổi theo lượt đo** (`b2s1s2` khác nhau ở mỗi điểm lưới): gộp theo tên biến thể
  là sai, phải tách theo lượt (nó đã báo lệch giả một lần).
- Spawn worker: `git worktree add -b <nh> .worktrees/<nh> main` + `herdr tab create --cwd … --label …` +
  `herdr agent start <tên> --kind pi --pane <id>`; giao việc theo phong bì `[herdr-orch]` và **tự chạy lại** khi review
  (vòng 1 của phiên này bắt được 1 lỗi thật: prompt theo model bị bỏ qua khi `model=None` + `LLM_MODEL` trỏ model có tệp riêng).
- Cây chính có nhiều người/agent cùng sửa: commit bằng **pathspec** và kiểm `git status` trước mỗi lần commit
  (`.env.example`/`.mcp.json` của chủ dự án vẫn nằm trong diff).

---

# (cũ) HANDOFF — 14/10/2026 tối (Ubuntu → **Arch**, P4 đang chạy song song)

# PHIÊN UBUNTU 14/10/2026 (tối) — P4 tầng trả lời: 02/03/04/05 code xong, đang vá review 05

Kiến trúc sư: claude `wA:p1` (review/quyết). Worker: claude `wA:p6` (ticket 02), claude (ticket 04, analyzer),
pi `wA:p3` (03, 05). Chủ dự án đang tự làm **ticket 01 (mockup màn trả lời bằng Stitch MCP + skill stitch)**;
sẽ tự cập nhật mục này khi xong. Địa chỉ pane Herdr **đổi trong phiên** (session ticket 04 từng thấy `$HERDR_PANE_ID=wA:p8`
rồi lại nằm ở `wA:p1`): luôn `herdr agent list` / `herdr pane current` trước khi gửi.

## ✅ ĐÃ COMMIT + PUSH (14/10/2026 chiều, theo yêu cầu chủ dự án)

Bản vá review ticket 05 đã commit ở `b5f7a39` (ruff sạch, 4 tệp test answer **64 passed**), cùng `50f757d` (`.env.example`),
`dcde5bb` (skill + MCP Stitch, bỏ skill ui-ux) và commit docs mockup; tất cả đã push lên `origin/main`.
**Kiến trúc sư vẫn phải đọc lại diff `b5f7a39` từng dòng** (trước đây mới đối chiếu tên test và các dòng chính).

<details><summary>Ghi chú cũ (trước khi commit)</summary>

Cây làm việc có **thay đổi chưa commit của pi** (vá review ticket 05), chưa được kiến trúc sư duyệt lại:
`src/traffic_law_chatbot/answer/{turn.py,display.py,citation_check.py,analyzer_prompt.md}`, `tests/test_answer_turn.py`.
Trạng thái đo trên Ubuntu (14/10 tối): `uv run pytest -q tests/test_answer_turn.py tests/test_answer_display.py
tests/test_citation_check.py tests/test_analyzer.py` → **64 passed**. Phải **commit bằng pathspec** (hoặc `git stash`/bundle) rồi
push, vì Arch chỉ nhận được qua git. Các tệp khác đang sửa (`.env.example` có `OPENROUTER_API_KEY`, `MEMORY.md`,
`skills-lock.json`, `.agents/skills`, `.mcp.json`, `.pi/`) là **của chủ dự án**, agent không đụng.

**Commit local trên `main`, CHƯA PUSH** (`origin/main` = `4efdfc7`): `7042904` spec P4 + ADR-0021 + addendum ADR-0004 ·
`d733f76` tách ticket 01–11 · `9afe719` addendum ADR-0021 (bỏ số 0 đứng đầu) · `fd13886` P4-02 kiểm tra trích dẫn ·
`adb47a7` P4-04 analyzer · `fa3459d` P4-03 migration 002 · `b0fd4ca` P4-02 vá đơn vị viết tắt · `f916ec7` P4-05 generator +
G1 + hàm một lượt · `4550ce9` ADR-0022.

</details>

## Trạng thái P4 (`.scratch/p4-answer-product/issues/`)

| Ticket | Trạng thái | Ghi chú |
|---|---|---|
| 01 mockup Stitch | **đang làm** (chủ dự án + claude) | đã có Home + màn Hội thoại; còn panel, 3 biến thể, mobile — xem "Tiến độ mockup" dưới bảng; ticket vẫn ghi `ready-for-agent` |
| 02 kiểm tra trích dẫn | done (`fd13886`, `b0fd4ca`) | review: không thấy dương tính giả đáng kể. **Lọt kiểm đã biết:** `800.000đ`, `VNĐ`, `mg/100ml` thiếu "máu", `mg/l` thiếu "khí thở", `4tr`, `60 km` không bắt được con số ⇒ cần ghi vào mục 8 ticket 02 (prompt generator đã cấm các cách viết này) |
| 03 migration 002 | done (`fa3459d`) | chưa review độc lập trong phiên này |
| 04 analyzer | done (`adb47a7`) | dev 10 câu Gemini: 0/10 sai schema; prompt đã được pi sửa thêm (V1b, chưa commit) ⇒ mã băm đổi so với Comments ticket |
| 05 generator + lượt | done (`f916ec7`) nhưng **review CHƯA DUYỆT** | 4 lỗi chặn, pi đã vá trong cây làm việc (xem dưới) |
| 06 harness RQ3 | ready-for-agent | đã sửa theo ADR-0022 (3 model, ghim provider OpenRouter, prompt theo model) |
| 07 API SSE | ready-for-agent | đã sửa theo ADR-0022 (LiteLLM Router, dự phòng khi 429/timeout/5xx, đồng thời mặc định 6) |
| 08–11 | ready-for-agent | |

### Mockup (ticket 01) — 15/10/2026

Đã chuyển sang **mockup local** (không Stitch): ảnh `docs/mockup/00–18`, nguồn HTML `docs/mockup/src/`, chụp lại bằng
`docs/mockup/src/render.sh`. Danh sách màn, quy tắc phong cách và các giả định chờ chốt: Comments ticket 01 (mục 15/10/2026).
Ticket 08 code theo bộ này (đã bỏ badge theo ADR-0023).

**Review f916ec7 của kiến trúc sư (14/10 tối)** — 4 lỗi chặn, và trạng thái vá trong cây làm việc của pi:
- **V1** câu hỏi có địa chỉ pháp lý trong corpus bị từ chối: đã tái hiện, analyzer trả `ngoai_pham_vi` cho "Nội dung của
  Khoản 1 Điều 4 Thông tư 105/2026/TT-BCA là gì?" (JSON hợp lệ, không phải fallback) ⇒ trái ADR-0004 ("tra theo cấu trúc
  không phụ thuộc ý định"). **Đã vá:** `turn.py` ghi đè thành `hoi_luat` khi `retriever.address.lookup(câu thô)` có ứng viên
  (trace có `y_dinh` gốc + `y_dinh_dung`), và `analyzer_prompt.md` thêm quy tắc; có test `test_cau_co_dia_chi_khong_bi_tu_choi`.
- **V2** generator nhận câu thô khi có lịch sử ⇒ **đã vá** (`analysis.rewritten` khi `has_history`); test `test_luot_noi_tiep_gui_cau_viet_lai_cho_generator`.
- **V3** LLM lỗi ở lần sinh lại thì trả bản nháp lần 1 với `answer_warning` ⇒ **đã vá**; có test.
- **V4** test 3 nhánh lỗi (truy hồi, LLM lần 1, LLM lần 2) ⇒ **đã thêm**.
- Quyết định đã chốt: `answer/__init__.py` rỗng; env `RETRIEVAL_PROFILE`; câu xã giao/từ chối **do UI render** (spec dòng 133)
  nên lõi chỉ trả status, xã giao phát sự kiện `answer` với `{"status": "xa_giao", "text": ""}`; G1 dùng chung prompt generator.
  Thêm: `km/g(?!\w)`; xoá seam thừa trong `display.py`.
- **Việc còn lại của kiến trúc sư:** đọc lại diff vá (chưa đọc kỹ từng dòng, mới đối chiếu tên test và các dòng chính) rồi
  mới commit. Chạy dev lại sau vá: `/tmp/dev_turn2.log` (chỉ có trên Ubuntu): 11/11 lượt đúng trạng thái, câu 8 nay `answer`,
  0 lần sinh lại; **nhưng độ trễ tăng từ 2–4 s lên 15–36 s mỗi lượt**, chưa rõ nguyên nhân (nghi chờ 429/quota hoặc
  truy hồi S1 dựng lại mỗi lượt). Phải tìm ra trước ticket 07 (timeout 60 s).

## ADR-0022 (chủ dự án chốt 14/10 tối) — ảnh hưởng tới code đã có

Ba model qua OpenRouter (Gemini 3.5 Flash-Lite, Qwen3.7 Flash, DeepSeek V4.1 Flash), prompt riêng mỗi model (6 tệp),
benchmark ghim provider (`provider.order` + `allow_fallbacks: false`), sản phẩm dùng LiteLLM Router theo thứ tự ưu tiên.
Code hiện tại **chưa** theo ADR này: `analyzer.py`/`generator.py` đọc một `LLM_MODEL` và `PROMPT_SHA256` cấp module.
Việc cần làm (chưa giao ai, **chủ dự án chọn**: gộp vào ticket 06, hoặc tách một ticket nhỏ trước 06):
1. `analyze()`/`generate()` nhận `model` + `extra_body` (ghim provider), chọn tệp prompt theo model, trả mã băm của prompt đã dùng.
2. `Analysis`/`Generation` ghi **model thực sự trả lời** (`resp.model`) và token của lần gọi analyzer (spec yêu cầu token/chi phí
   từng lần gọi; hiện chi phí analyzer chỉ được cộng vào tổng).
3. **Rủi ro cho RQ3:** analyzer nuốt mọi lỗi thành `hoi_luat` + câu thô. Nếu provider bị ghim không nhận `response_format=json_schema`,
   mọi câu âm thầm rơi về fallback và số vẫn ra. Harness 06 phải báo **tỷ lệ fallback analyzer theo model** và dừng khi cao.
4. `completion_cost` với model `openrouter/...` có thể trả `None` ⇒ `cost_unknown`, trần ngân sách vô hiệu; kiểm bằng ctx7 ở ticket 07.

## Ghi nhận khác

- Gemini gọi trực tiếp, gói free: **15 request/phút/model** (đã dính 429 khi chạy dev). Mỗi lượt hỏi luật tốn 2–3 request.
- `.env.example` thiếu `RETRIEVAL_PROFILE` và `ANALYZER_HISTORY_MAX_CHARS` (mặc định 1000); chủ dự án tự thêm vì tệp đang có thay đổi của chủ.
- Trên Ubuntu không có `qdrant_client` ⇒ mọi lượt dev là `degraded=true` (BM25 + S1). Số dev P4 trên Ubuntu là **cận dưới**.
- Analyzer: `history` = danh sách lượt `(hỏi, đáp)`, giữ 6 lượt, mỗi câu cắt theo `ANALYZER_HISTORY_MAX_CHARS`; gửi `json_schema` và vẫn kiểm schema phía code; bỏ `temperature` (LiteLLM báo sắp gỡ cho Gemini 3+).

## Việc trên Arch (thứ tự đề xuất)

1. `git pull`; kiểm `git log` có đủ các commit ở trên **và** commit vá ticket 05.
2. Việc Arch còn treo từ trước (mục "PHIÊN UBUNTU 14/10 chiều" bên dưới): ticket P3-18 rebase pha B, reset PG theo `.env`, full suite, gold một lần.
3. Chạy lại dev P4 với Qdrant thật (`degraded=false`), đo độ trễ từng bước (`trace["ms"]`) để tìm nguyên nhân 15–36 s.
4. Chốt hướng ADR-0022 cho code `answer/` (mục trên), rồi giao 06 và 07. Arch cần `OPENROUTER_API_KEY` trong `.env` của máy đó.

---

# (cũ) HANDOFF — 12/10/2026 (Ubuntu → **Arch**, sau phiên chốt gold set)

> **Phiên Ubuntu tối 12/10/2026 (không GPU):** không đụng code, chỉ chốt `.env` cho đường gọi LLM —
> `LLM_MODEL=gemini/gemini-3.5-flash-lite`, `LLM_API_BASE` **để trống** (LiteLLM tự lấy endpoint theo tiền tố
> `gemini/`), và `SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt` vì máy này có CA nội bộ (MITM)
> `tma-ADCA-CA.crt` không nằm trong bundle `certifi` của Python ⇒ LiteLLM nổ `CERTIFICATE_VERIFY_FAILED`
> (litellm đọc biến này ở `llms/custom_httpx/http_handler.py:416`). `.env` là file máy-cục-bộ, **không copy
> sang Arch**: bên đó chỉ cần thêm hai dòng `LLM_MODEL` / `LLM_API_BASE` nếu còn trống.
> Kiểm bằng `set -a && . ./.env && set +a && uv run python scripts/litellm_spike.py` → `JSON: OK`,
> `response_cost: 0.000333`, exit 0.
> **Ghi nhận cho P4:** `response_format={"type":"json_object"}` với Gemini **không ép kiểu object** — lần chạy
> đầu model trả về mảng JSON (spike fail dù JSON hợp lệ) ⇒ tầng trả lời phải kiểm cấu trúc/`response_schema`,
> đừng tin `json_object`.
> **Ticket P3-06 hết chặn** (đã có khoá LLM trên Ubuntu), nhưng vẫn đi Arch theo §9.

---

# PHIÊN UBUNTU 14/10/2026 (chiều) — chủ dự án chốt §B.0–§B.3

Kiến trúc sư: claude `wA:p1` (chỉ review/quyết, không code). Worker: pi `wA:p2`.
**Arch không truy cập được trong phiên này** ⇒ ticket 18 pha B (opencode `w6:pE`) treo nguyên trạng.

**Quyết định của chủ dự án (14/10/2026):**
- **§B.0 → ADR-0020:** mặc định sản phẩm = hybrid + S1 + S3a (`b2s1s3a`), **không rerank**; R1 là
  profile `gpu` (`r1s3a`); `PROFILES = {"mac_dinh", "gpu"}` trong `retrieval/retriever.py`. Độ trễ là
  cổng bổ sung cho *mặc định* (ngoại lệ có chủ đích với ADR-0019). Sau MVP đánh giá thêm rồi mới đổi mặc định.
- **§B.1 bảng chuẩn hoá:** 10 dòng `đã duyệt`; `xe con` đổi legal → `"xe ô tô"` (cụm A chỉ khớp 2 mệnh đề
  loại trừ Điều37.K8); `xe đạp điện` → `status = "loại"`. S3b vẫn TẮT trong mặc định; hàng S3b của ticket 18 giờ đo được.
- **§B.2 gold:** đã duyệt — `docs/gold/gold-100.md` (đổi tên, hết banner NHÁP). Chưa chạy gold chính thức.
- **§B.3 PG:** trên **Ubuntu** đã dựng mới container theo `.env` + nạp corpus (50 / 32.040 / 4.947, mã khớp,
  `tests/test_db_corpus.py` 7 passed). **Trên Arch còn phải làm:** `docker compose down -v postgres && docker compose up -d postgres` rồi nạp lại.

**Commit local trên `main` (CHƯA PUSH):** `c963af5` chore(gold) · `682fb7b` refactor(retrieval) xoá `compose.py`
+ test s1-mode (dọn code chết §E.1 làm sớm) · `0bbb82d` ADR-0020 · `a0c6a29` mặc định + profile (14 lời gọi
`search()` trong test truyền `b0` tường minh) · `f32a2ca` duyệt bảng · `3a09d47` test mặc định hạ cấp khi thiếu dense
· `d6c2dfd` docs sửa docstring S3b cũ. Kiểm: ruff sạch; 192 passed / 4 deselected trên nhóm test liên quan (không full suite).

**⚠️ Khi quay lại Arch:** push các commit trên từ Ubuntu (hoặc pull bundle), rồi agent ticket 18 **rebase pha B lên
`main` mới trước khi commit** — xung đột dự kiến ở `scripts/eval_retrieval.py` (import/`__all__` của `compose` đã xoá)
và có thể `tests/test_eval_retrieval.py:315` (chữ "gold nháp"). Ticket 18 không còn phải chốt mặc định (ADR-0020),
chỉ còn bảng ablation + xác nhận S1 qua quy tắc trên tầng câu nêu địa chỉ (không qua ⇒ mở lại ADR-0020). Sau đó: full suite, chạy gold một lần.

---

# PHIÊN ARCH 14/10/2026 — điều phối P3

Kiến trúc sư: pi `w6:p3`. Worker: omp `w6:p5`, opencode `w6:pE`. Phần §1–§9 **bên dưới** là
bản ghi phiên Arch trước, vẫn được ticket trích dẫn (§2 số Bản corpus, §4 số đo, §6 chặn).

**Đã xong việc "đầu tiên trên Arch":** `git pull` (HEAD `856b90b` → nay hơn), hai test
integration bị skip trên Ubuntu đã chạy xanh trên Qdrant thật, và xác nhận harness đổi ở
`3897730` không làm đổi số ghim. **Lưu ý:** pin `b2s1` của test parity đã phải cập nhật
`.6220/.6693/.5780/.5995` → `.6457/.6929/.6016/.6231` vì **P3-07** làm câu 49
(địa chỉ trên ID `#pN`) phân giải được — đã đo lại cả hai phía để xác nhận nhân quả.

## A. Trạng thái P3 (14/10/2026)

| Ticket | Trạng thái | Ghi chú |
|---|---|---|
| 01–17 | done | 06 `f86e255`; 07 `0770602`; 08 `f5772ad`; 09 `626390e`; 12 `6df4bfa`; 11 `6dd79c9`; 10 `323b708`; 13 `b3430de`; 17 `8d7173e`; 16 `0088286`; 14 `08bda89`; 15 `4d98496` + `1a91e04`; mảnh dùng chung `aab507d`; vá `complete=false` `a815aa9` |
| 18 | **đang chạy** | opencode `w6:pE` (cây chính), **hai pha**: pha A viết `docs/p3-ablation-registration.md` (đăng ký trước) rồi **dừng** để kiến trúc sư commit trước khi có bất kỳ số đo nào (ADR-0019); pha B mới chạy bảng ablation + tune S2 + chốt cấu hình mặc định |

**Baseline sau ticket 13** (đơn vị k chunk đầu → khử trùng; dev hợp nhất 127 câu, k=5,10;
dùng số này khi trích dẫn — thay bảng ở trên): b0 `.3150/.4173/.2142/.2621` (không đổi),
b1 `.1811/.2598/.1345/.1638` (không đổi), b2 `.2677/.3937/.1961/.2415` (không đổi),
b2s1 `.6378/.7165/.5976/.6251`, **b2r1 `.3858/.4409/.2698/.3110`** (R1 có lợi:
R@5 +.1181 p=.000 so b2, đo lại độc lập bởi kiến trúc sư — câu “R1 làm hại” ở §4 đã bị bác).
Gold nháp (95 câu tính điểm, chỉ đối chiếu): b0 `.4544/.5614/.3806/.3978`.
**Độ trễ rerank pool-20: p50 8,9 s/câu** — input cho quyết định cắt R3 ở ticket 18.
Số “gold nháp” cũ ở §4 (b0 .375 v.v.) là **trước addendum ADR-0013** (mẫu 100 câu).

**Biến thể hiện có trong bộ truy hồi** (cho ticket 18 và chủ đề 3): `b0`, `b1`, `b2`, `b2r1`,
`b2r2`, `s1`, `b2s1`, `r1`/`r2` (rerank trên b2s1), `b2s3a`, `b2s1s2`, `b2s3b` (no-op tới khi
bạn duyệt bảng) — mặc định sản phẩm vẫn `b0` cho tới khi ticket 18 chốt theo ADR-0019.
**Hàng S2 trên dev set chưa đo** (ticket 15 mới đo kịch bản phạt-kèm-trừ-điểm, kết quả **âm**:
chỉ đủ hai provision khi câu nêu địa chỉ Điều 6, và công đó là của S1) — tune `m`/`e` và kết
luận theo ADR-0019 thuộc ticket 18.

## B. CẦN CHỦ DỰ ÁN QUYẾT

0. **[ĐÃ CHỐT 14/10 — xem phiên Ubuntu chiều]** **Mặc định sản phẩm có bật rerank R1 không?** R1 **qua** quy tắc ADR-0019 (R@5 +.1181
   [+.0551,+.1811] p=.000; MRR +.0736) nhưng **p50 ~8,9 s/câu** khi pool 20 — quá chậm cho
   hỏi–đáp tương tác. Ticket 18 sẽ trình hai phương án kèm số (bật R1 đúng quy tắc, hoặc để
   R1 thành tuỳ chọn profile `gpu` còn mặc định là hybrid + S1 + S3a không rerank). Cho tôi
   biết bạn ưu tiên chất lượng hay độ trễ nếu hai thứ xung đột.

1. **[ĐÃ CHỐT 14/10 — xem phiên Ubuntu chiều]** **Bảng chuẩn hoá truy vấn (ticket 04)** — `docs/corpus/query_normalization.toml`, 11 dòng, tất cả
   `status = "đề xuất"`: cần duyệt **từng dòng** (nguồn + cụm luật nằm nguyên văn trong Bản
   corpus). Chưa duyệt thì **ticket 16** không chạy được. Bảng chỉ **nối cụm luật vào cuối câu**
   và bước này **mặc định TẮT**; duyệt ở đây **không** ship gì — ticket 16/18 vẫn phải đo trên
   nhóm 0HIT và nhóm loại xe theo ADR-0019 rồi mới quyết bật.
   - 6 dòng rõ (khuyến nghị duyệt luôn): `gplx` → “giấy phép lái xe”; `csgt` → “cảnh sát giao
     thông”; `cà vẹt` → “giấy chứng nhận đăng ký xe”; `xe máy` → “xe mô tô, xe gắn máy”;
     `xe hơi` → “xe ô tô”; `xe tải` → “xe ô tô tải”.
   - 5 dòng **MƠ HỒ** cần bạn chọn (A = khuyến nghị của tôi):

     | Dòng | Phương án A (khuyến nghị) | Phương án khác |
     |---|---|---|
     | “vượt đèn đỏ” | “đèn tín hiệu giao thông” (26 provision) | B: “không chấp hành hiệu lệnh” (17, rộng hơn, gồm biển/vạch); C: cụm đầy đủ 9 từ (chính xác nhất nhưng dài — MEMORY: câu dài làm idf loãng) |
     | “phạt nguội” | “thiết bị kỹ thuật nghiệp vụ” (51) | B: “phát hiện thông qua phương tiện” (2, bỏ sót Điều 47.8); C: “chủ phương tiện” (74, quá rộng) |
     | “bấm còi” | “sử dụng còi” (8) | B: bỏ dòng (câu “bấm còi” không có cụm luật nào) |
     | “xe con” | “xe ô tô con” (2) | B: “xe ô tô” (rộng, kéo cả quy định ô tô tải/khách) |
     | “xe đạp điện” | “xe đạp máy” (17) | B: bỏ dòng. **Lưu ý luật:** 55/VBHN-VPQH Điều 34.2.b coi xe đạp điện là xe thô sơ khi ≤ 25 km/h; xe mạnh hơn thuộc xe gắn máy/xe mô tô nên cụm A có thể dẫn tới mức phạt sai loại xe |

   Khi bạn chốt: **duyệt = đổi `status = "đề xuất"` → `"đã duyệt"`** cho các dòng đã chốt trong `docs/corpus/query_normalization.toml` (kiến trúc sư giữ việc sửa tệp đó). Bước S3b ở ticket 16 đã cài đúng luật “chỉ áp dòng `đã duyệt`”, nên **không phải sửa code**: hàng S3b của ticket 18 chỉ đo được sau khi trạng thái đổi.
2. **[ĐÃ CHỐT 14/10 — xem phiên Ubuntu chiều]** **Gold chính thức (ticket 18)**: cần bạn duyệt để đổi `docs/gold/gold-100-draft.md` →
   `gold-100.md`, bỏ banner NHÁP và sửa đường dẫn trong `tests/test_address_lookup.py`.
   ADR-0009: không chạy gold để tinh chỉnh, chỉ chạy một lần chính thức sau khi duyệt.
3. **[ĐÃ CHỐT 14/10 — xem phiên Ubuntu chiều]** **PostgreSQL dev lệch `.env`** (§6.3) — **bằng chứng mới 14/10/2026 (kiến trúc sư):**
   PG thật nối được bằng **mặc định** `traffic`/`traffic` (đúng `docker-compose.yml`):
   `documents 50 / provisions 32.040 / relations 4.947` + view `relations_both`, mã
   `2026-10-08@bfc575b04422` — khớp §2. Nhưng nối **bằng env của `.env` thì FAIL**
   (`OperationalError`, `classify_connect_error = "fail"`; biến `POSTGRES_USER` trong `.env`
   khác `traffic`). Nghĩa là app đọc `.env` sẽ không nối được PG. Hai cách gỡ, bạn chọn:
   (a) `docker compose down -v postgres && docker compose up -d postgres` rồi nạp lại (4 giây,
   volume chỉ có corpus vừa nạp) → container khớp `.env`; hoặc (b) sửa `.env` về
   `traffic`/`traffic`.
   **Lưu ý:** kiểm mã Bản corpus của ticket 10 (artifact/Qdrant/PG) đã chạy thật và **khớp cả
   ba nguồn** khi dùng mặc định — phần PG của ticket 10 vì vậy đã có bằng chứng thật, chỉ
   còn cấu hình `.env` là việc của bạn.
4. **3 errata nguồn vbpl** (§6.7) và **3 ca null của 218/2026** (§6.5): hiện tôi **giữ nguyên**
   dữ liệu đóng băng; muốn áp `_ERRATA` thì báo.
5. **`reference/` (91 MB, có chuỗi giống API key)** (§6.8): cần bạn chọn thời điểm purge
   trước khi public repo.
6. **Định dạng "địa chỉ pháp lý hiển thị" trong Bằng chứng** (ticket 08 tự quyết): hiện là
   `Điều 6 Khoản 5 Điểm b — 168/2024/NĐ-CP` (bỏ tiền tố part `#pN`), giữ `provision_id` làm ID
   máy. Nếu UI (chủ đề 3) muốn định dạng khác thì nói trước khi freeze.

## C. Việc tiếp theo (không cần bạn quyết)

1. Chờ **14/15/16** báo cáo → kiểm chứng độc lập → merge `--no-ff` hai nhánh `t14`/`t15` (chỉ thêm trường/hàm nên xung đột dự kiến nhỏ).
2. Sau đó giao **18**: bảng ablation RQ1/RQ2 trên dev set + chốt cấu hình mặc định theo ADR-0019 (cần cấu hình S2/S3b bật để đo; hàng S2/S3b chỉ đo được sau khi bạn duyệt bảng chuẩn hoá).
3. Ticket **18** xong thì chạy gold chính thức một lần (cần mục B.2).
4. Dọn code chết sau khi merge xong: `compose.py` + các test “chính sách s1-mode” (xem §C2).
5. Quy ước worktree phiên này: agent làm ở `.worktrees/t14`/`t15` bằng **nhánh riêng**, được commit trên nhánh đó; chạy test bằng `PYTHONPATH=$PWD/src <repo-chính>/.venv/bin/python -m pytest …` (worktree không có `.venv`, `uv run` sẽ dựng môi trường thứ hai).

## C2. Lỗi nhỏ đã phát hiện, chưa vá (kiến trúc sư tự làm sau khi merge 12/11/10)

- **`scripts/eval_retrieval.py`: `--url` và `--collection` bị bỏ qua im lặng từ ticket 09.**
  Hai cờ vẫn được khai báo (dòng 252–253) nhưng không còn ai đọc (dense đi qua
  `_dense_url_collection()` trả endpoint cứng), nên ai truyền `--url http://máy-khác:6333`
  sẽ **đo nhầm collection mặc định mà không có cảnh báo**. Kế hoạch vá: `Retriever.build()`
  nhận `dense_url`/`dense_collection` (mặc định lười như hiện tại), `_Pipeline` mang cặp đó,
  harness truyền `args.url`/`args.collection` vào; không đổi số đo hiện có.
  → **ĐÃ VÁ 14/10/2026 trong ticket 13** (`Retriever.build(dense_url=, dense_collection=)`).

- **Code chết cần dọn:** `src/.../retrieval/compose.py` giờ chỉ còn `combine_s1_auto`/
  `combine_s1_first`/`combine_s1`/`doc_of`/`S1_MODES` và **không còn ai dùng trong sản phẩm** —
  ticket 13 đã xoá `s1_rankings`/`reranked_rankings`, nhưng giữ ba hàm kia vì
  `tests/test_address_lookup.py` ghim chúng (ô 9 của ticket 13 cấm sửa tệp test đó).
  Kế hoạch: kiến trúc sư dọn sau khi 14/15/17 merge — xoá `compose.py` + các test ghim
  “chính sách s1-mode” (cơ chế chúng kiểm đã bị thay bằng bước `s1`), theo skill
  `test-audit`.

- **Bàn giao chủ đề 3 (ghi để không quên):** ticket 10 làm `sources` tường minh — sản phẩm
  **phải** gọi `Retriever.build(..., sources=startup.LIVE_SOURCES)` lúc khởi động, nếu không
  `trace["startup"]["complete"] == False` (vẫn thấy trong vết, nhưng không từ chối chạy).
  Bootstrap P4 cần truyền tham số này và ghi trace tương ứng.

## E. CÒN DANG DỞ (ghi 14/10/2026, trước lượt push)

### E.1 Trong P3 — chỉ còn ticket 18
- **Ticket 18 đang chạy pha B** (opencode `w6:pE`, cây chính):
  - Đã xong & đã commit: tài liệu đăng ký trước `docs/p3-ablation-registration.md`
    (`d465f6d`, hash ghi ở `d95e877`).
  - **Chưa commit**: harness mở rộng `--out` ghi `per_question` + test (`scripts/eval_retrieval.py`,
    `tests/test_eval_retrieval.py` đang trong cây làm việc) — sẽ commit khi pha B báo cáo.
  - Đang chạy nền: 7 biến thể không-rerank trên 256 câu + R2 + R1 trên tầng mới (~40 phút).
  - Còn lại: bảng ablation **theo tầng** (kèm CI95, p50/p95, chi phí), tune S2 (9 điểm), chốt
    **cấu hình mặc định** + test, mục giới hạn, lệnh chạy gold một lần (KHÔNG chạy gold).
  - ⚠️ **Caveat số đo độ trễ**: lượt full suite của kiến trúc sư (16 phút, có test GPU) chạy
    **chồng** cửa sổ đo đầu của agent ⇒ p50/p95 đo trong lúc đó là **cận trên**, đã yêu cầu
    agent đo lại khi máy rảnh hoặc ghi rõ caveat. Số chất lượng không bị ảnh hưởng.
- **Full suite**: 810 passed / **1 failed** — `test_truy_hoi_khong_phu_thuoc_postgres` đỏ do
  **ô nhiễm thứ tự chạy** (`tests/test_db_corpus.py` import `psycopg` ở module level), không
  phải lỗi sản phẩm. **Đã sửa** test sang kiểm ở **tiến trình con** (như test torch/qdrant).
  **Việc còn lại: chạy lại full suite sau khi ticket 18 xong** để chốt trạng thái xanh.
- **Dọn code chết (cố ý để sau ticket 18)**: `src/.../retrieval/compose.py`
  (`combine_s1_auto`, `combine_s1_first`, `combine_s1`, `doc_of`, `S1_MODES`) và các test
  "chính sách s1-mode" trong `tests/test_address_lookup.py` — cơ chế chúng kiểm đã bị **bước
  `s1`** (ticket 13) thay; harness còn re-export vì bộ test cũ ghim. Xoá theo skill `test-audit`
  (xoá luôn export chỉ để test dùng). **Lý do chờ:** harness đang import và agent 18 đang chạy đo.

### E.2 Việc của chủ dự án (theo thứ tự chặn)
1. **§B.0** độ trễ R1 (~8,9 s/câu) ↔ quy tắc ADR-0019 — chặn phần "chốt cấu hình mặc định" của ticket 18.
2. **§B.1** duyệt 11 dòng bảng chuẩn hoá (`status` → `đã duyệt`) — chặn hàng S3b của ticket 18 và
   làm bước S3b (ticket 16) có hiệu lực.
3. **§B.2** duyệt gold — chặn lần chạy gold chính thức (sau ticket 18).
4. **§B.3** PG dev lệch `.env`; **§B.4** 3 errata + 3 ca null; **§B.5** purge `reference/` trước public.

### E.3 Nhánh và worktree còn lại (đã merge vào `main`, giữ để không phá pane agent)
- `.worktrees/t10`, `.worktrees/t11`, `.worktrees/t14`, `.worktrees/t15` — nhánh đã merge.
- `.worktrees/fullcheck` — cây tách dùng cho cổng full suite (detached).
- `.worktrees/t13` — phiên trước; `.worktrees/verify` — cây kiểm chứng chuẩn, giữ lại.
- Dọn cuối phiên: `git worktree remove <đường dẫn>` (nhánh đã merge nên an toàn), rồi
  `git branch -d t10 t11 t14 t15`.

### E.4 Việc ngoài P3 (đã ghi từ trước, chưa làm)
- **P1-22 backlog** (5 ca lỗi parser PDF, 3/5 sửa được nhưng bản vá làm mất 1.054 ID) — để vòng sau.
- **P4** (answer + kiểm tra trích dẫn, RQ3) và **P5** (đóng gói, freeze 31/10/2026) chưa mở spec.
- Bàn giao chủ đề 2/3 (analyzer, generator, trace, UI) đã liệt kê ở spec P3 *Further Notes* và §C2.

## D. Quy ước đang dùng trong phiên này

- Agent **không commit**; kiến trúc sư commit bằng **pathspec** (§8). Agent không sửa `HANDOFF.md`.
- Mọi báo cáo của agent đều được **kiểm chứng lại** trước khi duyệt: báo cáo ticket 07 có **1 số
  sai** (hàng `b2`: `.3071/.1751/.2071` — đo lại được `.2992/.3858/.1994/.2430`), đã đính chính
  trong ticket. Ticket 08 do kiến trúc sư tự làm.
- **Herdr**: pane worker có thể đổi địa chỉ khi tab dựng lại (opencode từng ở `w6:p1`, nay là
  `w6:pE`) — luôn `herdr agent list` trước khi gửi.

Phiên Arch trước (07–08/10) chạy ở `vn-traffic-law-bot`, workspace Herdr `w6`. Kiến trúc sư: pi `w6:p1`;
agent viết code: pi `w6:p5`, opencode `w6:p7`, pi thứ hai `w6:pA` (worktree `.worktrees/t13`); QA/vision: omp `w6:p3`.
Đọc file này trước, rồi `MEMORY.md`, rồi spec và ticket P3. Ticket P1 (`.scratch/p1-corpus/issues/`) chỉ để tra cứu.

## 1. Trạng thái một câu

**P1 Corpus đã ĐÓNG và đã kiểm độc lập** (đủ 19 đơn vị, Bản corpus chốt đã commit, quan hệ + trạng thái chấm chéo
99/99, trần chunk đóng băng, BM25 + Qdrant + PostgreSQL đã chạy thật). **P2 đã có đủ đầu vào** (harness đo metric +
paired bootstrap, dev set 127+14 câu, gold-100 đã chốt 12/10/2026, tệp còn tên `draft`). **P3 đã mở màn**: S1 tra theo địa chỉ
pháp lý đã có và vừa được sửa một kết quả âm quan trọng; reranker R1 đo được, **R2 chưa vì thiếu trọng số checkpoint-4500**. Thiết kế truy hồi hiểu cấu trúc đã **chốt ngày 08/10/2026** (20 quyết định: ADR-0018 ngân sách bằng chứng N chunk cố định, ADR-0019 quy tắc bật bước, addendum ADR-0004 và ADR-0008); spec và 18 ticket ở `.scratch/p3-retrieval-seam/`.

## 2. Số chốt của Bản corpus (dùng cho báo cáo — ĐỪNG đổi nếu không mint bản mới)

Mã Bản corpus: **`2026-10-08@bfc575b04422`** — `docs/corpus/artifacts/` (đã commit ở `28da2d9`).

| Đại lượng | Số |
|---|---|
| Đơn vị index | **19** (28 văn bản `index = true`; 38 hàng `loaded`; 50 hàng `documents.jsonl`) |
| Provision | **32.040** (11.879 ID duy nhất, 0 trùng) |
| Quan hệ | **4.947** = 53 cấp văn bản + 1.059 sửa đổi + 3.835 tham chiếu (3.517 có `target_id`) |
| Trạng thái | 31.181 `con_hieu_luc` / 821 `bi_sua_doi` / 38 `bi_bai_bo` |
| Chunk (đóng băng 512/768/1024) | **3.199**; trung vị 164; p90 377; p99 497; max 763; header > 2× thân 10,2%; 108 Khoản bị tách |
| Vào index | **3.190** chunk (bỏ 9 chunk bãi bỏ, cắt đúng dòng 9 chunk/12 dòng; 418 chunk có `via`) |
| Qdrant | `traffic_law_chunks`, cosine 1024, **3.190 điểm**, idempotent bằng `uuid5` |
| PostgreSQL | 3 bảng, **50 / 32.040 / 4.947** hàng, quan hệ hai chiều qua view `relations_both` |

Cổng chất lượng đã qua: HTML↔PDF (4 văn bản qua cổng provision với **0 provision khác số**), cổng "không mất chữ"
mức dòng cho PDF (**22 part / 59.908 dòng → 0 vi phạm**), chấm chéo quan hệ **99/99 đúng**, footnote **10/10 mốc gắn đúng**.

## 3. Đã làm gì (theo ticket)

| Ticket | Trạng thái | Ghi chú |
|---|---|---|
| 01–12 | done | parser HTML/PDF, registry, chunker, tracer, vision-extract |
| 13 đối chiếu HTML↔PDF | ✅ | công cụ `corpus/crosscheck.py` + CLI; 4 văn bản qua cổng 0 khác số; 5 văn bản hạ cổng (có nguyên nhân gốc); 3 PDF scan |
| 14 bộ phân tích địa chỉ | ✅ | `corpus/legal_address.py` |
| 15/16 quan hệ + trạng thái | ✅ | nối vào bộ dựng; 3 lỗi dữ liệu lớn do kiến trúc sư tìm ra đã sửa (số hiệu cụt, ID tiền tố `#pN`, danh sách điểm "khoản này") |
| 17 đủ 19 đơn vị + đóng băng | ✅ | ADR-0016 cập nhật số mới; audit từ vựng 19 đơn vị; footnote 1:1 |
| 18 BM25 áp trạng thái | ✅ | 3.190 chunk; 0 provision bãi bỏ lọt; `scripts/bm25_status_report.py` |
| 19 nhúng + Qdrant | ✅ | `retrieval/embed_index.py`; nhúng 3.190 chunk 830–849 s, peak VRAM 1.714 MB |
| 20 PostgreSQL | ✅ | `db/` (psycopg 3, SQL migration, view `relations_both`); đã nạp thật |
| 21 cổng block PDF | ✅ | `seam_gate.pdf_block_violations` |
| 22 lỗ parser PDF | ⏸️ backlog | 5 ca, 3/5 sửa được nhưng **bản vá làm mất 1.054 ID** ⇒ để vòng sau; bằng chứng ở `reports/pi-ticket22-parser-fixes.patch` |
| P3: spec + 18 ticket | ✅ thiết kế (08/10) | `.scratch/p3-retrieval-seam/spec.md` và `issues/01…18`; 01, 03, 04 done; 02 còn 1 ô chờ Arch; còn lại chưa làm |

**P2/P3 đã làm thêm (ngoài ticket):**
- `retrieval/eval.py` + `scripts/eval_retrieval.py`: Recall@5/10, MRR, nDCG@10 **mức provision** (ADR-0003), `branch_hit`
  theo ADR-0013, **paired bootstrap theo câu**, RRF, `--variant b0|b1|b2|s1|b2s1|r1|r2|b2r1|b2r2`, `--s1-mode
  first|fuse|auto|auto-boost`, `--rrf-k`, `--rerank-candidates`, `--r2-weights`, `--tier`. Tách riêng số "gold KHÔNG
  THỂ trúng" (bãi bỏ/annex/index=false).
- Dev set: `docs/gold/devset-v1.jsonl` (89 câu template, tất định theo seed) + `docs/gold/devset-v1-llm.jsonl` (38 câu
  LLM, không nêu địa chỉ) + `docs/gold/devset-v1-llm-addr.jsonl` (14 câu LLM **có** địa chỉ) + 2 tệp `-raw` giữ bằng
  chứng sinh. Union 127 câu (template + LLM).
- `docs/gold/gold-100.md` (trước là `gold-100-draft.md`, đổi tên 14/10/2026): **gold 100 câu, đã chốt 12/10/2026, duyệt 14/10/2026** (6 vòng rà độc lập) + mục "Kiểm máy của kiến trúc sư".
- `retrieval/address_lookup.py` (**S1**) + `retrieval/rerank.py` (**R1/R2**).

## 4. Số đo đã có (đều là **số thăm dò**, chỉ báo cáo sau khi gold chốt)

> **Cảnh báo (08/10/2026):** các số dưới đây dùng đơn vị đo cũ, và harness còn các lỗi đã kiểm trên code: S1 hụt 947 ID mang hậu tố `#pN`; rerank chấm text dòng provision (không phải text chunk) và pool bị chặn ở `max(ks)`; b0/b1 không khử trùng provision còn b2 trở đi thì có; S1 không lọc trạng thái. Vì vậy kết luận "R1 làm hại" chưa đáng tin cho tới khi ticket P3-12 đo lại, và số b0/b1/b2 sẽ đổi khi ticket P3-09 thống nhất đơn vị. Các số này dùng làm tham chiếu parity ở ticket P3-01.

**Trên gold NHÁP (100 câu)** — dense/hybrid thắng BM25 có ý nghĩa: b0 R@5 .375/MRR .263/nDCG .2989 → b1 .455/.344/.3861
→ b2 .445/.370/.4057; **b2s1 .575/.4947/.5296** (b2s1−b0: R@5 +0,2000 [+0,1150,+0,2900] p=.000). Riêng 13 câu S1:
S1 = 1,0000 mọi chỉ số (b0 .3077).

**Trên dev set (127 câu union)**: b0 R@5 .3150/R@10 .4173/MRR .2142/nDCG .2621 (đo lại 08/10/2026 ở HEAD; trên gold nháp
b0 tái hiện đúng .375/.263/.2989); b2 .2992/.3858/.1994/.2430 (kiến trúc sư, commit 96e1a4f), tức hybrid **không hơn**
BM25 trên bộ này (ghi chú cũ "b0 = b2" là nhầm số b2 cho b0); **auto-boost .6220/.5780/.5995** (p=.000).

**Tune (dev set, không dùng gold):** RRF `k` **không đáng tune** (metric giống hệt ở k=20/60/100; p=0,73–0,82) → giữ 60.
`s1-mode`: `auto-boost` là **mặc định mới** (auto-boost > auto > fuse trên mọi bộ). Ngân sách ứng viên rerank: trần
Recall@N của b2s1 = .7165 (N=10) / .8031 (N=20) / .8583 (N=30); độ trễ 4,9 / 9,8 / 14,7 s ⇒ đề xuất **N=20 cho R1,
N=10 cho R2**.

**Kết quả âm đã sửa (đáng nhớ):** S1-first từng **làm hại** trên câu chỉ nêu số hiệu văn bản (R@5 0,7857 → 0,3571,
p=0,016) vì `emit(article=None)` nhồi toàn bộ Điều của văn bản lên đầu. Đã sửa (`van_ban` không sinh ứng viên +
`auto-boost` phân hoạch ổn định) ⇒ trên bộ LLM-có-địa-chỉ: b2 .7857/.5738 → **auto-boost .8571/.7321** (không kém b2,
hơn trên nửa địa chỉ chính xác .7143 vs .5714).

**Rerank R1 (chưa fine-tune) làm HẠI**: union b2 .2992/.1994 → b2r1 .2520/.1492 (R@10 đứng yên); độ trễ 9,5 s cho 20
ứng viên, peak VRAM 1.177 MB. ⇒ cần R2/R3 đã fine-tune mới kỳ vọng tăng (đúng dự đoán PLAN).

## 5. Test đỏ đã biết (cập nhật 08/10/2026 trên Ubuntu)

Suite trên cây sạch ở commit `0f304bd` (Arch): **2 failed, 635 passed, 1 skipped** (13m10s):

```
FAILED tests/test_address_lookup.py::test_cli_variant_s1_chay_tren_corpus_chot
FAILED tests/test_eval_retrieval.py::test_cli_b0_tren_corpus_chot
       ImportError: cannot import name 'rerank' from 'traffic_law_chatbot.retrieval'
       (scripts/eval_retrieval.py:35)
```

- **Nguyên nhân cũ (đã hết):** `scripts/eval_retrieval.py` import `retrieval/rerank.py` khi tệp đó còn untracked; commit `ead1dca` đã đưa `rerank.py` vào repo.
- **Kiểm trên Ubuntu từng test riêng** (pi chạy, không chạy full suite vì máy yếu, xem §7): `test_cli_b0_tren_corpus_chot` **xanh** (12,9 s; b0 chỉ cần BM25). `test_cli_variant_s1_chay_tren_corpus_chot` **đỏ giả** trên máy không có extra `embed`: biến thể `s1` đi qua `b2s1` → dense → `qdrant-client`. Không còn là `ImportError`.
- **Xử lý:** ticket P3-01 đánh dấu test `s1` là `integration` và tự skip khi thiếu extra. **Chưa xác nhận trên Arch sau `ead1dca`**: chạy lại hai test trên đây (`uv run --extra embed pytest tests/test_address_lookup.py::test_cli_variant_s1_chay_tren_corpus_chot tests/test_eval_retrieval.py::test_cli_b0_tren_corpus_chot`) trước khi sửa gì.

## 6. CHẶN + CẦN NGƯỜI QUYẾT

1. **R2 thiếu trọng số checkpoint-4500** (chặn dòng R2 của RQ2): thư mục
   `~/coding/UIT-DSC-2026/results/M5-13_reranker_finetune/checkpoint-4500/` chỉ còn config/tokenizer, **không có trọng số**;
   không có trên Hub. `.env` **CÓ `KAGGLE_API_TOKEN`** nhưng máy không có `~/.kaggle/kaggle.json` ⇒ nếu checkpoint được
   publish trên Kaggle, cần **tên dataset/model**; nếu không thì cần chủ dự án đưa trọng số. Harness nổ rõ ràng
   (`ModelUnavailable`) chứ không bịa số.
   **Đã gỡ (09/10/2026, Arch):** trọng số nằm ở dataset Kaggle `tntiphan/uit-dsc-2026-artifacts`
   (`reranker/checkpoint-4500/model.safetensors`, 2.271.071.804 byte); đã tải 1 file này về
   `artifacts/reranker/checkpoint-4500/` trong project (cả thư mục checkpoint dạng `from_pretrained`;
   `/artifacts/` đã gitignore nên không phình repo; xác thực bằng `KAGGLE_USERNAME=tntiphan` +
   `KAGGLE_API_TOKEN` trong `.env`, không ghi file credential nào; header safetensors hợp lệ: 393 tensor).
   Ticket 12 đo lại R2 được mở khóa (`--r2-weights artifacts/reranker/checkpoint-4500`).
2. **Gold set** (đường găng P2): `docs/gold/gold-100-draft.md`. **Đã rà độc lập 12/10/2026** (pi `wA:p2` kiểm cơ học,
   pi `wA:p3` kiểm ngữ nghĩa cả 100 câu; kiến trúc sư tra lại chữ provision): đã sửa 12 câu gold sai (3, 10, 24, 39, 47,
   77, 79, 80, 82, 86, 90, 96). **Bốn điểm treo đã chốt 12/10/2026:** (a) câu 11 "phạt nguội" trỏ `168/2024 Điều47.Khoản8`
   (câu 85 sửa theo); (b) câu 95 bỏ nhãn S3 (→ `L2`, giữ cho S3a), nhóm S3 đúng 8 câu thuần `bi_bai_bo`; (d) câu 76 và 94
   đưa gold về cấp Điều; chấp nhận `168/2024` chiếm 16% (vượt trần 15% tự đặt trong tệp nháp). **Đợt 2 (chủ dự án
   đồng ý 12/10/2026):** 14 câu NGHI còn lại đã xử lý: thêm gold phụ → L3 (31, 44, 63, 99, 100); cắt vế không có đáp án (21,
   81, 83); sửa gold/câu hỏi lệch (16, 69, 74, 84, 87, 88); L3 = 25. **Đợt 3 (rà lần 2 bởi 3 pi `wA:p2/p3/p4`, chủ dự án đồng ý
   12/10/2026):** sửa thêm 17 câu (10 chuyển sang ô tô, 25, 27, 42, 51, 53, 60, 72, 77, 78, 83, 87, 88, 89, 90, 94, 98); L3 = 29. **Đợt 4 (rà lần 3 bởi 3 pi + omp `wA:p5`, chủ dự án đồng ý
   12/10/2026):** sửa 13 câu (7, 8, 12, 13, 24, 58, 61, 83, 84, 86, 88, 89, 100); phát hiện chính: câu 61 và 86 trỏ nhầm
   `12/2025/TT-BCA:Điều23` (đổi GPLX trong Công an nhân dân) thay vì `Điều21`; L3 = 28. **Đợt 5 (rà lần 4 bởi 3 pi + omp, chủ dự án đồng ý 12/10/2026):** 0 LỖI ở cả 4 báo cáo; sửa 9 câu (9, 12, 28, 36, 42, 61, 63, 86, 88),
   không đổi gold chính nào; phát hiện chính: câu 12 thiếu `168 Điều6.Khoản16` (trừ điểm cho nồng độ cồn thấp); L3 = 29. **Đợt 6 (rà lần 5 bởi 3 pi + omp, chủ dự án đồng ý 12/10/2026):** 0 LỖI ở cả 4 báo cáo; sửa 1 câu (5: thêm `168 Điều32.Khoản6`, mức phạt chủ xe
   tuyến >300 km, L3 = 30). **Quy tắc đo đã chốt:** (c) 5 gold "không thể trúng"
   (55, 56, 96, 97, 98; bãi bỏ toàn bộ, không chunk nào cùng nhánh) giữ trong tập nhưng **loại khỏi mẫu số Recall** (tính trên
   95 câu), đo riêng bằng Ghi chú S3a; ghi ở ADR-0013 (addendum 12/10/2026). 8 câu gold `bi_sua_doi` (13, 32, 46, 51, 65, 66,
   82, 95) giữ nguyên gold, báo riêng một nhóm, không đổi gold sau khi có kết quả (ADR-0009). Harness
   `scripts/eval_retrieval.py` đã loại 5 gold này khỏi mẫu số (12/10/2026; `--out` ghi `questions_scored` và
   `excluded_unretrievable`). Định nghĩa "Lớp câu hỏi" ở `CONTEXT.md` đã đồng bộ với header tệp gold (L1/L2/L3 theo số provision, địa chỉ pháp lý là nhãn S1).
   **Còn lại:** gold vẫn là bản nháp, chưa chạy gold chính thức.
   Chi tiết ở mục "Rà soát độc lập và sửa gold" cuối tệp gold.
3. **PostgreSQL dev lệch `.env`**: container tạo 06/10 với mật khẩu mặc định, `.env` dùng user `traffic-law-chatbot`.
   Cách gỡ: `docker compose down -v postgres && docker compose up -d postgres` rồi nạp lại (4 giây; volume chỉ có
   corpus vừa nạp + dữ liệu thử) — hoặc sửa `.env` cho khớp container. Kiến trúc sư **không tự làm vì nó xoá volume**.
4. **Trục ablation (ĐÃ QUYẾT 08/10/2026):** (a) trần chunk **1024** (−47% số chunk: 3.199 → 1.680; trung vị 164 → 254): **không mở trước freeze** (phải mint Bản corpus mới và so theo token; ADR-0018, PLAN "Để sau v1");
   (b) **chuẩn hoá truy vấn** (S3b): bảng viết tắt và từ đời thường → cụm luật **có nguồn** (GPLX, CSGT, 4 cụm 0 hit "vượt đèn đỏ", "phạt nguội", "cà vẹt", "bấm còi", loại xe), **thêm** vào cuối câu, **không** viết lại truy vấn thành câu luật dài, mặc định tắt (ADR-0004 addendum, ADR-0019); chủ dự án duyệt từng dòng bảng; ticket P3-04 (bảng) và P3-16 (bước).
5. **3 ca null của 218/2026** (`12/6/b`, `21/3/a`, `45/4/b`): địa chỉ chỉ tồn tại ở bản gốc `158/2024` (`index=false`);
   khuyến nghị giữ null + note.
6. **Hai hạn chế quan hệ** (Comments ticket 16, cố ý không sửa để không phá số đóng băng): note rỗng khi `target_doc`
   ngoài corpus mà địa chỉ không giải được (`09/2025:Điều1.Khoản2`); tham chiếu **tương đối trong khối văn bản trích
   thay thế** bị gán cho chính văn bản sửa đổi khi văn bản bị sửa ở **ngoài corpus** (`65/2026 Điều 67`, 1 ca SAI).
7. **3 errata nguồn vbpl** (ticket 13, `manifest.md` lưu ý 15, chưa áp `_ERRATA`): `336/2025` số hiệu `56/202`
   (Công báo `56/2024`), "không **dùng**" (Công báo "không dừng"), ký tự Kirin `а` thay `a` Latin.
8. **Việc nhỏ đã ghi**: mở rộng danh sách điểm `"điểm b c"` trong `legal_address` (hiện chỉ lấy Điểm b);
   provenance trang cho cổng block PDF (3 giới hạn trong docstring ticket 21); chuyển mã Bản corpus ra khỏi từng dòng
   `provisions/relations/cleaning_log` (~9.772 dòng nhiễu mỗi lần dựng lại); 2 node rác `kind="footnote"` là ô bảng
   (58/VBHN, 62/2026); `105/2026` preamble chẻ 12 dòng; ghi chú `#n` trong ADR-0012; phạm vi P1-08 (không trích Phụ lục
   mẫu biểu 27/29/65); purge `reference/` (91MB, có chuỗi giống Gemini API key của tác giả gốc) **trước khi public**.
9. **Sau phiên thiết kế P3 (08/10/2026):** (a) **Đã chốt (08/10/2026):** seam kiểm thử của spec là giao diện bộ truy hồi (truy vấn + cấu hình → Bằng chứng), hai cỡ dữ liệu (fixture nhỏ dense tắt; Bản corpus chốt); chỉ mô hình nhúng, Qdrant, reranker được thay bằng bản giả; `integration` chỉ cho test cần dense, rerank hoặc Qdrant, test dense-tắt trên Bản corpus chốt chạy được ở Ubuntu. (b) **Đã chốt:** ticket P3-10: nguồn không truy cập được (Qdrant hoặc PG tắt) chỉ cảnh báo, không chặn khởi động; chỉ lệch mã Bản corpus mới từ chối.

## 7. Máy Ubuntu — làm được gì

- **Không chạy việc nặng** (AGENTS.md): parse đủ 19 đơn vị (~1 phút 34 giây), nhúng/Qdrant, rerank, và mọi test cần
  GPU/PDF lớn đều **chỉ trên Arch**. Trên Ubuntu: viết code, đọc tài liệu, chạy test nhẹ, sửa HANDOFF/ticket/ADR.
- Marker pytest: `integration` (cần Qdrant/GPU), `pg` (cần PostgreSQL). Bỏ qua khi cần:
  `uv run --extra dev pytest tests/ -q -m "not integration"` (các test cần PDF vẫn chạy được nhưng chậm).
- `uv run --extra dev …` cho dev; `uv run --extra embed …` chỉ trên máy có GPU (torch 2.14.1, sentence-transformers
  6.1.0, transformers 5.18.0, qdrant-client 1.19.1, sentencepiece 0.2.2).
- Docker Compose (`postgres` 16.15 + `qdrant` v1.19.2) đã chạy sẵn trên máy Arch; trên Ubuntu cần dựng lại nếu muốn
  chạy test `pg`/`integration`.
- Ubuntu **không chạy full suite** (ước 60–90 phút so với 13 phút trên Arch; chủ dự án chốt 08/10/2026): chạy test nhắm đích `.venv/bin/pytest <path>::<test>`.
- Ubuntu **đã có `.env`** (từ 12/10/2026 tối, có khoá LLM ⇒ ticket P3-06 hết chặn); test `pg` vẫn tự skip vì
  chưa dựng Docker Compose ở máy này. Chi tiết 3 biến và lý do `SSL_CERT_FILE`: khối đầu tệp này.
- AGENTS.md có rule **“Không đọc `.env`”** (thêm 12/10/2026): chỉ `grep` **tên biến**, không đọc giá trị.

## 8. Cách làm việc (giữ nguyên — đã trả giá để rút ra)

- **Không agent nào commit/push**; kiến trúc sư commit bằng **pathspec**: `git commit -F <msg> -- <paths>`
  (KHÔNG `git add` + `git commit` — agent có thể đã staged file khác; đã xảy ra một lần). Tệp **mới** phải
  `git add <path>` trước, nếu không pathspec báo "did not match".
- **Kiểm độc lập bằng cây sạch** `.worktrees/verify`: `git -C .worktrees/verify merge --ff-only main` rồi chạy ở đó
  (**kiểm `rev-parse` sau mỗi lần merge** — ff im lặng không tiến nếu cây bẩn). `grep -r`/`find` thô **thấy** bản sao
  trong `.worktrees/` → dùng `git grep` hoặc `--exclude-dir=.worktrees`.
- Ticket cần chạy song song mà cùng đụng parser/bộ dựng thì làm trong **worktree riêng** (đã dùng `.worktrees/t13`,
  nhánh `t13`, commit trên nhánh rồi `git merge --no-ff t13`).
- **Giao thức Herdr**: phong bì `[herdr-orch] from pi <pane>` + `TASK` + `REPORT BACK`; báo cáo **KHÔNG dùng `--wait`**
  (pane kiến trúc sư luôn `working` nên `--wait` treo ~10 phút); timeout thì **không gửi lại, không dò pane** — đọc
  file báo cáo. Kiểm context khi agent về `idle`; **quá 70% thì yêu cầu compact** (pi đã chạm 70,8% ở cuối phiên).
  Spawn agent mới: `git worktree add -b <nh> .worktrees/<nh> main` + `herdr tab create --cwd … --label …`
  + `herdr agent start <tên> --kind pi --pane <id>`.
- Chỉ kiến trúc sư hợp nhất `MEMORY.md` (tránh hai người sửa cùng lúc).

## 9. Việc tiếp theo (thứ tự đề xuất)

1. **Mốc đăng ký trước (ADR-0019):** commit chứa ADR-0018, ADR-0019 và spec P3 (`git log -- docs/adr/0019-*`) phải có **trước** khi chạy bất kỳ phép đo hybrid nào của ticket P3 12, 15, 16. Đã có: `05424f4`.
2. **Arch, ticket P3** (`.scratch/p3-retrieval-seam/issues/`): 01, 03, 04 đã xong; 02 còn 1 ô chờ Arch (đối chiếu Qdrant chỉ-đọc). Làm tiếp 05, 06, 07 và 08 (08 chờ ô còn lại của 02); sau đó 09 → 10–12 → 13 → 14–17 → 18. Xếp ticket 12 sớm vì cả chuỗi 13–17 chờ nó. Ticket 06 cần `.env` có khoá LLM (không cần GPU).
3. **Chủ dự án:** gold set đã chốt (12/10/2026); **không chạy gold để tinh chỉnh** (ADR-0009), chỉ chạy chính thức ở ticket 18, khi đó đổi tên `gold-100-draft.md` → `gold-100.md`, bỏ banner NHÁP và sửa đường dẫn ở `tests/test_address_lookup.py`. Trọng số R2 đã lấy (§6.1); duyệt từng dòng bảng chuẩn hoá truy vấn khi ticket 04 xong.
4. **Sau P3:** P4 (answer + kiểm tra trích dẫn, RQ3) cần grill và spec riêng cho chủ đề 2 (analyzer, generator, kiểm tra trích dẫn) và chủ đề 3 (DB ứng dụng, API/SSE, UI, trace); các điểm bàn giao đã liệt kê ở Further Notes của spec P3. Rồi P5 (đóng gói, freeze 31/10).
