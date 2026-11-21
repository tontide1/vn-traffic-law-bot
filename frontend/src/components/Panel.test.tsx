// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { Panel } from "./Panel";
import { displayOrder } from "../lib/answerText";
import type { Chunk } from "../lib/types";

const mockChunks: Chunk[] = [
  {
    n: 1,
    chunk_id: "c1",
    doc_id: "doc-1",
    dia_chi: "Điều 5 Khoản 1 Điểm a",
    so_hieu: "168/2024/NĐ-CP",
    loai_van_ban: "Nghị định",
    nhan: "168/2024/NĐ-CP",
    dieu: "5",
    khoan: "1",
    diem: "a",
    noi_dung: "Nội dung trích dẫn thứ nhất",
    hieu_luc: "con_hieu_luc",
    ngay_hieu_luc: "2025-01-01",
    ghi_chu: ["Ghi chú 1"],
  },
  {
    n: 2,
    chunk_id: "c2",
    doc_id: "doc-1",
    dia_chi: "Điều 6 Khoản 2",
    so_hieu: "168/2024/NĐ-CP",
    loai_van_ban: "Nghị định",
    nhan: "168/2024/NĐ-CP",
    dieu: "6",
    khoan: "2",
    diem: null,
    noi_dung: "Nội dung trích dẫn thứ hai",
    hieu_luc: "con_hieu_luc",
    ngay_hieu_luc: "2025-01-01",
    ghi_chu: [],
  },
];

afterEach(cleanup);

describe("panel nguyên văn trích dẫn", () => {
  it("hiển thị trích dẫn và kích hoạt đóng qua nút hoặc scrim với breakpoint overlay <=1183px", () => {
    let closed = false;
    let currentN = 1;

    render(
      <Panel chunks={mockChunks} n={currentN} onN={(n) => { currentN = n; }} onClose={() => { closed = true; }} order={displayOrder("", mockChunks.length)} />
    );

    expect(screen.getByText("Nội dung trích dẫn thứ nhất")).toBeTruthy();
    expect(screen.getByText("1 / 2")).toBeTruthy();

    const scrim = screen.getByRole("presentation");
    expect(scrim.className).toContain("min-[1184px]:hidden");

    const aside = screen.getByRole("complementary", { name: "Nguyên văn trích dẫn" });
    expect(aside.className).toContain("min-[1184px]:static");

    fireEvent.click(screen.getByRole("button", { name: "Trích dẫn sau" }));
    expect(currentN).toBe(2);

    fireEvent.click(screen.getByRole("button", { name: "Đóng" }));
    expect(closed).toBe(true);

    closed = false;
    fireEvent.click(scrim);
    expect(closed).toBe(true);
  });
});
