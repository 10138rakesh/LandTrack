import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Field, Input, ErrorBox, btn } from '../components/ui'
import { useAuth } from '../hooks/useAuth'

export default function Login() {
  const { user, login } = useAuth()
  const nav = useNavigate()
  const from = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={from} replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!username.trim() || !password) return setError('Enter your username and password.')
    setBusy(true); setError(null)
    try { await login(username.trim(), password); nav(from, { replace: true }) }
    catch (err) { setError(err instanceof ApiError && err.status === 401 ? 'Invalid username or password.' : 'Could not sign in. Please try again.') }
    finally { setBusy(false) }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={submit} className="w-full max-w-sm rounded-lg border border-stone-200 bg-white p-6 shadow-sm" noValidate>
        <h1 className="mb-1 text-2xl font-bold">LandTrack</h1>
        <p className="mb-4 text-sm text-stone-500">Land acquisition and management — demo prototype</p>
        <ErrorBox error={error} />
        <Field label="Username" required><Input autoFocus value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" /></Field>
        <Field label="Password" required><Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" /></Field>
        <button className={`${btn.primary} w-full`} disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        <p className="mt-4 text-xs text-stone-500">Demo accounts are listed in the README. All data is synthetic.</p>
      </form>
    </div>
  )
}
