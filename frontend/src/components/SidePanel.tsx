import { X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";

/** Panel chi tiết trượt từ phải (dùng chung cho chat): mở trên một lớp mờ, đóng bằng
 * nút ✕, Esc hoặc bấm nền. Chat tự có bản riêng — không import từ admin. */
export function SidePanel({
  title,
  meta,
  wide = false,
  onClose,
  children,
}: {
  title: ReactNode;
  meta?: ReactNode;
  /** Văn bản pháp luật đọc dài: panel rộng hơn để đỡ gãy dòng. */
  wide?: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    // Tiêu điểm vào nút đóng để Tab/Esc hoạt động ngay khi panel vừa mở.
    closeRef.current?.focus();
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-40">
      <div className="absolute inset-0 bg-[#2E3E58]/30" onClick={onClose} role="presentation" />
      <aside role="dialog" aria-label={typeof title === "string" ? title : undefined} className={`absolute inset-y-0 right-0 flex w-full flex-col border-l border-line bg-surface shadow-[0_8px_40px_rgb(0_0_0/0.12)] ${wide ? "sm:w-[44rem]" : "sm:w-[34rem]"}`}>
        <header className="flex items-start justify-between gap-3 border-b border-line px-5 pb-4 pt-5">
          <div className="min-w-0">
            <h2 className="truncate text-[16px] font-bold text-ink">{title}</h2>
            {meta && <p className="mt-0.5 text-[13px] text-ink-mute">{meta}</p>}
          </div>
          <button ref={closeRef} type="button" onClick={onClose} aria-label="Đóng chi tiết"
            className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg text-ink-mute hover:bg-surface-2 hover:text-ink">
            <X className="size-4" />
          </button>
        </header>
        <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>
      </aside>
    </div>
  );
}
