import { Fragment, useEffect, useState, type FormEvent, type ReactNode } from "react";
import {
  deleteAccount, getTrace, getKeyStatus, listAccounts, listFeedback, listTraces, PAGE, saveKey,
  setAdmin, setLocked, setRole, setTempPassword, usageByAccount,
  type AdminAccount, type AdminFeedback, type AdminTrace, type AdminTraceDetail, type AdminUsage,
} from "../lib/admin";
import { ApiError } from "../lib/api";
import { count, ms as fmtMs, percent, usd } from "../lib/format";
import { fetchStats, STATUS_META, TRACE_STATUSES, type DayStats, type Stats } from "../lib/stats";
import { timingSteps, timingTotal, traceCost, usageRows } from "../lib/trace-detail";
import { BarList } from "./charts/BarList";
import { Kpi, LineChart } from "./charts/LineChart";
import { StackedBars } from "./charts/StackedBars";
import { Waterfall } from "./charts/Waterfall";
import { DetailPanel, RowMenu } from "./panel";
import { Badge, SortTh, StaticTh, TablePager, TableShell, TableState, useSort } from "./table";
import type { AdminTab } from "./AdminShell";

const input = "h-9 px-3 rounded-xl bg-surface-2 border-[1.5px] border-line-3 text-[14px] text-ink outline-none focus:border-brand-400";
const btn = "h-8 px-3 rounded-lg border-[1.5px] border-line-3 hover:border-brand-400 bg-surface shadow-[var(--shadow-xs)] text-ink-mute hover:text-ink text-[13px] font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed aria-disabled:opacity-50 aria-disabled:cursor-not-allowed";
const danger = `${btn} border-err text-err`;
// Không `whitespace-nowrap`: header và ô Thao tác phải được xuống hàng để bảng không ép
// container vượt khung và sinh thanh cuộn ngang (bảng Tài khoản cần ~1300px nếu bắt buộc 1 hàng).
const td = "px-3 py-3 align-top text-[13.5px] text-ink-body";
const tdNum = `${td} text-right tabular-nums`;

const message = (e: unknown) => (e instanceof ApiError && e.detail ? e.detail : "Không tải được dữ liệu, hãy thử lại.");
const when = (iso: string) => new Date(iso).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
// "2025-01-01" → "01/01/2025", không qua Date để khỏi lệch múi giờ (chat có bản riêng: hai app
// không import chéo).
const day = (iso: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : iso;
};
/** Nhãn trục X: "16/11" — năm đã ghi ở tiêu đề thẻ nên không lặp lại trên từng mốc. */
const dayShort = (iso: string) => day(iso).slice(0, 5);
// Trục độ trễ dùng một đơn vị duy nhất: trộn "0 ms" với "20 s" trên cùng một trục thì mắt
// phải đổi đơn vị giữa hai mốc.
const seconds = (n: number) =>
  `${(n / 1000).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} s`;

// Nhãn tiếng Việt của trạng thái nằm ở `STATUS_META` (một chỗ cho cả biểu đồ và bảng).

// Nhãn tiếng Việt của mã lý do báo lỗi trích dẫn (chat có bảng riêng vì hai app không import chéo).
const CITATION_REASON_LABEL: Record<string, string> = {
  sai_so_hieu: "Sai số hiệu văn bản",
  sai_dieu_khoan: "Sai điều, khoản",
  noi_dung_lech: "Nội dung không khớp nguyên văn",
  het_hieu_luc: "Văn bản đã hết hiệu lực",
};

function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let live = true;
    setData(null);
    setError(null);
    load().then((d) => live && setData(d)).catch((e) => live && setError(message(e)));
    return () => { live = false; };
    // `deps` là danh sách phụ thuộc của từng tab; `load` luôn đọc đúng các giá trị đó.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, reload: () => setTick((t) => t + 1) };
}

/** Khung một khối biểu đồ; tiêu đề nói dữ liệu là gì, `hint` nói cách đọc. */
function Card({ title, hint, action, children }: { title: string; hint?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-xl border-[1.5px] border-line bg-surface shadow-[var(--shadow-sm)] p-3 flex flex-col gap-2 min-w-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <div className="flex min-w-0 items-baseline gap-2">
          <h2 className="shrink-0 text-[13px] font-bold text-ink">{title}</h2>
          {hint && <span className="min-w-0 truncate text-[12px] text-ink-mute">{hint}</span>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

/** Chip trạng thái trace/bảng (nhãn + màu nằm ở STATUS_META, một chỗ cho cả hai). */
const TraceBadge = ({ status }: { status: string }) => {
  const meta = STATUS_META[status as keyof typeof STATUS_META];
  return meta
    ? <Badge dot={meta.bar} tone="bg-surface-2 border border-line text-ink-soft">{meta.label}</Badge>
    : <Badge dot="bg-line-2" tone="bg-surface-2 border border-line text-ink-soft">{status}</Badge>;
};

/** Cột trạng thái theo ngày, dùng chung cho tab Trace/Tài khoản. */
const statusColumns = (days: DayStats[]) =>
  days.map((d) => ({
    label: dayShort(d.day),
    segments: TRACE_STATUSES.map((s) => ({ fill: STATUS_META[s].fill, value: d.by_status[s] })),
  }));

const statusLegend = TRACE_STATUSES.map((s) => ({ label: STATUS_META[s].label, fill: STATUS_META[s].fill }));

type Row = AdminAccount & { usage: AdminUsage | null };

/** Đầu tab Tài khoản: quy mô, lượt guest vs tài khoản, và ai dùng nhiều nhất. */
function AccountsOverview({ rows }: { rows: Row[] }) {
  const { data, error } = useLoad<Stats>(() => fetchStats(30), []);
  const admins = rows.filter((r) => r.is_admin).length;
  const locked = rows.filter((r) => r.locked).length;
  const top = rows
    .filter((r) => (r.usage?.turns ?? 0) > 0)
    .sort((a, b) => (b.usage?.turns ?? 0) - (a.usage?.turns ?? 0))
    .slice(0, 6)
    .map((r) => ({ label: r.email, value: r.usage?.turns ?? 0, bar: "bg-brand-400" }));
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        <Kpi label="Tài khoản" value={count(rows.length)} hint={`${count(admins)} có quyền quản trị`} />
        <Kpi label="Đang khoá" value={count(locked)} tone={locked ? "text-st-error" : undefined} hint="không đăng nhập được" />
        <Kpi
          label="Lượt có tài khoản"
          value={data ? percent(data.totals.accounts, data.totals.turns) : "—"}
          hint="30 ngày, còn lại là guest"
        />
        <Kpi label="Tài khoản có lượt" value={count(top.length)} hint="trong 6 tài khoản dùng nhiều nhất" />
      </div>
      {error && <p role="alert" className="text-err">{error}</p>}
      {data && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
          <Card title="Lượt hỏi theo nguồn" hint="guest = chưa đăng nhập">
            <StackedBars
              columns={data.days.map((d) => ({
                label: dayShort(d.day),
                segments: [
                  { fill: "fill-brand-400", value: d.accounts },
                  { fill: "fill-st-refusal", value: d.guests },
                ],
              }))}
              legend={[
                { label: "Tài khoản", fill: "fill-brand-400" },
                { label: "Guest", fill: "fill-st-refusal" },
              ]}
              label="Số lượt hỏi theo ngày, chia tài khoản và guest"
            />
          </Card>
          <Card title="Tài khoản dùng nhiều nhất" hint="30 ngày">
            <BarList items={top} label="Xếp hạng tài khoản theo số lượt trong 30 ngày" format={count} />
          </Card>
        </div>
      )}
    </div>
  );
}

function AccountsTab({ me, role = "admin" }: { me: string; role?: "user" | "admin" | "super_admin" }) {
  const { data, error, reload } = useLoad<Row[]>(async () => {
    const [accounts, usage] = await Promise.all([listAccounts(), usageByAccount()]);
    const byId = new Map(usage.map((u) => [u.account_id, u]));
    return accounts.map((a) => ({ ...a, usage: byId.get(a.id) ?? null }));
  }, []);
  const myAccount = data?.find((a) => a.email === me);
  const isSuper = myAccount ? myAccount.role === "super_admin" : role === "super_admin";
  const [query, setQuery] = useState("");
  const [resetId, setResetId] = useState<number | null>(null);
  const [deleteId, setDeleteId] = useState<number | null>(null);
  const [purge, setPurge] = useState(false);
  const [password, setPassword] = useState("");
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    try {
      await fn();
      setNote({ ok: true, text: ok });
      reload();
    } catch (e) {
      setNote({ ok: false, text: message(e) });
    }
  };
  const reset = async (e: FormEvent, a: AdminAccount) => {
    e.preventDefault();
    await act(() => setTempPassword(a.id, password), `Đã đặt mật khẩu tạm cho ${a.email}.`);
    setResetId(null);
    setPassword("");
  };
  const remove = (a: AdminAccount) => {
    const withPurge = purge;
    setDeleteId(null);
    setPurge(false);
    act(
      () => deleteAccount(a.id, withPurge),
      withPurge ? `Đã xoá ${a.email} và câu hỏi thô của tài khoản này.` : `Đã xoá ${a.email}.`,
    );
  };

  const all = data ?? [];
  // `listAccounts` trả toàn bộ danh sách nên tìm kiếm phía client là trung thực.
  const rows = all.filter((a) => a.email.toLowerCase().includes(query.trim().toLowerCase()));
  const { sorted, sort, onSort } = useSort(rows, {
    email: (r) => r.email,
    turns: (r) => r.usage?.turns ?? null,
    cost: (r) => r.usage?.cost_usd ?? null,
    created: (r) => r.created_at,
  });

  return (
    <div className="flex flex-col gap-3">
      {all.length > 0 && <AccountsOverview rows={all} />}
      {note && <p role="status" className={note.ok ? "text-ok" : "text-err"}>{note.text}</p>}
      <TableShell
        toolbar={
          <div className="flex flex-wrap items-center justify-between gap-2">
            <input
              className={`${input} w-64`}
              type="search"
              placeholder="Tìm email…"
              aria-label="Tìm email"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <p className="text-[13px] tabular-nums text-ink-mute">{count(all.length)} tài khoản</p>
          </div>
        }
      >
        <table className="w-full text-[13px]">
          <thead className="bg-surface-2"><tr>
            <SortTh label="Tài khoản" sortKey="email" sort={sort} onSort={onSort} />
            <StaticTh label="Vai trò" />
            <StaticTh label="Trạng thái" />
            <SortTh label="Lượt 30 ngày" sortKey="turns" sort={sort} onSort={onSort} align="right" />
            <SortTh label="Chi phí 30 ngày" sortKey="cost" sort={sort} onSort={onSort} align="right" />
            <StaticTh label="Hoạt động cuối" />
            <StaticTh label="Tạo lúc" hide="hidden xl:table-cell" />
            <StaticTh label="Thao tác" />
          </tr></thead>
          <tbody>
            <TableState colSpan={8} error={error} empty={!!data && !rows.length}
              loading={!data && !error} onRetry={reload}
              emptyText={query ? `Không có tài khoản nào khớp “${query.trim()}”.` : "Chưa có tài khoản nào."} />
            {sorted.map((a) => {
              const self = a.email === me;
              const accountRole = a.role || (a.is_admin ? "super_admin" : "user");
              return (
                <Fragment key={a.id}>
                  <tr className="border-t border-line hover:bg-surface-2 transition-colors">
                    <td className={td}><span className="block max-w-[220px] truncate" title={a.email}>{a.email}</span></td>
                    <td className={`${td} whitespace-nowrap`}>
                      {accountRole === "super_admin" ? "Super Admin" : accountRole === "admin" ? "Admin" : "Thành viên"}
                    </td>
                    <td className={td}>
                      {a.locked
                        ? <Badge dot="bg-st-error" tone="bg-err-bg text-err">Đang khoá</Badge>
                        : <Badge dot="bg-st-answer" tone="bg-surface-2 border border-line text-ink-soft">Hoạt động</Badge>}
                    </td>
                    <td className={`${tdNum} ${(a.usage?.turns ?? 0) === 0 ? "text-ink-mute" : "font-medium text-ink"}`}>{a.usage?.turns ?? 0}</td>
                    <td className={`${tdNum} ${(a.usage?.cost_usd ?? 0) === 0 ? "text-ink-mute" : "font-medium text-ink"}`}>{usd(a.usage?.cost_usd ?? 0)}</td>
                    <td className={`${td} whitespace-nowrap`}>
                      {a.usage?.last_active_at ? when(a.usage.last_active_at) : "—"}
                      {a.usage?.last_status && (
                        <span className="text-ink-mute"> · {STATUS_META[a.usage.last_status as keyof typeof STATUS_META]?.label ?? a.usage.last_status}</span>
                      )}
                    </td>
                    <td className={`${td} hidden xl:table-cell whitespace-nowrap`}>{when(a.created_at)}</td>
                    <td className={`${td} relative`}>
                      {!isSuper ? (
                        <span className="text-ink-mute text-[13px]">Chỉ xem</span>
                      ) : self ? (
                        <button type="button" className={btn}
                          onClick={() => { setResetId(a.id); setPassword(""); }}>
                          Đặt mật khẩu tạm
                        </button>
                      ) : (
                        <div className="flex flex-nowrap items-center gap-2">
                          {accountRole !== "user" && (
                            <select
                              aria-label="Vai"
                              className="h-8 px-2 rounded-lg border border-line bg-surface-2 text-ink text-[13px] font-semibold outline-none focus:border-brand-400"
                              value={accountRole}
                              onChange={(e) => {
                                const nextRole = e.target.value as "admin" | "super_admin";
                                act(
                                  () => setRole(a.id, nextRole),
                                  `Đã đổi vai trò của ${a.email} thành ${nextRole === "super_admin" ? "Super Admin" : "Admin"}.`
                                );
                              }}
                            >
                              <option value="admin">Admin</option>
                              <option value="super_admin">Super Admin</option>
                            </select>
                          )}
                          <RowMenu label={`Thao tác với ${a.email}`} items={[
                          {
                            label: a.locked ? "Mở khoá" : "Khoá",
                            onClick: () => act(() => setLocked(a.id, !a.locked), a.locked ? `Đã mở khoá ${a.email}.` : `Đã khoá ${a.email}.`),
                          },
                          {
                            label: "Đặt mật khẩu tạm",
                            onClick: () => { setResetId(a.id); setPassword(""); },
                          },
                          accountRole === "user"
                            ? { label: "Cấp quyền admin", onClick: () => act(() => setAdmin(a.id, true), `Đã cấp quyền admin cho ${a.email}.`) }
                            : { label: "Thu quyền (về Thành viên)", onClick: () => act(() => setAdmin(a.id, false), `Đã thu quyền admin của ${a.email}.`) },
                          {
                            label: "Xoá tài khoản…",
                            danger: true,
                            onClick: () => { setDeleteId(a.id); setPurge(false); },
                          },
                        ]} />
                        </div>
                      )}
                    </td>
                  </tr>
                  {resetId === a.id && (
                    <tr className="border-t border-line bg-surface-2">
                      <td className={td} colSpan={8}>
                        <form onSubmit={(e) => reset(e, a)} className="flex flex-wrap items-center gap-2">
                          <input className={input} type="password" autoComplete="new-password" required minLength={8} maxLength={128}
                            placeholder="Mật khẩu tạm (ít nhất 8 ký tự)" value={password} onChange={(e) => setPassword(e.target.value)} />
                          <button type="submit" className={`${btn} bg-brand-700 text-white border-brand-700`}>Lưu</button>
                          <button type="button" className={btn} onClick={() => setResetId(null)}>Huỷ</button>
                        </form>
                      </td>
                    </tr>
                  )}
                  {deleteId === a.id && (
                    <tr className="border-t border-line bg-surface-2">
                      <td className={td} colSpan={8}>
                        <div className="flex flex-wrap items-center gap-3">
                          <p className="text-ink">
                            Xoá vĩnh viễn <span className="font-semibold">{a.email}</span>? Hội thoại và tin nhắn mất hết;
                            trace vẫn giữ nhưng không còn gắn với tài khoản.
                          </p>
                          <label className="flex items-center gap-2 text-ink-soft">
                            <input type="checkbox" checked={purge} onChange={(e) => setPurge(e.target.checked)} />
                            Xoá cả câu hỏi thô trong trace
                          </label>
                          <button type="button" className={danger} onClick={() => remove(a)}>Xoá tài khoản</button>
                          <button type="button" className={btn} onClick={() => setDeleteId(null)}>Huỷ</button>
                        </div>
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </TableShell>
    </div>
  );
}

/** Sức khoẻ trace 30 ngày: tỉ lệ trả lời, lỗi, độ trễ đuôi, cột trạng thái theo ngày. */
function TraceHealth({ stats }: { stats: Stats }) {
  const totals = stats.totals;
  const answered = totals.by_status.answer + totals.by_status.answer_warning;
  const all = Object.values(totals.by_status).reduce((a, b) => a + b, 0);
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
        <Kpi label="Tỉ lệ trả lời" value={percent(answered, all)} hint={`${count(answered)}/${count(all)} lượt · 30 ngày`} />
        <Kpi label="Từ chối" value={percent(totals.by_status.refusal, all)} hint={`${count(totals.by_status.refusal)} lượt`} />
        <Kpi
          label="Lỗi"
          value={count(totals.by_status.error)}
          tone={totals.by_status.error ? "text-st-error" : undefined}
          hint="lượt không trả lời được"
        />
        <Kpi label="Độ trễ p50" value={fmtMs(totals.latency_p50_ms)} hint={`p95 ${fmtMs(totals.latency_p95_ms)}`} />
        <Kpi
          label="Chi phí chưa đủ"
          value={count(totals.cost_unknown)}
          tone={totals.cost_unknown ? "text-st-warning" : undefined}
          hint={`${count(totals.degraded)} lượt degraded`}
        />
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
        <Card title="Trạng thái theo ngày" hint="cột = lượt, tính cả guest">
          <StackedBars
            columns={statusColumns(stats.days)}
            legend={statusLegend}
            label="Số lượt theo ngày, chia theo trạng thái trả lời"
          />
        </Card>
        <Card title="Độ trễ p50 / p95" hint="bỏ lượt lỗi và lượt vượt ngân sách">
          <LineChart
            series={[
              { key: "p50", label: "p50", stroke: "text-brand-400", values: stats.days.map((d) => d.latency_p50_ms), connect: true },
              { key: "p95", label: "p95", stroke: "text-st-warning", values: stats.days.map((d) => d.latency_p95_ms), connect: true },
            ]}
            labels={stats.days.map((d) => dayShort(d.day))}
            format={seconds}
            label="Độ trễ trung vị và bách phân vị 95 theo ngày"
          />
        </Card>
      </div>
    </div>
  );
}

/** Chi tiết một trace: waterfall thời gian, token/chi phí từng lần gọi, JSON thô.
 * Không lặp lại cột của dòng bảng: thời điểm nằm ở meta của panel, trạng thái ở meta, */
function TraceDetail({ detail }: { detail: AdminTraceDetail }) {
  const steps = timingSteps(detail.detail);
  const rows = usageRows(detail.detail);
  const cost = traceCost(detail.detail);
  const prompt = rows.reduce((sum, r) => sum + r.prompt, 0);
  const completion = rows.reduce((sum, r) => sum + r.completion, 0);
  const calls = rows.reduce((sum, r) => sum + r.cost_usd, 0);
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
        <Kpi label="Độ trễ" value={fmtMs(detail.latency_ms)} />
        <Kpi
          label="Chi phí"
          value={usd(detail.cost_usd)}
          tone={cost.unknown ? "text-st-warning" : undefined}
          hint={cost.unknown ? "trace ghi: chi phí chưa đủ" : `các lần gọi: ${usd(calls)}`}
        />
        <Kpi label="Token sinh" value={count(completion)} hint={`prompt ${count(prompt)}`} />
      </div>
      <Card title="Thời gian từng bước" hint={`${count(rows.length)} lần gọi model · phần dư hiện thành “Khác”`}>
        <Waterfall steps={steps} total={timingTotal(detail.detail)} label="Thời gian từng bước của lượt trả lời" />
      </Card>
      {rows.length > 0 && (
        <Card title="Token và chi phí từng lần gọi" hint="Jev chỉ báo chi phí, không có token">
          <div className="overflow-x-auto rounded-xl border border-line-2">
            <table className="w-full text-[13px]">
              <thead className="bg-surface-2 border-b border-line-2"><tr><th className="text-left text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Lần gọi</th><th className="text-right text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Prompt</th><th className="text-right text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Sinh</th><th className="text-right text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Cache</th><th className="text-right text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Reasoning</th><th className="text-right text-xs font-semibold uppercase tracking-[0.03em] text-ink-soft px-3 py-2.5">Chi phí</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.label} className="border-t border-line hover:bg-surface-2 transition-colors">
                    <td className={td}>{r.label}</td>
                    <td className={`${tdNum} ${r.prompt === 0 ? "text-ink-mute" : ""}`}>{count(r.prompt)}</td>
                    <td className={`${tdNum} ${r.completion === 0 ? "text-ink-mute" : ""}`}>{count(r.completion)}</td>
                    <td className={`${tdNum} ${r.cached === 0 ? "text-ink-mute" : ""}`}>{count(r.cached)}</td>
                    <td className={`${tdNum} ${r.reasoning === 0 ? "text-ink-mute" : ""}`}>{count(r.reasoning)}</td>
                    <td className={`${tdNum} font-semibold text-ink`}>{usd(r.cost_usd)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
      <details className="rounded-xl border border-line bg-surface-2 p-3">
        <summary className="text-[13px] font-semibold text-ink cursor-pointer">JSON thô của trace</summary>
        <pre className="mt-2 max-h-[420px] overflow-auto text-[13px] text-ink-soft whitespace-pre-wrap break-all">
          {JSON.stringify(detail.detail, null, 2)}
        </pre>
      </details>
    </div>
  );
}

/** Tab lọc trạng thái dạng hàng tab gạch chân (thay select); hành vi cũ giữ nguyên. */
function StatusTabs({ status, onStatus }: { status: string; onStatus: (s: string) => void }) {
  const tabs: { value: string; label: string }[] = [
    { value: "", label: "Tất cả" },
    ...TRACE_STATUSES.map((s) => ({ value: s, label: STATUS_META[s].label })),
  ];
  return (
    <div role="tablist" aria-label="Lọc theo trạng thái" className="flex min-w-full items-center gap-2 border-b border-line-2 px-1">
      {tabs.map((t) => {
        const on = t.value === status;
        return (
          <button key={t.value || "all"} type="button" role="tab" aria-selected={on}
            onClick={() => onStatus(t.value)}
            className={`relative box-content flex h-10 items-center whitespace-nowrap rounded-t-xl px-2 pb-px text-[13px] font-medium after:absolute after:inset-x-2 after:bottom-0 after:h-0.5 after:rounded-full ${on ? "text-ink after:bg-ink" : "text-ink-mute after:bg-transparent hover:text-ink"}`}>
            {t.label}
          </button>
        );
      })}
    </div>
  );
}

function TracesTab() {
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<AdminTraceDetail | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const { data, error, reload } = useLoad<AdminTrace[]>(() => listTraces(status, offset), [status, offset]);
  const stats = useLoad<Stats>(() => fetchStats(30), []);

  const { sorted, sort, onSort } = useSort(data ?? [], {
    created: (r) => r.created_at,
    cost: (r) => r.cost_usd,
    latency: (r) => r.latency_ms,
  });

  const open = (id: number) => {
    setDetail(null);
    setDetailError(null);
    setDetailLoading(true);
    getTrace(id)
      .then(setDetail)
      .catch((e) => setDetailError(message(e)))
      .finally(() => setDetailLoading(false));
  };
  const closePanel = () => { setDetail(null); setDetailError(null); };

  return (
    <div className="flex flex-col gap-3">
      {stats.data && <TraceHealth stats={stats.data} />}
      <TableShell
        toolbar={<StatusTabs status={status} onStatus={(s) => { setStatus(s); setOffset(0); setDetail(null); }} />}
        pager={<TablePager offset={offset} setOffset={setOffset} rows={data?.length ?? 0} pageSize={PAGE} />}
      >
        <table className="w-full text-[13px]">
          <thead className="bg-surface-2 border-b border-line-2"><tr>
            <SortTh label="Thời điểm" sortKey="created" sort={sort} onSort={onSort} />
            <StaticTh label="Trạng thái" />
            <StaticTh label="Ý định" hide="hidden lg:table-cell" />
            <SortTh label="Chi phí" sortKey="cost" sort={sort} onSort={onSort} align="right" />
            <SortTh label="Độ trễ" sortKey="latency" sort={sort} onSort={onSort} align="right" />
            <StaticTh label="Câu hỏi" />
          </tr></thead>
          <tbody>
            <TableState colSpan={6} error={error} empty={!!data && !data.length} loading={!data && !error} onRetry={reload}
              emptyText={status ? "Không có trace nào ở trạng thái này." : "Chưa có trace nào."} />
            {sorted.map((t) => (
              <tr key={t.id} onClick={() => open(t.id)}
                className={`border-t border-line cursor-pointer hover:bg-surface-2 transition-colors ${detail?.id === t.id ? "bg-brand-50" : ""}`}>
                <td className={`${td} whitespace-nowrap`}>{when(t.created_at)}</td>
                <td className={td}><TraceBadge status={t.status} /></td>
                <td className={`${td} hidden lg:table-cell`}>{t.intent ?? "—"}</td>
                <td className={tdNum}>{usd(t.cost_usd)}</td>
                <td className={tdNum}>{fmtMs(t.latency_ms)}</td>
                <td className={`${td} max-w-[280px]`}><span className="block truncate" title={t.cau_hoi ?? ""}>{t.cau_hoi ?? "—"}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableShell>
      {detailLoading && <DetailPanel title="Trace" onClose={closePanel}><p className="text-[13px] text-ink-mute">Đang tải chi tiết…</p></DetailPanel>}
      {detailError && (
        <DetailPanel title="Trace" onClose={closePanel}>
          <p role="alert" className="text-[13px] font-semibold text-err">{detailError}</p>
        </DetailPanel>
      )}
      {detail && (
        <DetailPanel title={`Trace #${detail.id}`} meta={`${STATUS_META[detail.status as keyof typeof STATUS_META]?.label ?? detail.status} · ${when(detail.created_at)}`} onClose={closePanel}>
          <TraceDetail detail={detail} />
        </DetailPanel>
      )}
    </div>
  );
}

/** Đầu tab Feedback: tỉ lệ hữu ích và đánh giá theo ngày (dữ liệu thật có thể chỉ 1 dòng). */
function FeedbackOverview() {
  const { data, error } = useLoad<Stats>(() => fetchStats(30), []);
  const up = data?.totals.feedback_up ?? 0;
  const down = data?.totals.feedback_down ?? 0;
  const rated = data?.days.filter((d) => d.feedback_up + d.feedback_down > 0).length ?? 0;
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
        <Kpi
          label="Tỉ lệ hữu ích"
          value={percent(up, up + down)}
          tone={up + down === 0 ? undefined : down > up ? "text-st-error" : "text-st-answer"}
          hint={`${count(up)} hữu ích / ${count(down)} chưa tốt · 30 ngày`}
        />
        <Kpi label="Số đánh giá" value={count(up + down)} hint="chưa tính lượt không đánh giá" />
        <Kpi label="Ngày có đánh giá" value={count(rated)} hint="trong 30 ngày" />
      </div>
      {error && <p role="alert" className="text-err">{error}</p>}
      {data && (
        <Card title="Đánh giá theo ngày" hint={up + down === 0 ? "chưa có đánh giá trong 30 ngày" : "xanh = hữu ích, đỏ = chưa tốt"}>
          <StackedBars
            columns={data.days.map((d) => ({
              label: dayShort(d.day),
              segments: [
                { fill: "fill-st-answer", value: d.feedback_up },
                { fill: "fill-st-error", value: d.feedback_down },
              ],
            }))}
            legend={[
              { label: "Hữu ích", fill: "fill-st-answer" },
              { label: "Chưa tốt", fill: "fill-st-error" },
            ]}
            label="Số đánh giá theo ngày, chia hữu ích và chưa tốt"
            height={140}
            format={(n) => n.toLocaleString("vi-VN")}
          />
        </Card>
      )}
    </div>
  );
}

/** Panel chi tiết một feedback: chỉ phần dòng bảng không có (ghi chú, trích dẫn đầy đủ,
 * câu hỏi gốc); "Mở trace" nạp panel trace cùng chỗ. */
function FeedbackPanel({ f, onClose }: { f: AdminFeedback; onClose: () => void }) {
  const [trace, setTrace] = useState<AdminTraceDetail | null>(null);
  const [traceError, setTraceError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const openTrace = () => {
    setLoading(true);
    setTraceError(null);
    getTrace(f.trace_id)
      .then(setTrace)
      .catch((e) => setTraceError(message(e)))
      .finally(() => setLoading(false));
  };
  const rating = f.rating == null ? null : f.rating === 1;
  return (
    <DetailPanel
      title={`Feedback #${f.id}`}
      meta={`${f.kind === "citation" ? "Báo lỗi trích dẫn" : "Đánh giá"} · ${when(f.created_at)}`}
      onClose={onClose}
      footer={
        <button type="button" className="h-9 px-3.5 rounded-xl bg-ink text-paper text-[13px] font-semibold" onClick={openTrace} disabled={loading}>
          {loading ? "Đang tải trace…" : `Mở trace #${f.trace_id}`}
        </button>
      }
    >
      <div className="flex flex-col gap-3">
        {rating != null && (
          <Badge dot={rating ? "bg-st-answer" : "bg-st-error"} tone={rating ? "bg-surface-2 border border-line text-ink-soft" : "bg-err-bg text-err"}>
            {rating ? "Hữu ích" : "Chưa tốt"}
          </Badge>
        )}
        {f.kind === "citation" && f.reason && (
          <div className="flex items-start gap-2.5 rounded-xl border border-warn-line bg-warn-bg p-3.5">
            <p className="text-[13px] leading-relaxed text-warn-text">
              <span className="font-semibold text-warn-title">{CITATION_REASON_LABEL[f.reason] ?? f.reason}.</span>
              {" "}Trích dẫn không khớp điều khoản gốc — cần đối chiếu văn bản trước khi trả lời lại.
            </p>
          </div>
        )}
        <dl className="grid grid-cols-[6.5rem_minmax(0,1fr)] gap-x-4 gap-y-2 text-[13px]">
          <dt className="text-ink-mute">Trích dẫn</dt>
          <dd className="min-w-0 break-words text-ink-soft">{f.address ?? f.chunk_id ?? "—"}</dd>
          <dt className="text-ink-mute">Trace</dt>
          <dd className="text-ink-soft"><span className="font-mono text-[12px]">#{f.trace_id}</span></dd>
          <dt className="text-ink-mute">Ghi chú</dt>
          <dd className="min-w-0 break-words text-ink-soft">{f.note ?? "—"}</dd>
          <dt className="text-ink-mute">Trạng thái</dt>
          <dd className="text-ink-soft">{f.status}</dd>
        </dl>
        {f.cau_hoi && (
          <section className="rounded-xl border border-line bg-surface p-3">
            <h3 className="text-[13px] font-bold text-ink">Câu hỏi gốc</h3>
            <p className="mt-1.5 text-[13px] leading-relaxed text-ink-soft">“{f.cau_hoi}”</p>
          </section>
        )}
        {traceError && <p role="alert" className="text-[13px] font-semibold text-err">{traceError}</p>}
        {trace && (
          <div className="flex flex-col gap-3 border-t border-line pt-3">
            <TraceDetail detail={trace} />
          </div>
        )}
      </div>
    </DetailPanel>
  );
}

function FeedbackTab() {
  const [offset, setOffset] = useState(0);
  const [openId, setOpenId] = useState<number | null>(null);
  const { data, error, reload } = useLoad<AdminFeedback[]>(() => listFeedback(offset), [offset]);
  const { sorted, sort, onSort } = useSort(data ?? [], { created: (r) => r.created_at });
  const open = sorted.find((f) => f.id === openId) ?? null;
  return (
    <div className="flex flex-col gap-3">
      <FeedbackOverview />
      <TableShell
        pager={<TablePager offset={offset} setOffset={setOffset} rows={data?.length ?? 0} pageSize={PAGE} />}
      >
        <table className="w-full text-[13px]">
          <thead className="bg-surface-2 border-b border-line-2"><tr>
            <SortTh label="Thời điểm" sortKey="created" sort={sort} onSort={onSort} />
            <StaticTh label="Loại" />
            <StaticTh label="Đánh giá" />
            <StaticTh label="Lý do" />
            <StaticTh label="Trạng thái" />
            <StaticTh label="Câu hỏi" />
          </tr></thead>
          <tbody>
            <TableState colSpan={6} error={error} empty={!!data && !data.length} loading={!data && !error} onRetry={reload}
              emptyText="Chưa có feedback nào." />
            {sorted.map((f) => (
              <tr key={f.id} onClick={() => setOpenId(f.id)}
                className={`border-t border-line cursor-pointer hover:bg-surface-2 transition-colors ${openId === f.id ? "bg-brand-50" : ""}`}>
                <td className={`${td} whitespace-nowrap`}>{when(f.created_at)}</td>
                <td className={td}>{f.kind === "citation" ? "Báo lỗi trích dẫn" : "Đánh giá"}</td>
                <td className={td}>
                  {f.rating == null ? "—"
                    : f.rating === 1
                    ? <Badge dot="bg-st-answer" tone="bg-surface-2 border border-line text-ink-soft">Hữu ích</Badge>
                    : <Badge dot="bg-st-error" tone="bg-err-bg text-err">Chưa tốt</Badge>}
                </td>
                <td className={`${td} max-w-[170px]`}>
                  <span className="block truncate" title={f.reason ? CITATION_REASON_LABEL[f.reason] ?? f.reason : ""}>
                    {f.reason ? <span className="font-medium text-warn-title">{CITATION_REASON_LABEL[f.reason] ?? f.reason}</span> : "—"}
                  </span>
                </td>
                <td className={td}><Badge dot="bg-line-2" tone="bg-surface-2 border border-line text-ink-soft">{f.status}</Badge></td>
                <td className={`${td} max-w-[240px]`}><span className="block truncate" title={f.cau_hoi ?? ""}>{f.cau_hoi ?? "—"}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableShell>
      {open && <FeedbackPanel f={open} onClose={() => setOpenId(null)} />}
    </div>
  );
}

function CostTab() {
  const { data, error, reload } = useLoad<Stats>(() => fetchStats(30), []);
  const days = data?.days ?? [];
  const totals = data?.totals;
  const peak = days.reduce<DayStats | null>((best, d) => (!best || d.cost_usd > best.cost_usd ? d : best), null);
  const perTurn = totals && totals.turns ? totals.cost_usd / totals.turns : 0;
  const { sorted, sort, onSort } = useSort([...days].reverse(), {
    day: (r) => r.day,
    turns: (r) => r.turns,
    cost: (r) => r.cost_usd,
    guests: (r) => r.guests,
    accounts: (r) => r.accounts,
    error: (r) => r.by_status.error,
  });
  return (
    <div className="flex flex-col gap-3">
      <p className="text-ink-mute">Theo ngày giờ Việt Nam, 30 ngày gần nhất — ngày không có lượt vẫn hiện 0.</p>
      {error && !data && <StatusBlock error={error} onRetry={reload} />}
      {data && totals && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
            <Kpi label="Tổng chi phí" value={usd(totals.cost_usd)} hint="30 ngày" />
            <Kpi label="Số lượt" value={count(totals.turns)} hint={`${count(totals.accounts)} lượt có tài khoản`} />
            <Kpi label="Chi phí / lượt" value={usd(perTurn)} hint="trung bình cả kỳ" />
            <Kpi label="Ngày đắt nhất" value={peak ? usd(peak.cost_usd) : usd(0)} hint={peak ? day(peak.day) : undefined} />
            <Kpi
              label="Chi phí chưa đủ"
              value={count(totals.cost_unknown)}
              tone={totals.cost_unknown ? "text-st-warning" : undefined}
              hint={`${count(totals.tokens.prompt)} token prompt`}
            />
          </div>
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
            <Card title="Chi phí theo ngày" hint={`tổng ${usd(totals.cost_usd)}`}>
              <LineChart
                series={[{ key: "cost", label: "USD", stroke: "text-brand-400", values: days.map((d) => d.cost_usd), area: true }]}
                labels={days.map((d) => dayShort(d.day))}
                format={(n) => `$${n.toFixed(3)}`}
                label="Chi phí theo ngày trong 30 ngày"
              />
            </Card>
            <Card title="Lượt hỏi theo ngày" hint={`tổng ${count(totals.turns)} lượt`}>
              <LineChart
                series={[{ key: "turns", label: "Lượt", stroke: "text-st-xa-giao", values: days.map((d) => d.turns), area: true }]}
                labels={days.map((d) => dayShort(d.day))}
                format={count}
                label="Số lượt hỏi theo ngày trong 30 ngày"
              />
            </Card>
          </div>
          <Card title="Bảng 30 ngày" hint="30 dòng, sắp xếp được theo từng cột">
            <div className="overflow-x-auto rounded-xl border border-line-2">
              <table className="w-full text-[13px]">
                <thead className="bg-surface-2 border-b border-line-2"><tr>
                  <SortTh label="Ngày" sortKey="day" sort={sort} onSort={onSort} />
                  <SortTh label="Lượt" sortKey="turns" sort={sort} onSort={onSort} align="right" />
                  <SortTh label="Chi phí (USD)" sortKey="cost" sort={sort} onSort={onSort} align="right" />
                  <SortTh label="Guest" sortKey="guests" sort={sort} onSort={onSort} align="right" hide="hidden sm:table-cell" />
                  <SortTh label="Có tài khoản" sortKey="accounts" sort={sort} onSort={onSort} align="right" hide="hidden sm:table-cell" />
                  <SortTh label="Lỗi" sortKey="error" sort={sort} onSort={onSort} align="right" />
                </tr></thead>
                <tbody>
                  {sorted.map((d) => (
                    <tr key={d.day} className="border-t border-line hover:bg-surface-2 transition-colors">
                      <td className={td}>{day(d.day)}</td>
                      <td className={`${tdNum} ${d.turns === 0 ? "text-ink-mute" : "font-medium text-ink"}`}>{count(d.turns)}</td>
                      <td className={`${tdNum} ${d.cost_usd === 0 ? "text-ink-mute" : ""}`}>{usd(d.cost_usd)}</td>
                      <td className={`${tdNum} hidden sm:table-cell ${d.guests === 0 ? "text-ink-mute" : ""}`}>{count(d.guests)}</td>
                      <td className={`${tdNum} hidden sm:table-cell ${d.accounts === 0 ? "text-ink-mute" : ""}`}>{count(d.accounts)}</td>
                      <td className={`${tdNum} ${d.by_status.error ? "text-err font-semibold" : "text-ink-mute"}`}>{count(d.by_status.error)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

/** Thông báo lỗi cả tab (không nằm trong bảng). */
function StatusBlock({ error, onRetry }: { error: string; onRetry: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-center gap-2 rounded-xl border border-line bg-surface p-6 text-center">
      <p className="text-[13px] font-semibold text-err">{error}</p>
      <button type="button" onClick={onRetry} className={btn}>Thử lại</button>
    </div>
  );
}

function SettingsTab({ role = "admin" }: { role?: "user" | "admin" | "super_admin" }) {
  const isSuper = role === "super_admin";
  const { data, error, reload } = useLoad(getKeyStatus, []);
  const [key, setKey] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const saved = await saveKey(key);
      setNote({ ok: true, text: `Đã lưu khoá ${saved.masked} (version ${saved.version}). Lượt chat kế tiếp dùng khoá mới.` });
      setKey("");
      reload();
    } catch (err) {
      setNote({ ok: false, text: message(err) });
    } finally {
      setConfirming(false);
    }
  };

  return (
    <div className="flex flex-col gap-3">
      {error && !data && <StatusBlock error={error} onRetry={reload} />}
      {data && (
        <div className="flex flex-col gap-2 rounded-xl border border-line-2 p-3 bg-surface-2">
          <p className="text-ink">
            Khoá OpenRouter:{" "}
            {data.configured
              ? <span className="font-semibold">{data.masked} · version {data.version}</span>
              : <span className="font-semibold text-err">chưa cấu hình</span>}
          </p>
          <p className="text-ink-mute">
            Nguồn: {data.source === "db" ? "cơ sở dữ liệu" : data.source === "env" ? "biến môi trường (dự phòng)" : "—"}
            {data.env_fallback ? " · có OPENROUTER_API_KEY trong môi trường" : ""}
          </p>
          <p className="text-ink-mute">
            Jev: {data.jev.enabled ? "đang bật" : "đang tắt"} — {data.jev.reason} · model {data.jev.model}
          </p>
          {data.jev.warning && <p role="alert" className="text-err">{data.jev.warning}</p>}
          {data.updated_by && <p className="text-ink-mute">Người đặt gần nhất: {data.updated_by} · {data.updated_at ? when(data.updated_at) : "—"}</p>}
          {data.reason && <p role="alert" className="text-err">{data.reason}</p>}
        </div>
      )}
      {isSuper ? (
        <>
          <p className="text-ink-mute">
            Khoá lưu mã hoá trong PostgreSQL; giao diện chỉ hiển thị bản che. Dán khoá mới để thay thế, áp dụng ngay không cần restart.
          </p>
          <form onSubmit={submit} className="flex flex-wrap items-center gap-2">
            <input className={`${input} flex-1 min-w-[280px]`} type="password" autoComplete="off" spellCheck={false}
              placeholder={data?.configured ? "Dán khoá mới để thay thế" : "sk-or-v1-…"} value={key}
              onChange={(e) => { setKey(e.target.value); setConfirming(false); }} />
            {confirming ? (
              <>
                <button type="submit" className={`${btn} bg-brand-700 text-white border-brand-700`}>Xác nhận lưu</button>
                <button type="button" className={btn} onClick={() => setConfirming(false)}>Huỷ</button>
              </>
            ) : (
              <button type="button" className={btn} disabled={key.trim().length < 20}
                title={key.trim().length < 20 ? "Khoá phải dài ít nhất 20 ký tự" : undefined}
                onClick={() => { setNote(null); setConfirming(true); }}>Lưu</button>
            )}
          </form>
        </>
      ) : (
        <p className="text-ink-mute">
          Chỉ super_admin mới có quyền thay đổi khoá OpenRouter.
        </p>
      )}
      {note && <p role="status" className={note.ok ? "text-ok" : "text-err"}>{note.text}</p>}
    </div>
  );
}

/** Nội dung của tab đang chọn; `me` là email của admin đang đăng nhập, `role` là vai quản trị. */
export function AdminTabs({
  tab,
  me,
  role = "admin",
}: {
  tab: AdminTab;
  me: string;
  role?: "user" | "admin" | "super_admin";
}) {
  if (tab === "accounts") return <AccountsTab me={me} role={role} />;
  if (tab === "traces") return <TracesTab />;
  if (tab === "feedback") return <FeedbackTab />;
  if (tab === "cost") return <CostTab />;
  return <SettingsTab role={role} />;
}
