import { H2, Lbl, Lead, Mono, Note, Reveal, Slide, Son } from "../design/parts";
import { C } from "../design/theme";

export const Project: React.FC = () => (
  <Slide
    sec="Dự án là gì"
    page={2}
    src="PLAN.md:3-8 · CONTEXT.md · .scratch/p3-retrieval-seam/issues/18-ablation-and-default-config.md:41-46"
  >
    <Reveal delay={0.05}>
      <H2 maxWidth="24ch">
        Tìm đúng điều luật, rồi trả lời <Son>kèm trích dẫn</Son>
      </H2>
    </Reveal>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 52, marginTop: 34 }}>
      <Reveal delay={0.35}>
        <Lead>
          Người hỏi: “Vượt đèn đỏ với xe máy bị phạt bao nhiêu?” Hệ thống không được trả lời từ trí nhớ — nó phải tìm
          ra đúng điều luật rồi gắn nhãn <Mono>[1]</Mono>, <Mono>[2]</Mono> vào từng câu, để người đọc tự kiểm.
        </Lead>
        <Lead style={{ marginTop: 20 }}>
          Muốn vậy, <em>provision</em> (đơn vị pháp lý: Điều › Khoản › Điểm) phải được tìm đúng ngay từ đầu.
        </Lead>
      </Reveal>
      <Reveal delay={0.6}>
        <Lbl style={{ marginBottom: 12 }}>Hai bước, đo ở bước đầu</Lbl>
        <ol style={{ margin: 0, paddingLeft: 18, fontSize: 17, lineHeight: 1.6 }}>
          <li style={{ marginBottom: 12 }}>
            <b>Truy hồi</b> — lấy 10 provision liên quan nhất. Đo bằng <b>Recall@10</b>: trong 10 cái đó có cái đúng
            không.
          </li>
          <li>
            <b>Sinh câu trả lời</b> — chỉ từ các provision đã lấy, mỗi câu có trích dẫn.
          </li>
        </ol>
        <Note style={{ marginTop: 20, paddingTop: 14, borderTop: `1px solid ${C.hair}` }}>
          <b>MRR</b> = provision đúng nằm ở hạng mấy (hạng 1 tốt hơn hạng 5). <b>p50</b> = một nửa số câu nhanh hơn mức
          này. <b>Hạ cấp</b> = dịch vụ ngoài lỗi, hệ thống giữ thứ tự cũ thay vì bịa.
        </Note>
      </Reveal>
    </div>
  </Slide>
);
