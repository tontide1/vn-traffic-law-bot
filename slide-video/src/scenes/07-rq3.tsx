import { Big, H2, Lead, Note, Reveal, Slide, Son } from "../design/parts";
import { C } from "../design/theme";

export const Rq3: React.FC = () => (
  <Slide
    sec="RQ3 · trích dẫn"
    page={7}
    src="docs/report/chuong-rq3.md:106-107,141-147,276-280 · .scratch/p4-answer-product/gold-100/RESULTS.md §2, §9"
  >
    <Reveal delay={0.05}>
      <H2 maxWidth="30ch">Một cổng kiểm tự động: mỗi con số phải nằm trong chunk mà câu đó trích</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 430px", gap: 46, marginTop: 26 }}>
      <Reveal delay={0.35}>
        <Lead>
          Người đọc không tự kiểm được “800.000 đồng” có đúng là mức phạt trong điều luật kia không. Cổng này kiểm bằng
          máy, tất định, trước khi trả lời.
        </Lead>
        <Lead style={{ marginTop: 16 }}>
          So hai chế độ trên cùng một lượt gold 100 câu: <b>G0</b> không kiểm, <b>G1</b> có kiểm và sinh lại một lần nếu
          trượt.
        </Lead>
        <Lead style={{ marginTop: 16, color: C.son }}>
          Kết luận: đúng ở đúng chỗ nó nhắm (số nằm ngoài chunk trích → 0), nhưng <b>không</b> chứng minh được nó làm
          giảm trích dẫn sai.
        </Lead>
      </Reveal>
      <div style={{ display: "grid", rowGap: 16, alignContent: "start" }}>
        <Reveal delay={0.55}>
          <Big>
            <span style={{ color: C.muted }}>0,025</span> <span style={{ fontSize: 28, color: C.muted }}>→</span>{" "}
            <Son>0,000</Son>
          </Big>
          <Note style={{ marginTop: 5 }}>tỷ lệ số nằm ngoài chunk được trích · 4/159 số → 0/156 · gold 100 câu</Note>
        </Reveal>
        <Reveal delay={0.72} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>2/100</Big>
          <Note style={{ marginTop: 5 }}>số câu cổng phải sinh lại · cả 2 qua lần thứ hai · 0 câu bị hạ thành “từ chối”</Note>
        </Reveal>
        <Reveal delay={0.88} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>
            +2,6 điểm <span style={{ fontSize: 19, color: C.muted }}>p = 0,169</span>
          </Big>
          <Note style={{ marginTop: 5 }}>tỷ lệ số đúng · 28 câu gold có số · CI [−0,7; +7,2] chứa 0 ⇒ chưa kết luận</Note>
        </Reveal>
      </div>
    </div>
  </Slide>
);
