import type { ReactNode } from "react";

export function Logo({ size = 88, compact = false }: { size?: number; compact?: boolean }) {
  // Bản nhỏ: viewBox 40 thay vì 68 để đèn và thân lớn hơn; bỏ tick phụ dưới 1px.
  if (compact) {
    return (
      <svg fill="none" width={size} height={size} viewBox="0 0 40 40" aria-hidden>
        <rect fill="#3F516E" height="32" rx="5.5" stroke="#7086A1" strokeWidth="1.4" width="17" x="11.5" y="4" />
        <circle cx="20" cy="12" fill="#EF4444" r="3.5" />
        <circle cx="20" cy="20" fill="#F5B93B" r="3.5" />
        <circle cx="20" cy="28" fill="#34D399" r="3.5" />
      </svg>
    );
  }
  return (
    <svg fill="none" width={size} height={size} viewBox="0 0 68 68" aria-hidden>
      <rect fill="#2E3E58" height="48" rx="9" width="22" x="23" y="10" />
      <path d="M19 18H23M19 34H23M19 50H23M45 18H49M45 34H49M45 50H49" stroke="#556682" strokeLinecap="round" strokeWidth="2.5" />
      <circle cx="34" cy="20" fill="#EF4444" r="5" /><circle cx="34" cy="34" fill="#F5B93B" r="5" /><circle cx="34" cy="48" fill="#34D399" r="5" />
    </svg>
  );
}
