import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { api } from '../api/client'
import { Zap, Eye, EyeOff, AlertCircle, UserCheck } from 'lucide-react'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [tab, setTab] = useState<'login' | 'register'>('login')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  // Login form
  const [lUser, setLUser] = useState('')
  const [lPass, setLPass] = useState('')

  // Register form
  const [rUser, setRUser] = useState('')
  const [rEmail, setREmail] = useState('')
  const [rPass, setRPass] = useState('')
  const [rName, setRName] = useState('')

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(''); setLoading(true)
    try {
      await login(lUser, lPass)
      navigate('/', { replace: true })
    } catch (err: any) {
      setError(err.message || 'Invalid credentials')
    } finally { setLoading(false) }
  }

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(''); setLoading(true)
    try {
      await api.register(rUser, rEmail, rPass, rName)
      setSuccess('Account created! Please sign in.')
      setTab('login'); setLUser(rUser)
    } catch (err: any) {
      setError(err.message || 'Registration failed')
    } finally { setLoading(false) }
  }

  const fillDemo = (type: 'admin' | 'engineer') => {
    setTab('login')
    setLUser(type)
    setLPass(type === 'admin' ? 'AdminPass123!' : 'EngineerPass123!')
  }

  return (
    <div className="min-h-screen bg-[#0a0f1e] flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background glow */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl" />
      </div>

      <div className="w-full max-w-md relative animate-fade-in">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl shadow-2xl shadow-indigo-500/30 mb-4">
            <Zap size={28} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">AI-Powered ETL Copilot</h1>
          <p className="text-slate-400 text-sm mt-1">Enterprise-grade AI data engineering</p>
        </div>

        {/* Card */}
        <div className="bg-[#0f172a] border border-[#1e293b] rounded-2xl shadow-2xl overflow-hidden">
          {/* Tabs */}
          <div className="flex border-b border-[#1e293b]">
            {(['login', 'register'] as const).map(t => (
              <button
                key={t}
                onClick={() => { setTab(t); setError(''); setSuccess('') }}
                className={`flex-1 py-4 text-sm font-semibold transition-colors ${
                  tab === t ? 'text-indigo-400 border-b-2 border-indigo-500' : 'text-slate-500 hover:text-slate-300'
                }`}
              >
                {t === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            ))}
          </div>

          <div className="p-6">
            {error && (
              <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-3 mb-4 text-red-400 text-sm">
                <AlertCircle size={15} /> {error}
              </div>
            )}
            {success && (
              <div className="flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-4 py-3 mb-4 text-emerald-400 text-sm">
                <UserCheck size={15} /> {success}
              </div>
            )}

            {tab === 'login' ? (
              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label className="label">Username or Email</label>
                  <input className="input" value={lUser} onChange={e => setLUser(e.target.value)}
                    placeholder="admin" autoComplete="username" required />
                </div>
                <div>
                  <label className="label">Password</label>
                  <div className="relative">
                    <input className="input pr-10" type={showPass ? 'text' : 'password'}
                      value={lPass} onChange={e => setLPass(e.target.value)}
                      placeholder="••••••••" autoComplete="current-password" required />
                    <button type="button" onClick={() => setShowPass(!showPass)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300">
                      {showPass ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </div>
                <button type="submit" disabled={loading} className="btn-primary w-full mt-2">
                  {loading ? 'Signing in...' : 'Sign In'}
                </button>
              </form>
            ) : (
              <form onSubmit={handleRegister} className="space-y-3">
                <div>
                  <label className="label">Username</label>
                  <input className="input" value={rUser} onChange={e => setRUser(e.target.value)}
                    placeholder="john_doe" pattern="^[a-zA-Z0-9_\-]+$"
                    title="Letters, numbers, _ and - only" required />
                </div>
                <div>
                  <label className="label">Email</label>
                  <input className="input" type="email" value={rEmail} onChange={e => setREmail(e.target.value)}
                    placeholder="you@company.com" required />
                </div>
                <div>
                  <label className="label">Password</label>
                  <input className="input" type="password" value={rPass} onChange={e => setRPass(e.target.value)}
                    placeholder="Min 8 chars, 1 uppercase, 1 digit" minLength={8} required />
                </div>
                <div>
                  <label className="label">Full Name <span className="text-slate-600">(optional)</span></label>
                  <input className="input" value={rName} onChange={e => setRName(e.target.value)} placeholder="John Doe" />
                </div>
                <button type="submit" disabled={loading} className="btn-primary w-full mt-1">
                  {loading ? 'Creating account...' : 'Create Account'}
                </button>
              </form>
            )}

            {/* Demo accounts */}
            <div className="mt-5 pt-4 border-t border-[#1e293b]">
              <p className="text-xs text-slate-600 text-center mb-3">Quick demo access</p>
              <div className="grid grid-cols-2 gap-2">
                <button onClick={() => fillDemo('admin')}
                  className="btn-secondary text-xs py-2 text-center">
                  ⚡ Admin Account
                </button>
                <button onClick={() => fillDemo('engineer')}
                  className="btn-secondary text-xs py-2 text-center">
                  🔧 Engineer Account
                </button>
              </div>
              <p className="text-[10px] text-slate-600 text-center mt-2">
                Fills credentials automatically — just click Sign In
              </p>
            </div>
          </div>
        </div>

        <p className="text-center text-xs text-slate-700 mt-4">
          ETL Copilot v1.0 &bull; Powered by Gemini AI
        </p>
      </div>
    </div>
  )
}
