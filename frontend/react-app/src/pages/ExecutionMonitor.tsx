import { useState, useEffect } from 'react'
import { api, Execution, Pipeline } from '../api/client'
import { Activity, RefreshCw, Loader2, Clock, CheckCircle, XCircle, Play, AlertCircle } from 'lucide-react'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'
import clsx from 'clsx'

const STATUS_COLORS: Record<string, string> = {
  success:   '#22c55e',
  failed:    '#ef4444',
  running:   '#3b82f6',
  pending:   '#f59e0b',
  cancelled: '#94a3b8',
}

function StatusIcon({ status }: { status: string }) {
  const props = { size: 14, className: 'shrink-0' }
  if (status === 'success')  return <CheckCircle {...props} className="text-emerald-400 shrink-0" />
  if (status === 'failed')   return <XCircle {...props} className="text-red-400 shrink-0" />
  if (status === 'running')  return <Loader2 {...props} className="text-blue-400 animate-spin shrink-0" />
  if (status === 'pending')  return <Clock {...props} className="text-amber-400 shrink-0" />
  return <AlertCircle {...props} className="text-slate-400 shrink-0" />
}

export default function ExecutionMonitor() {
  const [executions, setExecutions] = useState<Execution[]>([])
  const [pipelines, setPipelines] = useState<Pipeline[]>([])
  const [selected, setSelected] = useState<string>('all')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    const [ed, pd] = await Promise.allSettled([
      api.getExecutions(selected === 'all' ? undefined : selected),
      api.getPipelines(),
    ])
    if (ed.status === 'fulfilled') setExecutions(ed.value.items)
    if (pd.status === 'fulfilled') setPipelines(pd.value.items)
    setLoading(false)
  }

  useEffect(() => { load() }, [selected])

  const statusCounts = executions.reduce<Record<string, number>>((acc, e) => {
    acc[e.status] = (acc[e.status] || 0) + 1
    return acc
  }, {})

  const pieData = Object.entries(statusCounts).map(([name, value]) => ({ name, value }))

  const recentByDay: Record<string, number> = {}
  executions.forEach(e => {
    if (e.started_at) {
      const day = new Date(e.started_at).toLocaleDateString('en', { month: 'short', day: 'numeric' })
      recentByDay[day] = (recentByDay[day] || 0) + 1
    }
  })
  const barData = Object.entries(recentByDay).slice(-7).map(([date, count]) => ({ date, count }))

  const dur = (e: Execution) => {
    if (!e.started_at || !e.completed_at) return '—'
    const ms = new Date(e.completed_at).getTime() - new Date(e.started_at).getTime()
    return ms < 60000 ? `${(ms / 1000).toFixed(1)}s` : `${(ms / 60000).toFixed(1)}m`
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Execution Monitor</h1>
          <p className="text-slate-400 text-sm mt-1">Track pipeline runs, timing, and logs</p>
        </div>
        <div className="flex items-center gap-3">
          <select value={selected} onChange={e => setSelected(e.target.value)}
            className="input w-52 text-sm">
            <option value="all">All pipelines</option>
            {pipelines.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          <button onClick={load} disabled={loading} className="btn-secondary flex items-center gap-2 text-sm">
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <Loader2 size={28} className="animate-spin text-indigo-500" />
        </div>
      ) : executions.length === 0 ? (
        <div className="card text-center py-20">
          <Activity size={48} className="text-slate-700 mx-auto mb-4" />
          <p className="text-slate-400 font-medium">No executions recorded</p>
          <p className="text-slate-600 text-sm mt-1">Activate a pipeline and run it to see executions here</p>
        </div>
      ) : (
        <>
          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
            <div className="card">
              <h3 className="font-semibold text-white mb-4 text-sm">Status Distribution</h3>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={55} outerRadius={80}
                    dataKey="value" nameKey="name" paddingAngle={3}>
                    {pieData.map(({ name }) => (
                      <Cell key={name} fill={STATUS_COLORS[name] || '#64748b'} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                    labelStyle={{ color: '#e2e8f0' }} itemStyle={{ color: '#94a3b8' }} />
                </PieChart>
              </ResponsiveContainer>
              <div className="flex flex-wrap gap-3 justify-center mt-2">
                {pieData.map(({ name, value }) => (
                  <div key={name} className="flex items-center gap-1.5">
                    <div className="w-2 h-2 rounded-full" style={{ background: STATUS_COLORS[name] || '#64748b' }} />
                    <span className="text-xs text-slate-400">{name}: <strong className="text-slate-200">{value}</strong></span>
                  </div>
                ))}
              </div>
            </div>

            <div className="card">
              <h3 className="font-semibold text-white mb-4 text-sm">Runs by Day</h3>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={barData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                    labelStyle={{ color: '#e2e8f0' }} itemStyle={{ color: '#818cf8' }} />
                  <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} name="Runs" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Executions list */}
          <div className="card">
            <h3 className="font-semibold text-white mb-4">Execution Log</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-xs text-slate-600 uppercase tracking-wider border-b border-[#1e293b]">
                    {['Status', 'Pipeline', 'Started', 'Duration', 'Rows'].map(h => (
                      <th key={h} className="text-left py-2.5 px-3 font-medium">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {executions.map(e => {
                    const pipeline = pipelines.find(p => p.id === e.pipeline_id)
                    return (
                      <tr key={e.id} className="border-b border-[#0f172a] hover:bg-white/2 transition-colors">
                        <td className="py-3 px-3">
                          <div className="flex items-center gap-2">
                            <StatusIcon status={e.status} />
                            <span className={clsx('text-xs font-medium',
                              e.status === 'success' ? 'text-emerald-400' :
                              e.status === 'failed' ? 'text-red-400' :
                              e.status === 'running' ? 'text-blue-400' : 'text-slate-400'
                            )}>{e.status}</span>
                          </div>
                        </td>
                        <td className="py-3 px-3 text-slate-300 font-medium truncate max-w-[160px]">
                          {pipeline?.name || e.pipeline_id.slice(0, 8) + '...'}
                        </td>
                        <td className="py-3 px-3 text-slate-500 text-xs whitespace-nowrap">
                          {e.started_at ? new Date(e.started_at).toLocaleString() : '—'}
                        </td>
                        <td className="py-3 px-3 text-slate-400 text-xs">{dur(e)}</td>
                        <td className="py-3 px-3 text-slate-400 text-xs">
                          {e.rows_processed?.toLocaleString() ?? '—'}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
