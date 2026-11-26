// Shared API client: JWT in localStorage, one automatic refresh on 401, consistent error parsing.
const BASE = '/api'
const ACCESS = 'lt_access'
const REFRESH = 'lt_refresh'

export class ApiError extends Error {
  status: number
  code: string
  details: Record<string, string[] | string> | null
  constructor(status: number, code: string, message: string, details: ApiError['details']) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
  /** Backend validation message for a given field, if any. */
  field(name: string): string | undefined {
    const d = this.details?.[name]
    return Array.isArray(d) ? d.join(' ') : d
  }
}

export const tokens = {
  get access() { return localStorage.getItem(ACCESS) },
  get refresh() { return localStorage.getItem(REFRESH) },
  set(access: string, refresh?: string) {
    localStorage.setItem(ACCESS, access)
    if (refresh) localStorage.setItem(REFRESH, refresh)
  },
  clear() { localStorage.removeItem(ACCESS); localStorage.removeItem(REFRESH) },
}

type Params = Record<string, string | number | undefined | null>
export const qs = (params?: Params) => {
  const p = new URLSearchParams()
  Object.entries(params ?? {}).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== '') p.set(k, String(v)) })
  const s = p.toString()
  return s ? `?${s}` : ''
}

async function refreshAccess(): Promise<boolean> {
  const refresh = tokens.refresh
  if (!refresh) return false
  const res = await fetch(`${BASE}/auth/token/refresh/`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh }),
  })
  if (!res.ok) return false
  tokens.set((await res.json()).access)
  return true
}

async function toError(res: Response): Promise<ApiError> {
  try {
    const body = await res.json()
    const e = body.error ?? {}
    return new ApiError(res.status, e.code ?? 'error', e.message ?? res.statusText, e.details ?? null)
  } catch {
    return new ApiError(res.status, 'error', res.statusText || 'Request failed', null)
  }
}

async function raw(path: string, init: RequestInit = {}, retry = true): Promise<Response> {
  const headers = new Headers(init.headers)
  if (tokens.access) headers.set('Authorization', `Bearer ${tokens.access}`)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const res = await fetch(`${BASE}${path}`, { ...init, headers })
  if (res.status === 401 && retry && tokens.refresh && (await refreshAccess())) return raw(path, init, false)
  if (res.status === 401) window.dispatchEvent(new Event('lt:unauthorized'))
  if (!res.ok) throw await toError(res)
  return res
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await raw(path, init)
  return res.status === 204 ? (undefined as T) : res.json()
}

export const api = {
  get: <T>(path: string, params?: Params) => json<T>(path + qs(params)),
  post: <T>(path: string, body?: unknown) => json<T>(path, { method: 'POST', body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }),
  patch: <T>(path: string, body: unknown) => json<T>(path, { method: 'PATCH', body: JSON.stringify(body) }),
  del: (path: string) => json<void>(path, { method: 'DELETE' }),
  /** Authenticated file download (CSV or uploaded document). */
  async download(path: string, params: Params | undefined, filename: string) {
    const res = await raw(path + qs(params))
    const url = URL.createObjectURL(await res.blob())
    const a = Object.assign(document.createElement('a'), { href: url, download: filename })
    document.body.appendChild(a); a.click(); a.remove()
    URL.revokeObjectURL(url)
  },
  async login(username: string, password: string) {
    const res = await fetch(`${BASE}/auth/token/`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password }),
    })
    if (!res.ok) throw await toError(res)
    const data = await res.json()
    tokens.set(data.access, data.refresh)
  },
}
