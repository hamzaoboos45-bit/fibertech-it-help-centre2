"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  adminLogin, getAdminDashboard, getAdminTickets, updateTicketAdmin,
  deleteAdminTicket, getAdminUsers, createAdminUser, updateAdminUser,
  deleteAdminUser, getNodeAdminStats // تم استيراد دالة الـ Node هنا
} from "../../lib/api";

import {
  Activity, BarChart3, CheckCircle2, Clock3, LayoutDashboard, LogOut,
  Plus, RefreshCw, Search, ShieldCheck, Shield, Ticket, Trash2,
  Users, X, Eye, Pencil, UserCheck, UserX, Server, Wifi, AlertTriangle // تم إضافة AlertTriangle
} from "lucide-react";

const STATUS_FLOW = {
  OPEN: ["OPEN", "REVIEWING"],
  REVIEWING: ["REVIEWING", "IN_PROGRESS"],
  IN_PROGRESS: ["IN_PROGRESS", "RESOLVED"],
  RESOLVED: ["RESOLVED", "CLOSED"],
  CLOSED: ["CLOSED"],
};
const STATUS_LABELS = {
  OPEN: "Open",
  REVIEWING: "Reviewing",
  IN_PROGRESS: "In Progress",
  RESOLVED: "Resolved",
  CLOSED: "Closed",
};
const ROLE_LABELS = { admin: "Administrator", analyst: "Analyst", support: "Support" };

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString();
}
function initials(value = "") {
  return value.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase() || "U";
}
function StatusBadge({ status }) {
  const styles = {
    OPEN: "border-sky-400/20 bg-sky-400/10 text-sky-300",
    REVIEWING: "border-amber-400/20 bg-amber-400/10 text-amber-300",
    IN_PROGRESS: "border-violet-400/20 bg-violet-400/10 text-violet-300",
    RESOLVED: "border-emerald-400/20 bg-emerald-400/10 text-emerald-300",
    CLOSED: "border-slate-400/20 bg-slate-400/10 text-slate-300",
  };
  return <span className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-semibold ${styles[status] || styles.OPEN}`}>{STATUS_LABELS[status] || status}</span>;
}
function MetricCard({ label, value, hint, icon: Icon, tone = "blue" }) {
  const tones = {
    blue: "bg-blue-500/10 text-blue-300 ring-blue-400/20",
    green: "bg-emerald-500/10 text-emerald-300 ring-emerald-400/20",
    amber: "bg-amber-500/10 text-amber-300 ring-amber-400/20",
    violet: "bg-violet-500/10 text-violet-300 ring-violet-400/20",
    red: "bg-rose-500/10 text-rose-300 ring-rose-400/20",
  };
  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#111b2e] p-5 shadow-[0_12px_35px_rgba(0,0,0,.14)]">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-slate-400">{label}</p>
          <p className="mt-3 text-3xl font-bold tracking-tight text-white">{value ?? "—"}</p>
          <p className="mt-2 text-xs text-slate-500">{hint}</p>
        </div>
        <span className={`rounded-xl p-3 ring-1 ${tones[tone]}`}><Icon size={21}/></span>
      </div>
    </div>
  );
}
function Modal({ title, onClose, children, wide = false }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className={`max-h-[90vh] w-full ${wide ? "max-w-3xl" : "max-w-xl"} overflow-y-auto rounded-2xl border border-white/10 bg-[#111b2e] shadow-2xl`}>
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-[#111b2e] px-5 py-4">
          <h2 className="text-lg font-semibold text-white">{title}</h2>
          <button onClick={onClose} className="rounded-lg p-2 text-slate-400 hover:bg-white/5 hover:text-white" aria-label="Close"><X size={19}/></button>
        </header>
        <div className="p-5">{children}</div>
      </section>
    </div>
  );
}
const fieldClass = "w-full rounded-xl border border-slate-700 bg-[#0b1425] px-3.5 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-blue-400 focus:ring-2 focus:ring-blue-400/10";
const buttonPrimary = "inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50";
const buttonSecondary = "inline-flex items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 py-2.5 text-sm font-medium text-slate-300 transition hover:bg-white/[0.08] hover:text-white disabled:opacity-50";

export default function AdminPage() {
  const [token, setToken] = useState("");
  const [role, setRole] = useState("admin");
  const [profileEmail, setProfileEmail] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginLoading, setLoginLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [dashboard, setDashboard] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [userFilter, setUserFilter] = useState("ALL");
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [userModal, setUserModal] = useState(null);
  const [userForm, setUserForm] = useState({ name: "", email: "", password: "", role: "analyst" });
  const [nodeStats, setNodeStats] = useState(null);

  useEffect(() => {
    const savedToken = window.sessionStorage.getItem("fibertech_admin_token");
    const savedRole = window.sessionStorage.getItem("fibertech_admin_role");
    const savedEmail = window.sessionStorage.getItem("fibertech_admin_email");
    
    if (savedToken) setToken(savedToken);
    if (savedRole) setRole(savedRole);
    if (savedEmail) setProfileEmail(savedEmail);
  }, []);

  useEffect(() => {
    if (activeTab === "node_service") {
        getNodeAdminStats().then(setNodeStats).catch(console.error);
    }
  }, [activeTab]);

  const refreshAll = useCallback(async (authToken = token, authRole = role) => {
    if (!authToken) return;
    setLoading(true);
    setError("");
    try {
      const [overview, ticketRows] = await Promise.all([
        getAdminDashboard(authToken),
        getAdminTickets(authToken),
      ]);
      setDashboard(overview);
      setTickets(Array.isArray(ticketRows) ? ticketRows : []);
      if (authRole === "admin") {
        try {
          const userRows = await getAdminUsers(authToken);
          setUsers(Array.isArray(userRows) ? userRows : []);
        } catch (userError) {
          setUsers([]);
          if (activeTab === "users") throw userError;
        }
      }
    } catch (err) {
      setError(err.message || "Unable to load admin data");
      if (/unauthorized/i.test(err.message || "")) {
        window.sessionStorage.removeItem("fibertech_admin_token");
        setToken("");
      }
    } finally {
      setLoading(false);
    }
  }, [token, role, activeTab]);

  useEffect(() => {
    if (token) refreshAll(token, role);
  }, [token, role, refreshAll]);

  async function handleLogin(event) {
    event.preventDefault();
    setLoginLoading(true);
    setError("");
    try {
      const result = await adminLogin(email.trim(), password);
      window.sessionStorage.setItem("fibertech_admin_token", result.token);
      window.sessionStorage.setItem("fibertech_admin_role", result.role || "admin");
      window.sessionStorage.setItem("fibertech_admin_email", result.email || email.trim());
      setRole(result.role || "admin");
      setProfileEmail(result.email || email.trim());
      setToken(result.token);
      setPassword("");
    } catch (err) {
      setError(err.message || "Sign in failed");
    } finally {
      setLoginLoading(false);
    }
  }

  function signOut() {
    window.sessionStorage.removeItem("fibertech_admin_token");
    window.sessionStorage.removeItem("fibertech_admin_role");
    window.sessionStorage.removeItem("fibertech_admin_email");
    setToken("");
    setDashboard(null);
    setTickets([]);
    setUsers([]);
  }

  async function changeTicketStatus(ticket, nextStatus) {
    setError(""); setNotice("");
    try {
      await updateTicketAdmin(token, ticket.id, { status: nextStatus });
      setTickets((rows) => rows.map((row) => row.id === ticket.id ? { ...row, status: nextStatus } : row));
      setSelectedTicket((row) => row?.id === ticket.id ? { ...row, status: nextStatus } : row);
      await refreshAll(token, role);
      setSelectedTicket((current) => current?.id === ticket.id ? { ...current, status: nextStatus } : current);
      setNotice(`Ticket ${ticket.ticket_id} updated.`);
    } catch (err) { setError(err.message); }
  }

  async function removeTicket(ticket) {
    if (!window.confirm(`Delete ticket ${ticket.ticket_id}? This action cannot be undone.`)) return;
    try {
      await deleteAdminTicket(token, ticket.id);
      setSelectedTicket(null);
      await refreshAll(token, role);
      setNotice("Ticket deleted successfully.");
    } catch (err) { setError(err.message); }
  }

  function openCreateUser() {
    setUserForm({ name: "", email: "", password: "", role: "analyst" });
    setUserModal({ mode: "create" });
  }

  function openEditUser(user) {
    setUserForm({ name: user.name, email: user.email, password: "", role: user.role, status: user.status });
    setUserModal({ mode: "edit", user });
  }

  async function saveUser(event) {
    event.preventDefault();
    setError(""); setNotice("");
    try {
      if (userModal.mode === "create") {
        await createAdminUser(token, userForm);
        setNotice("User created successfully.");
      } else {
        const payload = { name: userForm.name, email: userForm.email, role: userForm.role, status: userForm.status };
        if (userForm.password) payload.password = userForm.password;
        await updateAdminUser(token, userModal.user.id, payload);
        setNotice("User updated successfully.");
      }
      setUserModal(null);
      await refreshAll(token, role);
    } catch (err) { setError(err.message); }
  }

  async function toggleUserStatus(user) {
    const next = user.status === "active" ? "inactive" : "active";
    try {
      await updateAdminUser(token, user.id, { status: next });
      await refreshAll(token, role);
      setNotice(`${user.name} is now ${next}.`);
    } catch (err) { setError(err.message); }
  }

  async function removeUser(user) {
    if (!window.confirm(`Delete ${user.name} (${user.email})?`)) return;
    try {
      await deleteAdminUser(token, user.id);
      await refreshAll(token, role);
      setNotice("User deleted successfully.");
    } catch (err) { setError(err.message); }
  }

  const filteredTickets = useMemo(() => tickets.filter((ticket) => {
    const query = search.toLowerCase();
    const matchesQuery = !query || [ticket.ticket_id, ticket.name, ticket.email, ticket.subject].some((value) => String(value || "").toLowerCase().includes(query));
    return matchesQuery && (statusFilter === "ALL" || ticket.status === statusFilter);
  }), [tickets, search, statusFilter]);

  const filteredUsers = useMemo(() => users.filter((user) => {
    const query = search.toLowerCase();
    const matchesQuery = !query || [user.name, user.email, user.role].some((value) => String(value || "").toLowerCase().includes(query));
    return matchesQuery && (userFilter === "ALL" || user.status === userFilter);
  }), [users, search, userFilter]);

  if (!token) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#070d19] px-4 py-10 text-slate-100">
        <div className="w-full max-w-md">
          <div className="mb-7 flex items-center gap-3">
            <div className="rounded-2xl bg-blue-500/15 p-3 text-blue-300"><ShieldCheck size={27}/></div>
            <div><p className="text-xs font-bold tracking-[.22em] text-blue-300">FIBERTECH</p><h1 className="text-2xl font-bold text-white">Security Operations</h1></div>
          </div>
          <form onSubmit={handleLogin} className="rounded-2xl border border-white/10 bg-[#111b2e] p-7 shadow-2xl">
            <h2 className="text-xl font-semibold text-white">Administrator sign in</h2>
            <p className="mt-2 text-sm leading-6 text-slate-400">Sign in with your authorized staff account to manage tickets and users.</p>
            <label className="mt-6 block text-sm font-medium text-slate-300">Email address</label>
            <input className={`${fieldClass} mt-2`} type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="admin@fibertech.com"/>
            <label className="mt-4 block text-sm font-medium text-slate-300">Password</label>
            <input className={`${fieldClass} mt-2`} type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Enter your password"/>
            {error && <p className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/10 p-3 text-sm text-rose-300">{error}</p>}
            <button disabled={loginLoading} className={`${buttonPrimary} mt-6 w-full py-3`}>{loginLoading ? "Authenticating…" : "Sign in securely"}</button>
            <p className="mt-5 text-center text-xs text-slate-600">Protected staff access · Session expires automatically</p>
          </form>
        </div>
      </main>
    );
  }

  const canManageUsers = role === "admin";
  const navItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "tickets", label: "Ticket Management", icon: Ticket },
    ...(canManageUsers ? [{ id: "users", label: "User Management", icon: Users }] : []),
    { id: "node_service", label: "Node Analytics (CVE Target)", icon: Server }, 
  ];
  const ticketStats = dashboard?.tickets || {};
  const userStats = dashboard?.users || {};

  return (
    <main className="min-h-screen bg-[#070d19] text-slate-200">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-white/[0.07] bg-[#0b1425] p-5 lg:flex lg:flex-col">
          <div className="flex items-center gap-3 px-2 py-3">
            <div className="rounded-xl bg-blue-500/15 p-2.5 text-blue-300"><ShieldCheck size={23}/></div>
            <div><p className="text-[10px] font-bold tracking-[.2em] text-blue-300">FIBERTECH</p><p className="font-semibold text-white">IT Help Centre</p></div>
          </div>
          <p className="mb-3 mt-10 px-3 text-[10px] font-bold uppercase tracking-[.2em] text-slate-600">Workspace</p>
          <nav className="space-y-1">
            {navItems.map(({ id, label, icon: Icon }) => (
              <button key={id} onClick={() => { setActiveTab(id); setSearch(""); }} className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium transition ${activeTab === id ? "bg-blue-500/15 text-blue-200 ring-1 ring-blue-400/20" : "text-slate-400 hover:bg-white/[0.04] hover:text-white"}`}>
                <Icon size={18}/>{label}
              </button>
            ))}
          </nav>
          <div className="mt-auto rounded-xl border border-white/[0.07] bg-white/[0.025] p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300"><span className="h-2 w-2 rounded-full bg-emerald-400"/> Secure session</div>
            <p className="mt-2 truncate text-xs text-slate-500">{profileEmail}</p>
            <p className="mt-1 text-[10px] uppercase tracking-wider text-slate-600">{ROLE_LABELS[role] || role}</p>
          </div>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/[0.07] bg-[#0b1425]/90 px-5 py-4 backdrop-blur-xl md:px-8">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[.2em] text-blue-300">Security Operations Center</p>
              <h1 className="mt-1 text-lg font-semibold text-white">{navItems.find((item) => item.id === activeTab)?.label || "Admin Console"}</h1>
            </div>
            <div className="flex items-center gap-2">
              <button onClick={() => refreshAll(token, role)} disabled={loading} className={buttonSecondary}><RefreshCw size={15} className={loading ? "animate-spin" : ""}/><span className="hidden sm:inline">Refresh</span></button>
              <button onClick={signOut} className={buttonSecondary}><LogOut size={15}/><span className="hidden sm:inline">Sign out</span></button>
            </div>
          </header>

          <div className="border-b border-white/[0.06] px-4 py-2 lg:hidden">
            <div className="flex gap-2 overflow-x-auto">
              {navItems.map((item) => <button key={item.id} onClick={() => setActiveTab(item.id)} className={`whitespace-nowrap rounded-lg px-3 py-2 text-xs ${activeTab === item.id ? "bg-blue-500/15 text-blue-200" : "text-slate-400"}`}>{item.label}</button>)}
            </div>
          </div>

          <div className="mx-auto max-w-[1600px] p-4 md:p-8">
            {(error || notice) && <div className={`mb-5 flex items-start justify-between gap-3 rounded-xl border p-3 text-sm ${error ? "border-rose-400/20 bg-rose-400/10 text-rose-300" : "border-emerald-400/20 bg-emerald-400/10 text-emerald-300"}`}><span>{error || notice}</span><button onClick={() => { setError(""); setNotice(""); }}><X size={16}/></button></div>}

            {activeTab === "overview" && (
              <div className="space-y-7">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div><h2 className="text-2xl font-bold tracking-tight text-white">System Overview</h2><p className="mt-1 text-sm text-slate-500">Live operational snapshot from your help centre database.</p></div>
                  <span className="text-xs text-slate-500">Updated {dashboard ? new Date().toLocaleTimeString() : "—"}</span>
                </div>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <MetricCard label="Total Tickets" value={ticketStats.total} hint="All submitted requests" icon={Ticket} tone="blue"/>
                  <MetricCard label="Open Tickets" value={ticketStats.open} hint="Awaiting review" icon={Clock3} tone="amber"/>
                  <MetricCard label="In Progress" value={ticketStats.inProgress} hint="Reviewing or being resolved" icon={Activity} tone="violet"/>
                  <MetricCard label="Resolved Tickets" value={ticketStats.resolved} hint="Resolved and closed" icon={CheckCircle2} tone="green"/>
                  <MetricCard label="Total Users" value={userStats.total} hint="Staff accounts" icon={Users} tone="blue"/>
                  <MetricCard label="Active Users" value={userStats.active} hint="Enabled staff accounts" icon={UserCheck} tone="green"/>
                  <div className="rounded-2xl border border-emerald-400/15 bg-gradient-to-br from-emerald-500/[0.10] to-[#111b2e] p-5 xl:col-span-2">
                    <div className="flex items-center justify-between"><div><p className="text-sm font-medium text-slate-300">System Health</p><p className="mt-2 text-2xl font-bold text-emerald-300">{dashboard?.system?.status === "healthy" ? "Operational" : "Checking…"}</p><p className="mt-1 text-xs text-slate-500">Backend API and database connectivity</p></div><ShieldCheck size={34} className="text-emerald-300"/></div>
                    <div className="mt-5 grid grid-cols-2 gap-3"><div className="flex items-center gap-2 text-xs text-slate-400"><Wifi size={15} className="text-emerald-300"/> API <span className="ml-auto text-emerald-300">{dashboard?.system?.api || "—"}</span></div><div className="flex items-center gap-2 text-xs text-slate-400"><Server size={15} className="text-emerald-300"/> Database <span className="ml-auto text-emerald-300">{dashboard?.system?.database || "—"}</span></div></div>
                  </div>
                </div>

                <div className="grid gap-5 xl:grid-cols-[1.5fr_1fr]">
                  <section className="rounded-2xl border border-white/[0.07] bg-[#111b2e] p-5">
                    <div className="flex items-center justify-between"><div><h3 className="font-semibold text-white">Ticket Activity</h3><p className="mt-1 text-xs text-slate-500">New tickets over the last 7 days</p></div><BarChart3 className="text-blue-300" size={20}/></div>
                    <div className="mt-7 flex h-48 items-end gap-3 border-b border-l border-white/10 px-3 pb-2">
                      {(ticketStats.trend || []).map((day) => {
                        const max = Math.max(1, ...(ticketStats.trend || []).map((item) => item.count));
                        const height = Math.max(5, (day.count / max) * 100);
                        return <div key={day.date} className="flex h-full flex-1 flex-col items-center justify-end gap-2"><span className="text-[10px] text-slate-400">{day.count}</span><div className="w-full max-w-12 rounded-t-md bg-gradient-to-t from-blue-700 to-cyan-400" style={{ height: `${height}%` }}/><span className="text-[10px] text-slate-500">{day.label}</span></div>;
                      })}
                      {!ticketStats.trend?.length && <p className="m-auto text-sm text-slate-600">No activity data available</p>}
                    </div>
                  </section>
                  <section className="rounded-2xl border border-white/[0.07] bg-[#111b2e] p-5">
                    <h3 className="font-semibold text-white">Ticket Status</h3><p className="mt-1 text-xs text-slate-500">Current distribution</p>
                    <div className="mt-6 space-y-4">
                      {Object.entries(ticketStats.byStatus || {}).map(([status, count]) => {
                        const percent = ticketStats.total ? Math.round((count / ticketStats.total) * 100) : 0;
                        const color = { OPEN: "bg-sky-400", REVIEWING: "bg-amber-400", IN_PROGRESS: "bg-violet-400", RESOLVED: "bg-emerald-400", CLOSED: "bg-slate-500" }[status];
                        return <div key={status}><div className="mb-1.5 flex justify-between text-xs"><span className="text-slate-400">{STATUS_LABELS[status] || status}</span><span className="font-semibold text-slate-200">{count} <span className="font-normal text-slate-600">({percent}%)</span></span></div><div className="h-2 overflow-hidden rounded-full bg-white/[0.06]"><div className={`h-full rounded-full ${color}`} style={{ width: `${percent}%` }}/></div></div>;
                      })}
                    </div>
                  </section>
                </div>

                <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#111b2e]">
                  <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-4"><div><h3 className="font-semibold text-white">Recent Tickets</h3><p className="mt-1 text-xs text-slate-500">Latest requests submitted to the help centre</p></div><button onClick={() => setActiveTab("tickets")} className="text-xs font-semibold text-blue-300 hover:text-blue-200">View all tickets →</button></div>
                  <div className="overflow-x-auto"><table className="w-full min-w-[700px] text-left text-sm"><thead className="bg-white/[0.025] text-xs uppercase tracking-wider text-slate-500"><tr><th className="px-5 py-3">Ticket</th><th className="px-5 py-3">Requester</th><th className="px-5 py-3">Subject</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Created</th></tr></thead><tbody className="divide-y divide-white/[0.05]">{(dashboard?.recentTickets || []).map((ticket) => <tr key={ticket.id} className="hover:bg-white/[0.02]"><td className="px-5 py-3 font-mono text-xs text-blue-300">{ticket.ticket_id}</td><td className="px-5 py-3"><p className="text-slate-200">{ticket.name}</p><p className="text-xs text-slate-500">{ticket.email}</p></td><td className="max-w-64 truncate px-5 py-3 text-slate-300">{ticket.subject}</td><td className="px-5 py-3"><StatusBadge status={ticket.status}/></td><td className="px-5 py-3 text-xs text-slate-500">{formatDate(ticket.createdAt)}</td></tr>)}</tbody></table>{!dashboard?.recentTickets?.length && <p className="p-8 text-center text-sm text-slate-500">No tickets have been submitted yet.</p>}</div>
                </section>
              </div>
            )}

            {activeTab === "tickets" && (
              <div className="space-y-5">
                <div><h2 className="text-2xl font-bold text-white">Ticket Management</h2><p className="mt-1 text-sm text-slate-500">Review requests, update their workflow and inspect the status history.</p></div>
                <div className="flex flex-col gap-3 rounded-2xl border border-white/[0.07] bg-[#111b2e] p-4 md:flex-row">
                  <div className="relative flex-1"><Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={17}/><input className={`${fieldClass} pl-10`} placeholder="Search ticket ID, requester, email or subject…" value={search} onChange={(event) => setSearch(event.target.value)}/></div>
                  <select className={`${fieldClass} md:w-52`} value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="ALL">All statuses</option>{Object.entries(STATUS_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
                  <div className="flex items-center px-2 text-xs text-slate-500">{filteredTickets.length} results</div>
                </div>
                <div className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#111b2e]">
                  <div className="overflow-x-auto"><table className="w-full min-w-[900px] text-left text-sm"><thead className="bg-white/[0.025] text-[11px] uppercase tracking-wider text-slate-500"><tr><th className="px-5 py-4">Ticket ID</th><th className="px-5 py-4">Requester</th><th className="px-5 py-4">Subject</th><th className="px-5 py-4">Status</th><th className="px-5 py-4">Created</th><th className="px-5 py-4 text-right">Actions</th></tr></thead><tbody className="divide-y divide-white/[0.05]">{filteredTickets.map((ticket) => <tr key={ticket.id} className="hover:bg-white/[0.025]"><td className="px-5 py-4 font-mono text-xs text-blue-300">{ticket.ticket_id}</td><td className="px-5 py-4"><p className="font-medium text-slate-200">{ticket.name}</p><p className="text-xs text-slate-500">{ticket.email}</p></td><td className="max-w-56 truncate px-5 py-4 text-slate-300">{ticket.subject}</td><td className="px-5 py-4"><StatusBadge status={ticket.status}/></td><td className="px-5 py-4 text-xs text-slate-500">{formatDate(ticket.createdAt)}</td><td className="px-5 py-4"><div className="flex justify-end gap-2"><button onClick={() => setSelectedTicket(ticket)} className="rounded-lg border border-white/10 p-2 text-slate-400 hover:bg-white/5 hover:text-white" title="View details"><Eye size={16}/></button>{role === "admin" && <button onClick={() => removeTicket(ticket)} className="rounded-lg border border-rose-400/15 p-2 text-rose-300 hover:bg-rose-400/10" title="Delete ticket"><Trash2 size={16}/></button>}</div></td></tr>)}</tbody></table></div>
                  {!filteredTickets.length && <div className="p-12 text-center"><Ticket className="mx-auto mb-3 text-slate-600" size={30}/><p className="font-medium text-slate-300">No matching tickets</p><p className="mt-1 text-sm text-slate-500">Try changing your search or status filter.</p></div>}
                </div>
              </div>
            )}

            {activeTab === "users" && canManageUsers && (
              <div className="space-y-5">
                <div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="text-2xl font-bold text-white">User Management</h2><p className="mt-1 text-sm text-slate-500">Manage staff accounts, roles and access status.</p></div><button onClick={openCreateUser} className={buttonPrimary}><Plus size={17}/> Add user</button></div>
                <div className="grid gap-4 sm:grid-cols-3"><MetricCard label="All Staff" value={users.length} hint="Registered staff accounts" icon={Users} tone="blue"/><MetricCard label="Active Accounts" value={users.filter((user) => user.status === "active").length} hint="Can sign in" icon={UserCheck} tone="green"/><MetricCard label="Inactive Accounts" value={users.filter((user) => user.status !== "active").length} hint="Access disabled" icon={UserX} tone="amber"/></div>
                <div className="flex flex-col gap-3 rounded-2xl border border-white/[0.07] bg-[#111b2e] p-4 md:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={17}/><input className={`${fieldClass} pl-10`} placeholder="Search name, email or role…" value={search} onChange={(event) => setSearch(event.target.value)}/></div><select className={`${fieldClass} md:w-48`} value={userFilter} onChange={(event) => setUserFilter(event.target.value)}><option value="ALL">All accounts</option><option value="active">Active</option><option value="inactive">Inactive</option></select></div>
                <div className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#111b2e]"><div className="overflow-x-auto"><table className="w-full min-w-[850px] text-left text-sm"><thead className="bg-white/[0.025] text-[11px] uppercase tracking-wider text-slate-500"><tr><th className="px-5 py-4">User</th><th className="px-5 py-4">Role</th><th className="px-5 py-4">Status</th><th className="px-5 py-4">Created</th><th className="px-5 py-4 text-right">Manage</th></tr></thead><tbody className="divide-y divide-white/[0.05]">{filteredUsers.map((user) => <tr key={user.id} className="hover:bg-white/[0.025]"><td className="px-5 py-4"><div className="flex items-center gap-3"><div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-500/15 text-xs font-bold text-blue-200">{initials(user.name)}</div><div><p className="font-semibold text-slate-200">{user.name}</p><p className="text-xs text-slate-500">{user.email}</p></div></div></td><td className="px-5 py-4"><span className="inline-flex items-center gap-2 text-slate-300"><Shield size={14} className="text-blue-300"/>{ROLE_LABELS[user.role] || user.role}</span></td><td className="px-5 py-4"><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${user.status === "active" ? "bg-emerald-400/10 text-emerald-300" : "bg-slate-500/15 text-slate-400"}`}>{user.status}</span></td><td className="px-5 py-4 text-xs text-slate-500">{formatDate(user.createdAt)}</td><td className="px-5 py-4"><div className="flex justify-end gap-2">{user.isSystemAccount ? <span className="text-xs text-slate-500">Managed by environment</span> : <><button onClick={() => openEditUser(user)} className="rounded-lg border border-white/10 p-2 text-slate-400 hover:bg-white/5 hover:text-white" title="Edit user"><Pencil size={15}/></button><button onClick={() => toggleUserStatus(user)} className="rounded-lg border border-amber-400/15 p-2 text-amber-300 hover:bg-amber-400/10" title={user.status === "active" ? "Deactivate" : "Activate"}>{user.status === "active" ? <UserX size={15}/> : <UserCheck size={15}/>}</button><button onClick={() => removeUser(user)} className="rounded-lg border border-rose-400/15 p-2 text-rose-300 hover:bg-rose-400/10" title="Delete user"><Trash2 size={15}/></button></>}</div></td></tr>)}</tbody></table></div>{!filteredUsers.length && <div className="p-12 text-center"><Users className="mx-auto mb-3 text-slate-600" size={30}/><p className="font-medium text-slate-300">No users found</p><p className="mt-1 text-sm text-slate-500">Create your first staff account to get started.</p></div>}</div>
              </div>
            )}

            {/* هنا مكان تبويب الـ Node.js الصحيح (داخل الحاوية الرئيسية) */}
            {activeTab === "node_service" && (
              <div className="space-y-7">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <h2 className="text-2xl font-bold tracking-tight text-white">Node.js Microservice Analytics</h2>
                    <p className="mt-1 text-sm text-slate-500">Live data from the auxiliary analytics service (Port 5001).</p>
                  </div>
                </div>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  <MetricCard label="Total Tickets (Node)" value={nodeStats?.totalTickets} hint="Data pulled from Node.js" icon={Ticket} tone="blue"/>
                  <MetricCard label="Active Users (Node)" value={nodeStats?.activeUsers} hint="Data pulled from Node.js" icon={Users} tone="green"/>
                  
                  <div className="rounded-2xl border border-rose-400/20 bg-gradient-to-br from-rose-500/[0.10] to-[#111b2e] p-5">
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-sm font-medium text-rose-300">System Health</p>
                            <p className="mt-2 text-xl font-bold text-rose-400">{nodeStats?.systemHealth || "Loading..."}</p>
                            <p className="mt-1 text-xs text-slate-500">Warning: Running on v24.22.0</p>
                        </div>
                        <AlertTriangle size={34} className="text-rose-400" />
                    </div>
                  </div>
                </div>
              </div>
            )}

          </div>
        </section>
      </div>

      {selectedTicket && (
        <Modal title={`Ticket ${selectedTicket.ticket_id}`} onClose={() => setSelectedTicket(null)} wide>
          <div className="grid gap-5 md:grid-cols-[1.2fr_.8fr]">
            <div className="space-y-4">
              <div><p className="text-xs uppercase tracking-wider text-slate-500">Subject</p><h3 className="mt-1 text-xl font-semibold text-white">{selectedTicket.subject}</h3></div>
              <div className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-4"><p className="text-xs uppercase tracking-wider text-slate-500">Description</p><p className="mt-2 whitespace-pre-wrap text-sm leading-7 text-slate-300">{selectedTicket.description}</p></div>
              <div><p className="text-xs uppercase tracking-wider text-slate-500">Requester</p><p className="mt-1 font-medium text-white">{selectedTicket.name}</p><p className="text-sm text-slate-400">{selectedTicket.email}</p></div>
            </div>
            <div className="space-y-4">
              <div><label className="mb-2 block text-xs uppercase tracking-wider text-slate-500">Update status</label><select className={fieldClass} value={selectedTicket.status} onChange={(event) => changeTicketStatus(selectedTicket, event.target.value)}>{(STATUS_FLOW[selectedTicket.status] || [selectedTicket.status]).map((status) => <option key={status} value={status}>{STATUS_LABELS[status]}</option>)}</select></div>
              <div className="rounded-xl border border-white/[0.07] p-4"><p className="text-xs uppercase tracking-wider text-slate-500">Ticket information</p><div className="mt-3 space-y-3 text-sm"><div><p className="text-xs text-slate-500">Created</p><p className="mt-1 text-slate-300">{formatDate(selectedTicket.createdAt)}</p></div><div><p className="text-xs text-slate-500">Last updated</p><p className="mt-1 text-slate-300">{formatDate(selectedTicket.updatedAt)}</p></div><div><p className="text-xs text-slate-500">Current status</p><div className="mt-1"><StatusBadge status={selectedTicket.status}/></div></div></div></div>
            </div>
          </div>
          <div className="mt-6 border-t border-white/[0.07] pt-5"><h3 className="font-semibold text-white">Status history</h3><div className="mt-4 space-y-3">{(selectedTicket.statusHistory || []).map((entry, index) => <div key={`${entry.createdAt}-${index}`} className="flex gap-3"><div className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full bg-blue-400 ring-4 ring-blue-400/10"/><div><p className="text-sm font-medium text-slate-200">{STATUS_LABELS[entry.status] || entry.status}</p><p className="mt-0.5 text-xs text-slate-500">{entry.note || "Status updated"} · {formatDate(entry.createdAt)}</p></div></div>)}{!selectedTicket.statusHistory?.length && <p className="text-sm text-slate-500">No status history recorded.</p>}</div></div>
        </Modal>
      )}

      {userModal && (
        <Modal title={userModal.mode === "create" ? "Add staff user" : "Edit staff user"} onClose={() => setUserModal(null)}>
          <form onSubmit={saveUser} className="space-y-4">
            <div><label className="mb-2 block text-sm text-slate-300">Full name</label><input className={fieldClass} required minLength={2} maxLength={100} value={userForm.name} onChange={(event) => setUserForm({ ...userForm, name: event.target.value })} placeholder="Full name"/></div>
            <div><label className="mb-2 block text-sm text-slate-300">Email address</label><input className={fieldClass} type="email" required value={userForm.email} onChange={(event) => setUserForm({ ...userForm, email: event.target.value })} placeholder="name@company.com"/></div>
            <div><label className="mb-2 block text-sm text-slate-300">{userModal.mode === "create" ? "Temporary password" : "New password (optional)"}</label><input className={fieldClass} type="password" minLength={12} required={userModal.mode === "create"} value={userForm.password} onChange={(event) => setUserForm({ ...userForm, password: event.target.value })} placeholder="At least 12 characters"/><p className="mt-1 text-xs text-slate-500">Use at least 12 characters. Passwords are stored as secure hashes.</p></div>
            <div><label className="mb-2 block text-sm text-slate-300">Role</label><select className={fieldClass} value={userForm.role} onChange={(event) => setUserForm({ ...userForm, role: event.target.value })}>{Object.entries(ROLE_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></div>
            {userModal.mode === "edit" && <div><label className="mb-2 block text-sm text-slate-300">Account status</label><select className={fieldClass} value={userForm.status} onChange={(event) => setUserForm({ ...userForm, status: event.target.value })}><option value="active">Active</option><option value="inactive">Inactive</option></select></div>}
            <div className="flex justify-end gap-2 border-t border-white/[0.07] pt-4"><button type="button" className={buttonSecondary} onClick={() => setUserModal(null)}>Cancel</button><button type="submit" className={buttonPrimary}>{userModal.mode === "create" ? "Create user" : "Save changes"}</button></div>
          </form>
        </Modal>
      )}
    </main>
  );
}