import { Big, Card, H2, Mono, Note, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

export const Paper: React.FC = () => (
  <Slide
    sec="Kết quả · phủ tham chiếu"
    page={17}
    src=".scratch/p7-crossref-augment/issues/02-crossref-metrics-and-structural-ceiling.md:104-147 · scripts/crossref_metrics.py · artifacts/p7/crossref-metrics.json"
  >
    <Reveal delay={0.05}>
      <H2>Vì sao con số 97,6 % của paper không đo điều nó tuyên bố</H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 34, marginTop: 26 }}>
      <Card delay={0.3}>
        <Big size={46}>0 / 3276</Big>
        <p style={{ marginTop: 9, fontSize: 16, lineHeight: 1.5, color: C.muted, margin: "9px 0 0" }}>
          Cặp tham chiếu được “phủ” theo đúng định nghĩa của paper. Văn bản luật Việt Nam <b>không</b> có marker kiểu{" "}
          <Mono size={12}>§7</Mono>, nên metric đó bằng 0 <b>theo cấu trúc</b> — không phải vì bảo toàn kém.
        </p>
      </Card>
      <Card delay={0.45}>
        <Big size={46}>8,9 %</Big>
        <p style={{ marginTop: 9, fontSize: 16, lineHeight: 1.5, color: C.muted, margin: "9px 0 0" }}>
          Số trung thực: 291/3276 cặp phủ được ở mức 200 ký tự và nguyên văn (có tính cả tổ tiên). Mẫu số loại-trùng
          2916 cho cùng tỉ lệ 259/2916 = 8,9 %.
        </p>
      </Card>
      <Card delay={0.6}>
        <Big size={46}>0,64 %</Big>
        <p style={{ marginTop: 9, fontSize: 16, lineHeight: 1.5, color: C.muted, margin: "9px 0 0" }}>
          Nếu chỉ tính nguồn + hậu duệ: 21/3276. Chênh 14 lần vì chunker gán mã provision cho nút <b>cha</b> — 1778/3276
          cặp nguồn không có chunk cùng mã (item 1349 · clause 419 · article 10).
        </p>
      </Card>
    </div>
    <div
      style={{
        marginTop: 26,
        paddingTop: 16,
        borderTop: `1px solid ${C.hair}`,
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: 44,
      }}
    >
      <Reveal delay={0.8}>
        <Note>
          Nếu bộ augment ghi thẳng <Mono size={12}>→ §{"{số}"}</Mono> như paper, metric của họ bằng <b>100 % theo cấu trúc</b>.
          Vì vậy 97,6 % của paper đo <b>chính bộ augment của họ</b>, không đo mức bảo toàn tham chiếu của văn bản luật.
        </Note>
      </Reveal>
      <Reveal delay={0.95}>
        <Note>
          Định nghĩa thứ ba (khớp spec, khác hai cái trên): chunk có chứa tham chiếu = <b>569/3190 = 17,8 %</b> — nhưng nó{" "}
          <em>giữ</em> tự tham chiếu và <em>loại</em> đích đã bị bãi bỏ. Ba con số, ba câu hỏi khác nhau; không cái nào
          thay được cái nào.
        </Note>
      </Reveal>
    </div>
  </Slide>
);
