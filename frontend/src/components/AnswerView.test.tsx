import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { AnswerView } from "./AnswerView";
import type { Chunk } from "../lib/types";

const chunk = (n: number, dieu: string): Chunk => ({
  n, chunk_id: `c${n}`, dia_chi: "", noi_dung: "", doc_id: "d", so_hieu: null, loai_van_ban: null, nhan: null,
  dieu, khoan: null, diem: null, hieu_luc: "con_hieu_luc", ngay_hieu_luc: null, ghi_chu: [],
});
const render = (text: string, loi: { kind: string; sentence: number; start: number; end: number; text: string }[] = []) =>
  renderToStaticMarkup(<AnswerView text={text} chunks={[chunk(1, "Điều 7"), chunk(2, "Điều 6")]} loi={loi} activeN={null} onCite={() => {}} />);

describe("câu trả lời hiển thị như văn bản thuần (ADR-0025 lớp 5)", () => {
  it("HTML/markdown từ model bị escape, không thành thẻ", () => {
    const html = render('Kết luận: <img src=x onerror=alert(1)> **đậm** <script>x</script> [1]');
    expect(html).not.toContain("<img");
    expect(html).not.toContain("<script");
    expect(html).toContain("&lt;img src=x onerror=alert(1)&gt;");
    expect(html).toContain("**đậm**");
  });

  it("chỉ [n] hợp lệ thành chip; [9] ngoài 1..N giữ nguyên chữ", () => {
    const html = render("Phạt [1] và [2] nhưng [9] không có.");
    expect(html.match(/data-cite="/g)).toHaveLength(2);
    expect(html).toContain('data-cite="1"');
    expect(html).toContain("Điều 7");
    expect(html).toContain("[9]");
  });

  it("giữ xuống dòng và gạch đầu dòng", () => {
    const html = render("Kết luận: A [1].\nChi tiết:\n- ý một [1]\n- ý hai [2]");
    expect(html.match(/<li>/g)).toHaveLength(2);
    expect(html.match(/<ul/g)).toHaveLength(1);
    expect(html.match(/<p /g)).toHaveLength(2); // Kết luận + Chi tiết
  });

  it("tô vàng đúng con số trượt theo start/end, kể cả ở dòng bullet", () => {
    const text = "Kết luận: A [1].\n- tạm giữ đến 07 ngày [2]";
    const start = text.indexOf("07 ngày");
    const html = render(text, [{ kind: "con_so_khong_khop", sentence: 1, start, end: start + 7, text: "07 ngày" }]);
    expect(html).toMatch(/<mark[^>]*data-warn[^>]*>07 ngày<\/mark>/);
    expect(html.match(/data-warn/g)).toHaveLength(1);
  });

  it("hiển thị streaming-cursor khi đang stream câu trả lời", () => {
    const html = renderToStaticMarkup(
      <AnswerView text="Đang sinh văn bản" chunks={[]} loi={[]} activeN={null} onCite={() => {}} streaming={true} />
    );
    expect(html).toContain("streaming-cursor");
  });
});
