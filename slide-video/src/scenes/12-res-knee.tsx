import { Den, H2, Note, Reveal, Row, Slide, Tbl } from "../design/parts";
import { C } from "../design/theme";

const rows: Row[] = [
  { cells: [<span>b2r1 <Den>R1</Den></span>, "10", "0,4765", "−0,0490", "5 707 ms", "10 920 ms", <span style={{ color: C.muted }}>kém rõ (p = 0,004)</span>] },
  { key: true, cells: [<span>b2r1</span>, "20", <b>0,5255</b>, "mốc", "11 001 ms", "21 324 ms", <span style={{ color: C.muted }}>mốc</span>] },
  { cells: [<span>b2r1</span>, "50", "0,5294", "+0,0039", "19 283 ms", "36 842 ms", <span style={{ color: C.muted }}>trần là pool · trong nhiễu</span>] },
  { cells: [<span>b2r2 <Den>R2</Den></span>, "20", "0,4882", "mốc", "10 984 ms", "21 319 ms", <span style={{ color: C.muted }}>mốc</span>] },
  { cells: [<span>b2r2</span>, "50", "0,4549", <b style={{ color: C.son }}>−0,0333</b>, "19 293 ms", "36 824 ms", <span style={{ color: C.muted }}>hại (p = 0,046)</span>] },
];

export const ResKnee: React.FC = () => (
  <Slide
    sec="Kết quả · RQ2 · đường cong"
    page={12}
    src="ticket 10:282-320 (bảng 1, kết luận) · HANDOFF.md:208-226 — dev 255 câu, paired bootstrap 1.000 mẫu · chỉ số: slide 04"
  >
    <Reveal delay={0.05}>
      <H2>Chấm thêm ứng viên có mua được gì? Điểm gối là 20</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 20 }}
      cols={[
        { label: "Cấu hình", width: 150 },
        { label: "rc", num: true },
        { label: "Recall@10", num: true },
        { label: "Δ so rc=20", num: true },
        { label: "p50 cả lượt", num: true },
        { label: "p95", num: true },
        { label: "Nhãn", width: 250 },
      ]}
      rows={rows}
    />
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 34, marginTop: 26 }}>
      <Reveal delay={0.55}>
        <Note>
          <b>10 → 20</b> mua <b style={{ color: C.son }}>+0,000926</b> Recall@10 mỗi 100 ms (0,0490 điểm cho 5 294 ms).
        </Note>
      </Reveal>
      <Reveal delay={0.7}>
        <Note>
          <b>20 → 50</b> không đọc được độ dốc: trả thêm 8,3 s mà Δ trong nhiễu; p95 21 s → 37 s.
        </Note>
      </Reveal>
      <Reveal delay={0.85}>
        <Note>
          <b>Vì sao rc=50 ≈ rc=20:</b> ở pool 20/nguồn chỉ có ~35 ứng viên để chấm ⇒ 50 đã là “chấm hết”, <em>không</em>{" "}
          phải “50 ứng viên không giúp gì”.
        </Note>
      </Reveal>
    </div>
  </Slide>
);
