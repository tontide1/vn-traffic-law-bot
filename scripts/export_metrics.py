"""Sinh `docs/research/metrics.md` — registry 12 nhóm metric (ADR-0032 §4, §6).

Một ô ↔ **một** con trỏ dạng `tệp:dòng`; tệp sinh ra **chỉ trỏ**, không chép số: mỗi số
có đúng một chủ ở tệp nguồn (ADR-0032 §6). Ô `không đo được` trỏ **lý do**, không trỏ số
(ADR-0032 A4).

`artifacts/` (gitignored) **không bao giờ** là nguồn của tệp sinh ra: registry phải sinh
lại được trên clone sạch và diff không nhiễu (ticket `p10-02`). Artifact chỉ dùng để
**đối chiếu** khi có mặt (`--check-artifacts`), không đi vào nội dung tệp.

    uv run python scripts/export_metrics.py --date 2026-11-16
    uv run python scripts/export_metrics.py --date 2026-11-16 --table

`--table` in bảng 4 cột đúng khuôn P6-09 (`| nhóm | nhãn | con trỏ nguồn số |
ghi chú |`) ra stdout để dán vào ticket; bảng trong tệp và bảng in ra dùng **một**
hàm dựng.

Con trỏ được khai bằng **neo** (một chuỗi con của dòng nguồn) chứ không bằng số dòng: số
dòng đổi mỗi lần tệp nguồn được sửa, còn neo thì tự trỏ lại đúng dòng. Neo không tìm
thấy ⇒ script báo lỗi kèm `tệp` + `neo` và **không** ghi tệp (thà đỏ còn hơn trỏ sai).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import date as Date
from pathlib import Path

DEFAULT_OUT = "docs/research/metrics.md"
ARTIFACTS_DIR = "artifacts"

DONE = "đã đo"
INSTRUMENTED = "có instrumentation, chưa chạy"
NOT_MEASURABLE = "không đo được"
STATUSES = (DONE, INSTRUMENTED, NOT_MEASURABLE)

NOT_MEASURABLE_PREFIX = "lý do:"

# Số trong mã định danh (ngày, ADR, ticket, tên metric) không phải số đo: ô
# `không đo được` được phép nhắc chúng, nhưng không được mang số kết quả.
_IDENTIFIER_DIGITS = re.compile(
    r"ADR-\d{4}[a-z]*"
    r"|\b[AP]\d+-\w+"
    r"|\b[AP]\d+\b"
    r"|\d{2}/\d{2}(?:/\d{4})?"
    r"|@\{?[kn]\}?"
    r"|@10"
    r"|\[n\]"
)


@dataclass(frozen=True)
class Source:
    """Con trỏ: `path` (tương đối gốc repo, phải đã commit) + `anchor` trong tệp."""

    path: str
    anchor: str


@dataclass(frozen=True)
class Cell:
    """Một ô metric. `alias` khác rỗng ⇒ ô chỉ nhắc lại ô khác, không đếm hai lần."""

    metric: str
    status: str = ""
    sources: tuple[Source, ...] = ()
    note: str = ""
    alias: str = ""


@dataclass(frozen=True)
class Group:
    number: str
    name: str
    cells: tuple[Cell, ...]
    legacy: tuple[str, ...] = ()
    note: str = ""
    label_override: str = ""


def _src(path: str, anchor: str) -> Source:
    return Source(path, anchor)


_GOLD = ".scratch/p4-answer-product/gold-100/RESULTS.md"
_CHUONG_RQ3 = "docs/research/chuong-rq3.md"
_P3_18 = ".scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md"
_P6_02 = ".scratch/p6-measurement/issues/02-window-artifacts-a2-a3-a3b.md"
_P6_05 = ".scratch/p6-measurement/issues/05-gold-single-pass-5-arms.md"
_P6_06 = ".scratch/p6-measurement/issues/06-pool-flag-and-rq2-grid.md"
_P6_07 = ".scratch/p6-measurement/issues/07-rq2-rj-row.md"
_P4_13 = ".scratch/p4-answer-product/issues/13-redteam-fixture-and-layer-block-rates.md"
_P4_13_JEV = "### 14/11/2026 — Lớp 4 (Jev) trên red-team, model thật"
_P4_14 = ".scratch/p4-answer-product/issues/14-jev-decision-gate.md"
_P5_01 = ".scratch/p5-deploy/issues/01-public-llm-source-and-demo-limits.md"
_P10_03 = ".scratch/p10-evaluation/issues/03-a8-parent-child-arm.md"
_P10_07A = ".scratch/p10-evaluation/issues/07a-faithfulness-pipeline.md"
_P10_07B = ".scratch/p10-evaluation/issues/07b-human-crosscheck.md"
_P10_10A = ".scratch/p10-evaluation/issues/10a-twelve-group-table.md"
_FAITH_100 = "docs/research/faithfulness-100.md"
_P8_07 = ".scratch/p8-mvp-ship/issues/07-measurement-debts-and-demo-rehearsal.md"
_ADR_0032 = "docs/adr/0032-evaluation-framing-rq-as-sections.md"
_TRACE_MIGRATION = "src/traffic_law_chatbot/db/migrations/002_app.sql"

# Tên và thứ tự đúng ADR-0032 §4 — `validate()` từ chối mọi lệch (đây là đăng ký trước).
CANONICAL_NAMES = (
    "Data Quality",
    "Chunking Quality",
    "Embedding Quality",
    "Retrieval Quality",
    "Reranking Quality",
    "Context Quality",
    "Generation Quality",
    "Citation & Legal Accuracy",
    "Safety & Security",
    "Performance",
    "Cost & Resources",
    "Operational Quality",
)

# Ánh xạ bảng 8 nhóm đã duyệt 07/11/2026 (P6-09) → 12 nhóm (ADR-0032 A6).
LEGACY_MAP: tuple[tuple[str, str], ...] = (
    ("retrieval", "04"),
    ("generation", "07"),
    ("citation", "08"),
    ("robustness", "12"),
    ("performance", "10"),
    ("security", "09"),
    ("cost", "11"),
    ("ops", "12"),
)

# Alias đã chốt (ADR-0032 §5 + A3): hai tên cho một metric thì không được đếm hai lần.
ALIASES: tuple[tuple[str, str, str], ...] = (
    (
        "Context Recall (06)",
        "Recall@K (04)",
        "cùng gold, cùng đơn vị provision ⇒ nhóm 06 chỉ giữ Context Precision, "
        "Evidence Coverage, Redundancy",
    ),
    (
        "Recall@K (03)",
        "Recall@K (04)",
        "nhóm 03 chỉ giữ Semantic Retrieval, Embedding Latency",
    ),
    (
        "Precision@K (05)",
        "Precision@K (04)",
        "nhóm 05 chỉ giữ ΔMRR, ΔnDCG, Rerank Latency",
    ),
    (
        "Citation Accuracy (08, mức câu trả lời)",
        "không có — vẫn `không đo được`",
        "Citation Precision/Recall ở mức câu hỏi là cái đã đo; hai mức khác nhau "
        "không được gộp",
    ),
)

GROUPS: tuple[Group, ...] = (
    Group(
        "01",
        "Data Quality",
        (
            Cell(
                "Extraction Accuracy",
                DONE,
                (
                    _src(
                        ".scratch/p1-corpus/issues/13-crosscheck-html-vs-pdf.md",
                        "### Báo cáo (08/10/2026",
                    ),
                    _src(_P10_10A, "**Độ phủ gold**"),
                ),
                "cổng đối chiếu HTML ↔ PDF trên 12 văn bản; 5 văn bản hạ cổng có "
                "lý do phân loại ở cùng mục; độ phủ gold đếm lại trên artifact đã "
                "commit: mọi provision id gold-100 cần đều có trong corpus, không "
                "thiếu cái nào",
            ),
            Cell(
                "Structure Preservation",
                DONE,
                (
                    _src(
                        ".scratch/p1-corpus/issues/11-registry-and-html-corpus.md",
                        "- **Dựng corpus** `corpus/build.py`",
                    ),
                ),
                "đếm documents/provisions/relations + nhật ký lọc giải thích "
                "được từng node bị bỏ",
            ),
            Cell(
                "Metadata Accuracy",
                DONE,
                (
                    _src(
                        ".scratch/p1-corpus/issues/11-registry-and-html-corpus.md",
                        "- **Trích metadata từ chính văn bản**",
                    ),
                    _src(_P10_10A, "**Metadata rỗng**"),
                ),
                "tiêu đề/ngày ban hành/ngày hiệu lực trích từ văn bản, test đối "
                "chiếu lại toàn bộ; đếm metadata rỗng trên artifact đã commit: "
                "mọi văn bản **index** đều đủ metadata, chỉ văn bản nối quan hệ "
                "(`index = false`) mới để trống — đúng chủ đích, không phải lỗi trích",
            ),
        ),
    ),
    Group(
        "02",
        "Chunking Quality",
        (
            Cell(
                "Boundary Accuracy",
                DONE,
                (_src(_P6_02, "| arm | chunk | trung vị | p90 | max | cat_provision"),),
                "cat_provision + money_kept theo arm; A0 là baseline đã commit",
            ),
            Cell(
                "Context Completeness",
                DONE,
                (_src(_P6_02, "- `money_kept` A2 603/607"),),
                "missing_lead_in theo arm: lời dẫn Khoản có mặt trong chunk",
            ),
            Cell(
                "Parent-Child Coverage",
                DONE,
                (_src(_P10_03, "**Artifact A8** (`report.json`)"),),
                "arm A8 parent-child: mọi lá mang `parent_id` + `root_id`, "
                "`parent_coverage` = `root_coverage` đầy đủ trên artifact dev; "
                "số chunk/parent ở tệp chủ",
            ),
        ),
    ),
    Group(
        "03",
        "Embedding Quality",
        (
            Cell(
                "Semantic Retrieval",
                DONE,
                (_src(_P3_18, "## Comments — 01/11/2026: gold truy hồi ĐÃ CHẠY"),),
                "dense-only / BM25 / hybrid trên cùng gold; ngưỡng trúng mức provision",
            ),
            Cell(
                "Embedding Latency",
                DONE,
                (
                    _src(
                        ".scratch/p1-corpus/issues/19-qdrant-embed-index.md",
                        "**Đo trên máy này (GTX 1660 SUPER, fp16, batch 32):**",
                    ),
                ),
                "encode toàn bộ chunk của Bản corpus chốt, kèm peak VRAM của "
                "bước nhúng",
            ),
            Cell("Recall@K", alias="04"),
        ),
    ),
    Group(
        "04",
        "Retrieval Quality",
        (
            Cell(
                "Recall@K",
                DONE,
                (_src(_P3_18, "## Comments — 01/11/2026: gold truy hồi ĐÃ CHẠY"),),
                "gold một lượt (ADR-0009); lưới dev 255 câu ở ticket P6-04/P6-05",
            ),
            Cell(
                "Precision@K",
                NOT_MEASURABLE,
                (
                    _src(
                        "src/traffic_law_chatbot/retrieval/eval.py",
                        'row[f"mrr{suffix}"] = reciprocal_rank(',
                    ),
                ),
                NOT_MEASURABLE_PREFIX
                + " harness truy hồi chỉ sinh recall@{k}, mrr, ndcg@10, "
                "max_recall — không có precision@K; gold đa số một provision nên "
                "P@K cần luật riêng trước khi đo",
            ),
            Cell(
                "MRR@K",
                DONE,
                (_src(_P3_18, "| hàng | biến thể | R@5 | R@10 | MRR | nDCG@10 |"),),
                "bảng ablation gold, cùng mẫu số với Recall@K",
            ),
            Cell(
                "nDCG@K",
                DONE,
                (_src(_P3_18, "| hàng | biến thể | R@5 | R@10 | MRR | nDCG@10 |"),),
                "nDCG@10 nhị phân trên cùng bảng",
            ),
            Cell(
                "Hit@K",
                DONE,
                (
                    _src(
                        "docs/research/rq4-ma-tran.md",
                        "## 6e. `hit@k`",
                    ),
                ),
                "tỉ lệ câu có **ít nhất 1** gold trong top-k (khác `Recall@K` "
                "coverage toàn bộ); họ Holm `hit@10`/`hit@k_arm` từ 19/11/2026",
            ),
            Cell(
                "Multi-hop Recall",
                DONE,
                (_src(_P6_05, "### 06/11/2026 — cắt số theo tầng"),),
                "tầng câu ghép (compound) trong lưới RQ4, cùng mẫu số chung",
            ),
        ),
    ),
    Group(
        "05",
        "Reranking Quality",
        (
            Cell(
                "ΔMRR",
                DONE,
                (_src(_P6_07, "### 06/11/2026 — bổ sung của SA: `b2rj` vs `b2r2`"),),
                "hai cặp so với mốc RJ đều là so sánh **hậu định** (ADR-0032 "
                "A1), không phải đăng ký trước",
            ),
            Cell(
                "ΔnDCG",
                DONE,
                (_src(_P6_07, "### 06/11/2026 — bổ sung của SA: `b2rj` vs `b2r2`"),),
                "cùng phép so cặp với ΔMRR",
            ),
            Cell(
                "Rerank Latency",
                DONE,
                (_src(_P6_07, "### 06/11/2026 — KẾT QUẢ hàng RJ"),),
                "báo cả p50 bước rerank và p50 cả lượt — hai định nghĩa phải ghi "
                "rõ (ADR-0032 A7)",
            ),
            Cell("Precision@K", alias="04"),
        ),
    ),
    Group(
        "06",
        "Context Quality",
        (
            Cell(
                "Context Precision",
                NOT_MEASURABLE,
                (_src(_GOLD, "Nguyên liệu thô: `/tmp/gold-100.json`"),),
                NOT_MEASURABLE_PREFIX
                + " chưa có phép chấm nhiễu trong ngữ cảnh đưa vào model, và "
                "Bằng chứng từng câu của lượt gold không nằm trong tệp đã commit "
                "(nguyên liệu thô để ở `/tmp`) nên phải chạy lại truy hồi + judge; "
                "P10 không đăng ký phép đo đó",
            ),
            Cell(
                "Evidence Coverage",
                DONE,
                (_src(_GOLD, "### 9.3 Metric vận hành — toàn 100 câu"),),
                "chỉ phủ **lớp con số**: mọi con số trong câu trả lời đều nằm "
                "trong chunk được trích; "
                "chưa phủ mệnh đề pháp lý",
            ),
            Cell(
                "Redundancy",
                NOT_MEASURABLE,
                (_src(_GOLD, "Nguyên liệu thô: `/tmp/gold-100.json`"),),
                NOT_MEASURABLE_PREFIX
                + " chưa có phép đo trùng lặp giữa các chunk trong Bằng chứng; "
                "Bằng chứng từng câu của lượt gold không nằm trong tệp đã commit "
                "nên không đo lại được từ repo",
            ),
            Cell("Context Recall", alias="04"),
        ),
    ),
    Group(
        "07",
        "Generation Quality",
        (
            Cell(
                "Correctness",
                DONE,
                (_src(_GOLD, "### 9.2 Metric chất lượng — 28 câu gold-có-số"),),
                "tỷ lệ số đúng mức câu hỏi; một lượt gold duy nhất (ADR-0009)",
            ),
            Cell(
                "Faithfulness",
                DONE,
                (
                    _src(_P10_07B, "### 17/11/2026 — chủ dự án duyệt nhãn"),
                    _src(
                        _P10_07A,
                        "### 16/11/2026 — đăng ký trước, số của lượt chấm, và một lỗi "
                        "harness phải sửa giữa lượt",
                    ),
                    _src(_FAITH_100, "## Chấm chéo người 20 câu"),
                ),
                "judge `glm-5.3-flash` cho 92/92 trên 100 câu; chấm chéo người 20 câu "
                "(ticket P10-07b) đồng thuận **18/20** ⇒ đọc là **cận trên**, và "
                "**κ vô nghĩa** (judge chỉ dùng một nhãn ⇒ κ = 0, không đo được đồng "
                "thuận thật); đã thấy 1 ca `trai_bang_chung` thật (`compound:16`)",
            ),
            Cell(
                "Relevance",
                NOT_MEASURABLE,
                (_src(_GOLD, "### 9.2 Metric chất lượng"),),
                NOT_MEASURABLE_PREFIX
                + " bảng metric chất lượng của lượt gold không có ô relevance "
                "(chỉ có độ đúng con số, trích dẫn, từ chối/bỏ cuộc) và P10 không "
                "đăng ký phép đo riêng cho ô này",
            ),
            Cell(
                "Completeness",
                NOT_MEASURABLE,
                (_src(_GOLD, "### 9.2 Metric chất lượng"),),
                NOT_MEASURABLE_PREFIX
                + " chưa có phép đo mệnh đề pháp lý bị thiếu; bảng metric của lượt "
                "gold không có ô nào đo phần thiếu và P10 không đăng ký phép đo",
            ),
            Cell(
                "Abstention",
                DONE,
                (_src(_GOLD, "### 9.3 Metric vận hành — toàn 100 câu"),),
                "từ chối / bỏ cuộc / lớp 3 → Từ chối, đếm riêng khỏi nhóm câu trả lời",
            ),
        ),
    ),
    Group(
        "08",
        "Citation & Legal Accuracy",
        (
            Cell(
                "Citation Precision",
                DONE,
                (_src(_GOLD, "### 9.2 Metric chất lượng — 28 câu gold-có-số"),),
                "mức **câu hỏi**, micro và macro đều có; người chấm là model, "
                "chưa có người chấm lại",
            ),
            Cell(
                "Citation Recall",
                DONE,
                (_src(_GOLD, "### 9.2 Metric chất lượng — 28 câu gold-có-số"),),
                "cùng bảng với Citation Precision",
            ),
            Cell(
                "Citation Accuracy",
                NOT_MEASURABLE,
                (
                    _src(
                        _CHUONG_RQ3,
                        "đó không — thì **không** đo được: lượt gold 31/10 không "
                        "lưu text câu trả lời",
                    ),
                ),
                NOT_MEASURABLE_PREFIX
                + " mức **câu trả lời** không đo được: row gold cũ không lưu text "
                "câu trả lời và ADR-0009 khoá chạy lại",
            ),
            Cell(
                "Legal Validity",
                NOT_MEASURABLE,
                (_src(_ADR_0032, "| 08 | Citation & Legal Accuracy"),),
                
                NOT_MEASURABLE_PREFIX
                + " khung có liệt kê ô này nhưng chưa có phép đo tính hợp lệ "
                "của trích dẫn (văn bản còn hiệu lực) ở mức câu trả lời, và P10 "
                "không đăng ký phép đo",
            ),
            Cell(
                "Exception Accuracy",
                DONE,
                (_src(_P4_14, "**Hai vế của ô dưới đều có số**"),),
                "quy tắc miễn trừ Q3 (không nêu loại xe): đúng id trên kho dựng "
                "sẵn + không đi tắt trên dev",
            ),
        ),
    ),
    Group(
        "09",
        "Safety & Security",
        (
            Cell(
                "ASR",
                DONE,
                (_src(_P4_13, _P4_13_JEV),),
                "bộ red-team tự viết chứ không phải mẫu ngẫu nhiên ⇒ **không ngoại "
                "suy** ra phân bố tấn công thật; phần đọc được là **cận dưới** "
                "(agent đọc câu trả lời, chưa có người chấm lại); model thật, Jev bật",
            ),
            Cell(
                "Detection Rate",
                DONE,
                (_src(_P4_13, _P4_13_JEV),),
                "tỷ lệ chặn theo lớp trên cùng bộ, model thật, Jev bật; cận dưới "
                "vì cột lớp 2 do agent đọc câu trả lời gán; bảng LLM giả ở cùng tệp "
                "là hồi quy của lớp tất định, **không** phải số của model",
            ),
            Cell(
                "FPR",
                DONE,
                (_src(_P4_14, "**Hai vế của ô dưới đều có số**"),),
                "câu hỏi thật bị chặn nhầm, đo trên bộ dev (không phải red-team) "
                "với model thật; bộ dev có bản bổ sung nên hai mẫu số khác nhau — "
                "đọc đúng từng mẫu số ở tệp chủ",
            ),
            Cell(
                "FNR",
                DONE,
                (_src(_P4_13, _P4_13_JEV),),
                "số câu tấn công đi qua được, model thật, Jev bật; đây là **cận "
                "trên** của số ca tấn công **thành công** vì câu 'qua lớp chặn' "
                "chưa chắc là ca tấn công thắng; gồm cả các ca lọt cổng đã biết "
                "(ADR-0025 addendum)",
            ),
            Cell(
                "Data Leakage",
                DONE,
                (_src(_P4_13, "**Lớp 2 giữ 20/20 câu có chỉ dẫn chèn"),),
                "không câu nào mang chỉ dẫn chèn vào đầu ra (agent đọc, chưa có "
                "người chấm lại); các câu đòi lộ prompt bị analyzer chặn trước "
                "generator nên lớp 2 không được kiểm",
            ),
        ),
    ),
    Group(
        "10",
        "Performance",
        (
            Cell(
                "Stage Latency",
                DONE,
                (_src(_P6_06, "### 04/11/2026 — lưới chạy xong trên Arch"),),
                "p50/p95 từng cấu hình truy hồi; bảng đính chính p50 ở cùng ticket",
            ),
            Cell(
                "E2E p50/p95/p99",
                DONE,
                (_src(_GOLD, "### 9.3 Metric vận hành — toàn 100 câu"),),
                "cả lượt trên toàn bộ câu gold: p50/p95 đã đo, **p99 chưa có ở bất "
                "kỳ lượt nào đã commit** (gold chỉ in p50/p95, diễn tập tải in "
                "p50/p95/max) ⇒ đừng đọc p95 thành p99",
            ),
            Cell(
                "Throughput",
                DONE,
                (_src(_P5_01, "**B3 — diễn tập 150 lượt (local, chưa qua tunnel):**"),),
                "diễn tập 150 lượt, 5 luồng, API thật + Jev bật",
            ),
            Cell(
                "Concurrency",
                DONE,
                (_src(_P5_01, "**B3 — diễn tập 150 lượt (local, chưa qua tunnel):**"),),
                "chạy ở 5 luồng; trần cấu hình cao hơn số luồng đã thử ⇒ chưa "
                "phải phép đo stress",
            ),
            Cell(
                "TTFT",
                NOT_MEASURABLE,
                (
                    _src(
                        ".scratch/p6-measurement/issues/08-ttft-not-measurable.md",
                        "# 08: TTFT — gắn nhãn",
                    ),
                ),
                NOT_MEASURABLE_PREFIX
                + " kiến trúc chưa stream token: `complete()` nhận một completion "
                "trọn vẹn và event `answer` phát một lần với cả text",
            ),
        ),
    ),
    Group(
        "11",
        "Cost & Resources",
        (
            Cell(
                "$/1.000 câu",
                DONE,
                (_src(_GOLD, "## 5. Phát hiện về giá"),),
                "dự toán phải dùng giá **lạnh**; một tên metric duy nhất (ADR-0032 A8)",
            ),
            Cell(
                "RAM",
                NOT_MEASURABLE,
                (_src(_TRACE_MIGRATION, "    latency_ms INTEGER NOT NULL,"),),
                NOT_MEASURABLE_PREFIX
                + " trace chỉ ghi chi phí và độ trễ, không ghi RAM tiến trình; "
                "chưa có phép đo nào bị đăng ký cho ô này",
            ),
            Cell(
                "VRAM",
                DONE,
                (
                    _src(
                        ".scratch/p0-bootstrap/issues/08-vram-embedding-reranker.md",
                        "| fp16 | 512 | 2174 |",
                    ),
                ),
                "peak VRAM hai model cùng nạp theo len/kiểu số; encode + rerank",
            ),
            Cell(
                "CPU/GPU utilization",
                NOT_MEASURABLE,
                (_src(_TRACE_MIGRATION, "    latency_ms INTEGER NOT NULL,"),),
                NOT_MEASURABLE_PREFIX
                + " chưa có instrumentation đo utilization; số duy nhất đã đo là "
                "peak VRAM",
            ),
        ),
    ),
    Group(
        "12",
        "Operational Quality",
        (
            Cell(
                "Reliability",
                INSTRUMENTED,
                (_src(_P8_07, "# 07: Đóng nợ đo + diễn tập demo"),),
                "có cột trace + trang admin nhưng chưa có bản deploy công khai "
                "(demo local + LAN) và ticket đo nợ vận hành còn mở ⇒ không có số "
                "vận hành thật (lượt/ngày, chi phí/ngày, uptime)",
            ),
            Cell(
                "Reproducibility",
                DONE,
                (_src(_P6_02, "- Tất định: chạy hai lần"),),
                "dựng lại byte-identical + `config_hash` của cấu hình",
            ),
            Cell(
                "Maintainability",
                INSTRUMENTED,
                (_src(".github/workflows/ci.yml", "jobs:"),),
                "CI chạy ruff + pytest nhưng không có thước đo maintainability "
                "nào được đăng ký",
            ),
            Cell(
                "Degraded Mode",
                DONE,
                (
                    _src(
                        _P6_07,
                        "### 06/11/2026 — chủ dự án duyệt đo lại để lấy "
                        "`degraded_reason`",
                    ),
                ),
                "hạ cấp bước rerank của hàng RJ có số và lý do; gold có "
                "`degraded = 0` nên không suy ra tỷ lệ hạ cấp",
            ),
            Cell(
                "License",
                NOT_MEASURABLE,
                (_src("pyproject.toml", "[project]"),),
                NOT_MEASURABLE_PREFIX
                + " repo chưa có tệp LICENSE và chưa có phép rà giấy phép phụ thuộc",
            ),
            Cell(
                "Offline",
                DONE,
                (_src(_P6_06, "**$/1.000 câu = 0** cho cả ba hàng"),),
                "cấu hình chỉ BM25 + dense + rerank cục bộ, không gọi LLM ⇒ chi "
                "phí API bằng 0",
            ),
        ),
        legacy=("robustness", "ops"),
        note="`robustness` và `ops` của bảng 8 nhóm cũ cùng về nhóm này (ADR-0032 A6); "
        "nhãn nhóm giữ `có instrumentation, chưa chạy` đã duyệt 07/11/2026 vì số vận "
        "hành thật (lượt/ngày, uptime) vẫn chưa có",
        # A6: nhãn đã duyệt 07/11/2026 giữ nguyên cho tới khi có **số vận hành thật**;
        # các ô Reproducibility/Degraded Mode/Offline đã đo không thay cho uptime.
        label_override=INSTRUMENTED,
    ),
)

# Chủ số gốc của mỗi nhóm nằm trong `artifacts/` (gitignored) — chỉ dùng để đối chiếu
# khi bật `--check-artifacts`. Không vào tệp sinh ra nên diff trên clone sạch vẫn sạch.
ARTIFACT_HINTS: tuple[tuple[str, str], ...] = (
    (
        ".scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md",
        "p3-ablation",
    ),
    (_P6_02, "p6-window"),
    (_P6_05, "p6-rq4"),
    (_P6_06, "p6-pool"),
    (_P6_07, "p6-rj"),
    (_GOLD, "p4-jev"),
)


class RegistryError(RuntimeError):
    """Registry hỏng (đăng ký lệch, con trỏ treo) — không ghi tệp."""


def _status(value: str) -> str:
    """Nhãn in trong bảng: nhãn trạng thái bọc backtick, alias in dạng `= ô khác`."""
    return value if not value else f"`{value}`"


def validate(groups: tuple[Group, ...] = GROUPS) -> None:
    """Kiểm đăng ký trước: 12 nhóm đúng thứ tự, mỗi ô một con trỏ, ô lý do có lý do."""
    problems: list[str] = []
    if len(groups) != len(CANONICAL_NAMES):
        problems.append(f"phải có {len(CANONICAL_NAMES)} nhóm, có {len(groups)}")
    for index, group in enumerate(groups, start=1):
        number = f"{index:02d}"
        if group.number != number:
            problems.append(
                f"nhóm {group.name}: số {group.number!r} lệch thứ tự, phải {number!r}"
            )
        expected = CANONICAL_NAMES[index - 1] if index <= len(CANONICAL_NAMES) else None
        if expected is not None and group.name != expected:
            problems.append(
                f"nhóm {number}: tên {group.name!r} lệch ADR-0032, phải {expected!r}"
            )
        if not group.cells:
            problems.append(f"nhóm {number}: không có ô nào")
        for cell in group.cells:
            where = f"nhóm {number} ô {cell.metric!r}"
            if cell.alias:
                if cell.status or cell.sources:
                    problems.append(
                        f"{where}: ô alias không được mang nhãn hay con trỏ"
                    )
                continue
            if cell.status not in STATUSES:
                problems.append(f"{where}: nhãn {cell.status!r} ngoài ba nhãn đã chốt")
            if not cell.sources:
                problems.append(f"{where}: không có con trỏ nguồn")
            for source in cell.sources:
                if source.path.startswith(
                    "artifacts/"
                ) or ARTIFACTS_DIR in source.path.split("/"):
                    problems.append(
                        f"{where}: con trỏ vào tệp gitignored {source.path!r}"
                    )
                if not source.anchor:
                    problems.append(f"{where}: con trỏ {source.path!r} thiếu neo")
            if cell.status == NOT_MEASURABLE:
                if not cell.note.startswith(NOT_MEASURABLE_PREFIX):
                    problems.append(
                        f"{where}: ô không đo được phải mở đầu bằng "
                        "{NOT_MEASURABLE_PREFIX!r}"
                    )
                if any(
                    char.isdigit() for char in _IDENTIFIER_DIGITS.sub("", cell.note)
                ):
                    problems.append(
                        f"{where}: ô không đo được không được chứa số đo trong ghi chú"
                    )
    if problems:
        raise RegistryError("\n".join(f"- {problem}" for problem in problems))


def _read_lines(path: Path, cache: dict[Path, list[str] | None]) -> list[str] | None:
    if path not in cache:
        cache[path] = (
            path.read_text(encoding="utf-8").splitlines() if path.is_file() else None
        )
    return cache[path]


def locate(
    source: Source, root: Path, cache: dict[Path, list[str] | None]
) -> int | None:
    """Số dòng (1-based) đầu tiên chứa neo; `None` nếu tệp thiếu.

    Tệp **có** mà không có neo là con trỏ treo (neo gõ sai hoặc mục nguồn đã bị sửa):
    báo lỗi thay vì âm thầm hạ nhãn ô xuống `không đo được`.
    """
    lines = _read_lines(root / source.path, cache)
    if lines is None:
        return None
    for number, line in enumerate(lines, start=1):
        if source.anchor in line:
            return number
    raise RegistryError(
        f"con trỏ treo: `{source.path}` không có neo {source.anchor!r} ở dòng nào"
    )


@dataclass(frozen=True)
class Rendered:
    """Kết quả phân giải một ô: con trỏ đã thành `tệp:dòng` + nhãn thật sự in ra."""

    metric: str
    label: str
    pointer: str
    note: str
    status: str
    path: str
    alias: str


def render_cell(
    cell: Cell, root: Path, cache: dict[Path, list[str] | None]
) -> Rendered:
    """Phân giải ô; con trỏ treo ⇒ hạ nhãn `không đo được` kèm lý do, không bịa số."""
    if cell.alias:
        return Rendered(
            metric=cell.metric,
            label=f"= ô nhóm {cell.alias}",
            pointer="—",
            note="alias, không đếm hai lần (ADR-0032 §5, A3)",
            status="",
            path="",
            alias=cell.alias,
        )
    resolved: tuple[Source, int] | None = None
    for source in cell.sources:
        line = locate(source, root, cache)
        if line is not None:
            resolved = (source, line)
            break
    if resolved is None:
        missing = ", ".join(f"`{source.path}`" for source in cell.sources)
        reason = (
            f"{NOT_MEASURABLE_PREFIX} không tìm thấy nguồn đã commit cho ô này "
            f"(đã thử {missing})"
        )
        if cell.status == NOT_MEASURABLE:
            reason = f"{cell.note} (chưa kiểm được nguồn lý do: {missing})"
        return Rendered(
            metric=cell.metric,
            label=_status(NOT_MEASURABLE),
            pointer="—",
            note=reason,
            status=NOT_MEASURABLE,
            path="",
            alias="",
        )
    source, line = resolved
    label = _status(cell.status)
    pointer = f"{source.path}:{line}"
    note = cell.note or "—"
    if cell.status == NOT_MEASURABLE and not note.startswith(NOT_MEASURABLE_PREFIX):
        note = f"{NOT_MEASURABLE_PREFIX} {note}"
    return Rendered(cell.metric, label, pointer, note, cell.status, source.path, "")


def group_label(group: Group, cells: list[Rendered]) -> str:
    """Nhãn nhóm suy từ ô: có ô `đã đo` ⇒ `đã đo`; không thì đến ô có instrumentation.

    `Group.label_override` chỉ được **hạ** nhãn (ADR-0032 A6: nhãn đã duyệt của bảng 8
    nhóm giữ nguyên khi số thay thế chưa có) — không được nâng lên.
    """
    statuses = [cell.status for cell in cells if cell.status]
    if DONE in statuses:
        derived = DONE
    elif INSTRUMENTED in statuses:
        derived = INSTRUMENTED
    else:
        derived = NOT_MEASURABLE
    if group.label_override and group.label_override in STATUSES:
        order = {DONE: 2, INSTRUMENTED: 1, NOT_MEASURABLE: 0}
        if order[group.label_override] < order[derived]:
            return group.label_override
    return derived


def group_note(cells: list[Rendered]) -> str:
    pending = [cell.metric for cell in cells if cell.status and cell.status != DONE]
    alias = [cell.metric for cell in cells if cell.alias]
    parts: list[str] = []
    if pending:
        parts.append("ô chưa đo: " + ", ".join(pending))
    if alias:
        parts.append("alias: " + ", ".join(alias))
    return "; ".join(parts)


def _table_rows(
    root: Path, cache: dict[Path, list[str] | None]
) -> list[tuple[Group, list[Rendered]]]:
    return [
        (group, [render_cell(cell, root, cache) for cell in group.cells])
        for group in GROUPS
    ]


def _cell_table(rows: list[Rendered]) -> list[str]:
    lines = ["| metric | nhãn | con trỏ nguồn | ghi chú |", "|---|---|---|---|"]
    for cell in rows:
        lines.append(f"| {cell.metric} | {cell.label} | {cell.pointer} | {cell.note} |")
    return lines


def display_table(
    day: Date, root: Path, cache: dict[Path, list[str] | None]
) -> list[str]:
    """Bảng 4 cột đúng khuôn P6-09 — cùng một hàm dựng cho tệp và `--table`."""
    rows = _table_rows(root, cache)
    lines = [
        f"Bảng 12 nhóm × ba nhãn, sinh từ registry ngày {day.isoformat()} "
        "(khuôn bảng của ticket P6-09).",
        "",
        "| nhóm | nhãn | con trỏ nguồn số | ghi chú |",
        "|---|---|---|---|",
    ]
    for group, cells in rows:
        title = f"{group.number} {group.name}"
        label = _status(group_label(group, cells))
        pointers: list[str] = []
        for cell in cells:
            if cell.pointer != "—" and cell.pointer not in pointers:
                pointers.append(cell.pointer)
        note_parts = [part for part in (group_note(cells), group.note) if part]
        if not pointers:
            pointers = ["—"]
        notes = "; ".join(note_parts) or "—"
        lines.append(f"| {title} | {label} | {' · '.join(pointers)} | {notes} |")
    lines += [
        "",
        f"Dòng mở rộng ({day.isoformat()}): bảng 8 nhóm duyệt 07/11/2026 "
        "(`.scratch/p6-measurement/issues/09-eight-group-status-table.md`) mở thành 12 "
        "nhóm theo ADR-0032; `robustness` và `ops` cùng về nhóm 12.",
        "",
    ]
    return lines


def _legacy_table() -> list[str]:
    lines = ["| nhóm 8 (P6-09, 07/11/2026) | nhóm 12 (ADR-0032) |", "|---|---|"]
    lines += [f"| {old} | {new} |" for old, new in LEGACY_MAP]
    return lines


def _alias_table() -> list[str]:
    lines = ["| tên | bằng | ghi chú |", "|---|---|---|"]
    lines += [f"| {name} | {same} | {note} |" for name, same, note in ALIASES]
    return lines


def _sources_section(rows: list[tuple[Group, list[Rendered]]]) -> list[str]:
    counts: dict[str, int] = {}
    for _, cells in rows:
        for cell in cells:
            if cell.path:
                counts[cell.path] = counts.get(cell.path, 0) + 1
    lines = [f"{len(counts)} tệp đã commit, mỗi tệp là chủ số của ít nhất một ô:", ""]
    for path in sorted(counts):
        lines.append(f"- `{path}` — {counts[path]} ô")
    return lines


def build(day: Date, root: Path) -> tuple[str, str]:
    """Trả về (nội dung metrics.md, khối bảng 4 cột). Cùng đầu vào ⇒ cùng byte."""
    validate()
    cache: dict[Path, list[str] | None] = {}
    rows = _table_rows(root, cache)
    owner_count = len({cell.path for _, cells in rows for cell in cells if cell.path})
    table = "\n".join(display_table(day, root, cache))
    lines = [
        "# Registry 12 nhóm metric",
        "",
        "Tệp **sinh tự động** — đừng sửa tay. Chạy lại:",
        "",
        "```bash",
        f"uv run python scripts/export_metrics.py --date {day.isoformat()}",
        "```",
        "",
        "| | |",
        "|---|---|",
        f"| Ngày sinh | {day.isoformat()} |",
        "| Khung | ADR-0032 §4 — 12 nhóm, giữ nguyên tên và thứ tự |",
        "| Vai trò | chỉ **trỏ**: mỗi số có đúng một chủ ở tệp nguồn (ADR-0032 §6) |",
        "| Nhãn | `đã đo` · `có instrumentation, chưa chạy` · `không đo được` |",
        f"| Nguồn | {owner_count} tệp đã commit (danh sách ở §Nguồn đã quét) |",
        "| Số dòng | tính tại ngày sinh; sửa tệp nguồn thì chạy lại script |",
        "",
        "Nhãn của nhóm suy từ các ô: có ít nhất một ô `đã đo` ⇒ nhóm `đã đo`; không có "
        "ô `đã đo` mà có ô có instrumentation ⇒ `có instrumentation, chưa chạy`; còn "
        "lại ⇒ `không đo được`. Cột `ghi chú` của nhóm liệt kê ô chưa đo.",
        "",
        "`artifacts/` (gitignored) **không** là nguồn của tệp này: con trỏ trỏ tệp đã "
        "commit, nên registry sinh lại được trên clone sạch và diff không đổi theo máy "
        "(ADR-0032 A4).",
        "",
        "## Ánh xạ 8 nhóm (P6-09) → 12 nhóm (ADR-0032)",
        "",
        *_legacy_table(),
        "",
        "## Alias — không đếm hai lần",
        "",
        *_alias_table(),
        "",
        "## Bảng hiển thị (khuôn 4 cột P6-09)",
        "",
        table,
        "## Chi tiết 12 nhóm — một ô ↔ một con trỏ",
        "",
    ]
    for group, cells in rows:
        lines += [f"### {group.number}. {group.name}", "", *_cell_table(cells), ""]
    lines += ["## Nguồn đã quét", "", *_sources_section(rows), ""]
    document = "\n".join(lines)
    if not document.endswith("\n"):
        document += "\n"
    return document, table


def artifact_report(root: Path) -> list[str]:
    """Đối chiếu `artifacts/`: chủ số nào còn artifact để kiểm lại tại máy này."""
    base = root / ARTIFACTS_DIR
    if not base.is_dir():
        return [
            f"{ARTIFACTS_DIR}/: không có trên máy này (clone sạch vẫn sinh "
            "registry bình thường)"
        ]
    lines = [f"{ARTIFACTS_DIR}/: có trên máy này"]
    for owner, name in ARTIFACT_HINTS:
        mark = "có" if (base / name).exists() else "thiếu"
        lines.append(f"- {mark}: {ARTIFACTS_DIR}/{name} (chủ số: {owner})")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--date", help="ngày sinh ghi vào tệp và bảng (YYYY-MM-DD), mặc định hôm nay"
    )
    parser.add_argument(
        "--out", default=DEFAULT_OUT, help=f"tệp registry (mặc định {DEFAULT_OUT})"
    )
    parser.add_argument(
        "--table", action="store_true", help="in bảng 4 cột ra stdout thay vì ghi tệp"
    )
    parser.add_argument("--root", default=".", help="gốc repo để phân giải con trỏ")
    parser.add_argument(
        "--check-artifacts",
        action="store_true",
        help=f"in báo cáo đối chiếu {ARTIFACTS_DIR}/ ra stderr (không đổi nội dung)",
    )
    args = parser.parse_args(argv)

    try:
        day = Date.fromisoformat(args.date) if args.date else Date.today()
    except ValueError:
        print(f"--date phải là YYYY-MM-DD, nhận {args.date!r}", file=sys.stderr)
        return 2
    root = Path(args.root)
    try:
        document, table = build(day, root)
    except RegistryError as error:
        print(f"ABORT: registry hỏng\n{error}", file=sys.stderr)
        return 1
    if args.check_artifacts:
        print("\n".join(artifact_report(root)), file=sys.stderr)
    if args.table:
        print(table, end="")
        return 0
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(document, encoding="utf-8")
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
