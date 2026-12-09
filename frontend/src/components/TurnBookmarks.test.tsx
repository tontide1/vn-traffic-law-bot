// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { newTurn } from "../lib/turn";
import { TurnBookmarks } from "./TurnBookmarks";

afterEach(cleanup);

const makeTurns = (count: number) =>
  Array.from({ length: count }, (_, i) => ({
    ...newTurn(`Câu hỏi số ${i + 1}`),
    id: `t-${i + 1}`,
  }));

describe("thanh bookmark câu hỏi bên phải khung chat", () => {
  it("không hiển thị khi chưa có câu hỏi nào", () => {
    const { container } = render(<TurnBookmarks turns={[]} activeId={null} onJump={() => {}} />);
    expect(container.firstChild).toBeNull();
  });

  it("mặc định chỉ hiển thị tối đa 3 thanh bar theo vị trí đang xem", () => {
    const turns = makeTurns(6);
    const { rerender } = render(<TurnBookmarks turns={turns} activeId="t-2" onJump={() => {}} />);

    const initialButtons = screen.getAllByRole("button");
    expect(initialButtons).toHaveLength(3);
    expect(initialButtons.map((b) => b.getAttribute("aria-label"))).toEqual([
      "Câu hỏi 1: Câu hỏi số 1",
      "Câu hỏi 2: Câu hỏi số 2",
      "Câu hỏi 3: Câu hỏi số 3",
    ]);

    rerender(<TurnBookmarks turns={turns} activeId="t-6" onJump={() => {}} />);
    const tailButtons = screen.getAllByRole("button");
    expect(tailButtons).toHaveLength(3);
    expect(tailButtons.map((b) => b.getAttribute("aria-label"))).toEqual([
      "Câu hỏi 4: Câu hỏi số 4",
      "Câu hỏi 5: Câu hỏi số 5",
      "Câu hỏi 6: Câu hỏi số 6",
    ]);
  });

  it("rê chuột vào mở toàn bộ danh sách câu hỏi, bấm để nhảy tới đúng câu hỏi và thu gọn khi rời chuột", () => {
    const turns = makeTurns(5);
    const onJump = vi.fn();
    render(<TurnBookmarks turns={turns} activeId="t-5" onJump={onJump} />);

    const nav = screen.getByRole("navigation", { name: "Mục lục câu hỏi" });
    expect(screen.getAllByRole("button")).toHaveLength(3);

    fireEvent.mouseEnter(nav);
    const expandedButtons = screen.getAllByRole("button");
    expect(expandedButtons).toHaveLength(5);
    expect(screen.getByText("Câu hỏi số 1")).toBeTruthy();

    fireEvent.click(screen.getByText("Câu hỏi số 2"));
    expect(onJump).toHaveBeenCalledTimes(1);
    expect(onJump).toHaveBeenCalledWith("t-2");
    expect(screen.getAllByRole("button")).toHaveLength(3);

    fireEvent.mouseEnter(nav);
    expect(screen.getAllByRole("button")).toHaveLength(5);
    fireEvent.mouseLeave(nav);
    expect(screen.getAllByRole("button")).toHaveLength(3);
  });
});
