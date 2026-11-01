# HANDOFF — 01/11/2026 — RQ3 đã chốt hướng, gold truy hồi đã chạy

Phiên trước (31/10, chuẩn bị grill RQ3): `git show 4bfc243:HANDOFF.md`. **Không tự push** (chủ dự án quyết).

## 0. Trạng thái git

`AGENTS.md` có thay đổi **của người dùng** (dòng `herdr-orch`/`herdr-orch-app`, bỏ ✅ trong `candidates.md`) —
không phải của agent, **đừng commit kèm**. `.worktreeinclude`, `paseo.json` vẫn untracked từ trước.
`main` hơn `origin/main`, chưa push.

## 1. Đã xong trong phiên này

**Grill RQ3 — 12 quyết định đã chốt** (Q1–Q5 vòng 1, Q6–Q9 vòng 2, Q10–Q12 vòng 3), tóm tắt cái có hệ quả:

- **Metric chính giữ nguyên ADR-0021** (đăng ký trước), bảng "câu đúng hết con số" chỉ là **bảng phụ hậu
  kiểm** với mẫu số **28 câu có con số trong nhánh gold** (không dùng mẫu số theo output G1: đó là chọn mẫu
  sau điều trị). Kết quả +10,7 điểm, CI [+0,0000; +0,2143] p=0,085 ⇒ **mô tả, không kết luận**.
- **"Con số đúng" là proxy theo nhãn gold**, không phải độ đúng pháp lý: `g1` có 0/156 con số ngoài chunk
  được trích, `g0` 4/159 (q16, q87 — đúng 2 câu phải sinh lại). 14 câu "sai hết số" ở `g1` thì **13 câu
  nhánh gold không có con số nào**, chỉ q83 là có gold số. Ghi ở addendum ADR-0021 31/10.
- **Đóng băng đường trả lời**: chỉ được sửa instrumentation (row có thêm trường `chunks`), mọi thứ khác
  thành limitations.
- **Không chạy dòng "tỷ lệ nền" trên dev** — gold đã cho 2,5 % (4/159, 2 câu); thêm mẫu không đổi bản chất.
- **Giữ mặc định `b2s1s3a`** dù đo được cái giá (addendum ADR-0020 01/11); tách "ghi chú hiệu lực" khỏi
  "ưu tiên provision mới" đưa vào "Để sau v1" của `PLAN.md`.

**Gold truy hồi RQ1/RQ2 — đã chạy** (0 đồng, 44 phút, `artifacts/p3-ablation/gold-100.json`, local):
95 câu tính điểm, 10 hàng (9 hàng đăng ký + hàng bổ sung `b2s1s3a` khai báo trước khi chạy). Bảng + bốn phát
hiện ghi ở **Comments ticket P3-18** (`.scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md`).
Tóm tắt: **R1 không tái lập trên gold** (R@5 −0.0000 p=0.952, dev từng +0.0625 p=0.008) · **dense ≈ hybrid**
(`b1`−`b2` +0.0298 p=0.370) · **S1 tái lập rất mạnh** (12 câu địa chỉ: R@5 +83,3 điểm, MRR +0.887, p=0.000)
· **S3a ăn lại thứ hạng của S1** (tầng địa chỉ MRR −0.475, toàn bộ R@5 −6,5 điểm p=0.027).

**Hàng `b2s1s3a` ở dev trước đó chưa từng tồn tại** (0/19 tệp) — đã chạy (255 câu, 1 phút) và thêm vào
`artifacts/p3-ablation/bang.md`; `phan-tich.py` nay bỏ qua `gold-*.json` (nếu không, bảng dev sẽ ăn lẫn gold).

## 2. Việc tiếp theo, theo thứ tự

1. **Trần truy hồi L3 đã có số**: cấu hình đang ship R@10 **0,533** trên 30 câu L3 vs cite R 0,483 ⇒ ghi
   thẳng vào chương RQ3 (đã có ở `RESULTS.md` §7.3).
2. **Phiên RQ1/RQ2** (chưa mở): câu chữ phải đổi theo số gold — "rerank tăng +0.1181 trên dev" ⇒ "không tái
   lập trên gold (n=95)". Không verdict ADR-0019 nào đổi (cổng xét trên dev).
3. **P6**: RQ4 chunking A1–A3 (vẫn **hoãn** theo chủ dự án), lưới pool RQ2, chương 8 nhóm tiêu chí.
4. **TODO: rà + sửa ADR để hết xung đột gây nhiễu** (chưa sửa tệp nào, chờ chủ dự án chốt). Hai agent đã
   recheck độc lập 29 ADR (pi `t10` + antigravity `t8`); hội tụ ở 4 điểm: ADR-0007/0027 vẫn `status: accepted`
   dù đã bị ADR-0028 thay; hàng RJ (ADR-0026) không có trong bảng đăng ký trước **và** không có trong code;
   `b2s1s3a` không phải hàng đăng ký trước; addendum ADR-0027 để `MAX_TOKENS` 2048/4096 đã cũ. Thứ tự sửa:
   - (a) ADR-0004 `:8/:20/:21` + ADR-0011 `:8`: thân ADR bị addendum 14/10 và 08/10 đảo ngược, và "kèm cảnh
     báo" nay là **Từ chối** — chỗ dễ implement sai nhất.
   - (b) ADR-0008 `:8` hứa bản public có reranker, ngược mặc định `none_rerank` của ADR-0020; chưa có chỗ nào
     nối compose profile → `RETRIEVAL_PROFILE`. Phải chốt trước P5.
   - (c) Metadata + đăng ký: `superseded` cho 0007/0027; ADR-0018/0013 ref sai ở ADR-0016 `:41/:53`; hàng RJ
     và `b2s1s3a` vào bảng đăng ký kèm ghi chú đăng ký-sau.
   - (d) ADR-0009 `:15` vs ADR-0029 `:113`: "một bản corpus khoá" trong khi `corpus_code` không chứa cấu hình
     chunk ⇒ RQ4 phải lách `TRAFFIC_LAW_ALLOW_CORPUS_MISMATCH`.
   Còn lại: `0013:19` câu cụt, `0029:52` mô tả sai `TypeError`, p50 R1 8,9 vs 12,8 s không nêu tầng đo,
   `PLAN.md:48` `RetrievalConfig` → `VariantConfig`, cổng dữ liệu cá nhân ở `0008:16` chưa có owner.
5. Còn treo từ trước: P5-01 (hạn mức demo), ticket 08 (banner), ticket 13/14 (chặn vì thiếu `JEV_API_KEY`),
   `docs/explainer.html` lệch nội dung.

## 3. Chặn / việc chủ dự án

- **`JEV_API_KEY` vẫn không có trong `.env`** trong khi `PLAN.md` tick `[x]` ⇒ ticket 13/14/15 chặn, RQ2 thiếu
  hàng RJ. Cần chốt: thêm key, hoặc bỏ hàng RJ + ghi lý do.
- Hạn mức OpenRouter: còn ~**$2,96**. Đo truy hồi **không tốn tiền**; P5-01 + diễn tập 150 lượt ≈ $0,3–0,6.
- `AGENTS.md` đang có sửa đổi của người dùng (xem §0) — cần chốt có commit hay không.

## 4. Quy ước phiên sau

- `.env` **không đọc**; cần biến thì `set -a; . ./.env; set +a`, in ra phải mask.
- Máy này là **Arch (Omarchy)** ⇒ được chạy workload nặng (gold truy hồi 44 phút đã chạy OK).
- Mọi khẳng định phải có lệnh đã chạy; số đo ghi ngày. Peer agent là ngữ cảnh, **không** là thẩm quyền.
- `/artifacts/` **không** được commit (`.gitignore:22`) ⇒ số nào cần sống thì ghi vào ticket hoặc ADR, đừng chỉ
  để trong JSON.
