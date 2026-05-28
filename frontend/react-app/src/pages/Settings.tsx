import { useAuth } from '../context/AuthContext'
import { User, Key, Server, ExternalLink, Shield } from 'lucide-react'

const services = [
  { name: 'Apache Airflow', url: 'http://localhost:8080', creds: 'airflow / airflow', desc: 'Schedule & monitor DAGs', color: 'text-sky-400', dot: 'bg-sky-400' },
  { name: 'Grafana', url: 'http://localhost:3000', creds: 'admin / admin', desc: 'Metrics & dashboards', color: 'text-orange-400', dot: 'bg-orange-400' },
  { name: 'Kafka UI', url: 'http://localhost:8090', creds: 'No auth required', desc: 'Stream topic browser', color: 'text-green-400', dot: 'bg-green-400' },
  { name: 'API Docs (Swagger)', url: 'http://localhost:8000/docs', creds: 'JWT token (auto-set)', desc: 'REST API explorer', color: 'text-purple-400', dot: 'bg-purple-400' },
  { name: 'Prometheus', url: 'http://localhost:9090', creds: 'No auth required', desc: 'Raw metrics & queries', color: 'text-red-400', dot: 'bg-red-400' },
]

export default function Settings() {
  const { user } = useAuth()

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-slate-400 text-sm mt-1">Account info and platform service links</p>
      </div>

      <div className="space-y-6">
        {/* Profile */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <User size={16} className="text-indigo-400" />
            <h2 className="font-semibold text-white">Your Profile</h2>
          </div>
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center text-white text-xl font-bold shrink-0">
              {user?.username?.[0]?.toUpperCase()}
            </div>
            <div className="grid grid-cols-2 gap-x-8 gap-y-1.5 flex-1">
              {[
                ['Username', user?.username],
                ['Email', user?.email],
                ['Full Name', user?.full_name || '—'],
                ['Role', user?.role],
              ].map(([k, v]) => (
                <div key={k}>
                  <p className="text-xs text-slate-600 uppercase tracking-wide">{k}</p>
                  <p className="text-sm text-slate-200 mt-0.5 font-medium">{v}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* API */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Key size={16} className="text-indigo-400" />
            <h2 className="font-semibold text-white">API Configuration</h2>
          </div>
          <div className="space-y-3">
            {[
              ['Backend URL', 'http://localhost:8000'],
              ['API Version', 'v1'],
              ['LLM Provider', 'Google Gemini (gemini-1.5-pro)'],
              ['Auth Method', 'JWT Bearer Token'],
            ].map(([k, v]) => (
              <div key={k} className="flex items-center justify-between py-2 border-b border-[#1e293b] last:border-0">
                <span className="text-sm text-slate-400">{k}</span>
                <code className="text-xs text-slate-200 bg-[#0f172a] px-2.5 py-1 rounded-lg">{v}</code>
              </div>
            ))}
          </div>
        </div>

        {/* Roles */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Shield size={16} className="text-indigo-400" />
            <h2 className="font-semibold text-white">Role Permissions</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {[
              { role: 'Admin', color: 'border-indigo-500/30 bg-indigo-500/5', perms: ['Full access', 'Manage users', 'Delete anything', 'View all pipelines'] },
              { role: 'Engineer', color: 'border-emerald-500/30 bg-emerald-500/5', perms: ['Create pipelines', 'Run executions', 'Manage datasets', 'View own pipelines'] },
              { role: 'Analyst', color: 'border-slate-700 bg-slate-800/30', perms: ['Read pipelines', 'View executions', 'Browse datasets', 'Generate SQL'] },
            ].map(({ role, color, perms }) => (
              <div key={role} className={`border rounded-xl p-4 ${color}`}>
                <p className="font-semibold text-white text-sm mb-2.5">{role}</p>
                <ul className="space-y-1.5">
                  {perms.map(p => <li key={p} className="text-xs text-slate-400 flex items-center gap-1.5"><span className="text-indigo-400">✓</span>{p}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* Services */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Server size={16} className="text-indigo-400" />
            <h2 className="font-semibold text-white">Platform Services</h2>
          </div>
          <div className="space-y-2">
            {services.map(s => (
              <div key={s.name} className="flex items-center justify-between p-3 rounded-xl bg-[#0a0f1e] border border-[#1e293b] hover:border-indigo-500/20 transition-colors group">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${s.dot}`} />
                  <div>
                    <p className="text-sm font-medium text-slate-200">{s.name}</p>
                    <p className="text-xs text-slate-600">{s.desc} &bull; <span className="text-slate-500">{s.creds}</span></p>
                  </div>
                </div>
                <a href={s.url} target="_blank" rel="noopener noreferrer"
                  className={`flex items-center gap-1.5 text-xs font-medium ${s.color} hover:opacity-80 transition-opacity`}>
                  Open <ExternalLink size={11} />
                </a>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
