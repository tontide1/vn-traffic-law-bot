import { H2, H3, Mono, Note, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const ITEMS = [
  {
    h: "Công cụ đo không ghi lý do",
    p: (
      <>
        <Mono size={12}>--out</Mono> không lưu lý do hạ cấp (2/255 câu ở <Mono size={12}>rc20c</Mono>, 7/255 ở lượt bị
        loại) và không lưu số ứng viên đã chấm ⇒ <b>không biết</b> vì sao hạ cấp: chỉ loại trừ được 429/529 vì{" "}
        <Mono size={12}>retries = 0</Mono>. Làm yếu: cổng “hạ cấp &lt; 1 %” chưa chứng minh được là ổn định; ước 551
        ms/ứng viên chỉ là <b>cận trên</b>.
      </>
    ),
  },
  {
    h: "TTFT: gắn nhãn “không đo được”",
    p: (
      <>
        Thời gian tới token đầu tiên không đo được vì kiến trúc <b>chưa stream token</b>; đo thật thì phải đổi đường gọi
        model — ngoài phạm vi “chỉ đo, không đổi feature”. Làm yếu: bảng 8 nhóm tiêu chí (độ trễ) thiếu đúng chỉ số
        người dùng cảm nhận rõ nhất.
      </>
    ),
  },
  {
    h: "Nhãn trích dẫn do agent gán",
    p: (
      <>
        100 lượt trích được chấm bằng <Mono size={12}>deepseek-v4.1-flash</Mono> — <b>trùng dòng model</b> đã sinh câu
        trả lời, một người chấm, chưa có người chấm lại. Làm yếu: con số 5 % trích dẫn sai; nếu chấm lại, “G1 không
        giảm” có thể đổi chiều.
      </>
    ),
  },
  {
    h: "Ba so sánh làm hậu định",
    p: (
      <>
        RJ so không-rerank / so R1 / so R2 nằm <b>ngoài</b> cổng đăng ký trước (cổng chỉ đăng ký Δ trong cùng cấu hình).
        Làm yếu: chúng là phân tích sau khi thấy số; và so với R2 thì repo <b>không ghi</b> ở đâu cả.
      </>
    ),
  },
];

export const Limit2: React.FC = () => (
  <Slide
    sec="Hạn chế · 2/2"
    page={19}
    src="ticket 07:270-285 · ticket 08:1-27 (TTFT) · chuong-rq3.md:209-212 · ticket 18:41-46"
  >
    <Reveal delay={0.05}>
      <H2>Bốn chỗ nữa: công cụ đo thiếu, một chỉ số không đo được, nhãn do máy gán, phân tích làm sau khi thấy số</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "24px 40px", marginTop: 24 }}>
      {ITEMS.map((it, i) => (
        <Reveal
          key={it.h}
          delay={0.3 + i * 0.14}
          style={{ borderTop: `1px solid ${i < 2 ? C.rule : C.hair}`, paddingTop: 12 }}
        >
          <H3>{it.h}</H3>
          <p style={{ margin: "9px 0 0", fontSize: 16, lineHeight: 1.5, color: C.muted }}>{it.p}</p>
        </Reveal>
      ))}
    </div>
    <Reveal delay={0.9}>
      <Note style={{ marginTop: 22 }}>
        Bốn chỗ trên không làm mất hiệu lực của các con số đã đo; chúng nói rõ <b>phạm vi</b> mà mỗi con số nói được —
        điều hội đồng sẽ hỏi trước tiên.
      </Note>
    </Reveal>
  </Slide>
);
