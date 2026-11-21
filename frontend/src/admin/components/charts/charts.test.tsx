// @vitest-environment jsdom
// Hợp đồng của từng chart: những gì người dùng NHÌN thấy (số cột, nhãn đọc màn hình, readout
// khi rê chuột) — không kiểm chi tiết path SVG, đó là việc của `scale.test.ts`.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { BarList } from "./BarList";
import { Kpi, LineChart, Sparkline } from "./LineChart";
import { StackedBars } from "./StackedBars";
import { Waterfall } from "./Waterfall";

afterEach(cleanup);

describe("LineChart", () => {
  const series = [
    { key: "luot", label: "Lượt", stroke: "text-brand-400", values: [2, 4, 0] },
    { key: "loi", label: "Lỗi", stroke: "text-st-error", values: [0, 1, 0] },
  ];
  const labels = ["09/11", "10/11", "11/11"];

  it("readout mặc định là số của ngày mới nhất, rê chuột đổi sang ngày được trỏ", () => {
    const { container } = render(
      <LineChart series={series} labels={labels} label="Số lượt theo ngày" />,
    );
    const readout = screen.getByTestId("chart-readout");
    expect(readout.textContent).toBe("Lượt: 0 · Lỗi: 0");

    fireEvent.mouseEnter(container.querySelector('[data-index="1"]') as Element);
    expect(readout.textContent).toBe("10/11 · Lượt: 4 · Lỗi: 1");

    fireEvent.mouseLeave(container.querySelector('[data-index="1"]') as Element);
    expect(readout.textContent).toBe("Lượt: 0 · Lỗi: 0");
    expect(screen.getByRole("img", { name: "Số lượt theo ngày" })).toBeTruthy();
  });

  it("chuỗi toàn null không làm vỡ biểu đồ (thang vẫn dựng được)", () => {
    render(
      <LineChart
        series={[{ key: "p95", label: "p95", stroke: "text-st-warning", values: [null, null] }]}
        labels={["09/11", "10/11"]}
        label="Độ trễ"
        format={(n) => `${n} ms`}
      />,
    );
    expect(screen.getByTestId("chart-readout").textContent).toBe("p95: 0 ms");
  });
});

describe("StackedBars", () => {
  it("chỉ vẽ lớp có giá trị, mỗi cột đúng số lớp khác 0", () => {
    const { container } = render(
      <StackedBars
        columns={[
          { label: "09/11", segments: [{ fill: "fill-st-answer", value: 3 }, { fill: "fill-st-error", value: 0 }] },
          { label: "10/11", segments: [{ fill: "fill-st-answer", value: 0 }, { fill: "fill-st-error", value: 2 }] },
        ]}
        legend={[
          { label: "Trả lời", fill: "fill-st-answer" },
          { label: "Lỗi", fill: "fill-st-error" },
        ]}
        label="Trạng thái theo ngày"
      />,
    );
    const chart = container.querySelector("svg[role='img']") as SVGSVGElement;
    expect(chart.querySelectorAll("rect.fill-st-answer")).toHaveLength(1);
    expect(chart.querySelectorAll("rect.fill-st-error")).toHaveLength(1);
    expect(screen.getByTestId("chart-readout").textContent).toBe("Tổng kỳ: 5");

    fireEvent.mouseEnter(container.querySelector('[data-index="1"]') as Element);
    expect(screen.getByTestId("chart-readout").textContent).toBe("10/11 · 2 (Lỗi 2)");
  });

  it("không có cột nào ⇒ không dựng rect dữ liệu (không vẽ biểu đồ rỗng gây hiểu nhầm)", () => {
    const { container } = render(
      <StackedBars columns={[]} legend={[{ label: "Trả lời", fill: "fill-st-answer" }]} label="Rỗng" />,
    );
    // `rect` của legend là swatch (không nằm trong svg có role="img").
    const chart = container.querySelector("svg[role='img']") as SVGSVGElement;
    expect(chart.querySelectorAll("rect.fill-st-answer")).toHaveLength(0);
    expect(screen.getByTestId("chart-readout").textContent).toBe("Tổng kỳ: 0");
  });
});

describe("BarList", () => {
  it("thanh dài theo tỉ lệ giá trị lớn nhất và hiện số đã định dạng", () => {
    const { container } = render(
      <BarList
        items={[
          { label: "user@example.com", value: 10, bar: "bg-brand-400" },
          { label: "other@example.com", value: 5, bar: "bg-brand-400" },
        ]}
        label="Xếp hạng tài khoản"
        format={(n) => `${n} lượt`}
      />,
    );
    const bars = [...container.querySelectorAll<HTMLElement>("span.bg-brand-400")];
    expect(bars.map((b) => b.style.width)).toEqual(["100%", "50%"]);
    expect(screen.getByText("10 lượt")).toBeTruthy();
  });

  it("danh sách rỗng ⇒ nói chưa có dữ liệu thay vì khung trắng", () => {
    render(<BarList items={[]} label="Xếp hạng tài khoản" />);
    expect(screen.getByText("Chưa có dữ liệu.")).toBeTruthy();
  });
});

describe("Waterfall", () => {
  const steps = [
    { label: "Phân tích câu hỏi", ms: 120 },
    { label: "Sinh câu trả lời", ms: 4000 },
  ];

  it("tổng lớn hơn các bước ⇒ hiện phần dư thành 'Khác' (không giãn tỉ lệ cho khớp)", () => {
    render(<Waterfall steps={steps} total={5600} label="Thời gian từng bước" />);
    expect(screen.getByText("Khác (ngoài bước đo)")).toBeTruthy();
    expect(screen.getByText(/Tổng lượt: 5,6 s/)).toBeTruthy();
    expect(screen.getByText(/các bước đo được: 4,1 s/)).toBeTruthy();
  });

  it("các bước phủ hết tổng ⇒ không có dòng 'Khác'", () => {
    render(<Waterfall steps={steps} total={4120} label="Thời gian từng bước" />);
    expect(screen.queryByText("Khác (ngoài bước đo)")).toBeNull();
  });

  it("trace không ghi `ms` ⇒ nói rõ chưa có số thay vì biểu đồ rỗng", () => {
    render(<Waterfall steps={[]} total={null} label="Thời gian từng bước" />);
    expect(screen.getByText("Trace này không ghi thời gian từng bước.")).toBeTruthy();
  });
});

describe("Kpi và Sparkline", () => {
  it("Kpi hiện nhãn, số, phụ và màu cảnh báo khi có", () => {
    render(<Kpi label="Tỉ lệ trả lời" value="83,4%" hint="349/418 lượt" tone="text-st-error" />);
    expect(screen.getByText("Tỉ lệ trả lời")).toBeTruthy();
    expect(screen.getByText("83,4%").className).toContain("text-st-error");
    expect(screen.getByText("349/418 lượt")).toBeTruthy();
  });

  it("Sparkline là ảnh có nhãn đọc màn hình", () => {
    render(<Sparkline values={[1, 4, 2]} stroke="text-brand-400" label="Xu hướng chi phí" />);
    expect(screen.getByRole("img", { name: "Xu hướng chi phí" })).toBeTruthy();
  });
});
