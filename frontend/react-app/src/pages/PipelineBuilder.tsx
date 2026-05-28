import { useState, useEffect } from 'react'
import { api, Pipeline } from '../api/client'
import { Zap, GitBranch, Play, Trash2, CheckCircle, Loader2, Download, Code2, RefreshCw, XCircle } from 'lucide-react'
import clsx from 'clsx'

type Tab = 'generate' | 'manage' | 'sql'

const TEMPLATES = [
  { label: 'Customer Dedup', prompt: 'Load customer CSV, remove duplicate emails, clean null phone numbers, schedule daily at midnight' },
  { label: 'Incremental Load', prompt: 'Incremental load from orders_staging using updated_at watermark, upsert to orders_warehouse' },
  { label: 'Sales Aggregation', prompt: 'Aggregate weekly sales by product category and region, calculate YoY growth percentage' },
  { label: 'Email Validation', prompt: 'Validate customer emails match RFC 5322 format, move invalid records to dead-letter queue table' },
  { label: 'S3 to Postgres', prompt: 'Load Parquet files from S3 bucket daily, transform and upsert into PostgreSQL fact table' },
]

function Badge({ status }: { status: string }) {
  return <span className={`badge-${status}`}>{status.toUpperCase()}</span>
}

export default function PipelineBuilder() {
  const [tab, setTab] = useState<Tab>('generate')
  const [prompt, setPrompt] = useState('')
  const [schema, setSchema] = useState('')
  const [generating, setGenerating] = useState(false)
  const [progress, setProgress] = useState(0)
  const [progressMsg, setProgressMsg] = useState('')
  const [result, setResult] = useState<Pipeline | null>(null)
  const [error, setError] = useState('')
  const [outTab, setOutTab] = useState<'sql' | 'dag' | 'config'>('sql')

  const [pipelines, setPipelines] = useState<Pipeline[]>([])
  const [loading, setLoading] = useState(false)
  const [runningId, setRunningId] = useState<string | null>(null)
  const [toast, setToast] = useState<{ msg: string; ok: boolean } | null>(null)

  const showToast = (msg: string, ok: boolean) => {
    setToast({ msg, ok })
    setTimeout(() => setToast(null), 4000)
  }

  const [sqlPrompt, setSqlPrompt] = useState('')
  const [sqlSchema, setSqlSchema] = useState('')
  const [sqlResult, setSqlResult] = useState('')
  const [sqlLoading, setSqlLoading] = useState(false)

  useEffect(() => { if (tab === 'manage') loadPipelines() }, [tab])

  const loadPipelines = async () => {
    setLoading(true)
    try { const d = await api.getPipelines(); setPipelines(d.items) }
    catch {} finally { setLoading(false) }
  }

  const generate = async () => {
    if (!prompt.trim()) return
    setGenerating(true); setResult(null); setError(''); setProgress(0)
    const steps: [number, string][] = [
      [20, 'Analyzing requirements...'],
      [40, 'Identifying transformations...'],
      [60, 'Writing SQL...'],
      [80, 'Building Airflow DAG...'],
      [95, 'Saving pipeline...'],
    ]
    for (const [p, m] of steps) {
      setProgress(p); setProgressMsg(m)
      await new Promise(r => setTimeout(r, 380))
    }
    try {
      const src = schema.trim() ? JSON.parse(schema) : undefined
      const r = await api.generatePipeline(prompt, src)
      setResult(r); setProgress(100); setProgressMsg('Done!')
    } catch (e: any) {
      setError(e.message)
    } finally { setGenerating(false) }
  }

  const activate = async (id: string) => {
    try {
      await api.activatePipeline(id)
      showToast('Pipeline activated — it is now scheduled!', true)
      loadPipelines()
    } catch (e: any) {
      showToast(e.message || 'Failed to activate', false)
    }
  }
  const run = async (id: string) => {
    if (runningId) return
    setRunningId(id)
    try {
      await api.executePipeline(id)
      showToast('Run request submitted — waiting for admin approval.', true)
    } catch (e: any) {
      showToast(`Run failed: ${e.message || 'Unknown error'}`, false)
    } finally {
      setRunningId(null)
    }
  }
  const del = async (id: string) => {
    if (!confirm('Delete this pipeline?')) return
    try {
      await api.deletePipeline(id)
      showToast('Pipeline deleted.', true)
      loadPipelines()
    } catch (e: any) {
      showToast(e.message || 'Failed to delete', false)
    }
  }

  const genSql = async () => {
    if (!sqlPrompt.trim()) return
    setSqlLoading(true); setSqlResult('')
    try {
      const src = sqlSchema.trim() ? JSON.parse(sqlSchema) : undefined
      const r = await api.generateSql(sqlPrompt, src)
      setSqlResult(r.sql)
    } catch (e: any) { setSqlResult(`-- Error: ${e.message}`) }
    finally { setSqlLoading(false) }
  }

  const tabs: { id: Tab; icon: React.ReactNode; label: string }[] = [
    { id: 'generate', icon: <Zap size={15} />, label: 'AI Generate' },
    { id: 'manage',   icon: <GitBranch size={15} />, label: 'My Pipelines' },
    { id: 'sql',      icon: <Code2 size={15} />, label: 'SQL Playground' },
  ]

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Toast */}
      {toast && (
        <div className={`fixed top-5 right-5 z-50 flex items-center gap-3 px-4 py-3 rounded-xl shadow-2xl border text-sm font-medium animate-slide-up
          ${toast.ok ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' : 'bg-red-500/10 border-red-500/30 text-red-300'}`}>
          {toast.ok ? <CheckCircle size={16} /> : <XCircle size={16} />}
          {toast.msg}
        </div>
      )}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Pipeline Builder</h1>
        <p className="text-slate-400 text-sm mt-1">Generate ETL pipelines from plain English. No SQL expertise needed.</p>
      </div>

      {/* Tab bar */}
      <div className="flex gap-1 bg-[#0f172a] border border-[#1e293b] rounded-xl p-1 w-fit mb-6">
        {tabs.map(({ id, icon, label }) => (
          <button key={id} onClick={() => setTab(id)}
            className={clsx('flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all',
              tab === id ? 'bg-indigo-500 text-white shadow-lg shadow-indigo-500/20' : 'text-slate-500 hover:text-slate-300')}>
            {icon}{label}
          </button>
        ))}
      </div>

      {/* ── AI GENERATE ── */}
      {tab === 'generate' && (
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <div className="lg:col-span-3 space-y-4">
            <div className="card">
              <h3 className="font-semibold text-white mb-3">Quick-start Templates</h3>
              <div className="grid grid-cols-1 gap-2">
                {TEMPLATES.map(t => (
                  <button key={t.label} onClick={() => setPrompt(t.prompt)}
                    className="text-left px-3 py-2.5 rounded-lg border border-[#334155] bg-[#0f172a] hover:border-indigo-500/50 hover:bg-indigo-500/5 transition-all group">
                    <span className="text-xs font-semibold text-indigo-400 group-hover:text-indigo-300">{t.label}</span>
                    <p className="text-xs text-slate-500 mt-0.5 group-hover:text-slate-400 line-clamp-1">{t.prompt}</p>
                  </button>
                ))}
              </div>
            </div>

            <div className="card">
              <h3 className="font-semibold text-white mb-3">Pipeline Description</h3>
              <textarea value={prompt} onChange={e => setPrompt(e.target.value)} rows={5}
                placeholder="Describe your ETL pipeline in natural language...&#10;Example: Load customer CSV from S3, remove duplicate emails, standardize phone numbers to E.164 format, load to PostgreSQL daily at midnight"
                className="input resize-none" />
            </div>
          </div>

          <div className="lg:col-span-2 space-y-4">
            <div className="card">
              <h3 className="font-semibold text-white mb-3">Schema Hint (optional)</h3>
              <p className="text-xs text-slate-500 mb-2">Provide source schema as JSON for better SQL generation</p>
              <textarea value={schema} onChange={e => setSchema(e.target.value)} rows={5}
                placeholder={'{\n  "email": "text",\n  "phone": "text",\n  "created_at": "timestamp"\n}'}
                className="input resize-none font-mono text-xs" />
            </div>

            <button onClick={generate} disabled={generating || !prompt.trim()}
              className="btn-primary w-full flex items-center justify-center gap-2 py-3">
              {generating ? <><Loader2 size={16} className="animate-spin" />{progressMsg}</> : <><Zap size={16} />Generate Pipeline with AI</>}
            </button>

            {generating && (
              <div className="card">
                <div className="flex justify-between text-xs text-slate-400 mb-2"><span>{progressMsg}</span><span>{progress}%</span></div>
                <div className="h-2 bg-[#1e293b] rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full transition-all duration-500"
                    style={{ width: `${progress}%` }} />
                </div>
              </div>
            )}

            {error && <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">{error}</div>}
          </div>

          {result && (
            <div className="lg:col-span-5 card animate-slide-up">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <div className="flex items-center gap-3">
                    <CheckCircle size={18} className="text-emerald-400" />
                    <h3 className="font-semibold text-white">{result.name}</h3>
                    <Badge status={result.status} />
                  </div>
                  <div className="flex gap-4 mt-1.5">
                    {[['Type', result.pipeline_type], ['Schedule', result.schedule_interval || 'manual']].map(([k, v]) => (
                      <span key={k} className="text-xs text-slate-500">{k}: <code className="text-slate-300 bg-[#1e293b] px-1.5 py-0.5 rounded">{v}</code></span>
                    ))}
                  </div>
                </div>
                <button onClick={async () => { await api.activatePipeline(result.id); setResult({ ...result, status: 'active' }) }}
                  disabled={result.status === 'active'}
                  className="btn-primary flex items-center gap-2 text-sm">
                  <Play size={14} /> {result.status === 'active' ? 'Active' : 'Activate'}
                </button>
              </div>

              <div className="flex gap-1 mb-3">
                {(['sql', 'dag', 'config'] as const).map(t => (
                  <button key={t} onClick={() => setOutTab(t)}
                    className={clsx('px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                      outTab === t ? 'bg-indigo-500 text-white' : 'text-slate-500 hover:text-slate-300 bg-[#1e293b]')}>
                    {t === 'sql' ? 'Generated SQL' : t === 'dag' ? 'Airflow DAG' : 'Pipeline Config'}
                  </button>
                ))}
              </div>

              <div className="relative bg-[#0a0f1e] rounded-xl border border-[#1e293b] overflow-hidden">
                <div className="flex items-center justify-between px-4 py-2 border-b border-[#1e293b]">
                  <span className="text-xs text-slate-600">{outTab === 'sql' ? 'query.sql' : outTab === 'dag' ? 'dag.py' : 'config.json'}</span>
                  {outTab !== 'config' && (
                    <button onClick={() => {
                      const txt = outTab === 'sql' ? result.generated_sql : result.generated_dag_code
                      const a = document.createElement('a')
                      a.href = URL.createObjectURL(new Blob([txt || ''], { type: 'text/plain' }))
                      a.download = outTab === 'sql' ? `${result.name}.sql` : `${result.name}_dag.py`
                      a.click()
                    }} className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-300">
                      <Download size={12} /> Download
                    </button>
                  )}
                </div>
                <pre className="p-4 text-xs text-slate-300 font-mono overflow-x-auto max-h-80 overflow-y-auto leading-relaxed">
                  {outTab === 'sql' ? (result.generated_sql || '-- No SQL generated')
                    : outTab === 'dag' ? (result.generated_dag_code || '# No DAG generated')
                    : JSON.stringify({ id: result.id, name: result.name, pipeline_type: result.pipeline_type, schedule_interval: result.schedule_interval }, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── MANAGE ── */}
      {tab === 'manage' && (
        <div>
          <div className="flex items-center justify-between mb-4">
            <p className="text-sm text-slate-400">{pipelines.length} pipeline{pipelines.length !== 1 ? 's' : ''}</p>
            <button onClick={loadPipelines} disabled={loading} className="btn-secondary flex items-center gap-2 text-sm">
              <RefreshCw size={13} className={loading ? 'animate-spin' : ''} /> Refresh
            </button>
          </div>
          {loading ? (
            <div className="flex items-center justify-center py-16"><Loader2 size={24} className="animate-spin text-indigo-500" /></div>
          ) : pipelines.length === 0 ? (
            <div className="card text-center py-16">
              <GitBranch size={40} className="text-slate-700 mx-auto mb-3" />
              <p className="text-slate-400">No pipelines yet</p>
              <button onClick={() => setTab('generate')} className="btn-primary mt-4 text-sm">Generate your first pipeline</button>
            </div>
          ) : (
            <div className="space-y-3">
              {pipelines.map(p => (
                <div key={p.id} className="card hover:border-indigo-500/20 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 flex-wrap">
                        <h3 className="font-semibold text-white">{p.name}</h3>
                        <Badge status={p.status} />
                        <code className="text-xs text-slate-500 bg-[#0f172a] px-2 py-0.5 rounded">{p.pipeline_type}</code>
                      </div>
                      {p.description && <p className="text-sm text-slate-500 mt-1 truncate">{p.description}</p>}
                      <p className="text-xs text-slate-600 mt-1">Schedule: {p.schedule_interval || 'manual'}</p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {p.status !== 'active' && (
                        <button onClick={() => activate(p.id)} className="btn-secondary text-xs flex items-center gap-1.5">
                          <CheckCircle size={13} /> Activate
                        </button>
                      )}
                      {p.status === 'active' && (
                        <button onClick={() => run(p.id)}
                          disabled={runningId === p.id}
                          className="btn-secondary text-xs flex items-center gap-1.5 text-emerald-400 hover:text-emerald-300 disabled:opacity-50 disabled:cursor-not-allowed">
                          {runningId === p.id
                            ? <><Loader2 size={13} className="animate-spin" /> Submitting…</>
                            : <><Play size={13} /> Request Run</>}
                        </button>
                      )}
                      <button onClick={() => del(p.id)} className="p-2 rounded-lg text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-all">
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                  {p.generated_sql && (
                    <details className="mt-3">
                      <summary className="text-xs text-slate-500 cursor-pointer hover:text-slate-300">View SQL</summary>
                      <pre className="mt-2 text-xs text-slate-400 bg-[#0a0f1e] p-3 rounded-lg overflow-x-auto font-mono max-h-40">{p.generated_sql}</pre>
                    </details>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── SQL PLAYGROUND ── */}
      {tab === 'sql' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="space-y-4">
            <div className="card">
              <h3 className="font-semibold text-white mb-3">What SQL do you need?</h3>
              <textarea value={sqlPrompt} onChange={e => setSqlPrompt(e.target.value)} rows={5}
                placeholder="Remove duplicate customer records by email, keeping the most recent entry..."
                className="input resize-none" />
            </div>
            <div className="card">
              <h3 className="font-semibold text-white mb-2 text-sm">Schema (optional JSON)</h3>
              <textarea value={sqlSchema} onChange={e => setSqlSchema(e.target.value)} rows={4}
                placeholder={'{"email": "text", "created_at": "timestamp"}'}
                className="input resize-none font-mono text-xs" />
            </div>
            <button onClick={genSql} disabled={sqlLoading || !sqlPrompt.trim()} className="btn-primary w-full flex items-center justify-center gap-2">
              {sqlLoading ? <><Loader2 size={15} className="animate-spin" /> Generating...</> : <><Code2 size={15} /> Generate SQL</>}
            </button>
          </div>
          <div className="card">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-white text-sm">Generated SQL</h3>
              {sqlResult && (
                <button onClick={() => {
                  const a = document.createElement('a')
                  a.href = URL.createObjectURL(new Blob([sqlResult], { type: 'text/plain' }))
                  a.download = 'query.sql'; a.click()
                }} className="text-xs text-slate-500 hover:text-slate-300 flex items-center gap-1">
                  <Download size={12} /> Download
                </button>
              )}
            </div>
            <pre className="text-xs text-slate-300 font-mono bg-[#0a0f1e] rounded-xl p-4 min-h-64 overflow-auto whitespace-pre-wrap border border-[#1e293b]">
              {sqlResult || '-- SQL will appear here after generation'}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
