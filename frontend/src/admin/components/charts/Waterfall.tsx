// Waterfall thời gian từng bước của một lượt trả lời: câu hỏi "chậm ở đâu" trả lời được
// bằng mắt. Thanh tính theo `total`, phần dư (thời gian ngoài các bước được đo) hiện riêng
// chứ không giãn tỉ lệ cho khớp.
import { ms as fmtMs } from "../../lib/format";
import type { TimingStep } from "../../lib/trace-detail";

export function Waterfall({
  steps,
  total,
  label,
}: {
  steps: TimingStep[];
  total: number | null;
  label: string;
}) {
  const measured = steps.reduce((sum, step) => sum + step.ms, 0);
  const denominator = Math.max(total ?? 0, measured, 1);
  const rest = Math.max(0, (total ?? measured) - measured);
  const rows = [
    ...steps.map((step) => ({ label: step.label, ms: step.ms, fill: "bg-brand-400" })),
    ...(rest > 1 ? [{ label: "Khác (ngoài bước đo)", ms: rest, fill: "bg-ink-ghost" }] : []),
  ];
  if (!rows.length) return <p className="text-ink-mute">Trace này không ghi thời gian từng bước.</p>;
  return (
    <div className="flex flex-col gap-1" role="group" aria-label={label}>
      {rows.map((row) => (
        <div key={row.label} className="grid grid-cols-[130px_minmax(0,1fr)_64px] items-center gap-2">
          <span className="text-[12px] text-ink-mute truncate" title={row.label}>{row.label}</span>
          <span className="h-2 rounded-full bg-surface-2 overflow-hidden" aria-hidden="true">
            <span
              className={`block h-full rounded-full ${row.fill}`}
              style={{ width: `${Math.max(1, (row.ms / denominator) * 100)}%` }}
            />
          </span>
          <span className="text-[12px] font-semibold text-ink-soft text-right tabular-nums">{fmtMs(Math.round(row.ms))}</span>
        </div>
      ))}
      {total !== null && (
        <p className="text-[12px] text-ink-mute">Tổng lượt: {fmtMs(total)} · các bước đo được: {fmtMs(Math.round(measured))}</p>
      )}
    </div>
  );
}
