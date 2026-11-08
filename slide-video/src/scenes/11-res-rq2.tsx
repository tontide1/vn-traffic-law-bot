import { Den, H2, Note, Reveal, Row, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

const rows: Row[] = [
  {
    cells: [
      <span>Không rerank <Den>(hybrid BM25 + vector)</Den></span>,
      "0,4667",
      "0,3149",
      "127 ms",
      "0",
    ],
  },
  { cells: [<span>R1 cục bộ <Den>(reranker gốc, GPU)</Den></span>, "0,5255", "0,3987", "11 001 ms", "0"] },
  {
    key: true,
    cells: [
      <span><b>RJ — Jev qua API</b> <Den>rc = 20</Den></span>,
      <b>0,5353</b>,
      <b><Son>0,4569</Son></b>,
      <b><Son>759 ms</Son></b>,
      "0,37",
    ],
  },
];

export const ResRq2: React.FC = () => (
  <Slide
    sec="Kết quả · RQ2"
    page={11}
    src="ticket 07:226-235 (bảng rc20), 307-317, 309-321 (bổ sung R2) · artifacts/p6-rj/b2rj-rc20.json · dev 255 câu · chỉ số: slide 04"
  >
    <Reveal delay={0.05}>
      <H2>Rerank có cần? Ba lựa chọn trên cùng 255 câu</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 22 }}
      cols={[
        { label: "Cấu hình", width: 290 },
        { label: "Recall@10", num: true },
        { label: "MRR", num: true },
        { label: "p50 / câu", num: true },
        { label: "$/1.000 câu", num: true },
      ]}
      rows={rows}
    />
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 44, marginTop: 28 }}>
      <Reveal delay={0.55}>
        <Note>
          So với <b>không</b> rerank: Recall@10 +0,0686 [+0,0314; +0,1078] p = 0,002 · MRR +0,1420.
          <br />
          So với <b>R1</b>: MRR +0,0582 p = 0,000, nDCG +0,0452 · Recall@10 +0,0098 <b>trong nhiễu</b> (p = 0,420).
        </Note>
      </Reveal>
      <Reveal delay={0.7}>
        <Note>
          Đọc đúng: Jev <b>không</b> hơn R1 về số mảnh đúng trong top 10 — nó hơn ở <b>thứ hạng</b> và nhanh hơn ~14
          lần, đổi lại $0,37 mỗi 1.000 câu.
        </Note>
      </Reveal>
    </div>
    <Reveal delay={0.85} style={{ marginTop: 20, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
      <Note>
        <b>So với R2</b> (checkpoint-4500), so cặp trên cùng 255 câu, <b style={{ color: C.son }}>không đăng ký trước</b>:
        Recall@10 <b>+0,0471</b> [+0,0176; +0,0765] p = 0,002 · MRR <b>+0,1041</b> [+0,0638; +0,1507] p = 0,000 ·
        Recall@5 +0,0882 p = 0,000 · nDCG@10 +0,0890 p = 0,000 — RJ hơn cả bốn chỉ số.
      </Note>
    </Reveal>
  </Slide>
);
