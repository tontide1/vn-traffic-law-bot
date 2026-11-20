// Chụp màn hình + kiểm tra hành vi với MOCK SSE (dev/mock-sse.mjs). Cần playwright-core cài NGOÀI project:
//   node dev/shoot.mjs <thư-mục-ảnh>   (BASE=http://127.0.0.1:5188, PW=đường-dẫn-playwright-core, CHROME=binary)
import { createRequire } from "node:module";
import fs from "node:fs";
const { chromium } = createRequire(import.meta.url)(process.env.PW ?? "playwright-core");
const BASE = process.env.BASE ?? "http://127.0.0.1:5188";
const CHROME = process.env.CHROME ?? "/usr/bin/google-chrome";
const OUT = process.argv[2] ?? "shots";
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ executablePath: CHROME, headless: true });
const results = [];
const check = (name, ok, extra = "") => { results.push(`${ok ? "PASS" : "FAIL"} ${name} ${extra}`); };

async function session(vp, fn) {
  const ctx = await browser.newContext({ viewport: vp, permissions: ["clipboard-read", "clipboard-write"] });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => check("pageerror", false, String(e)));
  await page.goto(BASE);
  await fn(page, ctx);
  await ctx.close();
}
// "Cuộc trò chuyện mới" remount composer (chat → trang chủ): fill ngay sau click có thể rơi vào node
// sắp bị thay ⇒ React không nhận onChange, Enter thành vô hiệu. Retry cho tới khi submit nuốt giá trị.
// (Race có sẵn — tái hiện được 3/3 ở HEAD worktree sạch, không phải do thay đổi phiên này.)
const ask = async (page, q) => {
  const box = page.getByRole("textbox", { name: "Câu hỏi" });
  await box.fill(q);
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Enter");
    await page.waitForTimeout(80);
    if ((await box.inputValue()) === "") return;
    await box.fill("");
    await box.fill(q);
  }
  throw new Error(`gửi câu hỏi thất bại: ${q.slice(0, 30)}`);
};
const settled = async (page) => {
  await page.locator("[data-step]").first().waitFor({ state: "detached", timeout: 15000 }).catch(() => {});
  await page.getByRole("button", { name: "Dừng tạo" }).waitFor({ state: "detached", timeout: 15000 }).catch(() => {});
};
const noHScroll = async (page, name) => check(`${name}: không cuộn ngang`, await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth && document.body.scrollWidth <= window.innerWidth));
const shot = (page, f) => page.screenshot({ path: `${OUT}/${f}.png` });
const newChat = (page) => page.getByRole("button", { name: "Cuộc trò chuyện mới" }).first().click();
const nums = (page, sel) => page.locator(sel).evaluateAll((els) => els.map((e) => e.textContent));
// Số hiển thị là 1..k theo thứ tự xuất hiện ⇒ tập con số ĐỘC NHẤT theo thứ tự đọc phải là 1..k
// (cùng một chunk được trích hai lần vẫn hiện cùng một số).
const seqOk = (a) => { const u = [...new Set(a)]; return u.length > 0 && u.every((v, i) => v === String(i + 1)); };
// Chờ typewriter xong: Căn cứ pháp lý / EvidenceList chỉ render khi hết gõ.
const waitTyping = (page) => page.locator(".streaming-cursor").waitFor({ state: "detached", timeout: 8000 }).catch(() => {});
const EXEMPT = "Thông tin chỉ mang tính tham khảo, không thay thế tư vấn pháp lý."; // nguyên văn DESIGN.md:293
const pager = async (page, re) => (await page.getByRole("complementary").getByText(re).count()) === 1;

// Hợp đồng màn đã trả lời: chip 1..k ở cả 3 chỗ, hết thanh 5 bước, chuỗi miễn trừ đúng DESIGN.md:293.
const answerContract = async (page, tag) => {
  await waitTyping(page);
  const chip = await nums(page, ".answer .cite .n");
  check(`${tag}: chip trong câu trả lời liệt 1..k liền mạch`, seqOk(chip), `(${chip})`);
  // Scope vào đúng article của lượt đã xong: lượt lỗi/đang chạy trước đó trong cùng hội thoại vẫn có [data-step] (đúng).
  const doneArticle = page.locator("article").filter({ has: page.locator(".answer") }).last();
  check(`${tag}: không còn [data-step] khi đã xong`, (await doneArticle.locator("[data-step]").count()) === 0);
  const cup = await page.locator("section").filter({ hasText: "Căn cứ pháp lý" }).locator(".cite .n").evaluateAll((els) => els.map((e) => e.textContent));
  check(`${tag}: chip trong \"Căn cứ pháp lý\" liệt 1..k liền mạch`, seqOk(cup), `(${cup})`);
  const k = new Set(chip).size;
  check(`${tag}: không có chip [n] ngoài 1..k`, chip.every((v) => Number(v) >= 1 && Number(v) <= k), `(k=${k})`);
  check(`${tag}: chuỗi miễn trừ khớp DESIGN.md:293`, (await page.getByText(EXEMPT, { exact: true }).count()) >= 1);
};

const DESK = { width: 1440, height: 900 }, MOB = { width: 390, height: 844 };

await session(DESK, async (page) => {
  await shot(page, "01-desktop-trang-chu");
  check("trang chủ không có badge/đếm corpus", !(await page.locator("body").innerText()).match(/\d+ văn bản|cập nhật \d/));
  check("trang chủ: chuỗi miễn trừ khớp DESIGN.md:293", (await page.getByText(EXEMPT, { exact: true }).count()) === 1);
  const soon = await page.locator("[data-soon]").evaluateAll((els) => els.map((e) => ({ t: e.getAttribute("title"), dis: !!e.querySelector("button:disabled") || !!e.closest("[data-soon]")?.querySelector("button:disabled") || e.tagName })));
  // Ở trang chủ chỉ có 3/5 chỗ (2 nút composer + tìm kiếm sidebar); feedback + tab panel chỉ có ở màn trả lời.
  check("mục SẮP CÓ trên trang chủ: tooltip đúng", soon.length >= 3 && soon.every((s) => s.t === "(SẮP CÓ)"), `(${soon.length} mục)`);
  check("nút SẮP CÓ đều disabled", await page.locator("[data-soon] button").evaluateAll((bs) => bs.length > 0 && bs.every((b) => b.disabled)));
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
  await answerContract(page, "desktop light");
  await page.locator("[data-cite='1']").first().click();
  await page.getByRole("complementary", { name: "Nguyên văn trích dẫn" }).waitFor();
  check("pager panel: '1 / 3'", await pager(page, /^1 \/ 3$/));
  await shot(page, "04-desktop-panel-nguyen-van");
  // Đủ cả 5 chỗ SẮP CÓ khi composer + feedback + sidebar + tab panel cùng hiện (p4/08).
  const soonAll = await page.locator("[data-soon]").evaluateAll((els) => els.map((e) => e.getAttribute("title")));
  check("5 chỗ SẮP CÓ đủ mặt ở màn trả lời + panel", soonAll.length >= 5 && soonAll.every((t) => t === "(SẮP CÓ)"), `(${soonAll.length} mục)`);
  await page.getByLabel("Hữu ích").click(); await page.getByLabel("Ghi chú đánh giá").fill("rõ ràng");
  await page.getByRole("button", { name: "Gửi đánh giá" }).click(); await page.getByText("Cảm ơn bạn đã đánh giá").waitFor();
  await shot(page, "04b-desktop-feedback");
  // hỏi tiếp: history 6 lượt
  await ask(page, "thế còn ô tô thì sao?"); await page.waitForTimeout(3500);
  await page.reload();
  check("lịch sử guest còn sau reload", await page.getByRole("navigation", { name: "Lịch sử hội thoại" }).getByText("Vượt đèn đỏ xe máy bị phạt bao nhiêu?").count() === 1);
  await page.getByRole("navigation", { name: "Lịch sử hội thoại" }).getByText("Vượt đèn đỏ xe máy bị phạt bao nhiêu?").click();
  check("mở lại hội thoại cũ sau reload có câu trả lời + chip", await page.locator("[data-cite='1']").count() > 0);
  await shot(page, "05-desktop-sau-reload-lich-su");
  check("sidebar nhóm 'Hôm nay'", await page.getByText("Hôm nay", { exact: true }).count() === 1);

  // Ca lỗ hổng số (mock 10 chunk, câu trả lời chỉ trích [5] [6] [8]): số hiển thị 1,2,3 — số nội bộ giữ nguyên.
  await newChat(page);
  await ask(page, "kiểm tra đánh số trích dẫn"); await page.locator(".answer").waitFor(); await settled(page); await page.waitForTimeout(1200);
  const gapChip = await nums(page, ".answer .cite .n");
  check("lỗ hổng số: chip trong câu trả lời 1,2,3", JSON.stringify(gapChip) === JSON.stringify(["1", "2", "3"]), `(${gapChip})`);
  const gapInner = await page.locator(".answer .cite").evaluateAll((els) => els.map((e) => e.getAttribute("data-cite")));
  check("lỗ hổng số: số nội bộ data-cite giữ nguyên 5,6,8", JSON.stringify(gapInner) === JSON.stringify(["5", "6", "8"]), `(${gapInner})`);
  const gapCup = await page.locator("section").filter({ hasText: "Căn cứ pháp lý" }).locator(".cite .n").evaluateAll((els) => els.map((e) => e.textContent));
  check("lỗ hổng số: chip 'Căn cứ pháp lý' 1,2,3", JSON.stringify(gapCup) === JSON.stringify(["1", "2", "3"]), `(${gapCup})`);
  await shot(page, "06b-desktop-lo-ho-so-so");
  await page.getByRole("button", { name: "Sao chép câu trả lời" }).click();
  const clip = await page.evaluate(() => navigator.clipboard.readText());
  check("bản copy đánh số lại theo màn hình (hết [5][6][8])", /\[1\]/.test(clip) && !/\[[568]\]/.test(clip), JSON.stringify(clip.slice(0, 90)));
  await page.locator(".answer .cite").first().click();
  await page.getByRole("complementary", { name: "Nguyên văn trích dẫn" }).waitFor();
  check("lỗ hổng số: pager panel '1 / 10'", await pager(page, /^1 \/ 10$/));
  await shot(page, "06c-desktop-lo-ho-so-panel");
  await page.getByLabel("Đóng", { exact: true }).click();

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
    if (file.includes("canh-bao")) { await waitTyping(page); check("số trượt tô vàng", await page.locator("mark[data-warn]").innerText() === "07 ngày"); check("căn cứ báo 'con số chưa khớp'", await page.getByText("con số chưa khớp").count() === 1); }
    if (file.includes("han-che")) check("banner hạn chế", await page.getByRole("status").getByText("kết quả có thể thiếu").count() === 1);
    if (file.includes("ngan-sach")) check("ô nhập bị khoá khi hết ngân sách", await page.getByRole("textbox", { name: "Câu hỏi" }).isDisabled());
    await shot(page, file);
  }
  await newChat(page); await ask(page, "x".repeat(520)); await page.getByText("Câu hỏi hơi dài").waitFor(); await shot(page, "16-desktop-cau-hoi-qua-dai");
  await page.getByRole("button", { name: "Hướng dẫn" }).click(); await page.getByRole("dialog").waitFor(); await shot(page, "17-desktop-huong-dan");
  await page.getByRole("button", { name: "Đã hiểu" }).click();
  await newChat(page); await ask(page, "Vượt đèn đỏ xe máy"); await page.locator("[data-cite='1']").first().waitFor(); await settled(page);
  await page.locator("[data-cite='1']").first().click();
  await page.getByLabel("Chuyển chế độ giao diện").click(); await page.waitForTimeout(200);
  await answerContract(page, "desktop dark");
  await shot(page, "18-desktop-dark-panel");
  await noHScroll(page, "desktop dark");
});

await session(MOB, async (page) => {
  await shot(page, "20-mobile-trang-chu"); await noHScroll(page, "mobile trang chủ");
  await page.getByLabel("Mở thanh bên").click(); await page.waitForTimeout(150); await shot(page, "21-mobile-sidebar"); await noHScroll(page, "mobile sidebar");
  await page.getByRole("button", { name: "Đóng thanh bên" }).click();
  // Câu gợi ý đổi ngày 15/11 (Home.tsx, chủ dự án chọn trong live mode): bấm câu đang có trên trang.
  await page.getByText("Đi xe máy không đội mũ bảo hiểm bị phạt bao nhiêu?").click();
  await page.locator(".answer").waitFor(); await settled(page); await page.waitForTimeout(200);
  await shot(page, "22-mobile-da-tra-loi"); await noHScroll(page, "mobile đã trả lời");
  await answerContract(page, "mobile light");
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
  await page.getByRole("button", { name: "Đã hiểu" }).click();
  // Lượt cuối (25) là lỗi hệ thống nên chưa có màn đã trả lời: hỏi tiếp ngay trong cuộc trò chuyện này.
  await ask(page, "kiểm tra đánh số trích dẫn"); await page.locator(".answer").waitFor(); await settled(page);
  await page.getByLabel("Chuyển chế độ giao diện").click(); await page.waitForTimeout(300);
  await answerContract(page, "mobile dark");
  await noHScroll(page, "mobile dark");
  await shot(page, "27-mobile-dark-da-tra-loi");
});

await browser.close();
console.log(results.join("\n"));
process.exit(results.some((r) => r.startsWith("FAIL")) ? 1 : 0);
