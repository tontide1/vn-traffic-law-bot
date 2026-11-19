// Dấu sản phẩm: chép từ `src/components/ui.tsx` vì chat và quản trị không import chéo
// trong mã nguồn (spec P9). Đổi logo thì phải sửa cả hai bản.
export function Brand({ size = 20 }: { size?: number }) {
  return (
    <svg fill="none" width={size} height={size} viewBox="0 0 68 68" aria-hidden>
      <rect fill="#2E3E58" height="48" rx="9" width="22" x="23" y="10" />
      <path d="M19 18H23M19 34H23M19 50H23M45 18H49M45 34H49M45 50H49" stroke="#556682" strokeLinecap="round" strokeWidth="2.5" />
      <circle cx="34" cy="20" fill="#EF4444" r="5" /><circle cx="34" cy="34" fill="#F5B93B" r="5" /><circle cx="34" cy="48" fill="#34D399" r="5" />
    </svg>
  );
}
