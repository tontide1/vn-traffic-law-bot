import { describe, expect, it } from "vitest";
import { areaPath, linePath, nearestIndex, niceMax, niceTicks, stackOffsets, xAt, yAt } from "./scale";

describe("thang trục Y", () => {
  it("mốc là số tròn và mốc cuối phủ hết dữ liệu", () => {
    expect(niceTicks(418)).toEqual([0, 200, 400, 600, 800]);
    expect(niceMax(418)).toBe(800);
    expect(niceTicks(0.42)).toEqual([0, 0.2, 0.4, 0.6, 0.8]);
  });

  it("max = 0 hoặc không hữu hạn vẫn cho thang dùng được (không chia cho 0)", () => {
    expect(niceTicks(0)).toEqual([0, 1]);
    expect(niceTicks(-5)).toEqual([0, 1]);
    expect(niceTicks(Number.NaN)).toEqual([0, 1]);
  });

  it("dữ liệu đúng bằng mốc thì không nhảy thêm một nấc", () => {
    expect(niceMax(40)).toBe(40);
    expect(niceMax(40.01)).toBe(80);
  });
});

describe("toạ độ", () => {
  it("trải điểm đều từ trái sang phải, và lật trục Y theo kiểu SVG", () => {
    expect([xAt(0, 3, 10, 100), xAt(1, 3, 10, 100), xAt(2, 3, 10, 100)]).toEqual([10, 60, 110]);
    expect(xAt(0, 1, 10, 100)).toBe(60);
    expect(yAt(0, 10, 110, 100)).toBe(110);
    expect(yAt(10, 10, 110, 100)).toBe(10);
    expect(yAt(5, 10, 110, 100)).toBe(60);
  });
});

describe("path", () => {
  it("`null` cắt đoạn, không nối tắt qua lỗ hổng thời gian", () => {
    expect(linePath([{ x: 0, y: 0 }, null, { x: 2, y: 3 }])).toBe("M0,0 M2,3");
    expect(linePath([])).toBe("");
  });

  it("vùng kín đóng xuống baseline đúng hai đáy", () => {
    expect(areaPath([{ x: 0, y: 5 }, { x: 10, y: 5 }], 20)).toBe("M0,5 L10,5 L10,20 L0,20 Z");
    expect(areaPath([null], 20)).toBe("");
  });
});

describe("cột chồng", () => {
  it("cộng dồn theo từng cột, giữ đúng thứ tự lớp (lớp 0 vẫn có đoạn rỗng)", () => {
    expect(stackOffsets([[1, 2], [0, 3]])).toEqual([
      [
        [0, 1],
        [1, 3],
      ],
      [
        [0, 0],
        [0, 3],
      ],
    ]);
    expect(stackOffsets([])).toEqual([]);
  });
});

describe("chỉ số gần chuột", () => {
  it("kẹp trong khoảng hợp lệ và làm tròn tới điểm gần nhất", () => {
    expect(nearestIndex(30, 0)).toBe(0);
    expect(nearestIndex(30, 1)).toBe(29);
    expect(nearestIndex(30, 0.5)).toBe(15);
    expect(nearestIndex(30, -2)).toBe(0);
    expect(nearestIndex(30, 42)).toBe(29);
    expect(nearestIndex(1, 0.7)).toBe(0);
  });
});
