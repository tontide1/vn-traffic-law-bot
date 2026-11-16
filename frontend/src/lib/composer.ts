// Số dòng của hộp soạn tính từ nội dung (dòng logic + ước lượng wrap), không đọc layout (ticket p9-05).
// Trần 6 dòng là duy nhất; quá thì textarea tự cuộn bên trong.

const WRAP = 60; // ước lượng ký tự mỗi dòng hiển thị, đủ tốt cho câu hỏi tiếng Việt ở 412 px và desktop

/** Nội dung → số dòng hiển thị: tối thiểu 2, tối đa `maxRows` (mặc định 6). */
export function rowsFor(text: string, maxRows = 6): number {
  const lines = text
    .split("\n")
    .reduce((n, line) => n + Math.max(1, Math.ceil(line.length / WRAP)), 0);
  return Math.min(maxRows, Math.max(2, lines));
}
