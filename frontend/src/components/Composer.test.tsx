// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Composer } from "./Composer";

const box = () => screen.getByLabelText("Câu hỏi") as HTMLTextAreaElement;

const setup = () => {
  const onSend = vi.fn();
  const onLookup = vi.fn();
  render(<Composer placeholder="Hỏi gì đó" busy={false} locked={false} onSend={onSend} onStop={() => {}} onLookup={onLookup} note={false} />);
  return { onSend, onLookup };
};

afterEach(cleanup);

describe("Composer cao dần theo nội dung (ticket p9-05)", () => {
  it("nội dung dài ⇒ cao lên tới 6 dòng rồi ngừng; gửi xong ⇒ về 2 dòng", () => {
    const { onSend } = setup();
    expect(box().rows).toBe(2);

    fireEvent.change(box(), { target: { value: "x".repeat(150) } });
    expect(box().rows).toBeGreaterThan(2);
    expect(box().rows).toBeLessThan(6);

    fireEvent.change(box(), { target: { value: "x".repeat(400) } });
    expect(box().rows).toBe(6);

    fireEvent.change(box(), { target: { value: "x".repeat(4000) } });
    expect(box().rows).toBe(6);

    fireEvent.keyDown(box(), { key: "Enter" });
    expect(onSend).toHaveBeenCalledTimes(1);
    expect(box().rows).toBe(2);
    expect(box().value).toBe("");
  });

  it("Enter gửi, Shift+Enter xuống dòng, Enter khi IME composition thì không gửi", () => {
    const { onSend } = setup();

    fireEvent.change(box(), { target: { value: "dòng một" } });
    fireEvent.keyDown(box(), { key: "Enter", shiftKey: true });
    expect(onSend).not.toHaveBeenCalled();

    fireEvent.keyDown(box(), { key: "Enter", isComposing: true });
    expect(onSend).not.toHaveBeenCalled();

    fireEvent.keyDown(box(), { key: "Enter" });
    expect(onSend).toHaveBeenCalledWith("dòng một");
  });
});

describe("Nút tra cứu văn bản trên khung gõ (ticket p4-11)", () => {
  it("bấm được và gọi onLookup", () => {
    const { onLookup } = setup();
    const nut = screen.getByRole("button", { name: "Tra cứu văn bản" }) as HTMLButtonElement;

    expect(nut.disabled).toBe(false);
    fireEvent.click(nut);

    expect(onLookup).toHaveBeenCalledTimes(1);
  });
});
