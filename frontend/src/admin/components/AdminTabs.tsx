import { Fragment, useEffect, useState, type FormEvent, type ReactNode } from "react";
import {
  deleteAccount, getKeyStatus, getTrace, listAccounts, listFeedback, listTraces, PAGE, saveKey,
  setAdmin, setRole, setLocked, setTempPassword, usageByAccount,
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
import type { AdminTab } from "./AdminShell";

const input = "h-9 px-3 rounded-xl bg-surface-2 border border-line text-[14px] text-ink outline-none focus:border-brand-400";
const btn = "h-8 px-3 rounded-lg border border-line text-ink-mute text-[13px] font-semibold disabled:opacity-50 disabled:cursor-not-allowed aria-disabled:opacity-50 aria-disabled:cursor-not-allowed";
const danger = `${btn} border-[#B42318] text-[#B42318]`;
// Không `whitespace-nowrap`: header và ô Thao tác phải được xuống hàng để bảng không ép
// container vượt khung và sinh thanh cuộn ngang (bảng Tài khoản cần ~1300px nếu bắt buộc 1 hàng).
const th = "text-left font-semibold text-ink-mute px-3 py-2";
const td = "px-3 py-2 align-top text-ink-soft";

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

function Status({ error, empty, loading }: { error: string | null; empty: boolean; loading: boolean }) {
  if (error) return <p role="alert" className="text-[#B42318]">{error}</p>;
  if (loading) return <p className="text-ink-mute">Đang tải…</p>;
  if (empty) return <p className="text-ink-mute">Chưa có dữ liệu.</p>;
  return null;
}

function Pager({ offset, setOffset, count: rows }: { offset: number; setOffset: (n: number) => void; count: number }) {
  return (
    <div className="flex items-center justify-end gap-2">
      <button type="button" className={btn} disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Trước</button>
      <button type="button" className={btn} disabled={rows < PAGE} onClick={() => setOffset(offset + PAGE)}>Sau</button>
    </div>
  );
}

/** Khung một khối biểu đồ; tiêu đề nói dữ liệu là gì, `hint` nói cách đọc. */
function Card({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-line bg-surface p-3 flex flex-col gap-2 min-w-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className="text-[13px] font-bold text-ink">{title}</h2>
        {hint && <span className="text-[12px] text-ink-mute">{hint}</span>}
      </div>
      {children}
    </section>
  );
}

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
      {error && <p role="alert" className="text-[#B42318]">{error}</p>}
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

  return (
    <div className="flex flex-col gap-3">
      {data && <AccountsOverview rows={data} />}
      {note && <p role="status" className={note.ok ? "text-brand-500" : "text-[#B42318]"}>{note.text}</p>}
      <Status error={error} empty={!!data && !data.length} loading={!data && !error} />
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full text-[13px]">
            <thead className="bg-surface-2"><tr><th className={th}>Email</th><th className={th}>Vai trò</th><th className={th}>Trạng thái</th><th className={th}>Lượt 30 ngày</th><th className={th}>Chi phí 30 ngày</th><th className={th}>Hoạt động cuối</th><th className={th}>Tạo lúc</th><th className={th}>Thao tác</th></tr></thead>
            <tbody>
              {data.map((a) => {
                const self = a.email === me;
                const accountRole = a.role || (a.is_admin ? "super_admin" : "user");
                return (
                  <Fragment key={a.id}>
                    <tr className="border-t border-line">
                      <td className={td}>{a.email}</td>
                      <td className={td}>
                        {accountRole === "super_admin"
                          ? "Super Admin"
                          : accountRole === "admin"
                          ? "Admin"
                          : "Thành viên"}
                      </td>
                      <td className={td}>{a.locked ? <span className="text-[#B42318]">Đang khoá</span> : "Hoạt động"}</td>
                      <td className={td}>{a.usage?.turns ?? 0}</td>
                      <td className={td}>{usd(a.usage?.cost_usd ?? 0)}</td>
                      <td className={td}>
                        {a.usage?.last_active_at ? when(a.usage.last_active_at) : "—"}
                        {a.usage?.last_status && (
                        <span className="text-ink-mute"> · {STATUS_META[a.usage.last_status as keyof typeof STATUS_META]?.label ?? a.usage.last_status}</span>
                      )}
                      </td>
                      <td className={td}>{when(a.created_at)}</td>
                      <td className={`${td} relative flex flex-wrap items-center gap-2`}>
                        {!isSuper ? (
                          <span className="text-ink-mute text-[13px]">Chỉ xem</span>
                        ) : self ? (
                          <button
                            type="button"
                            className={btn}
                            onClick={() => {
                              setResetId(a.id);
                              setPassword("");
                            }}
                          >
                            Đặt mật khẩu tạm
                          </button>
                        ) : (
                          <>
                            {a.is_admin ? (
                              <>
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
                                <button
                                  type="button"
                                  className={btn}
                                  onClick={() =>
                                    act(
                                      () => setAdmin(a.id, false),
                                      `Đã thu quyền admin của ${a.email}.`
                                    )
                                  }
                                >
                                  Thu quyền
                                </button>
                              </>
                            ) : (
                              <button
                                type="button"
                                className={btn}
                                onClick={() =>
                                  act(
                                    () => setAdmin(a.id, true),
                                    `Đã cấp quyền admin cho ${a.email}.`
                                  )
                                }
                              >
                                Cấp quyền
                              </button>
                            )}
                            <button
                              type="button"
                              className={btn}
                              onClick={() =>
                                act(
                                  () => setLocked(a.id, !a.locked),
                                  a.locked ? `Đã mở khoá ${a.email}.` : `Đã khoá ${a.email}.`
                                )
                              }
                            >
                              {a.locked ? "Mở khoá" : "Khoá"}
                            </button>
                            <button
                              type="button"
                              className={btn}
                              onClick={() => {
                                setResetId(a.id);
                                setPassword("");
                              }}
                            >
                              Đặt mật khẩu tạm
                            </button>
                            <button
                              type="button"
                              className={danger}
                              onClick={() => {
                                setDeleteId(a.id);
                                setPurge(false);
                              }}
                            >
                              Xoá
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                    {resetId === a.id && (
                      <tr className="border-t border-line bg-surface-2">
                        <td className={td} colSpan={8}>
                          <form onSubmit={(e) => reset(e, a)} className="flex flex-wrap items-center gap-2">
                            <input className={input} type="password" autoComplete="new-password" required minLength={8} maxLength={128}
                              placeholder="Mật khẩu tạm (ít nhất 8 ký tự)" value={password} onChange={(e) => setPassword(e.target.value)} />
                            <button type="submit" className={`${btn} bg-brand-400 text-white border-brand-400`}>Lưu</button>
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
        </div>
      )}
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

/** Chi tiết một trace: waterfall thời gian, token/chi phí từng lần gọi, JSON thô. */
function TraceDetail({ detail }: { detail: AdminTraceDetail }) {
  const steps = timingSteps(detail.detail);
  const rows = usageRows(detail.detail);
  const cost = traceCost(detail.detail);
  const prompt = rows.reduce((sum, r) => sum + r.prompt, 0);
  const completion = rows.reduce((sum, r) => sum + r.completion, 0);
  const calls = rows.reduce((sum, r) => sum + r.cost_usd, 0);
  return (
    <div className="flex flex-col gap-3">
      <h2 className="font-bold text-ink">Trace #{detail.id}</h2>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        <Kpi label="Độ trễ" value={fmtMs(detail.latency_ms)} hint={when(detail.created_at)} />
        <Kpi
          label="Chi phí"
          value={usd(detail.cost_usd)}
          tone={cost.unknown ? "text-st-warning" : undefined}
          hint={cost.unknown ? "trace ghi: chi phí chưa đủ" : `các lần gọi: ${usd(calls)}`}
        />
        <Kpi label="Token sinh" value={count(completion)} hint={`prompt ${count(prompt)}`} />
        <Kpi label="Lần gọi model" value={count(rows.length)} hint={`${count(steps.length)} bước đo thời gian`} />
      </div>
      <Card title="Thời gian từng bước" hint="phần dư hiện thành “Khác”">
        <Waterfall steps={steps} total={timingTotal(detail.detail)} label="Thời gian từng bước của lượt trả lời" />
      </Card>
      {rows.length > 0 && (
        <Card title="Token và chi phí từng lần gọi" hint="Jev chỉ báo chi phí, không có token">
          <div className="overflow-x-auto rounded-xl border border-line">
            <table className="w-full text-[13px]">
              <thead className="bg-surface-2"><tr><th className={th}>Lần gọi</th><th className={th}>Prompt</th><th className={th}>Sinh</th><th className={th}>Cache</th><th className={th}>Reasoning</th><th className={th}>Chi phí</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.label} className="border-t border-line">
                    <td className={td}>{r.label}</td>
                    <td className={td}>{count(r.prompt)}</td>
                    <td className={td}>{count(r.completion)}</td>
                    <td className={td}>{count(r.cached)}</td>
                    <td className={td}>{count(r.reasoning)}</td>
                    <td className={td}>{usd(r.cost_usd)}</td>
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

function TracesTab() {
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<AdminTraceDetail | null>(null);
  const { data, error } = useLoad<AdminTrace[]>(() => listTraces(status, offset), [status, offset]);
  const stats = useLoad<Stats>(() => fetchStats(30), []);

  const [pickError, setPickError] = useState<string | null>(null);
  const pick = (id: number) => {
    setPickError(null);
    getTrace(id).then(setDetail).catch((e) => setPickError(message(e)));
  };

  return (
    <div className="flex flex-col gap-3">
      {stats.data && <TraceHealth stats={stats.data} />}
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <label className="flex items-center gap-2 text-ink-soft font-semibold">Trạng thái
          <select className={input} value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}>
            <option value="">Tất cả</option>
            {TRACE_STATUSES.map((s) => <option key={s} value={s}>{STATUS_META[s].label}</option>)}
          </select>
        </label>
        {data && <Pager offset={offset} setOffset={setOffset} count={data.length} />}
      </div>
      <Status error={error} empty={!!data && !data.length} loading={!data && !error} />
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full text-[13px]">
            <thead className="bg-surface-2"><tr><th className={th}>Thời điểm</th><th className={th}>Trạng thái</th><th className={th}>Ý định</th><th className={th}>Chi phí</th><th className={th}>Độ trễ</th><th className={th}>Câu hỏi</th></tr></thead>
            <tbody>
              {data.map((t) => (
                <tr key={t.id} onClick={() => pick(t.id)} className={`border-t border-line cursor-pointer hover:bg-surface-2 ${detail?.id === t.id ? "bg-brand-50" : ""}`}>
                  <td className={td}>{when(t.created_at)}</td>
                  <td className={td}>{STATUS_META[t.status as keyof typeof STATUS_META]?.label ?? t.status}</td>
                  <td className={td}>{t.intent ?? "—"}</td>
                  <td className={td}>{usd(t.cost_usd)}</td>
                  <td className={td}>{t.latency_ms} ms</td>
                  <td className={`${td} max-w-[280px] truncate`}>{t.cau_hoi ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pickError && <p role="alert" className="text-[#B42318]">{pickError}</p>}
      {detail && <TraceDetail detail={detail} />}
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
      {error && <p role="alert" className="text-[#B42318]">{error}</p>}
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

function FeedbackTab() {
  const [offset, setOffset] = useState(0);
  const { data, error } = useLoad<AdminFeedback[]>(() => listFeedback(offset), [offset]);
  return (
    <div className="flex flex-col gap-3">
      <FeedbackOverview />
      {data && <Pager offset={offset} setOffset={setOffset} count={data.length} />}
      <Status error={error} empty={!!data && !data.length} loading={!data && !error} />
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full text-[13px]">
            <thead className="bg-surface-2"><tr><th className={th}>Thời điểm</th><th className={th}>Đánh giá</th><th className={th}>Loại</th><th className={th}>Trích dẫn</th><th className={th}>Lý do</th><th className={th}>Trace</th><th className={th}>Trạng thái</th><th className={th}>Câu hỏi</th><th className={th}>Ghi chú</th></tr></thead>
            <tbody>
              {data.map((f) => (
                <tr key={f.id} className="border-t border-line">
                  <td className={td}>{when(f.created_at)}</td>
                  <td className={td}>{f.rating == null ? "—" : f.rating === 1 ? "Hữu ích" : "Chưa tốt"}</td>
                  <td className={td}>{f.kind === "citation" ? "Báo lỗi trích dẫn" : "Đánh giá"}</td>
                  <td className={`${td} max-w-[220px] truncate`}>{f.address ?? f.chunk_id ?? "—"}</td>
                  <td className={td}>{f.reason ? CITATION_REASON_LABEL[f.reason] ?? f.reason : "—"}</td>
                  <td className={td}>#{f.trace_id}</td>
                  <td className={td}>{f.status}</td>
                  <td className={`${td} max-w-[240px] truncate`}>{f.cau_hoi ?? "—"}</td>
                  <td className={td}>{f.note ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function CostTab() {
  const { data, error } = useLoad<Stats>(() => fetchStats(30), []);
  const days = data?.days ?? [];
  const totals = data?.totals;
  const peak = days.reduce<DayStats | null>((best, d) => (!best || d.cost_usd > best.cost_usd ? d : best), null);
  const perTurn = totals && totals.turns ? totals.cost_usd / totals.turns : 0;
  return (
    <div className="flex flex-col gap-3">
      <p className="text-ink-mute">Theo ngày giờ Việt Nam, 30 ngày gần nhất — ngày không có lượt vẫn hiện 0.</p>
      <Status error={error} empty={false} loading={!data && !error} />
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
          <details className="rounded-xl border border-line bg-surface-2 p-3">
            <summary className="text-[13px] font-semibold text-ink cursor-pointer">Bảng 30 ngày</summary>
            <div className="mt-2 overflow-x-auto rounded-xl border border-line">
              <table className="w-full text-[13px]">
                <thead className="bg-surface-2"><tr><th className={th}>Ngày</th><th className={th}>Lượt</th><th className={th}>Chi phí (USD)</th><th className={th}>Guest</th><th className={th}>Có tài khoản</th><th className={th}>Lỗi</th></tr></thead>
                <tbody>
                  {[...days].reverse().map((d) => (
                    <tr key={d.day} className="border-t border-line">
                      <td className={td}>{day(d.day)}</td>
                      <td className={td}>{count(d.turns)}</td>
                      <td className={td}>{usd(d.cost_usd)}</td>
                      <td className={td}>{count(d.guests)}</td>
                      <td className={td}>{count(d.accounts)}</td>
                      <td className={td}>{count(d.by_status.error)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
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
      <Status error={error} empty={false} loading={!data && !error} />
      {data && (
        <div className="flex flex-col gap-2 rounded-xl border border-line p-3 bg-surface-2">
          <p className="text-ink">
            Khoá OpenRouter:{" "}
            {data.configured
              ? <span className="font-semibold">{data.masked} · version {data.version}</span>
              : <span className="font-semibold text-[#B42318]">chưa cấu hình</span>}
          </p>
          <p className="text-ink-mute">
            Nguồn: {data.source === "db" ? "cơ sở dữ liệu" : data.source === "env" ? "biến môi trường (dự phòng)" : "—"}
            {data.env_fallback ? " · có OPENROUTER_API_KEY trong môi trường" : ""}
          </p>
          <p className="text-ink-mute">
            Jev: {data.jev.enabled ? "đang bật" : "đang tắt"} — {data.jev.reason} · model {data.jev.model}
          </p>
          {data.jev.warning && <p role="alert" className="text-[#B42318]">{data.jev.warning}</p>}
          {data.updated_by && <p className="text-ink-mute">Người đặt gần nhất: {data.updated_by} · {data.updated_at ? when(data.updated_at) : "—"}</p>}
          {data.reason && <p role="alert" className="text-[#B42318]">{data.reason}</p>}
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
                <button type="submit" className={`${btn} bg-brand-400 text-white border-brand-400`}>Xác nhận lưu</button>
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
      {note && <p role="status" className={note.ok ? "text-brand-500" : "text-[#B42318]"}>{note.text}</p>}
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
