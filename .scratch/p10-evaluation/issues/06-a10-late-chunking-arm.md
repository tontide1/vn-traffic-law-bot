# 06: Arm A10 late chunking — probe token-level trước, hạ cấp nếu cần

**Status:** done
**Blocked by:** None - can start immediately (dùng script riêng; chỉ cần GPU trống)
**Chạy trên:** Arch (GPU, **nặng nhất** — chạy một mình).

**What to build:** probe 20 câu xem model nhúng có trả hidden state theo token. Lấy được: vector chunk = mean-pool token trong span của chunk
con + chuẩn hoá L2 (**khác CLS của A0**), đơn vị nhúng là một Điều, Điều > 2048 token cắt cửa sổ 2048, chunk vắt mốc lấy trung bình có trọng
số độ dài; không header. Không lấy được: hạ cấp thành "embedding cửa sổ 2048" và ghi rõ là biến thể yếu hơn. Viết **script riêng**
(`scripts/build_late_collection.py`); **không** sửa `embed_index.index_chunks` — thêm test khẳng định hành vi mặc định của nó không đổi.
Artifact ở `artifacts/p10-strategy/A10/` với `chunks.jsonl` copy **byte-identical** từ A0, collection riêng.

**Tiêu chí:**

- [x] Kết quả probe (lấy được / không) ghi Comments kèm lệnh + output.
- [x] Artifact có `late_truncated`; % Điều bị cắt cửa sổ báo trong bảng.
- [x] `index_chunks` mặc định không đổi hành vi (có test); collection riêng, không ghi đè collection sản phẩm.
- [x] Eval dev `b2` hai ngân sách, mẫu số 255/334/237; ghi rõ nếu là biến thể hạ cấp.
- [x] Không đổi byte `chunks.jsonl` của A0; arm cũ không đổi byte.

## Comments

## Comments

**Chạy 16/11/2026** trên Arch (Omarchy, GTX 1660 SUPER 6 GB; `nvidia-smi` lúc chạy chỉ có
299 MiB của API container — không có job nhúng nào khác), corpus `2026-10-08@bfc575b04422`.
Script riêng `scripts/build_late_collection.py` (ba lệnh `probe` / `spans` / `build`); lệnh
đầy đủ ở `artifacts/p10-strategy/A10/chay.sh`, số đo ở `report.json`, `probe.json`,
`late_spans.jsonl`. `embed_index.index_chunks` **không** bị sửa (test khẳng định).

### Bước 1 — probe token-level: **LẤY ĐƯỢC** ⇒ late chunking thật (không hạ cấp)

```console
$ uv run --extra embed python scripts/build_late_collection.py probe --out artifacts/p10-strategy/A10
{
  "model": "AITeamVN/Vietnamese_Embedding",
  "window_tokens": 2046,
  "token_level": true,
  "verdict": "late_chunking_token_level",
  "transformer": "XLMRobertaModel",
  "layers": 25,
  "hidden_dim": 1024,
  "articles": 20,
  "max_seq_length": 2048,
  "cos_cls_mean": {"min": 0.48357, "max": 0.645349},
  "cos_encode_cls": {"min": 0.999768, "max": 1.000246},
  "seconds": 0.8185
}
```

Đọc số: 20/20 Điều cho `last_hidden_state` dạng `(1, n_token, 1024)` — **một hàng cho mỗi
token**, không phải một vector cho cả câu (`token_level: true`, `layers: 25` gồm cả lớp
embedding đầu). `cos_encode_cls ≈ 1` ⇒ `model.encode(...)` của A0 **đúng là** CLS + L2;
`cos(CLS, mean-pool) 0,48–0,65` ⇒ vector của A10 là **pooling khác A0** như B8 đăng ký.
Biến thể "embedding cửa sổ 2048" (hạ cấp) **không** dùng: mọi số dưới đây là late chunking
thật, `report.json` ghi `downgraded: false`.

### Artifact A10 (`artifacts/p10-strategy/A10`, gitignored)

| đại lượng | số |
|---|---|
| chunk / Điều được nhúng | 3.190 / 910 (912 Điều trong corpus, 2 Điều bị bãi bỏ không còn chunk) |
| cửa sổ 2046 token (trần model 2048 cả `[CLS]`/`[SEP]`) | 937 |
| **% Điều bị cắt cửa sổ** (`articles_multiwindow_ratio`) | **23/910 = 2,53 %** (Điều > 2048 token: 23) |
| chunk có `late_truncated` | 535 (16,8 %) |
| token mỗi Điều: p50 / p90 / p99 / max / tổng | 345 / 1.064,5 / 2.853,1 / 7.578 / 461.221 |
| ánh xạ span | `exact` 3.173 · `lines` 3 · `article` 14 |
| nhúng (nạp model + 937 cửa sổ) | 657 s, `peak_vram_mb` 1.769,2 |
| `chunks.jsonl` sha256 | `612e86a1…bab4a06` — **trùng byte** `docs/corpus/artifacts/chunks.jsonl` (A0) |
| `vectors_sha256` | `1ef713241a54ef5bc15f6719d0ff71fca638c2e673a03a8d6da616df64c0022b` |
| Qdrant | collection riêng `a10`, 3.190 điểm (collection sản phẩm `traffic_law_chunks` không đụng) |

Hai ngoại lệ của phép ánh xạ, đã đếm chứ không im lặng:

- **`lines` 3 chunk** (`72/2024/TT-BCA:Điều8.Khoản3`, `72/2024/TT-BCA:Điều16`,
  `73/2024/TT-BCA:Điều29`): thân chunk là **bản đã cắt dòng bãi bỏ** (`apply_status`) nên
  không còn là chuỗi con liền của text Điều; khớp theo từng dòng và lấy bao đóng ⇒ span
  phủ trọn vùng chữ của chunk (kèm dòng đã bị bỏ).
- **`article` 14 chunk**: Điều bị bãi bỏ hoàn toàn, text Điều rỗng ⇒ text Điều = đúng dòng
  tiêu đề (`Điều 83. (được bãi bỏ)`), span rỗng ⇒ pool cả Điều. Vẫn có vector, không có
  chunk nào bị bỏ khỏi index.

Bất biến kiểm trên **cả 3.190 chunk** (không cần GPU): giải mã token của span ra đúng thân
chunk — khớp 3.165/3.190; 25 ca lệch đúng là 14 ca `article` + 11 ca `lines` ở trên.

### Eval dev `b2` — hai ngân sách (`--drop-gold`, mẫu số 255 câu / 334 gold tuple / 237 provision)

`artifacts/p10-strategy/A10/chay.sh`; `dense: hạ cấp 0/255 câu`; `excluded_unretrievable`
sau `--drop-gold` = 1 provision/1 câu (`devset-v1-llm-addr:4` — `151/2024/NĐ-CP:Điều25.Khoản1`).

| ngân sách | k | R@k | MRR | nDCG@10 | config_hash |
|---|---:|---:|---:|---:|---|
| **10 chunk** | 5, 10 | R@5 **0,3137** / R@10 **0,4275** | 0,2501 | 0,2848 | `N=10 hash=da7cd78817744376` |
| equal-token (~2.000 token; p50 chunk = 164 ⇒ k = `max(5, floor(2000/164))` = 12) | 12 | **0,4588** | 0,2543 | 0,2869 | `N=12 hash=7c2aadea4b3dd796` |

Đọc số (chưa so cặp — Holm 66 cặp là ticket 01): mốc tham chiếu đã công bố của **A0**
R@5 0,3725 / R@10 0,4667 / MRR 0,3149 / nDCG@10 0,3402 (ADR-0033 addendum B12), nên A10
**thấp hơn A0** ở cả bốn metric ở ngân sách 10 chunk (R@5 −5,9 điểm, R@10 −3,9, MRR −6,5,
nDCG@10 −5,5). Đây là **kết quả âm, báo cáo như kết quả** (spec, user story 21) — không
tuyên bố "kém" vì chưa có p Holm.

Hai điều phải đọc kèm, không được gộp:

1. Δ của A10 so với A0 **trộn hai hiệu ứng**: đổi **pooling** (mean-token thay CLS) **và**
   đổi **chữ đem nhúng** (text Điều headerless — A0 nhúng chunk **có** nhãn văn bản + tiêu
   đề Điều + lời dẫn Khoản). B8 chỉ đăng ký pooling; phần "không header" là hệ quả của
   "đơn vị nhúng là một Điều" nên Δ này **không** đọc được như "giá của late chunking".
   Muốn tách thì cần arm "A10 + header trong text Điều" (chưa đăng ký ở lượt này).
2. Chỉ 2,53 % Điều bị cắt cửa sổ ⇒ luật "vắt mốc lấy trung bình có trọng số độ dài" chỉ
   chạm 535/3.190 chunk (16,8 %); phần lớn Δ đến từ pooling + bỏ header, không từ cửa sổ.

### Bất biến đã canh

- `index_chunks` mặc định **không đổi**: test dùng Qdrant giả + model giả khẳng định nó vẫn
  nhúng `chunk["text"]` vào `traffic_law_chunks` và nạp đúng vector `encode` trả về
  (`tests/test_late_collection.py`). Mutation `texts = [chunk["body"] …]` ⇒ test đỏ.
- `late_truncated` + `% Điều bị cắt cửa sổ`: test trên fixture 2 Điều (một Điều ngắn, một
  Điều dài hơn cửa sổ 10 token) ⇒ cờ đúng Điều, `late_truncated_ratio = (1, 2, 0.5)`;
  mutation `> 1` → `> 99` ⇒ test đỏ.
- "Vắt mốc lấy trung bình có trọng số độ dài": `window_slices(8, 13, window=10)` =
  `[(0, 8, 10, 2), (1, 0, 3, 3)]` và `combine` cho trọng số 2:3, chuẩn L2; mutation bỏ trọng
  số ⇒ test đỏ.
- "Span token giải mã ra đúng thân chunk": test fixture + kiểm cả 3.190 chunk ở trên;
  mutation `char_end = char_start + 1` ⇒ test đỏ.
- `chunks.jsonl` của A10 là **bản sao byte-identical** của A0 (test so `read_bytes`).

### Không đổi byte các arm cũ (`sha256sum`)

```text
612e86a1dcb7428a870f204f00bde7ff2a901e2a0b43d02c755c7b6fcbab4a06  docs/corpus/artifacts/chunks.jsonl (A0)
612e86a1dcb7428a870f204f00bde7ff2a901e2a0b43d02c755c7b6fcbab4a06  artifacts/p10-strategy/A10/chunks.jsonl
0ea6bf05032c39c477a681e58f817290381963467d94a81a7ec32ae163d23861  artifacts/p10-strategy/A7/chunks.jsonl
3da8e788be546bbe3446e6f7d7c833e26dcf465442c51b0ac3653737c04fbea4  artifacts/p10-strategy/A8/chunks.jsonl
ab323fee95163483f78b89e7f4266dd87efaaef54a0b9230a48afe1d43c98ca4  artifacts/p10-strategy/A9/chunks.jsonl
```

`provisions.jsonl` của A10 = `ce1e0f43…d494` (trùng artifact chốt). Chạy lại `build` sau khi
tách phần token/cửa sổ sang CPU ra **đúng** `vectors_sha256` cũ ⇒ đường nhúng tất định.

### Chưa làm (ngoài phạm vi ticket)

- So cặp / Holm với A0 và các arm khác: chờ `scripts/pairwise_matrix.py` (ticket 01).
- Arm "A10 + header trong text Điều" để tách hiệu ứng pooling khỏi hiệu ứng header (chưa
  đăng ký).
