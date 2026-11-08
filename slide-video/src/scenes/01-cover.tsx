import { Lead, Mono, Note, Reveal, Slide } from "../design/parts";
import { C } from "../design/theme";

const tn = { color: C.ink, fontVariantNumeric: "tabular-nums" } as const;

export const Cover: React.FC = () => (
  <Slide bare>
    <div style={{ paddingTop: 96, paddingBottom: 22, display: "flex", flexDirection: "column", height: "100%" }}>
      <Reveal delay={0.1}>
        <Note style={{ marginBottom: 26 }}>
          Báo cáo tiến độ · 06/11/2026 · HEAD <Mono>957fbb7</Mono>
        </Note>
      </Reveal>
      <Reveal delay={0.3}>
        <h1
          style={{
            fontFamily: "inherit",
            fontWeight: 600,
            fontSize: 68,
            lineHeight: 1.06,
            letterSpacing: "-0.022em",
            maxWidth: "22ch",
            margin: 0,
          }}
        >
          Chatbot luật giao thông
        </h1>
      </Reveal>
      <Reveal delay={0.55}>
        <Lead style={{ marginTop: 26, maxWidth: "56ch" }}>
          Bốn câu hỏi nghiên cứu, phần đã đo được, phần còn thiếu — và 13 quyết định agent đã tự làm mà không hỏi chủ
          dự án.
        </Lead>
      </Reveal>
      <Reveal delay={0.85}>
        <div style={{ marginTop: 40, display: "flex", gap: 56, fontSize: 13.5, color: C.muted }}>
          <span>
            Mẫu số dùng trong cả bộ: <span style={tn}>255 câu</span> dev tổng hợp · <span style={tn}>95 câu</span> gold
          </span>
          <span>
            Tiền đã tiêu hôm nay: <span style={tn}>$0,511</span> / $0,65
          </span>
        </div>
      </Reveal>
      <Reveal delay={1.05}>
        <div style={{ marginTop: 44, fontSize: 12, color: C.muted }}>
          <Mono size={12}>24 slide · tự chạy · bản gốc slide/index.html</Mono>
        </div>
      </Reveal>
      <Reveal delay={1.2} style={{ marginTop: "auto" }}>
        <Note style={{ paddingTop: 18, borderTop: `1px solid ${C.hair}` }}>
          Bản đồ bằng chứng — mỗi con số trỏ về <Mono size={12}>path:line</Mono> hoặc tệp JSON/commit — nằm ở{" "}
          <Mono size={12}>slide/README.md</Mono>.
        </Note>
      </Reveal>
    </div>
  </Slide>
);
