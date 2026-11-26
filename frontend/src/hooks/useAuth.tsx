import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, tokens } from '../api/client'
import type { Role, User } from '../types'

interface AuthState {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  isStaff: boolean
  hasRole: (...roles: Role[]) => boolean
}

const Ctx = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(!!tokens.access)

  const logout = useCallback(() => { tokens.clear(); setUser(null) }, [])

  useEffect(() => {
    if (!tokens.access) return
    api.get<User>('/auth/me/').then(setUser).catch(logout).finally(() => setLoading(false))
  }, [logout])

  useEffect(() => {
    window.addEventListener('lt:unauthorized', logout)
    return () => window.removeEventListener('lt:unauthorized', logout)
  }, [logout])

  const value = useMemo<AuthState>(() => ({
    user, loading, logout,
    login: async (username, password) => {
      await api.login(username, password)
      setUser(await api.get<User>('/auth/me/'))
    },
    isStaff: user?.role === 'Administrator' || user?.role === 'District Officer',
    hasRole: (...roles) => !!user?.role && roles.includes(user.role),
  }), [user, loading, logout])

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useAuth() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
