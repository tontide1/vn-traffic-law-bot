// Dấu sản phẩm: chép từ `src/components/ui.tsx` vì chat và quản trị không import chéo
// trong mã nguồn (spec P9). Đổi logo thì phải sửa cả hai bản. Đây là bản compact 40-viewBox
// cho kích thước nhỏ; bản lớn ở chat (Home) vẫn dùng 68-viewBox.
export function Brand({ size = 28 }: { size?: number }) {
  return (
    <svg fill="none" width={size} height={size} viewBox="0 0 40 40" aria-hidden>
      <rect fill="#3F516E" height="32" rx="5.5" stroke="#7086A1" strokeWidth="1.4" width="17" x="11.5" y="4" />
      <circle cx="20" cy="12" fill="#EF4444" r="3.5" />
      <circle cx="20" cy="20" fill="#F5B93B" r="3.5" />
      <circle cx="20" cy="28" fill="#34D399" r="3.5" />
    </svg>
  );
}
