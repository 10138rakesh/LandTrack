import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import ParcelMap from '../components/ParcelMap'
import { Async, Card, ErrorBox, Notice, PageHeader, Select, StatusBadge, btn } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { VERIFICATION, acres, fmtDate, label } from '../lib'
import type { CaseRow, Paginated, Parcel, VerificationStatus } from '../types'

export default function ParcelDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const { user, isStaff } = useAuth()
  const { data: p, loading, error, reload } = useApi(() => api.get<Parcel>(`/parcels/${id}/`), [id])
  const cases = useApi(() => api.get<Paginated<CaseRow>>('/cases/', { parcel: id }), [id])
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<ApiError | null>(null)

  const canEdit = !!p && (isStaff || (p.verification_status === 'UNVERIFIED' && p.owner_user === user?.id))

  async function setStatus(v: VerificationStatus) {
    setErr(null); setMsg(null)
    try { await api.patch(`/parcels/${id}/`, { verification_status: v }); setMsg('Verification status updated.'); reload() }
    catch (e) { setErr(e as ApiError) }
  }
  async function remove() {
    if (!confirm('Delete this parcel?')) return
    try { await api.del(`/parcels/${id}/`); nav('/parcels') } catch (e) { setErr(e as ApiError) }
  }

  return (
    <Async loading={loading} error={error}>
      {p && (<>
        <PageHeader title={`Parcel ${p.parcel_code}`}>
          {canEdit && <Link to={`/parcels/${p.id}/edit`} className={btn.secondary}>Edit</Link>}
          {canEdit && <button className={btn.danger} onClick={remove}>Delete</button>}
        </PageHeader>
        {msg && <Notice>{msg}</Notice>}<ErrorBox error={err} />
        <div className="grid gap-4 lg:grid-cols-2">
          <Card title="Details">
            <dl className="grid grid-cols-[max-content_1fr] gap-x-6 gap-y-1.5 text-sm">
              <dt className="text-stone-500">Survey number</dt><dd>{p.survey_number}</dd>
              <dt className="text-stone-500">District</dt><dd>{p.district_name} ({p.district_code})</dd>
              <dt className="text-stone-500">Village</dt><dd>{p.village}</dd>
              <dt className="text-stone-500">Owner</dt><dd>{p.owner_name}</dd>
              <dt className="text-stone-500">Contact</dt><dd>{p.owner_contact || '—'}</dd>
              <dt className="text-stone-500">Area</dt><dd>{acres(p.area_acres)} acres</dd>
              <dt className="text-stone-500">Land type</dt><dd>{label(p.land_type)}</dd>
              <dt className="text-stone-500">Verification</dt><dd><StatusBadge status={p.verification_status} /></dd>
              <dt className="text-stone-500">Registered</dt><dd>{fmtDate(p.created_at)}</dd>
            </dl>
            {isStaff && (
              <div className="mt-4 max-w-xs">
                <label className="mb-1 block text-sm font-medium" htmlFor="verify">Update verification status</label>
                <Select id="verify" value={p.verification_status} onChange={(e) => setStatus(e.target.value as VerificationStatus)}>
                  {VERIFICATION.map((v) => <option key={v} value={v}>{label(v)}</option>)}
                </Select>
              </div>)}
          </Card>
          <Card title="Boundary"><ParcelMap parcels={[p]} height="300px" /></Card>
        </div>
        <Card title="Acquisition cases" className="mt-4">
          {cases.data && cases.data.count > 0 ? (
            <ul className="space-y-1 text-sm">{cases.data.results.map((c) => (
              <li key={c.id} className="flex items-center gap-2"><Link className="text-emerald-800 underline" to={`/cases/${c.id}`}>#{c.id}</Link>{c.project_code} — {c.project_name}<StatusBadge status={c.status} /></li>))}
            </ul>) : <p className="text-sm text-stone-500">This parcel is not part of any acquisition project.</p>}
        </Card>
      </>)}
    </Async>
  )
}
