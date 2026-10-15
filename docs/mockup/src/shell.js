// Khung dùng chung cho mọi màn mockup (gốc: Trang chủ v6 blue pastel).
// Mỗi trang chỉ viết phần <main>; sidebar + Tailwind config + icon do file này lo.
// <body data-active="vuot-den-do" data-sidebar="off" data-account="email"> — data-sidebar="off" để bỏ sidebar (mobile);
// data-account để hiện trạng thái đã đăng nhập.

tailwind.config = {
  theme: {
    extend: {
      fontFamily: { sans: ['"Be Vietnam Pro"', 'sans-serif'] },
      // Màu = token CSS (shell.css :root / [data-theme="dark"]) để dark mode chỉ cần đổi biến.
      colors: {
        brand: { 50: 'var(--brand-50)', 100: 'var(--brand-100)', 200: 'var(--brand-200)', 400: 'var(--brand-400)', 500: 'var(--brand-500)', 600: 'var(--brand-600)' },
        ink: { DEFAULT: 'var(--ink)', soft: 'var(--ink-soft)', mute: 'var(--ink-mute)', faint: 'var(--ink-faint)', ghost: 'var(--ink-ghost)' },
        line: { DEFAULT: 'var(--line)', 2: 'var(--line-2)', 3: 'var(--line-3)' },
        paper: 'var(--paper)',
      },
    },
  },
};

const HISTORY = [
  ['Hôm nay', [['vuot-den-do', 'Vượt đèn đỏ xe máy']]],
  ['Hôm qua', [['qua-toc-do', 'Mức phạt quá tốc độ'], ['gplx', 'GPLX bị trừ điểm'], ['nong-do-con', 'Nồng độ cồn khi lái xe']]],
  ['7 ngày trước', [['mu-bao-hiem', 'Không đội mũ bảo hiểm'], ['dung-do', 'Dừng đỗ xe sai quy định'], ['gia-xang', 'Giá xăng hôm nay']]],
];

function sidebar(active, account) {
  const groups = HISTORY.map(([label, items]) => `
    <div class="flex flex-col gap-1">
      <span class="text-[12.5px] font-semibold text-ink-faint px-2">${label}</span>
      ${items.map(([id, title]) => id === active
        ? `<a class="flex items-center gap-2.5 px-2.5 py-2 rounded-xl bg-brand-50 border border-brand-200 text-ink font-semibold">
             <i data-lucide="message-square" class="w-4 h-4 text-brand-400 shrink-0"></i><span class="truncate">${title}</span></a>`
        : `<a class="flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-ink-mute">
             <i data-lucide="message-square" class="w-4 h-4 text-[#A5B4C4] shrink-0"></i><span class="truncate">${title}</span></a>`).join('')}
    </div>`).join('');

  return `
  <aside class="w-[280px] shrink-0 h-screen bg-white border-r border-line flex flex-col z-20">
    <div class="p-4 flex flex-col gap-3 flex-1 min-h-0">
      <div class="flex items-center justify-between py-1">
        <div class="flex items-center gap-2.5">
          <div class="w-9 h-9 rounded-xl bg-ink flex items-center justify-center">${LOGO_SMALL}</div>
          <span class="font-bold text-[15px] text-ink tracking-tight leading-tight">Trợ lý luật<br/>giao thông</span>
        </div>
        <button class="text-ink-faint p-1.5 rounded-md" title="Đóng thanh bên"><i data-lucide="panel-left-close" class="w-4 h-4"></i></button>
      </div>
      <button class="w-full h-10 px-4 rounded-xl bg-brand-400 text-white font-semibold text-[14px] flex items-center gap-2">
        <i data-lucide="plus" class="w-4 h-4 stroke-[2.5]"></i><span>Cuộc trò chuyện mới</span>
      </button>
      <div class="relative flex items-center" title="(Sắp có)">
        <i data-lucide="search" class="w-4 h-4 text-[#A5B4C4] absolute left-3"></i>
        <div class="w-full h-9 pl-9 pr-2 rounded-xl bg-[#F5F9FD] border border-line text-[13px] text-ink-ghost flex items-center justify-between">
          <span class="truncate">Tìm trong cuộc trò chuyện…</span>
          <span class="flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[10.5px] font-semibold bg-line text-[#94A6B8] whitespace-nowrap">Ctrl K <span class="text-[8px] uppercase tracking-wide bg-line-2 rounded px-1">Sắp có</span></span>
        </div>
      </div>
      <div class="mt-2 flex-1 overflow-hidden pr-1 flex flex-col gap-4 text-[13.5px]">${groups}</div>
    </div>
    <div class="p-3 border-t border-line flex flex-col gap-1.5">
      <button class="w-full flex items-center justify-between p-2.5 rounded-xl bg-[#F5F9FD] border border-line text-left">
        <div class="flex items-center gap-2.5">
          <div class="w-8 h-8 rounded-full bg-line text-ink-faint flex items-center justify-center">${account ? `<span class="text-[13px] font-bold text-ink">${account[0].toUpperCase()}</span>` : '<i data-lucide="user" class="w-4 h-4"></i>'}</div>
          <div class="flex flex-col min-w-0"><span class="text-[13px] font-bold text-ink leading-tight truncate">${account || 'Khách'}</span>
          <span class="text-[11px] text-ink-faint leading-tight">${account ? 'Tài khoản' : 'Đăng nhập để lưu lịch sử'}</span></div>
        </div>
        <i data-lucide="chevron-right" class="w-4 h-4 text-[#A5B4C4]"></i>
      </button>
      <button class="w-full flex items-center justify-between px-2.5 py-2 rounded-xl text-ink-mute text-[13px] font-semibold">
        <div class="flex items-center gap-2.5"><i data-lucide="settings" class="w-4 h-4 text-ink-faint"></i><span>Cài đặt</span></div>
        <i data-lucide="chevron-right" class="w-4 h-4 text-[#A5B4C4]"></i>
      </button>
    </div>
  </aside>`;
}

const LOGO_SMALL = `<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none">
  <rect x="6" y="2" width="12" height="20" rx="3" fill="#2E3E58" stroke="#44546E" stroke-width="1.5"/>
  <circle cx="12" cy="6.5" r="2" fill="#EF4444"/><circle cx="12" cy="12" r="2" fill="#F5B93B"/><circle cx="12" cy="17.5" r="2" fill="#34D399"/>
  <path d="M4 6.5h1.6M4 12h1.6M4 17.5h1.6M18.4 6.5H20M18.4 12H20M18.4 17.5H20" stroke="#64748B" stroke-width="1.5" stroke-linecap="round"/></svg>`;

// Thanh trên của màn hội thoại: tiêu đề bên trái, lối tắt bên phải (giữ đúng v6).
function topbar(title) {
  const btn = (icon, label) => `<a class="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-line-2 bg-white/90 text-[12.5px] font-semibold text-ink-mute">
    <i data-lucide="${icon}" class="w-4 h-4 text-ink-faint"></i><span>${label}</span></a>`;
  return `<header class="h-14 px-6 flex items-center justify-between gap-2 shrink-0 z-10">
    <div class="flex items-center gap-2 min-w-0">${title ? `<span class="text-[14px] font-semibold text-ink truncate">${title}</span>
      <i data-lucide="chevron-down" class="w-4 h-4 text-ink-faint"></i>` : ''}</div>
    <div class="flex items-center gap-2">${btn('book-open', 'Văn bản pháp luật')}${btn('help-circle', 'Hướng dẫn')}
      <button class="w-9 h-9 rounded-xl border border-line-2 bg-white/90 text-ink-faint flex items-center justify-center" title="Chuyển chế độ giao diện"><i data-lucide="${document.documentElement.dataset.theme === 'dark' ? 'moon' : 'sun'}" class="w-4 h-4"></i></button>
    </div></header>`;
}

// Ô nhập. mode: '' | 'streaming' (nút "Dừng tạo") | 'locked' (hết ngân sách: khoá cả ô). note=false → bỏ dòng miễn trừ.
function composer({ mode = '', placeholder = 'Hỏi tiếp về luật giao thông…', note = true } = {}) {
  const streaming = mode === 'streaming', locked = mode === 'locked';
  const soon = (icon, label) => `<button disabled title="(Sắp có)" class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-line bg-[#F5F9FD] text-[12px] font-medium text-[#A5B4C4] whitespace-nowrap cursor-not-allowed">
    <i data-lucide="${icon}" class="w-3.5 h-3.5"></i><span>${label}</span>
    <span class="text-[8.5px] font-bold uppercase tracking-wide text-[#94A6B8] bg-line px-1.5 py-px rounded-md">Sắp có</span></button>`;
  const send = streaming
    ? `<button class="h-10 pl-3 pr-4 rounded-lg bg-ink text-white text-[13px] font-semibold flex items-center gap-2"><span class="w-3 h-3 rounded-[3px] bg-white"></span>Dừng tạo</button>`
    : locked
    ? `<button disabled aria-label="Gửi câu hỏi" class="w-10 h-10 rounded-full bg-line-2 text-ink-ghost flex items-center justify-center cursor-not-allowed"><i data-lucide="arrow-up" class="w-5 h-5 stroke-[2.5]"></i></button>`
    : `<button aria-label="Gửi câu hỏi" class="w-10 h-10 rounded-full bg-brand-400 text-white flex items-center justify-center"><i data-lucide="arrow-up" class="w-5 h-5 stroke-[2.5]"></i></button>`;
  return `<div class="w-full ${locked ? 'bg-[#F5F9FD]' : 'bg-white'} rounded-xl border border-line-3 p-4">
      <div class="text-[14.5px] font-medium text-ink-ghost">${placeholder}</div>
      <div class="flex items-center justify-between pt-4">
        <div class="flex items-center gap-2">${soon('paperclip', 'Đính kèm ảnh/biên bản')}${soon('search', 'Tra cứu văn bản')}</div>${send}
      </div></div>${note ? `
    <p class="mt-2.5 flex items-center justify-center gap-1.5 text-[11.5px] text-ink-faint">
      <i data-lucide="info" class="w-3.5 h-3.5 text-ink-ghost"></i>Thông tin chỉ mang tính tham khảo và không thay thế tư vấn pháp lý.</p>` : ''}`;
}

// Mặc định không render sidebar khi data-sidebar="off".
document.addEventListener('DOMContentLoaded', () => {
  const b = document.body;
  if (b.dataset.sidebar !== 'off') b.insertAdjacentHTML('afterbegin', sidebar(b.dataset.active, b.dataset.account));
  document.querySelectorAll('[data-topbar]').forEach(el => { el.outerHTML = topbar(el.dataset.topbar); });
  document.querySelectorAll('[data-composer]').forEach(el => {
    el.outerHTML = composer({ mode: el.dataset.composer, placeholder: el.dataset.placeholder, note: el.dataset.note !== 'off' });
  });
  lucide.createIcons();
});
