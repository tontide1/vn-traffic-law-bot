# 19: Chèn khối cấu trúc theo thứ tự bước (S1 > S3a > S2) thay vì luôn chèn đầu

Mở từ ô cuối vé [17](../../p4-answer-product/issues/17-s1-big-to-small-address-and-home-suggestion.md) (chốt 13/11/2026):
chuẩn đạt của vé 17 là **gold trong top-10 + câu trả lời trích đúng**; điều kiện "bằng chứng **đầu**" tách sang đây.
ADR-0020 addendum 01/11/2026 đã hoãn đúng việc này tới sau v1 (`PLAN.md:114-121`) — vé này là phần thi công, **đăng ký
trước khi chạy**. Kiểm 13/11/2026: cùng số đo trên biến thể đang ship `rjs3a` **và** `b2s1s3a`, không có gì để đo thêm
trước khi sửa.

**Số hiện tại (đọc từ artifact, 13/11/2026 — không chạy lại)**

Gold 95, 12 câu tầng `S1/*` (`artifacts/p3-ablation/gold-100.json`, `artifacts/p6-jev-default/rjs3a-gold.json`):

| biến thể | hạng của gold | MRR = 1,0 | R@10 | MRR |
|---|---|---:|---:|---:|
| `b2s1` | 1×12 | 12/12 | 1,0000 | 1,0000 |
| `b2s1s2` | 1,1,1,2,2,3,3,3,3,3,4,4 (tệ nhất **4**) | 3/12 | 1,0000 | 0,5139 |
| `b2s1s3a` | 1,1,1,1,2,3,3,3,5,5,5,5 | 4/12 | 1,0000 | 0,5250 |
| `rjs3a` (ship) | y hệt `b2s1s3a` | 4/12 | 1,0000 | 0,5250 |

Dev 255 (`artifacts/p3-ablation/bang.md:18,19,21`, `artifacts/p6-jev-default/rjs3a-dev.json`): MRR = 1,0 là
147 (`b2s1`) → 79 (`b2s1s3a`) / 81 (`rjs3a`); R@10 0,7039 / 0,7098 / 0,7020 / 0,7314; MRR 0,6363 / 0,4034 / 0,4385 / 0,4562.
Trong 69 câu mất hạng 1 trên dev khi thêm S3a, chỉ **4** là câu địa chỉ (`L1/llm-addr` 2 + `L2/llm-addr` 2); 31 ca mất
đúng **+4** hạng, khớp với cơ chế S3a kéo **cặp** (tối đa 2 chunk sửa đổi + 2 chunk cũ) lên trên — cơ chế đó không phụ thuộc
vị trí chèn, nên đổi thứ tự **không** cứu được các ca này.

**Nguyên nhân (đọc code)**

- `promote_structural` luôn đặt chunk mới lên **đầu** `state.candidates` (`retriever.py:280-283`); S1 (`:730`), S3a
  (`:1151`), S2 (`:971`) dùng chung seam này, nên bước chạy sau đè thứ tự bước chạy trước.
- `rjs3a` xếp `rerank` **trước** `s1` (`retriever.py:1466`); `_step_rerank` chỉ giữ khối cấu trúc **đã tồn tại** lúc nó
  chạy (`:530-531`) — với `rjs3a` khối đó rỗng ⇒ Jev không đổi thứ hạng tầng địa chỉ (số đo xác nhận trùng khít).
- S3a còn kéo chunk cũ ngay sau chunk sửa đổi (`:1159-1174`) ⇒ ca "gold là **chính** provision bị sửa đổi" không được cứu
  bằng đổi thứ tự chèn. Trong 12 câu `S1/*` chỉ q14 (`168/2024/NĐ-CP:Điều32.Khoản17.Điểmđ`, `status=bi_bai_bo`,
  `status_via=['238/2026/NĐ-CP:Điều19.Khoản17']`) — giữ nguyên dưới là **chủ ý** của S3a.

**What to build** (đúng thứ tự, dừng sau bước 1 để đăng ký trước)

1. Field cấu hình mới trong `VariantConfig` (`retriever.py:164-195`):
   `structural_insert: Literal["head", "step"] = "head"`. Mặc định `head` ⇒ mọi biến thể cũ **bit-identical** và số đã công
   bố tái lập được. Field tự vào `config_hash` (`:203-211`) ⇒ **mọi** hash đổi (kể cả `head`), nên:
2. Ghi `code_rev` (`git rev-parse --short HEAD`, thêm `-dirty` nếu cây bẩn) vào header JSON `--out`, cạnh `corpus`
   (`scripts/eval_retrieval.py`, chỗ dựng payload) để hash quy được về (code, config). Artifact cũ không có trường này ⇒
   tự nhận diện là "trước bản vá"; **không** đổi định dạng các khoá còn lại.
3. Biến thể mới, tên riêng: `b2s1s3a-step`, `b2s1s2-step`, `rjs3a-step`. Không đổi tên biến thể cũ, **không** đổi mặc định
   sản phẩm trong vé này (đổi mặc định là quyết định riêng, sau khi đạt tiêu chí).
4. Test đỏ trước ở biên retriever: mở rộng `tests/test_retriever.py:1170` (`test_s3a_va_s1_o_chung_bo_phan_bo_uu_tien_s1`).
   Hiện test chỉ khẳng định `len(chunks) == BUDGET`, `0 < len(structural) <= cap_structural`, tập nhãn `{s1, s3a}`, và kề cặp
   `AMENDING_G2` ngay trước `AMENDED_G2` — **không** khẳng định thứ tự giữa khối S1 và khối S3a. Thêm ca mà S3a đẩy provision
   sửa đổi của **provision khác** (không phải gold của câu) và khẳng định chunk nhãn `s1` đứng **trước** chunk nhãn `s3a`;
   ca đó phải **đỏ** trên `main` hôm nay. Ca cặp hiện có (kề cặp + `AMENDED_G2` có `step == "s1"`) phải **giữ xanh**: nó là
   ràng buộc "provision sửa đổi đứng trước bản cũ" và mâu thuẫn với "S1 luôn trước" nếu sửa quá tay.
5. Đăng ký trước (commit tài liệu này + tiêu chí, **trước** lượt chạy), rồi mới đo theo lệnh dưới.

**Tiêu chí đạt (chốt trước, không đổi sau khi thấy số)**

- Gold 95, tầng `S1/*`: số câu có MRR = 1,0 **≥ 11/12** và MRR **≥ 0,90** (mốc hiện tại 4/12 và 0,5250).
- Dev 255: MRR **≥ 0,4385** (không giảm so `b2s1s3a`) và R@10 **≥ 0,6980** (mất không quá 1 câu).
- Gold 95 toàn bộ: R@10 **≥ 0,7895** (mất không quá 1 câu so 0,8000).
- Trượt bất kỳ điều nào ⇒ đóng vé với **kết quả âm**, gỡ field, ghi vào `PLAN.md` "Để sau v1"; **không** đổi mặc định.

Dự đoán (chưa đo, để đối chiếu): S1 11/12 hạng 1, MRR ≈ 0,92–0,96; dev MRR +≈0,01; R@10 đổi 0. Cái được nằm ở tầng địa
chỉ, **không** phải MRR headline — 69 ca mất hạng 1 trên dev phần lớn là cơ chế cặp của S3a, không phải chèn đầu.

**Lệnh** (mỗi arm **một** tệp: `compare_arms.py:31-34` thoát khi một tệp có ≠ 1 biến thể)

```bash
# smoke 12 câu, ~10 s, $0 — không dùng số này để báo cáo
uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md \
  --variant b2s1s3a-step --tier S1 --bootstrap 1000

G6="docs/gold/devset-v1.jsonl,docs/gold/devset-v1-colloquial.jsonl,docs/gold/devset-v1-compound.jsonl,docs/gold/devset-v1-llm.jsonl,docs/gold/devset-v1-llm-addr.jsonl,docs/gold/devset-v1-llm-ref.jsonl"
for arm in b2s1s3a-step b2s1s2-step; do
  uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md --variant "$arm" \
    --k 5,10 --bootstrap 1000 --out "artifacts/p3-order/gold-$arm.json"
  uv run python scripts/eval_retrieval.py --gold "$G6" --variant "$arm" \
    --k 5,10 --bootstrap 1000 --out "artifacts/p3-order/dev-$arm.json"
done
# rjs3a-step: ghim model như artifacts/p6-jev-default/chay.sh, ~$0,127
uv run python scripts/eval_retrieval.py --gold docs/gold/gold-100.md --variant rjs3a-step \
  --k 5,10 --bootstrap 1000 --rerank-candidates 20 --out artifacts/p3-order/gold-rjs3a-step.json
uv run python scripts/eval_retrieval.py --gold "$G6" --variant rjs3a-step \
  --k 5,10 --bootstrap 1000 --rerank-candidates 20 --out artifacts/p3-order/dev-rjs3a-step.json

uv run python scripts/compare_arms.py \
  A3=artifacts/p3-order/gold-b2s1s3a-step.json B2=artifacts/p3-order/gold-b2s1s2-step.json \
  --samples 1000
```

**Chi phí / thời gian:** 3 arm không LLM × (dev 255 + gold 95) ≈ **5 phút máy, $0** (đo 08/11: ~50 s/biến thể dev, xem
`artifacts/p3-ablation/chay.log`); `rjs3a-step` = 350 câu ≈ **$0,1274** (đo thật 08/11: dev $0,0954 + gold $0,0320) và
~5–8 phút; `compare_arms.py` vài giây. Cộng ~2 h sửa sách **nếu** đạt và nếu đổi mặc định: ADR-0020/0030, báo cáo 6 trang,
deck 14 slide, `nguon-so.md` — và RQ3 sẽ mất chuỗi (bằng chứng gold sinh bằng hash `0f505b39d692ef31`, ADR-0020
addendum `:53-58`), nên đổi mặc định **sau** khi bảo vệ.

**Không làm:** đổi mặc định sản phẩm; sửa cơ chế cặp của S3a; đụng gold/dev set; chạy GPU song song với job khác.

**Đọc trước:** ADR-0018, ADR-0020 (addendum 01/11 + 08/11 + 13/11), ADR-0030, ADR-0013, `HANDOFF.md` §4.1, Comments
13/11 của [vé 17](../../p4-answer-product/issues/17-s1-big-to-small-address-and-home-suggestion.md).

**Chạy trên:** Arch (Qdrant + GPU cho dense; Jev cần `OPENROUTER_API_KEY`).

**Blocked by:** freeze feature **20/11/2026** (`PLAN.md:3`) — không làm trước freeze. vé 17 đã đóng 13/11.

**Status:** ready-for-agent — chỉ mở sau freeze; đăng ký trước khi chạy, mặc định giữ `head`

- [ ] Field `structural_insert` (+`code_rev` trong header `--out`), 3 biến thể `*-step`, không đổi biến thể cũ
- [ ] Test đỏ trước ở `tests/test_retriever.py` (thứ tự `s1` trước `s3a`) + ca cặp hiện có giữ xanh
- [ ] Đăng ký trước (commit tài liệu này với tiêu chí ở trên) **trước** lượt chạy đầu tiên
- [ ] Đo 3 arm × 2 bộ; `compare_arms.py`; ghi bảng + hash mới + `code_rev` vào `## Comments`
- [ ] Kết luận theo tiêu chí đã đăng ký: đạt ⇒ ADR mới/addendum + việc đổi mặc định tách riêng; trượt ⇒ kết quả âm, gỡ field
