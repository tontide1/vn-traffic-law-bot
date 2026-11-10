---
status: accepted
date: 2026-11-08
---

# Bật Jev làm mặc định: thay chỗ "xếp lại thứ tự" của truy hồi, và bật cổng quyết định

Chủ dự án chốt 08/11/2026: **Jev bật mặc định**. Trước đó Jev tồn tại ở hai vai nhưng đều tắt
(`JEV_ENABLED` mặc định `false`, ADR-0024) và rerank không nằm trong cấu hình sản phẩm (ADR-0020:
`b2s1s3a`, "không rerank"). ADR này thay chỗ đó.

**Sửa lại cách nói cho đúng thực tế.** Sản phẩm **không** chạy rerank cục bộ, nên "Jev thay rerank" không phải
thay một bước đang chạy — nó là **thêm bước xếp lại** vào cấu hình đang dùng. Cụ thể: không có biến thể nào là
`b2s1s3a` + rerank trước ADR này; `rj` hiện có là `bm25 → dense → rrf → rerank(Jev) → s1`, **thiếu `s3a`**.

## Số đo trước khi bật (08/11/2026)

Đo **một lượt/bộ câu**, corpus `2026-10-08@bfc575b04422`, N = 10, pool 20, `JEV_MODEL=typesafe/jev-1.14-20261014`
(ghim), mode `batch`, `JEV_TIMEOUT_SECONDS=3`. Mốc là `b2s1s3a` chạy lại trên cùng bộ câu (không gọi LLM).
Raw (local, `artifacts/` bị gitignore): `artifacts/p6-jev-default/{rjs3a,b2s1s3a}-{dev,gold}.json`.

| bộ | biến thể | R@5 | R@10 | MRR | nDCG@10 | p50/p95 bước xếp lại | hạ cấp | $/1.000 câu |
|---|---|---:|---:|---:|---:|---|---:|---:|
| dev 255 | `b2s1s3a` (mốc) | 0,5745 | 0,7020 | 0,4385 | 0,4860 | — | 0/255 | 0 |
| dev 255 | **`rjs3a`** | **0,6314** | **0,7314** | **0,4562** | **0,5082** | 762,7 / 1 529,3 ms | 0/255 | **0,374** |
| gold 95 | `b2s1s3a` (mốc) | 0,6509 | 0,8000 | 0,3797 | 0,4669 | — | 0/95 | 0 |
| gold 95 | **`rjs3a`** | **0,7333** | **0,8825** | **0,4630** | **0,5490** | 759,0 / 1 139,3 ms | 0/95 | **0,337** |

Δ so `b2s1s3a` (paired bootstrap, 1 000 mẫu):

| bộ | R@5 | R@10 | MRR | nDCG@10 |
|---|---|---|---|---|
| dev 255 | +0,0569 [+0,0176; +0,1000] p=0,004 | +0,0294 [+0,0059; +0,0569] **p=0,016** | +0,0177 [−0,0008; +0,0365] **p=0,064 — trong nhiễu** | +0,0222 [+0,0066; +0,0392] p=0,012 |
| gold 95 | +0,0825 [+0,0211; +0,1421] p=0,006 | +0,0825 [+0,0386; +0,1316] **p=0,000** | +0,0833 [+0,0384; +0,1329] **p=0,000** | +0,0821 [+0,0460; +0,1214] p=0,000 |

Căn cứ bật: **gold** hơn ở cả R@10 và MRR với p=0,000; hạ cấp **0/95** và **0/255**; p95 bước xếp lại 1 139–1 529 ms,
dưới cổng 2 s của ADR-0026. Dev **không** đủ lực cho MRR (CI chứa 0) — quyết định này dựa trên gold, không dựa
trên dev, và điều đó phải nói ra khi trích số.

So với rerank cục bộ (ADR-0026, ticket 07, cùng 255 câu): Jev hơn R1 ở R@5 +0,0373 p=0,022 và MRR +0,0582
p=0,000, R@10 trong nhiễu (p=0,420); đổi lại giá $0,37/1.000 câu (R1: $0) và **759 ms** thay **11 147 ms**.

## Quyết định

1. **Thêm biến thể `rjs3a`** = `bm25 → dense → rrf → rerank(Jev) → s1 → s3a`, tức đúng thứ tự của `r1s3a`:
   xếp lại chấm ứng viên **nội dung** trước, rồi S1/S3a mới đẩy chunk cấu trúc lên đầu (ADR-0018).
2. **Profile `jev` → `rjs3a`** là profile mặc định; `DEFAULT_VARIANT` và `RETRIEVAL_PROFILE` mặc định đổi theo.
   `none_rerank` và `rerank` giữ nguyên để tái lập mọi số đã công bố.
3. **Cổng quyết định bật** (`JEV_ENABLED` mặc định `true`, ADR-0024): bốn nhánh chặn Q4 / chặn sớm / đi tắt /
   pipeline sống ở mọi lượt. Q4 = 0,7 đã đo 07/11/2026 (27/31 chặn đúng, 1 chặn nhầm, dev 0/256).
4. **Thiếu khoá thì không dùng Jev**: `default_config()` rơi về `none_rerank` khi không có `JEV_API_KEY` và
   không có `OPENROUTER_API_KEY`. Lý do: lỗi **cấu hình** của bước RJ bị ném ra ngoài `try` (ADR-0026, để không
   hạ cấp âm thầm thành số của hybrid), nên nếu vẫn chọn `jev` thì mọi lượt chết ở bước xếp lại. Trace vẫn ghi
   `variant` thật nên số không bị đọc nhầm thành số của Jev.
5. **Test không gọi API thật**: `tests/conftest.py` đặt `JEV_ENABLED=false` cho mọi test (autouse); test nào thử
   cổng thì tự bật. Trước ADR này mặc định tắt nên chuyện này không cần.

## Hệ quả phải biết

- **Mỗi lượt tốn thêm ~$0,00037 và ~760 ms** (bước xếp lại). Với `ACCOUNT_DAILY_LIMIT=100` và
  `DAILY_BUDGET_USD=1,0` thì 100 lượt/ngày/tài khoản ≈ $0,037/ngày — không chạm trần.
- **Phụ thuộc API đóng**: Jev lỗi/timeout/hết quota thì hạ cấp, giữ thứ tự hybrid và ghi `degraded_reason`
  (`degraded` 0/95 khi đo, nhưng đây là mạng thật lúc chạy). Câu hỏi người dùng đi qua bên thứ ba — cùng loại
  rủi ro đã có với analyzer/generator (ADR-0028), không phải loại mới.
- **Ngưỡng Q1/Q2 chốt 09/11/2026 (ticket 14)**: Q1 **tắt** (`intent=1.01`, default của code — 0,7/0,9/0,95
  đều chặn sớm câu thật), Q2 = 0,9 (30/30 đi tắt đúng id, dev 0 lần đi tắt), Q4 = 0,7. Tắt Q2 khi cần:
  `JEV_THRESHOLD_MATCH=1.01`, không phải `1.0` (`decide` so `>=`, `p` có thể bằng đúng 1,000).
- **Một lượt/bộ câu**: Jev là API đóng nên đây là giới hạn tái lập (biên độ R@10 giữa hai lượt cùng hash đã đo ở
  ticket 07 là ~1,2 điểm).

## Considered Options

- **Chỉ bật bước xếp lại, giữ cổng tắt** — an toàn hơn (ngưỡng Q1/Q2 chưa hiệu chỉnh) nhưng chủ dự án chốt bật
  cả hai; rủi ro còn lại ghi ở trên kèm hai biến để tắt riêng.
- **Bật Jev mà không đổi `RETRIEVAL_PROFILE`** — không được: cổng quyết định không cải thiện thứ tự, nên "thay
  rerank" không xảy ra.
- **Đổi hẳn `PROFILES["none_rerank"]` sang `rjs3a`** — bị loại: tên profile sẽ nói sai việc nó làm, và mọi số
  tái lập của `b2s1s3a` mất đường tra.
- **Bật mặc định dựa trên dev** — bị loại: MRR trên dev có CI chứa 0; chỉ gold đủ lực.
