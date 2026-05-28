import { useState, useEffect } from 'react'
import { api, Dataset } from '../api/client'
import { Database, RefreshCw, Loader2, FileText, BarChart2, Hash } from 'lucide-react'

export default function DatasetManager() {
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => { load() }, [])

  const load = async () => {
    setLoading(true)
    try { const d = await api.getDatasets(); setDatasets(d.items) }
    catch {} finally { setLoading(false) }
  }

  const fmt = (bytes?: number) => {
    if (!bytes) return '—'
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Dataset Manager</h1>
          <p className="text-slate-400 text-sm mt-1">Browse and manage your registered data sources</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={13} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <Loader2 size={28} className="animate-spin text-indigo-500" />
        </div>
      ) : datasets.length === 0 ? (
        <div className="card text-center py-20">
          <Database size={48} className="text-slate-700 mx-auto mb-4" />
          <p className="text-slate-400 font-medium">No datasets registered</p>
          <p className="text-slate-600 text-sm mt-1">Datasets are created automatically when you run a pipeline</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {datasets.map(d => (
            <div key={d.id} className="card hover:border-indigo-500/20 transition-all group">
              <div className="flex items-start gap-3 mb-4">
                <div className="w-10 h-10 rounded-xl bg-blue-500/10 flex items-center justify-center shrink-0">
                  <FileText size={18} className="text-blue-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-white truncate group-hover:text-indigo-300 transition-colors">{d.name}</p>
                  <span className="inline-flex items-center mt-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-800 text-slate-400 border border-slate-700">
                    {d.format?.toUpperCase() || 'UNKNOWN'}
                  </span>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { icon: Hash, label: 'Rows', value: d.row_count?.toLocaleString() || '—' },
                  { icon: BarChart2, label: 'Columns', value: d.column_count ?? '—' },
                  { icon: FileText, label: 'Size', value: fmt(d.file_size_bytes) },
                ].map(({ icon: Icon, label, value }) => (
                  <div key={label} className="bg-[#0a0f1e] rounded-lg p-2.5 text-center">
                    <p className="text-sm font-bold text-slate-200">{value}</p>
                    <p className="text-[10px] text-slate-600 mt-0.5">{label}</p>
                  </div>
                ))}
              </div>
              <p className="text-xs text-slate-600 mt-3">
                Added {new Date(d.created_at).toLocaleDateString()}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
