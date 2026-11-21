// Danh sách thanh ngang cho xếp hạng (top tài khoản, phân bố trạng thái): đọc nhanh hơn bảng
// khi câu hỏi là "ai/cái nào nhiều nhất", không cần cột số.
export function BarList({
  items,
  label,
  format = (n) => String(n),
}: {
  items: { label: string; value: number; bar: string }[];
  label: string;
  format?: (n: number) => string;
}) {
  const max = Math.max(0, ...items.map((i) => i.value));
  if (!items.length) return <p className="text-ink-mute">Chưa có dữ liệu.</p>;
  return (
    <ul className="flex flex-col gap-1.5 m-0 p-0 list-none" aria-label={label}>
      {items.map((item) => (
        <li key={item.label} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1">
          <span className="text-[13px] text-ink-soft truncate">{item.label}</span>
          <span className="text-[13px] font-semibold text-ink tabular-nums">{format(item.value)}</span>
          <span className="col-span-2 h-1.5 rounded-full bg-surface-2 overflow-hidden" aria-hidden="true">
            <span
              className={`block h-full rounded-full ${item.bar}`}
              style={{ width: `${max > 0 ? Math.max(2, (item.value / max) * 100) : 0}%` }}
            />
          </span>
        </li>
      ))}
    </ul>
  );
}
