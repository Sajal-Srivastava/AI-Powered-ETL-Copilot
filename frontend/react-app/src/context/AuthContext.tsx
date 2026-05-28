import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { api } from '../api/client'

interface User { id: string; username: string; role: string; email: string; full_name: string }
interface AuthCtx {
  user: User | null
  token: string | null
  login: (u: string, p: string) => Promise<void>
  logout: () => void
  loading: boolean
}

const Ctx = createContext<AuthCtx>(null!)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'))
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(!!token)

  useEffect(() => {
    if (token) {
      api.me()
        .then(setUser)
        .catch(() => { localStorage.removeItem('token'); setToken(null) })
        .finally(() => setLoading(false))
    }
  }, [token])

  const login = async (u: string, p: string) => {
    const res = await api.login(u, p)
    localStorage.setItem('token', res.access_token)
    setToken(res.access_token)
    const me = await api.me()
    setUser(me)
    setLoading(false)
  }

  const logout = () => {
    localStorage.removeItem('token')
    setToken(null)
    setUser(null)
  }

  return <Ctx.Provider value={{ user, token, login, logout, loading }}>{children}</Ctx.Provider>
}
