import { Big, H2, Lead, Note, Reveal, Slide, Son } from "../design/parts";
import { C } from "../design/theme";

export const Rq2: React.FC = () => (
  <Slide
    sec="RQ2 · rerank"
    page={6}
    src=".scratch/p6-measurement/issues/07-rq2-rj-row.md:307-317 · bảng 1 mục 1 (dòng rc20)"
  >
    <Reveal delay={0.05}>
      <H2 maxWidth="30ch">Bước xếp lại thứ tự có thật sự cần — và nó mua được gì?</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 430px", gap: 46, marginTop: 26 }}>
      <Reveal delay={0.35}>
        <Lead>
          Sau khi tìm 10 provision, một bước <em>rerank</em> chấm lại và xếp lại thứ tự. Đây là bước đắt nhất: chạy GPU
          cục bộ ~11 giây mỗi câu, hoặc trả tiền API.
        </Lead>
        <Lead style={{ marginTop: 16 }}>
          Vì vậy câu hỏi không phải “có tốt hơn không” mà “tốt hơn bao nhiêu trên mỗi 100 ms và mỗi 1.000 câu”.
        </Lead>
        <Lead style={{ marginTop: 16, color: C.son }}>
          Kết luận: <b>có cần</b> — nhưng phần mua được nằm ở <b>chấm sâu hơn</b>, không phải ở mở rộng danh sách ứng
          viên. Điểm gối là 20 (slide 11).
        </Lead>
      </Reveal>
      <div style={{ display: "grid", rowGap: 16, alignContent: "start" }}>
        <Reveal delay={0.55}>
          <Big>
            <Son>+0,0686</Son>
          </Big>
          <Note style={{ marginTop: 5 }}>Recall@10 so với <em>không</em> rerank · 255 câu · p = 0,002</Note>
        </Reveal>
        <Reveal delay={0.72} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>+0,0582</Big>
          <Note style={{ marginTop: 5 }}>MRR so R1 cục bộ · p = 0,000 · Recall@10 thì hoà (+0,0098, trong nhiễu)</Note>
        </Reveal>
        <Reveal delay={0.88} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>
            759 ms <span style={{ fontSize: 19, color: C.muted }}>so 11 147 ms</span>
          </Big>
          <Note style={{ marginTop: 5 }}>mỗi câu · Jev qua API so R1 trên GPU cục bộ</Note>
        </Reveal>
      </div>
    </div>
  </Slide>
);
