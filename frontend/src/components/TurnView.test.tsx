// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Turn } from "../lib/types";
import { TurnView } from "./TurnView";

afterEach(cleanup);

const mockTurn: Turn = {
  id: "turn-1",
  question: "Đi xe không gương chiếu hậu bị phạt bao nhiêu?",
  status: "answer",
  step: null,
  text: "Theo quy định [1], mức phạt là 100.000 đến 200.000 đồng.",
  chunks: [
    {
      n: 1,
      chunk_id: "c-1",
      doc_id: "doc-1",
      dia_chi: "Điều 17 Khoản 1 Điểm a",
      so_hieu: "100/2019/NĐ-CP",
      loai_van_ban: "Nghị định",
      nhan: "Nghị định 100/2019/NĐ-CP",
      dieu: "17",
      khoan: "1",
      diem: "a",
      noi_dung: "Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với hành vi...",
      hieu_luc: "con_hieu_luc",
      ngay_hieu_luc: "2020-01-15",
      ghi_chu: [],
    },
  ],
  loi: [],
  ghiChu: [],
  degraded: false,
  refusalReason: null,
  errorReason: null,
  errorMessage: null,
  traceId: 101,
  rating: null,
  errStep: null,
};

describe("TurnView", () => {
  it("màn đã trả lời khớp mockup 03: hết thanh 5 bước, chỉ còn dòng xác nhận trích dẫn", () => {
    const { container } = render(
      <TurnView
        t={mockTurn}
        activeN={null}
        onCite={vi.fn()}
        onRetry={vi.fn()}
        onAsk={vi.fn()}
        onRated={vi.fn()}
      />
    );

    expect(container.querySelectorAll("[data-step]")).toHaveLength(0);
    expect(screen.queryByText("✓ Hoàn tất")).toBeNull();
    expect(screen.queryByText("Phân tích")).toBeNull();
    expect(screen.getByText("Đã kiểm tra 1 trích dẫn với nguyên văn")).toBeTruthy();
  });

  it("đang xử lý: thanh 5 bước vẫn hiện và bằng chứng hiện ngay khi có (p4/08)", () => {
    const { container } = render(
      <TurnView
        t={{ ...mockTurn, status: "pending", step: "checking", text: "" }}
        activeN={null}
        onCite={vi.fn()}
        onRetry={vi.fn()}
        onAsk={vi.fn()}
        onRated={vi.fn()}
      />
    );

    expect(container.querySelectorAll("[data-step]").length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: /Đã tìm thấy 1 điều khoản liên quan/i })).toBeTruthy();
  });

  it("renders EvidenceList collapsed by default and expands on click", () => {
    const onCite = vi.fn();
    render(
      <TurnView
        t={mockTurn}
        activeN={null}
        onCite={onCite}
        onRetry={vi.fn()}
        onAsk={vi.fn()}
        onRated={vi.fn()}
      />
    );

    // Nút tiêu đề của EvidenceList
    const toggleButton = screen.getByRole("button", {
      name: /Đã tìm thấy 1 điều khoản liên quan/i,
    });
    expect(toggleButton).toBeTruthy();
    expect(toggleButton.getAttribute("aria-expanded")).toBe("false");

    // Nội dung chunk chưa hiển thị
    expect(
      screen.queryByText(/Phạt tiền từ 100.000 đồng đến 200.000 đồng/i)
    ).toBeNull();

    // Bấm để mở rộng
    fireEvent.click(toggleButton);
    expect(toggleButton.getAttribute("aria-expanded")).toBe("true");
    expect(
      screen.getByText(/Phạt tiền từ 100.000 đồng đến 200.000 đồng/i)
    ).toBeTruthy();

    // Bấm lần nữa để thu gọn
    fireEvent.click(toggleButton);
    expect(toggleButton.getAttribute("aria-expanded")).toBe("false");
    expect(
      screen.queryByText(/Phạt tiền từ 100.000 đồng đến 200.000 đồng/i)
    ).toBeNull();
  });
});
