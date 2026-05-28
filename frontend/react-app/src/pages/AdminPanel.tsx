import { useState, useEffect, useCallback } from 'react'
import { api, User, Pipeline, Execution } from '../api/client'
import {
  Shield, Users, GitBranch, RefreshCw, Loader2,
  CheckCircle, XCircle, Clock, UserPlus, Trash2
} from 'lucide-react'
import clsx from 'clsx'

const ROLES = ['admin', 'engineer', 'analyst'] as const
type Role = typeof ROLES[number]

const ROLE_COLORS: Record<Role, string> = {
  admin:    'bg-indigo-500/10 text-indigo-300 border-indigo-500/30',
  engineer: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  analyst:  'bg-amber-500/10 text-amber-300 border-amber-500/30',
}

const STATUS_COLORS: Record<string, string> = {
  active:            'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  draft:             'bg-slate-700/50 text-slate-400 border-slate-600',
  pending_approval:  'bg-amber-500/10 text-amber-300 border-amber-500/30',
  running:           'bg-blue-500/10 text-blue-300 border-blue-500/30',
  success:           'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  failed:            'bg-red-500/10 text-red-300 border-red-500/30',
  rejected:          'bg-rose-500/10 text-rose-300 border-rose-500/30',
}

type Tab = 'approvals' | 'users' | 'pipelines'

// ── Types ──────────────────────────────────────────────────────────────────
interface Collaborator {
  id: string
  pipeline_id: string
  user_id: string
  assigned_by?: string
  created_at: string
}

export default function AdminPanel() {
  const [tab, setTab] = useState<Tab>('approvals')
  const [users, setUsers] = useState<User[]>([])
  const [pipelines, setPipelines] = useState<Pipeline[]>([])
  const [approvals, setApprovals] = useState<Execution[]>([])
  const [loading, setLoading] = useState(false)
  const [actionId, setActionId] = useState<string | null>(null)
  const [toast, setToast] = useState<{ msg: string; ok: boolean } | null>(null)

  // ── Assignment modal state ────────────────────────────────────────────────
  const [assignPipeline, setAssignPipeline] = useState<Pipeline | null>(null)
  const [collabs, setCollabs] = useState<Collaborator[]>([])
  const [assignUserId, setAssignUserId] = useState('')

  const showToast = (msg: string, ok: boolean) => {
    setToast({ msg, ok })
    setTimeout(() => setToast(null), 3500)
  }

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [u, p, a] = await Promise.all([
        api.getUsers(),
        api.getAllPipelines(),
        api.getPendingApprovals(),
      ])
      setUsers(u.items)
      setPipelines(p.items)
      setApprovals(a)
    } catch (e: unknown) {
      showToast('Failed to load data', false)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadData() }, [loadData])

  // ── Role change ────────────────────────────────────────────────────────────
  const handleRoleChange = async (userId: string, role: string) => {
    try {
      const updated = await api.changeUserRole(userId, role)
      setUsers(prev => prev.map(u => u.id === userId ? { ...u, role: updated.role } : u))
      showToast('Role updated', true)
    } catch (e: unknown) {
      showToast('Failed to update role', false)
    }
  }

  // ── Approval actions ──────────────────────────────────────────────────────
  const handleApprove = async (executionId: string) => {
    setActionId(executionId)
    try {
      await api.approveExecution(executionId)
      setApprovals(prev => prev.filter(e => e.id !== executionId))
      showToast('Execution approved and triggered', true)
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Approve failed', false)
    } finally {
      setActionId(null)
    }
  }

  const handleReject = async (executionId: string) => {
    setActionId(executionId)
    try {
      await api.rejectExecution(executionId)
      setApprovals(prev => prev.filter(e => e.id !== executionId))
      showToast('Execution rejected', true)
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Reject failed', false)
    } finally {
      setActionId(null)
    }
  }

  // ── Collaborator modal ────────────────────────────────────────────────────
  const openAssign = async (pipeline: Pipeline) => {
    setAssignPipeline(pipeline)
    setAssignUserId('')
    try {
      const data = await api.getPipelineCollaborators(pipeline.id)
      setCollabs(data as unknown as Collaborator[])
    } catch {
      setCollabs([])
    }
  }

  const handleAddCollab = async () => {
    if (!assignPipeline || !assignUserId.trim()) return
    try {
      const c = await api.addCollaborator(assignPipeline.id, assignUserId.trim())
      setCollabs(prev => [...prev, c as unknown as Collaborator])
      setAssignUserId('')
      showToast('User assigned to pipeline', true)
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Assignment failed', false)
    }
  }

  const handleRemoveCollab = async (userId: string) => {
    if (!assignPipeline) return
    try {
      await api.removeCollaborator(assignPipeline.id, userId)
      setCollabs(prev => prev.filter(c => c.user_id !== userId))
      showToast('Collaborator removed', true)
    } catch (e: unknown) {
      showToast(e instanceof Error ? e.message : 'Remove failed', false)
    }
  }

  // helpers
  const getUserName = (userId: string) =>
    users.find(u => u.id === userId)?.username ?? userId.slice(0, 8) + '…'

  const getPipelineName = (pipelineId: string) =>
    pipelines.find(p => p.id === pipelineId)?.name ?? pipelineId.slice(0, 8) + '…'

  // ── Stats ──────────────────────────────────────────────────────────────────
  const roleCount = (role: string) => users.filter(u => u.role === role).length
  const pipelinesByStatus = (s: string) => pipelines.filter(p => p.status === s).length

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Toast */}
      {toast && (
        <div className={clsx(
          'fixed top-4 right-4 z-50 px-5 py-3 rounded-xl shadow-xl text-sm font-medium flex items-center gap-2',
          toast.ok ? 'bg-emerald-500 text-white' : 'bg-red-500 text-white'
        )}>
          {toast.ok ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
          {toast.msg}
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Shield className="w-7 h-7 text-indigo-400" />
          <div>
            <h1 className="text-2xl font-bold text-white">Admin Panel</h1>
            <p className="text-slate-400 text-sm">Manage users, approve executions, assign collaborators</p>
          </div>
        </div>
        <button onClick={loadData} disabled={loading} className="btn-secondary flex items-center gap-2">
          <RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} />
          Refresh
        </button>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: 'Total Users', value: users.length, color: 'text-white' },
          { label: 'Admins', value: roleCount('admin'), color: 'text-indigo-400' },
          { label: 'Engineers', value: roleCount('engineer'), color: 'text-emerald-400' },
          { label: 'Analysts', value: roleCount('analyst'), color: 'text-amber-400' },
          { label: 'Pending Approvals', value: approvals.length, color: approvals.length > 0 ? 'text-amber-400' : 'text-slate-400' },
        ].map(s => (
          <div key={s.label} className="card text-center py-3">
            <div className={clsx('text-2xl font-bold', s.color)}>{s.value}</div>
            <div className="text-xs text-slate-500 mt-1">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-slate-700/50">
        {([
          { id: 'approvals', label: 'Pending Approvals', icon: Clock, badge: approvals.length },
          { id: 'users',     label: 'User Management',   icon: Users },
          { id: 'pipelines', label: 'All Pipelines',     icon: GitBranch },
        ] as const).map(t => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={clsx(
              'flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors',
              tab === t.id
                ? 'border-indigo-500 text-indigo-400'
                : 'border-transparent text-slate-400 hover:text-slate-300'
            )}
          >
            <t.icon className="w-4 h-4" />
            {t.label}
            {t.badge != null && t.badge > 0 && (
              <span className="ml-1 bg-amber-500 text-black text-xs font-bold rounded-full px-1.5 py-0.5 leading-none">
                {t.badge}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* ── TAB: Pending Approvals ─────────────────────────────────────────── */}
      {tab === 'approvals' && (
        <div className="card overflow-hidden">
          {approvals.length === 0 ? (
            <div className="text-center py-16 text-slate-500">
              <CheckCircle className="w-12 h-12 mx-auto mb-3 text-emerald-500/50" />
              <p className="font-medium text-slate-400">No pending approvals</p>
              <p className="text-sm mt-1">All pipeline run requests have been reviewed.</p>
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-700/50 text-left text-slate-400 text-xs uppercase tracking-wide">
                  <th className="py-3 px-4">Pipeline</th>
                  <th className="py-3 px-4">Requested By</th>
                  <th className="py-3 px-4">Requested At</th>
                  <th className="py-3 px-4">Execution ID</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/30">
                {approvals.map(exec => (
                  <tr key={exec.id} className="hover:bg-slate-700/20 transition-colors">
                    <td className="py-3 px-4 font-medium text-white">
                      {getPipelineName(exec.pipeline_id)}
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {exec.triggered_by ? getUserName(exec.triggered_by) : '—'}
                    </td>
                    <td className="py-3 px-4 text-slate-400">
                      {exec.created_at ? new Date(exec.created_at).toLocaleString() : '—'}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-500">
                      {exec.id.slice(0, 8)}…
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => handleApprove(exec.id)}
                          disabled={actionId === exec.id}
                          className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium rounded-lg transition-colors disabled:opacity-50"
                        >
                          {actionId === exec.id
                            ? <Loader2 className="w-3 h-3 animate-spin" />
                            : <CheckCircle className="w-3 h-3" />}
                          Approve & Run
                        </button>
                        <button
                          onClick={() => handleReject(exec.id)}
                          disabled={actionId === exec.id}
                          className="flex items-center gap-1.5 px-3 py-1.5 bg-red-700 hover:bg-red-600 text-white text-xs font-medium rounded-lg transition-colors disabled:opacity-50"
                        >
                          <XCircle className="w-3 h-3" />
                          Reject
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ── TAB: User Management ──────────────────────────────────────────── */}
      {tab === 'users' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700/50 text-left text-slate-400 text-xs uppercase tracking-wide">
                <th className="py-3 px-4">Username</th>
                <th className="py-3 px-4">Email</th>
                <th className="py-3 px-4">Role</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Joined</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/30">
              {users.map(user => (
                <tr key={user.id} className="hover:bg-slate-700/20 transition-colors">
                  <td className="py-3 px-4">
                    <span className="font-medium text-white">{user.username}</span>
                    {user.full_name && (
                      <span className="text-slate-500 text-xs ml-2">{user.full_name}</span>
                    )}
                  </td>
                  <td className="py-3 px-4 text-slate-300 text-xs">{user.email}</td>
                  <td className="py-3 px-4">
                    <select
                      value={user.role}
                      onChange={e => handleRoleChange(user.id, e.target.value)}
                      className={clsx(
                        'text-xs font-medium rounded-lg px-2 py-1 border bg-transparent cursor-pointer transition-colors',
                        ROLE_COLORS[user.role as Role] ?? 'text-slate-300 border-slate-600'
                      )}
                    >
                      {ROLES.map(r => <option key={r} value={r} className="bg-slate-800">{r}</option>)}
                    </select>
                  </td>
                  <td className="py-3 px-4">
                    <span className={clsx(
                      'text-xs px-2 py-0.5 rounded-full border',
                      user.is_active
                        ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                        : 'bg-red-500/10 text-red-300 border-red-500/30'
                    )}>
                      {user.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-500 text-xs">
                    {new Date(user.created_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* ── TAB: All Pipelines ─────────────────────────────────────────────── */}
      {tab === 'pipelines' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700/50 text-left text-slate-400 text-xs uppercase tracking-wide">
                <th className="py-3 px-4">Pipeline Name</th>
                <th className="py-3 px-4">Owner</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Schedule</th>
                <th className="py-3 px-4">Created</th>
                <th className="py-3 px-4 text-right">Assign</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/30">
              {pipelines.map(p => (
                <tr key={p.id} className="hover:bg-slate-700/20 transition-colors">
                  <td className="py-3 px-4 font-medium text-white">{p.name}</td>
                  <td className="py-3 px-4 text-slate-400 text-xs font-mono">{p.id.slice(0, 8)}…</td>
                  <td className="py-3 px-4">
                    <span className={clsx(
                      'text-xs px-2 py-0.5 rounded-full border',
                      STATUS_COLORS[p.status] ?? 'text-slate-300 border-slate-600'
                    )}>
                      {p.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-400 text-xs">{p.schedule_interval ?? '—'}</td>
                  <td className="py-3 px-4 text-slate-500 text-xs">
                    {new Date(p.created_at).toLocaleDateString()}
                  </td>
                  <td className="py-3 px-4 text-right">
                    <button
                      onClick={() => openAssign(p)}
                      className="flex items-center gap-1.5 ml-auto px-3 py-1.5 bg-indigo-700 hover:bg-indigo-600 text-white text-xs font-medium rounded-lg transition-colors"
                    >
                      <UserPlus className="w-3 h-3" />
                      Assign Users
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* ── Assignment Modal ──────────────────────────────────────────────── */}
      {assignPipeline && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-800 border border-slate-700 rounded-2xl shadow-2xl w-full max-w-lg">
            <div className="flex items-center justify-between p-5 border-b border-slate-700">
              <div>
                <h2 className="text-white font-semibold">Assign Collaborators</h2>
                <p className="text-slate-400 text-xs mt-0.5">{assignPipeline.name}</p>
              </div>
              <button onClick={() => setAssignPipeline(null)} className="text-slate-400 hover:text-white">
                <XCircle className="w-5 h-5" />
              </button>
            </div>
            <div className="p-5 space-y-4">
              {/* Add user */}
              <div>
                <label className="label">Assign user by ID</label>
                <div className="flex gap-2">
                  <select
                    className="input flex-1"
                    value={assignUserId}
                    onChange={e => setAssignUserId(e.target.value)}
                  >
                    <option value="">Select a user…</option>
                    {users
                      .filter(u => !collabs.some(c => c.user_id === u.id))
                      .map(u => (
                        <option key={u.id} value={u.id}>{u.username} ({u.role})</option>
                      ))
                    }
                  </select>
                  <button
                    onClick={handleAddCollab}
                    disabled={!assignUserId}
                    className="btn-primary flex items-center gap-1.5 disabled:opacity-50"
                  >
                    <UserPlus className="w-4 h-4" />
                    Add
                  </button>
                </div>
              </div>

              {/* Current collaborators */}
              <div>
                <p className="text-xs text-slate-400 uppercase tracking-wide mb-2">
                  Current Collaborators ({collabs.length})
                </p>
                {collabs.length === 0 ? (
                  <p className="text-slate-500 text-sm">No collaborators yet.</p>
                ) : (
                  <div className="space-y-2">
                    {collabs.map(c => (
                      <div key={c.id} className="flex items-center justify-between bg-slate-700/30 rounded-lg px-3 py-2">
                        <div>
                          <span className="text-white text-sm font-medium">{getUserName(c.user_id)}</span>
                          <span className="text-slate-500 text-xs ml-2">assigned by {c.assigned_by ? getUserName(c.assigned_by) : '—'}</span>
                        </div>
                        <button
                          onClick={() => handleRemoveCollab(c.user_id)}
                          className="text-red-400 hover:text-red-300 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
