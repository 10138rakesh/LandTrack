import type { ReactNode, SelectHTMLAttributes, InputHTMLAttributes, TextareaHTMLAttributes } from 'react'
import { useEffect } from 'react'
import type { ApiError } from '../api/client'
import { CASE_COLORS, VERIFICATION_COLORS, label } from '../lib'
import type { CaseStatus, DocStatus, ProjectStatus, VerificationStatus } from '../types'

export const btn = {
  primary: 'inline-flex items-center justify-center rounded-md bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800 disabled:opacity-50 disabled:cursor-not-allowed',
  secondary: 'inline-flex items-center justify-center rounded-md border border-stone-300 bg-white px-3.5 py-2 text-sm font-medium hover:bg-stone-100 disabled:opacity-50',
  danger: 'inline-flex items-center justify-center rounded-md bg-red-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-red-800 disabled:opacity-50',
}
const inputCls = 'w-full rounded-md border border-stone-300 bg-white px-3 py-2 text-sm focus:outline-2 focus:outline-emerald-600'

type Badge = CaseStatus | VerificationStatus | ProjectStatus | DocStatus
const BADGE_COLORS: Record<string, string> = {
  ...CASE_COLORS, ...VERIFICATION_COLORS, DRAFT: '#78716c', ACTIVE: '#2563eb', PENDING: '#a8a29e',
}
export function StatusBadge({ status }: { status: Badge | null | undefined }) {
  if (!status) return <span className="text-stone-400">—</span>
  const color = BADGE_COLORS[status] ?? '#78716c'
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-stone-200 bg-white px-2.5 py-0.5 text-xs font-medium">
      <span aria-hidden className="h-2 w-2 rounded-full" style={{ background: color }} />
      {label(status)}
    </span>
  )
}

export function Card({ title, actions, children, className = '' }: { title?: string; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-lg border border-stone-200 bg-white p-4 shadow-sm ${className}`}>
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="text-base font-semibold">{title}</h2>}
          {actions}
        </div>
      )}
      {children}
    </section>
  )
}

export function Stat({ title, value, hint }: { title: string; value: ReactNode; hint?: string }) {
  return (
    <div className="rounded-lg border border-stone-200 bg-white p-4 shadow-sm">
      <div className="text-xs uppercase tracking-wide text-stone-500">{title}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{value}</div>
      {hint && <div className="text-xs text-stone-500">{hint}</div>}
    </div>
  )
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-xl font-semibold">{title}</h1>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  )
}

export function Loading({ text = 'Loading…' }: { text?: string }) {
  return <div role="status" className="p-6 text-center text-sm text-stone-500">{text}</div>
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="p-6 text-center text-sm text-stone-500">{children}</div>
}
export function ErrorBox({ error }: { error: ApiError | string | null }) {
  if (!error) return null
  const msg = typeof error === 'string' ? error : error.message
  return <div role="alert" className="mb-3 rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800">{msg}</div>
}
export function Notice({ children }: { children: ReactNode }) {
  return <div role="status" className="mb-3 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">{children}</div>
}

/** Renders loading / error / empty states around a table or list. */
export function Async({ loading, error, empty, children }: { loading: boolean; error: ApiError | null; empty?: ReactNode; children: ReactNode }) {
  if (loading) return <Loading />
  if (error) return <ErrorBox error={error} />
  if (empty) return <Empty>{empty}</Empty>
  return <>{children}</>
}

interface FieldProps { label: string; error?: string; hint?: string; children: ReactNode; required?: boolean }
export function Field({ label: text, error, hint, children, required }: FieldProps) {
  return (
    <label className="mb-3 block text-sm">
      <span className="mb-1 block font-medium">{text}{required && <span aria-hidden className="text-red-700"> *</span>}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-stone-500">{hint}</span>}
      {error && <span role="alert" className="mt-1 block text-xs text-red-700">{error}</span>}
    </label>
  )
}
export const Input = (p: InputHTMLAttributes<HTMLInputElement>) => <input {...p} className={`${inputCls} ${p.className ?? ''}`} />
export const Textarea = (p: TextareaHTMLAttributes<HTMLTextAreaElement>) => <textarea {...p} className={`${inputCls} ${p.className ?? ''}`} />
export const Select = (p: SelectHTMLAttributes<HTMLSelectElement>) => <select {...p} className={`${inputCls} ${p.className ?? ''}`} />

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div role="dialog" aria-modal="true" aria-label={title} className="fixed inset-0 z-[2000] flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <div className="max-h-[90vh] w-full max-w-md overflow-auto rounded-lg bg-white p-5 shadow-xl" onClick={(e) => e.stopPropagation()}>
        <h2 className="mb-3 text-lg font-semibold">{title}</h2>
        {children}
      </div>
    </div>
  )
}

export function Table({ head, children }: { head: ReactNode[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-stone-200 text-xs uppercase tracking-wide text-stone-500">
          <tr>{head.map((h, i) => <th key={i} className="px-2 py-2 font-medium">{h}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-stone-100">{children}</tbody>
      </table>
    </div>
  )
}
export const Td = ({ children, num, className = '' }: { children?: ReactNode; num?: boolean; className?: string }) => (
  <td className={`px-2 py-2 align-top ${num ? 'text-right tabular-nums' : ''} ${className}`}>{children}</td>
)

export function Pager({ page, count, size, onPage }: { page: number; count: number; size: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(count / size))
  if (pages <= 1) return null
  return (
    <div className="mt-3 flex items-center justify-center gap-3 text-sm">
      <button className={btn.secondary} disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button className={btn.secondary} disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </div>
  )
}
