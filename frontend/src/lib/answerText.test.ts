import { describe, expect, it } from "vitest";
import { answerForCopy, displayOrder } from "./answerText";

describe("số hiển thị cho bản sao câu trả lời", () => {
  it("đánh số lại theo màn hình, giữ nguyên [n] ngoài 1..N và không đổi chữ khác", () => {
    // Ca lỗ hổng số: 10 chunk, model chỉ trích [5] [6] [8] ⇒ người dùng thấy [1] [2] [3].
    expect(answerForCopy("Phạt [5] và trừ [6] điểm, ô tô [8]. Ngoai ra [99].", 10)).toBe(
      "Phạt [1] và trừ [2] điểm, ô tô [3]. Ngoai ra [99]."
    );
  });

  it("chunk chưa trích xếp sau phần trích nên pager panel luôn 1..N không có lỗ", () => {
    const { disp, byDisp } = displayOrder("Dẫn [2] trước.", 3);
    expect(byDisp).toEqual([2, 1, 3]);
    expect([...disp.entries()]).toEqual([
      [2, 1],
      [1, 2],
      [3, 3],
    ]);
  });
});
