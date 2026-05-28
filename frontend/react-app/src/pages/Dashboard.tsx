import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { api, Pipeline } from '../api/client'
import { Zap, GitBranch, Activity, CheckCircle, TrendingUp, ChevronRight, Loader2, RefreshCw } from 'lucide-react'
import clsx from 'clsx'

const templates = [
  'Load customer CSV, deduplicate by email, clean nulls, run daily',
  'Incremental load from orders_staging using updated_at watermark',
  'Aggregate weekly sales by region and product, calculate YoY growth',
  'Validate customer emails, move invalid rows to dead-letter queue',
]

function Badge({ status }: { status: string }) {
  return <span className={`badge-${status}`}>{status.toUpperCase()}</span>
}

function MetricCard({ icon, label, value, sub, color }: { icon: React.ReactNode; label: string; value: string | number; sub?: string; color: string }) {
  return (
    <div className="card flex items-start gap-4 animate-slide-up">
      <div className={clsx('w-11 h-11 rounded-xl flex items-center justify-center shrink-0', color)}>
        {icon}
      </div>
      <div>
        <p className="text-2xl font-bold text-white leading-none">{value}</p>
        <p className="text-sm text-slate-400 mt-1">{label}</p>
        {sub && <p className="text-xs text-slate-600 mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [pipelines, setPipelines] = useState<Pipeline[]>([])
  const [execTotal, setExecTotal] = useState(0)
  const [prompt, setPrompt] = useState('')
  const [generating, setGenerating] = useState(false)
  const [genProgress, setGenProgress] = useState(0)
  const [result, setResult] = useState<Pipeline | null>(null)
  const [genError, setGenError] = useState('')
  const [refreshing, setRefreshing] = useState(false)

  const load = async () => {
    const [pd, ed] = await Promise.allSettled([api.getPipelines(), api.getExecutions()])
    if (pd.status === 'fulfilled') setPipelines(pd.value.items)
    if (ed.status === 'fulfilled') setExecTotal(ed.value.total)
  }

  useEffect(() => { load() }, [])

  const refresh = async () => { setRefreshing(true); await load(); setRefreshing(false) }

  const generate = async () => {
    if (!prompt.trim()) return
    setGenerating(true); setResult(null); setGenError(''); setGenProgress(0)
    const steps = [15, 35, 55, 75, 90]
    const msgs = ['Parsing requirements...', 'Writing SQL...', 'Building DAG...', 'Saving pipeline...', 'Done!']
    for (let i = 0; i < steps.length; i++) {
      setGenProgress(steps[i])
      await new Promise(r => setTimeout(r, 350))
    }
    try {
      const r = await api.generatePipeline(prompt)
      setResult(r); setGenProgress(100); setPipelines(p => [r, ...p])
    } catch (e: any) {
      setGenError(e.message)
    } finally { setGenerating(false) }
  }

  const active = pipelines.filter(p => p.status === 'active').length
  const successRate = execTotal ? '—' : '—'

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Hero */}
      <div className="bg-gradient-to-r from-indigo-900/40 via-purple-900/20 to-transparent border border-indigo-500/20 rounded-2xl p-6 mb-6 animate-fade-in">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">
              Good day, <span className="text-indigo-400">{user?.username}</span> 👋
            </h1>
            <p className="text-slate-400 text-sm mt-1">
              Your AI-powered data engineering platform is ready.
            </p>
          </div>
          <button onClick={refresh} disabled={refreshing}
            className="btn-secondary flex items-center gap-2 text-sm">
            <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} /> Refresh
          </button>
        </div>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <MetricCard icon={<GitBranch size={20} className="text-indigo-400" />} label="Total Pipelines"
          value={pipelines.length} color="bg-indigo-500/10" />
        <MetricCard icon={<CheckCircle size={20} className="text-emerald-400" />} label="Active Pipelines"
          value={active} color="bg-emerald-500/10" />
        <MetricCard icon={<Activity size={20} className="text-blue-400" />} label="Total Executions"
          value={execTotal} color="bg-blue-500/10" />
        <MetricCard icon={<TrendingUp size={20} className="text-purple-400" />} label="Success Rate"
          value={successRate} color="bg-purple-500/10" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Quick Generator */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Zap size={18} className="text-indigo-400" />
            <h2 className="font-semibold text-white">Quick Pipeline Generator</h2>
          </div>
          <p className="text-xs text-slate-500 mb-3">Click a template or describe your pipeline</p>

          <div className="grid grid-cols-1 gap-2 mb-4">
            {templates.map((t, i) => (
              <button key={i} onClick={() => setPrompt(t)}
                className="text-left text-xs px-3 py-2 rounded-lg bg-indigo-500/5 border border-indigo-500/20 text-slate-400 hover:text-slate-200 hover:border-indigo-500/50 hover:bg-indigo-500/10 transition-all">
                {t}
              </button>
            ))}
          </div>

          <textarea
            value={prompt}
            onChange={e => setPrompt(e.target.value)}
            placeholder="Or describe your pipeline in plain English..."
            rows={3}
            className="input resize-none mb-3"
          />

          {generating && (
            <div className="mb-3">
              <div className="flex justify-between text-xs text-slate-500 mb-1">
                <span>Generating with AI...</span><span>{genProgress}%</span>
              </div>
              <div className="h-1.5 bg-navy-700 rounded-full overflow-hidden">
                <div className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full transition-all duration-300"
                  style={{ width: `${genProgress}%` }} />
              </div>
            </div>
          )}

          {genError && <p className="text-red-400 text-xs mb-3">{genError}</p>}

          <button onClick={generate} disabled={generating || !prompt.trim()} className="btn-primary w-full flex items-center justify-center gap-2">
            {generating ? <><Loader2 size={15} className="animate-spin" /> Generating...</> : <><Zap size={15} /> Generate Pipeline</>}
          </button>

          {result && (
            <div className="mt-4 p-4 bg-emerald-500/5 border border-emerald-500/20 rounded-xl animate-slide-up">
              <p className="text-sm font-semibold text-emerald-400 mb-2">Pipeline created: {result.name}</p>
              <div className="bg-[#0a0f1e] rounded-lg p-3 max-h-40 overflow-y-auto">
                <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono">
                  {result.generated_sql || 'No SQL generated'}
                </pre>
              </div>
              <button onClick={() => navigate('/pipelines')}
                className="mt-3 text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1">
                Open in Pipeline Builder <ChevronRight size={12} />
              </button>
            </div>
          )}
        </div>

        {/* Recent Pipelines */}
        <div className="card">
          <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
            <GitBranch size={18} className="text-slate-400" /> Recent Pipelines
          </h2>
          {pipelines.length === 0 ? (
            <div className="text-center py-10">
              <GitBranch size={32} className="text-slate-700 mx-auto mb-3" />
              <p className="text-slate-500 text-sm">No pipelines yet</p>
              <p className="text-slate-600 text-xs mt-1">Use the generator to create your first one</p>
            </div>
          ) : (
            <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
              {pipelines.map(p => (
                <div key={p.id}
                  onClick={() => navigate('/pipelines')}
                  className="flex items-center gap-3 p-3 rounded-xl bg-[#0a0f1e] border border-[#1e293b] hover:border-indigo-500/30 cursor-pointer transition-all group">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-200 truncate group-hover:text-indigo-300 transition-colors">{p.name}</p>
                    <p className="text-xs text-slate-600 truncate mt-0.5">{p.description || p.pipeline_type}</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <code className="text-[10px] text-slate-600 bg-[#1e293b] px-2 py-0.5 rounded">
                      {p.schedule_interval || 'manual'}
                    </code>
                    <Badge status={p.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
