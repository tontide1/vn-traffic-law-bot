// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Panel } from "./Panel";
import { displayOrder } from "../lib/answerText";
import type { Chunk } from "../lib/types";

const DOC_ID = "168/2024/NĐ-CP";
const DOC_PATH = `/api/documents/${encodeURIComponent(DOC_ID)}`;

const mockChunks: Chunk[] = [
  {
    n: 1,
    chunk_id: "c1",
    doc_id: DOC_ID,
    dia_chi: "Điều 5 Khoản 1 Điểm a",
    so_hieu: DOC_ID,
    loai_van_ban: "Nghị định",
    nhan: DOC_ID,
    dieu: "Điều 5",
    khoan: "Khoản 1",
    diem: "Điểm a",
    noi_dung: "Nội dung trích dẫn thứ nhất",
    hieu_luc: "con_hieu_luc",
    ngay_hieu_luc: "2025-01-01",
    ghi_chu: ["Ghi chú 1"],
  },
  {
    n: 2,
    chunk_id: "c2",
    // `#pN` (hậu tố ID máy của VBHN) phải bị cắt trước khi gọi backend.
    doc_id: `${DOC_ID}#p2`,
    dia_chi: "Điều 6 Khoản 1",
    so_hieu: DOC_ID,
    loai_van_ban: "Nghị định",
    nhan: DOC_ID,
    dieu: "Điều 6",
    khoan: "Khoản 1",
    diem: null,
    noi_dung: "Nội dung trích dẫn thứ hai",
    hieu_luc: "con_hieu_luc",
    ngay_hieu_luc: "2025-01-01",
    ghi_chu: [],
  },
];

// "Khoản 1" lặp ở hai điều: địa chỉ khoản một mình không đủ xác định khoản đang trích.
const DOC_DETAIL = {
  document: {
    doc_id: DOC_ID,
    so_hieu: DOC_ID,
    ten: "Nghị định quy định về trật tự, an toàn giao thông",
    trang_thai: "in-force",
    ngay_hieu_luc: "2025-01-01",
    ghi_chu: null,
  },
  provisions: [
    { id: null, address: null, kind: "preamble", text: "CĂN CỨ BAN HÀNH", status: "con_hieu_luc" },
    { id: "p2", address: "Điều 5", kind: "article", text: "Điều 5. Trật tự đường bộ", status: "con_hieu_luc" },
    { id: "p3", address: "Khoản 1", kind: "clause", text: "1. Khoản một của Điều 5", status: "bi_sua_doi" },
    { id: "p4", address: "Điều 6", kind: "article", text: "Điều 6. Xử phạt", status: "con_hieu_luc" },
    { id: "p5", address: "Khoản 1", kind: "clause", text: "1. Khoản một của Điều 6", status: "con_hieu_luc" },
  ],
};

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** Mock `fetch` và trả về danh sách URL đã gọi để khẳng định endpoint/lần thử lại. */
const stubFetch = (respond: () => Response) => {
  const urls: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    urls.push(url);
    return Promise.resolve(respond());
  });
  return urls;
};

const renderPanel = (n = 1) =>
  render(<Panel chunks={mockChunks} n={n} onN={() => {}} onClose={() => {}} order={displayOrder("", mockChunks.length)} />);

const rowOf = (text: string) => screen.getByText(text).parentElement as HTMLElement;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("panel nguyên văn trích dẫn", () => {
  // Nhãn hẹp ở 375px đổi thành "Trích dẫn" nhưng tên a11y phải giữ nguyên: test và screen reader
  // đều bám tên, không bám chữ hiển thị.
  it("giữ tên tab ổn định dù nhãn hẹp đổi chữ", () => {
    render(
      <Panel chunks={mockChunks} n={1} onN={() => {}} onClose={() => {}} order={displayOrder("", mockChunks.length)} />
    );
    expect(screen.getByRole("tab", { name: "Nguyên văn trích dẫn" })).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Toàn văn" })).toBeTruthy();
  });

  it("hiển thị trích dẫn và kích hoạt đóng qua nút hoặc scrim với breakpoint overlay <=1279px", () => {
    let closed = false;
    let currentN = 1;

    render(
      <Panel chunks={mockChunks} n={currentN} onN={(n) => { currentN = n; }} onClose={() => { closed = true; }} order={displayOrder("", mockChunks.length)} />
    );

    expect(screen.getByText("Nội dung trích dẫn thứ nhất")).toBeTruthy();
    expect(screen.getByText("1 / 2")).toBeTruthy();

    const scrim = screen.getByRole("presentation");
    expect(scrim.className).toContain("min-[1280px]:hidden");

    const aside = screen.getByRole("complementary", { name: "Nguyên văn trích dẫn" });
    expect(aside.className).toContain("min-[1280px]:static");

    fireEvent.click(screen.getByRole("button", { name: "Trích dẫn sau" }));
    expect(currentN).toBe(2);

    fireEvent.click(screen.getByRole("button", { name: "Đóng" }));
    expect(closed).toBe(true);

    closed = false;
    fireEvent.click(scrim);
    expect(closed).toBe(true);
  });

  it("tab toàn văn tải đúng văn bản, tô sáng điều/khoản đang trích và cuộn một lần tới khoản", async () => {
    const scrollIntoView = vi.fn<(opts?: boolean | ScrollIntoViewOptions) => void>();
    Element.prototype.scrollIntoView = scrollIntoView;
    const urls = stubFetch(() => json(DOC_DETAIL));

    renderPanel(2);

    fireEvent.click(screen.getByRole("tab", { name: "Toàn văn" }));
    expect(screen.getByText("Đang tải toàn văn…")).toBeTruthy();

    await screen.findByText("1. Khoản một của Điều 5");
    await waitFor(() => expect(scrollIntoView).toHaveBeenCalledTimes(1));
    expect(urls).toEqual([DOC_PATH]);
    // Pager chỉ áp cho tab trích dẫn.
    expect(screen.queryByRole("button", { name: "Trích dẫn sau" })).toBeNull();

    // Header văn bản: nhãn trạng thái văn bản theo `trangThaiLabel` + ngày hiệu lực.
    expect(screen.getByText("Còn hiệu lực · Hiệu lực từ 01/01/2025")).toBeTruthy();
    expect(screen.getByText(`${DOC_ID} · Nghị định quy định về trật tự, an toàn giao thông`)).toBeTruthy();
    // Nhãn trạng thái provision chỉ hiện khi khác `con_hieu_luc`.
    expect(screen.getByText("Đã được sửa đổi, bổ sung")).toBeTruthy();

    // Điều và khoản đang trích được tô sáng; khoản cùng tên ở điều TRƯỚC thì không.
    expect(rowOf("Điều 6. Xử phạt").className).toContain("bg-brand-50");
    expect(rowOf("1. Khoản một của Điều 6").className).toContain("bg-brand-50");
    expect(rowOf("Điều 5. Trật tự đường bộ").className).not.toContain("bg-brand-50");
    expect(rowOf("1. Khoản một của Điều 5").className).not.toContain("bg-brand-50");

    expect(scrollIntoView.mock.instances[0]).toBe(rowOf("1. Khoản một của Điều 6"));
    // Chỉ một lần cuộn: panel mobile và cột phải desktop là cùng một phần tử.
    expect(scrollIntoView).toHaveBeenCalledTimes(1);
  });

  it("lỗi tải toàn văn hiện thông điệp và nút Thử lại gọi lại fetch", async () => {
    Element.prototype.scrollIntoView = () => {};
    const urls = stubFetch(() => json({ detail: "Không đọc được cơ sở dữ liệu" }, 503));

    renderPanel();

    fireEvent.click(screen.getByRole("tab", { name: "Toàn văn" }));
    await screen.findByText("Không tải được toàn văn, thử lại.");

    fireEvent.click(screen.getByRole("button", { name: "Thử lại" }));
    await waitFor(() => expect(urls).toEqual([DOC_PATH, DOC_PATH]));
    await screen.findByText("Không tải được toàn văn, thử lại.");
  });
});
