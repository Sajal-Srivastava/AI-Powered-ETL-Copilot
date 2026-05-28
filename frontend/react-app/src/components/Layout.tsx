import { Outlet, NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  LayoutDashboard, GitBranch, Database, Activity,
  Settings, LogOut, Zap, ExternalLink, ChevronRight, Shield
} from 'lucide-react'
import clsx from 'clsx'

const nav = [
  { to: '/',          icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/pipelines', icon: GitBranch,       label: 'Pipeline Builder' },
  { to: '/datasets',  icon: Database,        label: 'Dataset Manager' },
  { to: '/executions',icon: Activity,        label: 'Execution Monitor' },
  { to: '/settings',  icon: Settings,        label: 'Settings' },
]

const services = [
  { label: 'Airflow',   url: 'http://localhost:8080', color: 'text-sky-400' },
  { label: 'Grafana',   url: 'http://localhost:3000', color: 'text-orange-400' },
  { label: 'Kafka UI',  url: 'http://localhost:8090', color: 'text-green-400' },
  { label: 'API Docs',  url: 'http://localhost:8000/docs', color: 'text-purple-400' },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const location = useLocation()

  return (
    <div className="flex h-screen bg-[#0a0f1e] overflow-hidden">
      {/* ── Sidebar ── */}
      <aside className="w-60 flex flex-col bg-[#0f172a] border-r border-[#1e293b] shrink-0">
        {/* Logo */}
        <div className="px-5 pt-6 pb-4 border-b border-[#1e293b]">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center shadow-lg shadow-indigo-500/30">
              <Zap size={16} className="text-white" />
            </div>
            <div>
              <p className="font-bold text-white text-sm leading-none">ETL Copilot</p>
              <p className="text-[10px] text-slate-500 mt-0.5">AI Data Platform</p>
            </div>
          </div>
        </div>

        {/* User */}
        <div className="px-4 py-3 border-b border-[#1e293b]">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center text-white text-xs font-bold shrink-0">
              {user?.username?.[0]?.toUpperCase() ?? 'U'}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-200 truncate">{user?.username}</p>
              <p className="text-[11px] text-slate-500 capitalize">{user?.role}</p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
          <p className="px-2 text-[10px] font-semibold text-slate-600 uppercase tracking-wider mb-2">Navigation</p>
          {nav.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150',
                isActive
                  ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
              )}
            >
              <Icon size={16} />
              {label}
              {location.pathname === to && <ChevronRight size={12} className="ml-auto text-indigo-400" />}
            </NavLink>
          ))}

          {/* Admin-only link */}
          {user?.role === 'admin' && (
            <NavLink
              to="/admin"
              className={({ isActive }) => clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 mt-1',
                isActive
                  ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                  : 'text-indigo-400/70 hover:text-indigo-300 hover:bg-indigo-500/10'
              )}
            >
              <Shield size={16} />
              Admin Panel
              <span className="ml-auto text-[9px] font-bold bg-indigo-500/20 text-indigo-300 px-1.5 py-0.5 rounded-full border border-indigo-500/30">ADMIN</span>
            </NavLink>
          )}

          <div className="pt-4 mt-2 border-t border-[#1e293b]">
            <p className="px-2 text-[10px] font-semibold text-slate-600 uppercase tracking-wider mb-2">Services</p>
            {services.map(({ label, url, color }) => (
              <a
                key={label}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs text-slate-500 hover:text-slate-300 hover:bg-white/5 transition-all"
              >
                <span className={clsx('w-1.5 h-1.5 rounded-full bg-current', color)} />
                {label}
                <ExternalLink size={10} className="ml-auto opacity-50" />
              </a>
            ))}
          </div>
        </nav>

        {/* Logout */}
        <div className="p-3 border-t border-[#1e293b]">
          <button
            onClick={logout}
            className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm text-slate-400 hover:text-red-400 hover:bg-red-500/10 transition-all"
          >
            <LogOut size={16} />
            Sign Out
          </button>
        </div>
      </aside>

      {/* ── Main content ── */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  )
}
