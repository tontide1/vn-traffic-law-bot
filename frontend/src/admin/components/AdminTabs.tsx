import { Fragment, useEffect, useState, type FormEvent } from "react";
import {
  dailyCost, deleteAccount, getKeyStatus, getTrace, listAccounts, listFeedback, listTraces, PAGE, saveKey,
  setAdmin, setRole, setLocked, setTempPassword, usageByAccount,
  type AdminAccount, type AdminFeedback, type AdminTrace, type AdminTraceDetail, type AdminUsage, type DailyCost,
} from "../lib/admin";
import { ApiError } from "../lib/api";
import type { AdminTab } from "./AdminShell";

const input = "h-9 px-3 rounded-xl bg-surface-2 border border-line text-[13.5px] text-ink outline-none focus:border-brand-400";
const btn = "h-8 px-3 rounded-lg border border-line text-ink-mute text-[12.5px] font-semibold disabled:opacity-50 disabled:cursor-not-allowed aria-disabled:opacity-50 aria-disabled:cursor-not-allowed";
const danger = `${btn} border-[#B42318] text-[#B42318]`;

// Nút tự-thao-tác của admin đang đăng nhập: `title` chỉ là tooltip chuột, không phải accessible
// description, nên lý do phải gắn bằng aria-describedby tới text ẩn (sr-only).
// Dùng aria-disabled (không phải `disabled`) để nút vẫn nhận focus — screen reader đọc được lý do
// ở cả browse mode lẫn focus mode; handler tự chặn hành động.
const SELF_WHY = {
  role: "Không thể tự thu quyền admin của mình",
  lock: "Không thể khoá tài khoản đang đăng nhập",
  delete: "Không thể xoá tài khoản đang đăng nhập",
} as const;
const th = "text-left font-semibold text-ink-faint px-3 py-2 whitespace-nowrap";
const td = "px-3 py-2 align-top text-ink-soft";

const message = (e: unknown) => (e instanceof ApiError && e.detail ? e.detail : "Không tải được dữ liệu, hãy thử lại.");
const when = (iso: string) => new Date(iso).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
const usd = (n: number) => `$${n.toFixed(4)}`;
// "2025-01-01" → "01/01/2025", không qua Date để khỏi lệch múi giờ (chat có bản riêng: hai app
// không import chéo).
const day = (iso: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : iso;
};

const STATUSES = ["answer", "answer_warning", "refusal", "xa_giao", "error", "budget"];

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
  if (loading) return <p className="text-ink-faint">Đang tải…</p>;
  if (empty) return <p className="text-ink-faint">Chưa có dữ liệu.</p>;
  return null;
}

function Pager({ offset, setOffset, count }: { offset: number; setOffset: (n: number) => void; count: number }) {
  return (
    <div className="flex items-center justify-end gap-2">
      <button type="button" className={btn} disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Trước</button>
      <button type="button" className={btn} disabled={count < PAGE} onClick={() => setOffset(offset + PAGE)}>Sau</button>
    </div>
  );
}

type Row = AdminAccount & { usage: AdminUsage | null };

function AccountsTab({ me, role = "super_admin" }: { me: string; role?: "user" | "admin" | "super_admin" }) {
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
                        {a.usage?.last_status && <span className="text-ink-faint"> · {a.usage.last_status}</span>}
                      </td>
                      <td className={td}>{when(a.created_at)}</td>
                      <td className={`${td} relative flex items-center gap-2 whitespace-nowrap`}>
                        {!isSuper ? (
                          <span className="text-ink-faint text-[12.5px]">Chỉ xem</span>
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
                                  className="h-8 px-2 rounded-lg border border-line bg-surface-2 text-ink text-[12.5px] font-semibold outline-none focus:border-brand-400"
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

function TracesTab() {
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<AdminTraceDetail | null>(null);
  const { data, error } = useLoad<AdminTrace[]>(() => listTraces(status, offset), [status, offset]);

  const [pickError, setPickError] = useState<string | null>(null);
  const pick = (id: number) => {
    setPickError(null);
    getTrace(id).then(setDetail).catch((e) => setPickError(message(e)));
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <label className="flex items-center gap-2 text-ink-soft font-semibold">Trạng thái
          <select className={input} value={status} onChange={(e) => { setStatus(e.target.value); setOffset(0); }}>
            <option value="">Tất cả</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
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
                  <td className={td}>{t.status}</td>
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
      {detail && (
        <div className="flex flex-col gap-2">
          <h2 className="font-bold text-ink">Trace #{detail.id}</h2>
          <pre className="max-h-[420px] overflow-auto p-3 rounded-xl bg-surface-2 border border-line text-[12px] text-ink-soft whitespace-pre-wrap break-all">
            {JSON.stringify(detail.detail, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

function FeedbackTab() {
  const [offset, setOffset] = useState(0);
  const { data, error } = useLoad<AdminFeedback[]>(() => listFeedback(offset), [offset]);
  return (
    <div className="flex flex-col gap-3">
      {data && <Pager offset={offset} setOffset={setOffset} count={data.length} />}
      <Status error={error} empty={!!data && !data.length} loading={!data && !error} />
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full text-[13px]">
            <thead className="bg-surface-2"><tr><th className={th}>Thời điểm</th><th className={th}>Đánh giá</th><th className={th}>Trace</th><th className={th}>Trạng thái</th><th className={th}>Câu hỏi</th><th className={th}>Ghi chú</th></tr></thead>
            <tbody>
              {data.map((f) => (
                <tr key={f.id} className="border-t border-line">
                  <td className={td}>{when(f.created_at)}</td>
                  <td className={td}>{f.rating === 1 ? "Hữu ích" : "Chưa tốt"}</td>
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
  const { data, error } = useLoad<DailyCost[]>(dailyCost, []);
  return (
    <div className="flex flex-col gap-3">
      <p className="text-ink-faint">Theo ngày giờ Việt Nam, 30 ngày gần nhất có lượt hỏi.</p>
      <Status error={error} empty={!!data && !data.length} loading={!data && !error} />
      {data && data.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-line">
          <table className="w-full text-[13px]">
            <thead className="bg-surface-2"><tr><th className={th}>Ngày</th><th className={th}>Số lượt</th><th className={th}>Chi phí (USD)</th></tr></thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.day} className="border-t border-line">
                  <td className={td}>{day(d.day)}</td>
                  <td className={td}>{d.turns}</td>
                  <td className={td}>{usd(d.cost_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function SettingsTab({ role = "super_admin" }: { role?: "user" | "admin" | "super_admin" }) {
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
          <p className="text-ink-faint">
            Nguồn: {data.source === "db" ? "cơ sở dữ liệu" : data.source === "env" ? "biến môi trường (dự phòng)" : "—"}
            {data.env_fallback ? " · có OPENROUTER_API_KEY trong môi trường" : ""}
          </p>
          <p className="text-ink-faint">
            Jev: {data.jev.enabled ? "đang bật" : "đang tắt"} — {data.jev.reason} · model {data.jev.model}
          </p>
          {data.jev.warning && <p role="alert" className="text-[#B42318]">{data.jev.warning}</p>}
          {data.updated_by && <p className="text-ink-faint">Người đặt gần nhất: {data.updated_by} · {data.updated_at ? when(data.updated_at) : "—"}</p>}
          {data.reason && <p role="alert" className="text-[#B42318]">{data.reason}</p>}
        </div>
      )}
      {isSuper ? (
        <>
          <p className="text-ink-faint">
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
        <p className="text-ink-faint">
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
  role = "super_admin",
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
