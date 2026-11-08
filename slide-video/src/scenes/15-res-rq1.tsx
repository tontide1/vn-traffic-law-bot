import { Den, H2, Mono, Note, Reveal, Row, Slide, Son, Tbl } from "../design/parts";
import { C } from "../design/theme";

const rows: Row[] = [
  { cells: [<span>Hybrid thường (<Mono size={14}>b2</Mono>)</span>, "0,4667", "0,7000", "0,5362", <span style={{ color: C.muted }}>mốc</span>] },
  {
    cells: [
      <span>+ tra theo địa chỉ (<Mono size={14}>b2s1</Mono>)</span>,
      <b>0,7039</b>,
      <b>0,8053</b>,
      <b><Son>0,6587</Son></b>,
      <span style={{ color: C.muted }}>bước duy nhất tăng mạnh, tái lập cả hai bộ</span>,
    ],
  },
  {
    key: true,
    cells: [
      <span>+ ưu tiên hiệu lực (<Mono size={14}>b2s1s3a</Mono>) <Den>đang ship</Den></span>,
      "0,7020",
      "0,8000",
      <b>0,3797</b>,
      <span style={{ color: C.muted }}>giữ độ phủ, mất thứ hạng</span>,
    ],
  },
];

export const ResRq1: React.FC = () => (
  <Slide
    sec="Kết quả · RQ1"
    page={15}
    src="ticket 18:59-64, 117-135, 143-152 · dev: artifacts/p3-ablation/bang.md:15,18,21 · chỉ số: slide 04"
  >
    <Reveal delay={0.05}>
      <H2>S1 mua được gì — và S3a trả giá bằng gì</H2>
    </Reveal>
    <Tbl
      delay={0.3}
      style={{ marginTop: 22 }}
      cols={[
        { label: "Bước / cấu hình", width: 300 },
        { label: "dev Recall@10", num: true },
        { label: "gold Recall@10", num: true },
        { label: "gold MRR", num: true },
        { label: "Đọc thế nào", width: 290 },
      ]}
      rows={rows}
    />
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 44, marginTop: 26 }}>
      <Reveal delay={0.55}>
        <Note>
          <b>Cái giá của S3a.</b> So với bước trước nó (<Mono size={12}>b2s1</Mono>) trên gold 95 câu: MRR{" "}
          <b>−0,2790</b> [−0,3554; −0,2074] p = 0,000 và Recall@5 −0,0649 p = 0,027. So với <Mono size={12}>b2</Mono>: MRR
          0,3797 so 0,5362. Trên dev cùng dấu và cùng độ lớn (MRR −0,1978 p = 0,000).
        </Note>
      </Reveal>
      <Reveal delay={0.7}>
        <Note>
          <b>Vì sao vẫn bật.</b> S3a không được chọn bằng Recall — nó bật theo test tất định vì đúng đắn (thứ tự văn bản
          còn hiệu lực), chấp nhận mất hạng. Hai kết quả âm khác (S2, S3b) thì <b>tắt</b>: S2 MRR −0,2367 trên tầng L3,
          S3b +0,0000 Recall@5.
        </Note>
      </Reveal>
    </div>
    <Reveal delay={0.85} style={{ marginTop: 20 }}>
      <Note>
        Tầng <Mono size={12}>L3</Mono> của gold: cấu hình đang ship đạt Recall@10 0,5333 — trần truy hồi của tầng này, đo
        được cite R 0,483 ở lượt RQ3.
      </Note>
    </Reveal>
  </Slide>
);
