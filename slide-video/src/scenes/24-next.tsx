import { H2, Lbl, Mono, Note, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const QUESTIONS = [
  <>
    <b>1.</b> <Mono size={12}>JEV_MODEL</Mono> vẫn <b>rỗng</b> trong <Mono size={12}>.env</Mono> ⇒ đường RJ trong sản
    phẩm sẽ <b>ném lỗi</b>. Ghim <Mono size={12}>typesafe/jev-1.14-20261014</Mono> hay chọn bản mới hơn?
  </>,
  <>
    <b>2.</b> Cổng “hạ cấp &lt; 1 %” đang sát ngưỡng: 2/255 = 0,78 %, nhưng lượt bị loại tới 7/255 = 2,7 %. Muốn biết lý
    do phải thêm <Mono size={12}>degraded_reason</Mono> rồi đo lại (tốn tiền) — làm hay chấp nhận?
  </>,
  <>
    <b>3.</b> Dòng S3b “nón bảo hiểm → mũ bảo hiểm” trong <Mono size={12}>query_normalization.toml</Mono>: duyệt, hay
    đưa câu đó vào dev set rồi đo lại?
  </>,
];

export const Next: React.FC = () => (
  <Slide sec="Tiếp theo" page={24} src="TODO.md:52-75, 96-108 · HANDOFF.md:133-142, 320-339">
    <Reveal delay={0.05}>
      <H2>Còn lại và ba câu đang chờ chủ dự án</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 52, marginTop: 26 }}>
      <Reveal delay={0.3}>
        <Lbl style={{ marginBottom: 11 }}>Việc tiếp, không cần GPU và không tốn tiền</Lbl>
        <ol style={{ margin: 0, paddingLeft: 17, fontSize: 16.5, lineHeight: 1.62 }}>
          <li style={{ marginBottom: 9 }}>Hai bảng cross-ref của P7 (K3-1, K3-2)</li>
          <li style={{ marginBottom: 9 }}>Cắt số RQ4 <b>theo tầng</b> — mục cuối còn thiếu của RQ4</li>
          <li>Bốn chương RQ1/RQ2/RQ4 + production-ready, sau freeze 20/11</li>
        </ol>
        <Note style={{ marginTop: 16 }}>
          Việc nhỏ đang treo: push commit trên <Mono size={12}>main</Mono> (chỉ khi có lệnh), xoá{" "}
          <Mono size={12}>reference/</Mono> 91 MB trước khi public.
        </Note>
      </Reveal>
      <Reveal delay={0.5}>
        <Lbl style={{ marginBottom: 11 }}>Ba câu chờ quyết</Lbl>
        {QUESTIONS.map((q, i) => (
          <div
            key={i}
            style={{
              borderTop: `1px solid ${i === 0 ? C.rule : C.hair}`,
              paddingTop: 11,
              marginBottom: i === QUESTIONS.length - 1 ? 0 : 14,
            }}
          >
            <p style={{ margin: 0, fontSize: 16.5, lineHeight: 1.5 }}>{q}</p>
          </div>
        ))}
      </Reveal>
    </div>
  </Slide>
);
