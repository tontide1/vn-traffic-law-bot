// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { within } from "@testing-library/dom";
import { DocumentsView } from "./DocumentsView";

const hit = (doc_id: string, so_hieu: string, ten: string, dia_chi: string, dieu: string) => ({
  doc_id, so_hieu, ten, dia_chi, dieu, khoan: "1", diem: null,
  hieu_luc: "con_hieu_luc", snippet: "Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với nồng độ cồn vượt mức", score: 3.2,
});

const HITS = [
  hit("168/2024/NĐ-CP", "168/2024/NĐ-CP", "Nghị định 168/2024/NĐ-CP", "Điều 7 khoản 1", "Điều 7"),
  hit("168/2024/NĐ-CP", "168/2024/NĐ-CP", "Nghị định 168/2024/NĐ-CP", "Điều 8 khoản 2", "Điều 8"),
  hit("100/2019/NĐ-CP", "100/2019/NĐ-CP", "Nghị định 100/2019/NĐ-CP", "Điều 5 khoản 1", "Điều 5"),
];

const stubFetch = () => {
  const sent: string[] = [];
  vi.stubGlobal("fetch", (url: string) => {
    sent.push(url);
    const body = url.startsWith("/api/documents/search")
      ? HITS
      : [{ doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force" }];
    return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
  });
  return sent;
};

/** Debounce 250ms dùng fake timers; fetch giả lập resolve bằng microtask nên phải flush tay (không dùng waitFor). */
const settle = async () => {
  await act(async () => { vi.advanceTimersByTime(250); });
  await act(async () => { for (let i = 0; i < 5; i += 1) await Promise.resolve(); });
};

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("trang văn bản pháp luật (P4-11)", () => {
  it("gõ từ 2 ký tự gọi /api/documents/search?q= và gom kết quả theo văn bản", async () => {
    vi.useFakeTimers();
    const sent = stubFetch();
    render(<DocumentsView onBack={() => {}} />);
    await settle(); // danh sách văn bản ban đầu

    const input = screen.getByLabelText("Tìm trong văn bản pháp luật");
    fireEvent.change(input, { target: { value: "n" } });
    await settle();

    expect(sent.filter((u) => u.startsWith("/api/documents/search"))).toEqual([]);
    expect(screen.getByText("Số hiệu")).toBeTruthy();

    fireEvent.change(input, { target: { value: "nong do con" } });
    await settle();

    expect(sent).toContain("/api/documents/search?q=nong%20do%20con");
    // Hai điều của cùng một văn bản ⇒ một nhóm, không lặp tiêu đề.
    expect(screen.getAllByText("Nghị định 168/2024/NĐ-CP")).toHaveLength(1);
    expect(screen.getByText("Điều 7 khoản 1")).toBeTruthy();
    expect(screen.getByText("Điều 8 khoản 2")).toBeTruthy();
    expect(screen.getByText("Nghị định 100/2019/NĐ-CP")).toBeTruthy();
  });

  it("mở toàn văn: dòng preamble không địa chỉ, không id vẫn hiển thị và không sập", async () => {
    // Dữ liệu thật của 168/2024/NĐ-CP có 44 dòng `id` NULL và 6 dòng `address` NULL (preamble);
    // trước 21/11/2026 dòng NULL làm `address.includes` ném lỗi và cả trang trắng.
    vi.useFakeTimers();
    Element.prototype.scrollIntoView = vi.fn();
    vi.stubGlobal("fetch", (url: string) => {
      const body = url.startsWith("/api/documents/search")
        ? HITS
        : {
            document: { doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force", ngay_hieu_luc: "2025-01-01", ghi_chu: null },
            provisions: [
              { id: null, address: null, kind: "preamble", text: "Căn cứ Luật Trật tự, an toàn giao thông đường bộ;", status: "con_hieu_luc" },
              { id: null, address: "Chương I", kind: "chapter", text: "QUY ĐỊNH CHUNG", status: "con_hieu_luc" },
              { id: "168/2024/NĐ-CP:Điều7", address: "Điều 7", kind: "article", text: "Điều 7. Xử phạt người điều khiển xe ô tô", status: "con_hieu_luc" },
            ],
          };
      return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    render(<DocumentsView onBack={() => {}} />);
    await settle();

    fireEvent.change(screen.getByLabelText("Tìm trong văn bản pháp luật"), { target: { value: "nong do con" } });
    await settle();
    await act(async () => { fireEvent.click(screen.getByText("Điều 7 khoản 1")); });
    await settle();

    expect(screen.getByText(/Căn cứ Luật Trật tự/)).toBeTruthy();
    expect(screen.getByText("Chương I")).toBeTruthy();
    expect(screen.getByText(/Điều 7\. Xử phạt/)).toBeTruthy();
  });

  it("bấm một dòng bảng mở panel phải với toàn văn; ✕ đóng về bảng", async () => {
    vi.useFakeTimers();
    Element.prototype.scrollIntoView = vi.fn();
    vi.stubGlobal("fetch", (url: string) => {
      const body = url.startsWith("/api/documents/search")
        ? HITS
        : url === "/api/documents"
        ? [{ doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force" }]
        : {
            document: { doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force", ngay_hieu_luc: "2025-01-01", ghi_chu: null },
            provisions: [
              { id: null, address: "Điều 7", kind: "article", text: "Điều 7. Xử phạt người điều khiển xe ô tô", status: "con_hieu_luc" },
            ],
          };
      return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    render(<DocumentsView onBack={() => {}} />);
    await settle();

    // Chưa mở: bảng vẫn hiện, chưa có dialog.
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();

    fireEvent.click(screen.getByText("Nghị định 168/2024/NĐ-CP").closest("tr") as HTMLTableRowElement);
    await settle();

    // Toàn văn nằm trong panel phải; bảng vẫn còn phía sau.
    const panel = screen.getByRole("dialog", { name: "Nghị định 168/2024/NĐ-CP" });
    expect(within(panel).getByText("Điều 7. Xử phạt người điều khiển xe ô tô")).toBeTruthy();
    expect(within(panel).getByText("168/2024/NĐ-CP")).toBeTruthy();
    expect(screen.getByRole("table")).toBeTruthy();

    fireEvent.click(within(panel).getByRole("button", { name: "Đóng chi tiết" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("toàn văn chỉ đánh dấu điều bị bãi bỏ/sửa đổi, không lặp \"Còn hiệu lực\" ở mọi dòng", async () => {
    // 31.181/32.040 dòng mang sẵn `con_hieu_luc`: hiện mặc định thì mỗi dòng một nhãn lặp.
    vi.useFakeTimers();
    vi.stubGlobal("fetch", (url: string) => {
      const body = url === "/api/documents"
        ? [{ doc_id: "100/2019/NĐ-CP", so_hieu: "100/2019/NĐ-CP", ten: "Nghị định 100/2019/NĐ-CP", trang_thai: "in-force" }]
        : {
            document: { doc_id: "100/2019/NĐ-CP", so_hieu: "100/2019/NĐ-CP", ten: "Nghị định 100/2019/NĐ-CP", trang_thai: "in-force", ngay_hieu_luc: "2020-01-01", ghi_chu: null },
            provisions: [
              { id: null, address: null, kind: "preamble", text: "Căn cứ Luật Giao thông đường bộ;", status: "con_hieu_luc" },
              { id: "a", address: "Điều 5", kind: "article", text: "Điều 5. Xử phạt người điều khiển xe ô tô", status: "con_hieu_luc" },
              { id: "b", address: "Khoản 1", kind: "clause", text: "1. Phạt tiền từ 6.000.000 đồng.", status: "con_hieu_luc" },
              { id: "c", address: "Khoản 2", kind: "clause", text: "2. Tước quyền sử dụng giấy phép.", status: "bi_bai_bo" },
            ],
          };
      return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    render(<DocumentsView onBack={() => {}} />);
    await settle();
    fireEvent.click(screen.getByText("Nghị định 100/2019/NĐ-CP").closest("tr") as HTMLTableRowElement);
    await settle();

    const panel = screen.getByRole("dialog");
    expect(within(panel).queryByText("Còn hiệu lực")).toBeNull();
    expect(within(panel).getByText("Đã bị bãi bỏ")).toBeTruthy();
    // Nhãn "Khoản 2" không in riêng vì câu đã bắt đầu bằng "2." — không lặp địa chỉ.
    expect(within(panel).queryByText("Khoản 2")).toBeNull();
  });

  it("tách nhãn Chương/Mục và loại văn bản bị parser dán dính trong text", async () => {
    // Dữ liệu thật: "Chương INHỮNG QUY ĐỊNH CHUNG", "Mục 1\u00a0VI PHẠM…", "NGHỊ ĐỊNHQuy định…".
    vi.useFakeTimers();
    Element.prototype.scrollIntoView = vi.fn();
    vi.stubGlobal("fetch", (url: string) => {
      const body = url === "/api/documents"
        ? [{ doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force" }]
        : {
            document: { doc_id: "168/2024/NĐ-CP", so_hieu: "168/2024/NĐ-CP", ten: "Nghị định 168/2024/NĐ-CP", trang_thai: "in-force", ngay_hieu_luc: null, ghi_chu: null },
            provisions: [
              { id: null, address: null, kind: "preamble", text: "NGHỊ ĐỊNHQuy định xử phạt vi phạm hành chính", status: "con_hieu_luc" },
              { id: null, address: "Chương I", kind: "chapter", text: "Chương INHỮNG QUY ĐỊNH CHUNG", status: "con_hieu_luc" },
              { id: null, address: "Mục 1", kind: "section", text: "Mục 1\u00a0VI PHẠM QUY ĐỊNH", status: "con_hieu_luc" },
              { id: "a", address: "Điều 1", kind: "article", text: "Điều 1. Phạm vi điều chỉnh", status: "con_hieu_luc" },
            ],
          };
      return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    render(<DocumentsView onBack={() => {}} />);
    await settle();
    fireEvent.click(screen.getByText("Nghị định 168/2024/NĐ-CP").closest("tr") as HTMLTableRowElement);
    await settle();

    const panel = screen.getByRole("dialog");
    expect(within(panel).getByText("NGHỊ ĐỊNH")).toBeTruthy();
    expect(within(panel).getByText("Quy định xử phạt vi phạm hành chính")).toBeTruthy();
    expect(within(panel).getByText("Chương I")).toBeTruthy();
    expect(within(panel).getByText("NHỮNG QUY ĐỊNH CHUNG")).toBeTruthy();
    expect(within(panel).getByText("Mục 1")).toBeTruthy();
    expect(within(panel).getByText("VI PHẠM QUY ĐỊNH")).toBeTruthy();
    // Không còn chuỗi dán dính.
    expect(within(panel).queryByText(/NGHỊ ĐỊNHQuy định/)).toBeNull();
    expect(within(panel).queryByText(/Chương INHỮNG/)).toBeNull();
  });
});
