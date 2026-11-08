import { Big, H2, Lead, Note, Reveal, Slide, Son } from "../design/parts";
import { C } from "../design/theme";

const Arrow = () => <span style={{ fontSize: 28, color: C.muted }}>→</span>;

export const Rq1: React.FC = () => (
  <Slide sec="RQ1 · cấu trúc" page={5} src="dev: artifacts/p3-ablation/bang.md:15,18 · ticket 18:59 · gold: ticket 18:123,133">
    <Reveal delay={0.05}>
      <H2 maxWidth="30ch">Hiểu cấu trúc luật: tra theo địa chỉ, mở rộng tham chiếu, ưu tiên văn bản còn hiệu lực</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 430px", gap: 46, marginTop: 26 }}>
      <Reveal delay={0.35}>
        <Lead>
          Người hỏi nêu đúng địa chỉ (“theo Điều 7 Nghị định 168”) hoặc dùng từ lóng (“nón bảo hiểm”), và hay hỏi về
          điều luật đã bị sửa. Hiểu cấu trúc là cách duy nhất để tìm trúng chứ không chỉ “gần đúng”.
        </Lead>
        <Lead style={{ marginTop: 16, color: C.son }}>
          Kết luận: bước tra theo địa chỉ (S1) là bước <b>duy nhất</b> vừa tăng mạnh vừa tái lập trên cả hai bộ câu hỏi.
          Bước ưu tiên hiệu lực (S3a) phải trả giá — xem slide 14.
        </Lead>
      </Reveal>
      <div style={{ display: "grid", rowGap: 16, alignContent: "start" }}>
        <Reveal delay={0.55}>
          <Big>
            0,4667 <Arrow /> <Son>0,7039</Son>
          </Big>
          <Note style={{ marginTop: 5 }}>Recall@10 khi bật S1 · dev 255 câu (hybrid → S1)</Note>
        </Reveal>
        <Reveal delay={0.72} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>+0,7778</Big>
          <Note style={{ marginTop: 5 }}>Recall@5 trên 45 câu <em>có nêu địa chỉ</em> · dev · p = 0,000</Note>
        </Reveal>
        <Reveal delay={0.88} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>1,0000</Big>
          <Note style={{ marginTop: 5 }}>Recall@5 trên 12 câu nêu địa chỉ của gold · MRR +0,8866</Note>
        </Reveal>
      </div>
    </div>
  </Slide>
);
