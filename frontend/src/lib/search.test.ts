import { describe, expect, it } from "vitest";
import { foldVietnamese, snippetAround } from "./search";

describe("tìm kiếm không dấu", () => {
  it("bỏ dấu cả hai phía, giữ nguyên độ dài hiển thị của đoạn khớp", () => {
    const text = "Người tham gia giao thông phải đội mũ bảo hiểm khi đi mô tô.";
    const snippet = snippetAround(text, "doi mu bao hiem");
    expect(snippet?.hit).toBe("đội mũ bảo hiểm");
    expect(snippet?.before).toContain("phải");
    expect(snippet?.after).toContain("khi đi mô tô");
  });

  it("không khớp thì trả null; truy vấn rỗng cũng vậy", () => {
    expect(snippetAround("Điều 6 Nghị định 168/2024/NĐ-CP", "het hieu luc")).toBeNull();
    expect(snippetAround("Điều 6", "   ")).toBeNull();
  });

  it("đ → d và Đ → D, không bỏ dấu được chữ khác", () => {
    expect(foldVietnamese("Điều 6 đèn đỏ")).toBe("dieu 6 den do");
    expect(foldVietnamese("Ông Nguyễn Văn Ánh")).toBe("ong nguyen van anh");
  });
});
