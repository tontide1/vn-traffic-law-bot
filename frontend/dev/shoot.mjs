// Chụp màn hình + kiểm tra hành vi với MOCK SSE (dev/mock-sse.mjs). Cần playwright-core cài NGOÀI project:
//   node dev/shoot.mjs <thư-mục-ảnh>   (BASE=http://127.0.0.1:5188, PW=đường-dẫn-playwright-core)
import { createRequire } from "node:module";
import fs from "node:fs";
const { chromium } = createRequire(import.meta.url)(process.env.PW ?? "playwright-core");
const BASE = process.env.BASE ?? "http://127.0.0.1:5188";
const OUT = process.argv[2] ?? "shots";
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ executablePath: "/usr/bin/google-chrome", headless: true });
const results = [];
const check = (name, ok, extra = "") => { results.push(`${ok ? "PASS" : "FAIL"} ${name} ${extra}`); };

async function session(vp, fn) {
  const ctx = await browser.newContext({ viewport: vp });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => check("pageerror", false, String(e)));
  await page.goto(BASE);
  await fn(page, ctx);
  await ctx.close();
}
const ask = async (page, q) => { await page.getByRole("textbox", { name: "Câu hỏi" }).fill(q); await page.keyboard.press("Enter"); };
const settled = async (page) => {
  await page.locator("[data-step]").first().waitFor({ state: "detached", timeout: 15000 }).catch(() => {});
  await page.getByRole("button", { name: "Dừng tạo" }).waitFor({ state: "detached", timeout: 15000 }).catch(() => {});
};
const noHScroll = async (page, name) => check(`${name}: không cuộn ngang`, await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth && document.body.scrollWidth <= window.innerWidth));
const shot = (page, f) => page.screenshot({ path: `${OUT}/${f}.png` });
const newChat = (page) => page.getByRole("button", { name: "Cuộc trò chuyện mới" }).first().click();

const DESK = { width: 1440, height: 900 }, MOB = { width: 390, height: 844 };

await session(DESK, async (page) => {
  await shot(page, "01-desktop-trang-chu");
  check("trang chủ không có badge/đếm corpus", !(await page.locator("body").innerText()).match(/\d+ văn bản|cập nhật \d/));
  // (SẮP CÓ)
  const soon = await page.locator("[data-soon]").evaluateAll((els) => els.map((e) => ({ t: e.getAttribute("title"), dis: !!e.querySelector("button:disabled") || !!e.closest("[data-soon]")?.querySelector("button:disabled") || e.tagName })));
  check("mục SẮP CÓ: tooltip đúng", soon.length >= 6 && soon.every((s) => s.t === "(SẮP CÓ)"), `(${soon.length} mục)`);
  check("nút SẮP CÓ đều disabled", await page.locator("[data-soon] button").evaluateAll((bs) => bs.length > 0 && bs.every((b) => b.disabled)));
  // đang trả lời (giữ ở bước kiểm tra)
  await ask(page, "chậm: vượt đèn đỏ xe máy");
  await page.locator("[data-step=checking] svg.animate-spin").waitFor();
  await page.getByText("Đã tìm thấy 3 điều khoản").waitFor();
  check("bằng chứng hiện trước câu trả lời", await page.locator(".answer").count() === 0);
  await shot(page, "02-desktop-dang-tra-loi");
  await page.getByRole("button", { name: "Dừng tạo" }).click();
  await page.getByText("Bạn đã dừng câu trả lời").waitFor();
  await shot(page, "02b-desktop-da-dung");

  await newChat(page);
  await ask(page, "Vượt đèn đỏ xe máy bị phạt bao nhiêu?"); await page.locator(".answer").waitFor(); await settled(page);
  check("HTML của model không thành thẻ", await page.locator(".answer img, .answer script").count() === 0 && (await page.locator(".answer").innerText()).includes("<img src=x"));
  check("[9] ngoài 1..N giữ nguyên chữ", (await page.locator(".answer").innerText()).includes("[9]"));
  await shot(page, "03-desktop-da-tra-loi");
  await page.locator("[data-cite='1']").first().click();
  await page.getByRole("complementary", { name: "Nguyên văn trích dẫn" }).waitFor();
  await shot(page, "04-desktop-panel-nguyen-van");
  // feedback
  await page.getByLabel("Hữu ích").click(); await page.getByLabel("Ghi chú đánh giá").fill("rõ ràng");
  await page.getByRole("button", { name: "Gửi đánh giá" }).click(); await page.getByText("Cảm ơn bạn đã đánh giá").waitFor();
  await shot(page, "04b-desktop-feedback");
  // hỏi tiếp: history 6 lượt
  await ask(page, "thế còn ô tô thì sao?"); await page.waitForTimeout(3500);
  // guest history persisted
  await page.reload();
  check("lịch sử guest còn sau reload", await page.getByRole("navigation", { name: "Lịch sử hội thoại" }).getByText("Vượt đèn đỏ xe máy bị phạt bao nhiêu?").count() === 1);
  await page.getByRole("navigation", { name: "Lịch sử hội thoại" }).getByText("Vượt đèn đỏ xe máy bị phạt bao nhiêu?").click();
  check("mở lại hội thoại cũ sau reload có câu trả lời + chip", await page.locator("[data-cite='1']").count() > 0);
  await shot(page, "05-desktop-sau-reload-lich-su");
  check("sidebar nhóm 'Hôm nay'", await page.getByText("Hôm nay", { exact: true }).count() === 1);

  for (const [file, q, wait] of [
    ["06-desktop-canh-bao-con-so", "cảnh báo tạm giữ", "Một số con số chưa đối chiếu được"],
    ["07-desktop-che-do-han-che", "hạn chế nồng độ cồn", "Đang tra cứu ở chế độ hạn chế"],
    ["08-desktop-tu-choi-ngoai-pham-vi", "giá xăng hôm nay", "Câu hỏi này nằm ngoài phạm vi"],
    ["09-desktop-tu-choi-khong-dat-cong", "không đạt cổng", "chưa đưa ra được câu trả lời đủ tin cậy"],
    ["10-desktop-loi-timeout", "timeout", "Trợ lý chưa trả lời kịp"],
    ["11-desktop-loi-he-thong", "lỗi sinh", "Trợ lý chưa trả lời được"],
    ["12-desktop-he-thong-ban-429", "bận", "Hệ thống đang bận"],
    ["13-desktop-het-han-muc-429", "hạn mức", "Bạn đã hết lượt hỏi"],
    ["14-desktop-xa-giao", "xin chào", "Xin chào! Mình là trợ lý"],
    ["15-desktop-het-ngan-sach", "ngân sách", "Trợ lý tạm ngừng nhận câu hỏi"],
  ]) {
    await newChat(page); await ask(page, q); await page.getByText(wait).first().waitFor({ timeout: 15000 }); await settled(page);
    if (file.includes("canh-bao")) { check("số trượt tô vàng", await page.locator("mark[data-warn]").innerText() === "07 ngày"); check("căn cứ báo 'con số chưa khớp'", await page.getByText("con số chưa khớp").count() === 1); }
    if (file.includes("han-che")) check("banner hạn chế", await page.getByRole("status").getByText("kết quả có thể thiếu").count() === 1);
    if (file.includes("ngan-sach")) check("ô nhập bị khoá khi hết ngân sách", await page.getByRole("textbox", { name: "Câu hỏi" }).isDisabled());
    await shot(page, file);
  }
  await newChat(page); await ask(page, "x".repeat(520)); await page.getByText("Câu hỏi hơi dài").waitFor(); await shot(page, "16-desktop-cau-hoi-qua-dai");
  await page.getByRole("button", { name: "Hướng dẫn" }).click(); await page.getByRole("dialog").waitFor(); await shot(page, "17-desktop-huong-dan");
  await page.getByRole("button", { name: "Đã hiểu" }).click();
  // dark + panel
  await newChat(page); await ask(page, "Vượt đèn đỏ xe máy"); await page.locator("[data-cite='1']").first().waitFor(); await settled(page);
  await page.locator("[data-cite='1']").first().click();
  await page.getByLabel("Chuyển chế độ giao diện").click(); await page.waitForTimeout(200);
  await shot(page, "18-desktop-dark-panel");
  await noHScroll(page, "desktop dark");
});

await session(MOB, async (page) => {
  await shot(page, "20-mobile-trang-chu"); await noHScroll(page, "mobile trang chủ");
  await page.getByLabel("Mở thanh bên").click(); await page.waitForTimeout(150); await shot(page, "21-mobile-sidebar"); await noHScroll(page, "mobile sidebar");
  await page.getByRole("button", { name: "Đóng thanh bên" }).click();
  await page.getByText("Vượt đèn đỏ thì bị phạt thế nào?").click();
  await page.locator(".answer").waitFor(); await settled(page); await page.waitForTimeout(200);
  await shot(page, "22-mobile-da-tra-loi"); await noHScroll(page, "mobile đã trả lời");
  await page.locator("[data-cite='1']").first().click(); await page.getByRole("complementary").waitFor(); await page.waitForTimeout(150);
  await shot(page, "23-mobile-panel-sheet"); await noHScroll(page, "mobile panel sheet");
  await page.getByLabel("Đóng", { exact: true }).click();
  await newChat(page).catch(async () => { await page.getByLabel("Mở thanh bên").click(); await newChat(page); });
  await ask(page, "cảnh báo tạm giữ"); await page.getByText("Một số con số chưa").waitFor(); await settled(page);
  await shot(page, "24-mobile-canh-bao"); await noHScroll(page, "mobile cảnh báo");
  await page.getByLabel("Mở thanh bên").click(); await newChat(page);
  await ask(page, "timeout"); await page.getByText("Trợ lý chưa trả lời kịp").waitFor(); await settled(page);
  await shot(page, "25-mobile-loi"); await noHScroll(page, "mobile lỗi");
  await page.getByRole("button", { name: "Hướng dẫn" }).click(); await page.getByRole("dialog").waitFor(); await shot(page, "26-mobile-huong-dan"); await noHScroll(page, "mobile hướng dẫn");
});

await browser.close();
console.log(results.join("\n"));
process.exit(results.some((r) => r.startsWith("FAIL")) ? 1 : 0);
