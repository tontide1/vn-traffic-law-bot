import { Big, H2, Lead, Note, Reveal, Slide, Son } from "../design/parts";
import { C } from "../design/theme";

export const Rq4: React.FC = () => (
  <Slide
    sec="RQ4 · chia văn bản"
    page={8}
    src="dev: ticket 04:260-276 · gold: ticket 05:91-125 · ADR-0029 (đăng ký trước 4 arm)"
  >
    <Reveal delay={0.05}>
      <H2 maxWidth="30ch">Cắt văn bản theo Điều–Khoản, hay cắt theo cửa sổ trượt?</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 430px", gap: 46, marginTop: 26 }}>
      <Reveal delay={0.35}>
        <Lead>
          Chia <em>chunk</em> (mảnh văn bản để tìm) theo cây Điều › Khoản › Điểm giữ được ngữ cảnh, nhưng mảnh to hơn.
          Cửa sổ trượt cắt đều tay, mảnh nhỏ nên nhét được nhiều mảnh hơn trong cùng ngân sách.
        </Lead>
        <Lead style={{ marginTop: 16 }}>
          Vì vậy phải so <b>hai lần</b>: cùng số mảnh (N=10), và cùng số token. Nếu cửa sổ trượt thắng, phải biết thắng
          vì <em>cắt ở đâu</em> hay vì <em>mảnh nhỏ hơn</em>.
        </Lead>
        <Lead style={{ marginTop: 16, color: C.son }}>
          Kết luận: ưu thế đến từ <b>ngân sách token</b> (585 so 164 token mỗi mảnh), không phải ranh giới cắt.
        </Lead>
      </Reveal>
      <div style={{ display: "grid", rowGap: 16, alignContent: "start" }}>
        <Reveal delay={0.55}>
          <Big size={56}>
            <Son>+0,1549</Son>
          </Big>
          <Note style={{ marginTop: 5 }}>Recall@10 · dev 255 câu · CI [+0,1039; +0,2118] · p = 0,000</Note>
        </Reveal>
        <Reveal delay={0.72} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={34}>
            +0,0632 <span style={{ fontSize: 19, color: C.muted }}>gold 95 câu</span>
          </Big>
          <Note style={{ marginTop: 5 }}>CI [−0,0246; +0,1421] chứa 0 ⇒ gold <b>không đủ lực</b> để xác nhận</Note>
        </Reveal>
        <Reveal delay={0.88} style={{ borderTop: `1px solid ${C.hair}`, paddingTop: 12 }}>
          <Big size={26}>
            −0,0039 <span style={{ fontSize: 17, color: C.muted }}>dev</span> · +0,0018{" "}
            <span style={{ fontSize: 17, color: C.muted }}>gold</span>
          </Big>
          <Note style={{ marginTop: 5 }}>cùng ~2.000 token: chênh lệch bằng 0 (p = 0,906 / 0,930)</Note>
        </Reveal>
      </div>
    </div>
  </Slide>
);
