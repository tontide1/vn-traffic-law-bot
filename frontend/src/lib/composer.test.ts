import { describe, expect, it } from "vitest";
import { rowsFor } from "./composer";

const line = (n: number) => "x".repeat(n);

describe("rowsFor — số dòng hộp soạn tính từ nội dung (ticket p9-05)", () => {
  it("rỗng hoặc một dòng ngắn ⇒ 2 dòng", () => {
    expect(rowsFor("")).toBe(2);
    expect(rowsFor("Phạt bao nhiêu?")).toBe(2);
  });

  it("nội dung dài theo bề ngang làm tăng số dòng", () => {
    expect(rowsFor(line(150))).toBeGreaterThan(2);
    expect(rowsFor(line(400))).toBeGreaterThan(rowsFor(line(150)));
  });

  it("nhiều dòng logic làm tăng số dòng", () => {
    expect(rowsFor("một\nhai\nba")).toBe(3);
  });

  it("không bao giờ vượt trần, kể cả nội dung rất dài", () => {
    expect(rowsFor(line(100_000))).toBe(6);
    expect(rowsFor(Array.from({ length: 40 }, () => "dòng").join("\n"))).toBe(6);
    expect(rowsFor(line(100_000), 3)).toBe(3);
  });
});
