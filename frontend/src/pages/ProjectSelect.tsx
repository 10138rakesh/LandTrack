import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import ParcelMap, { MapLegend } from '../components/ParcelMap'
import { Async, Card, ErrorBox, Input, PageHeader, StatusBadge, btn } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { acres, label } from '../lib'
import type { CaseRow, Paginated, Parcel, Project } from '../types'

export default function ProjectSelect() {
  const { id } = useParams()
  const nav = useNavigate()
  const project = useApi(() => api.get<Project>(`/projects/${id}/`), [id])
  const districtId = project.data?.district
  const parcels = useApi(
    () => (districtId ? api.get<Paginated<Parcel>>('/parcels/', { district: districtId, page_size: 1000 }) : Promise.resolve(null)),
    [districtId],
  )
  const existing = useApi(() => api.get<Paginated<CaseRow>>(`/projects/${id}/cases/`, { page_size: 1000 }), [id])
  const [selected, setSelected] = useState<Map<number, Parcel>>(new Map())
  const [search, setSearch] = useState('')
  const [err, setErr] = useState<ApiError | null>(null)
  const [busy, setBusy] = useState(false)

  const locked = useMemo(() => new Set(existing.data?.results.map((c) => c.parcel) ?? []), [existing.data])
  const selectedIds = useMemo(() => new Set(selected.keys()), [selected])
  const toggle = (p: Parcel) => {
    if (locked.has(p.id)) return
    const next = new Map(selected)
    next.has(p.id) ? next.delete(p.id) : next.set(p.id, p)
    setSelected(next)
  }
  const total = [...selected.values()].reduce((s, p) => s + Number(p.area_acres), 0)
  const filtered = (parcels.data?.results ?? []).filter((p) =>
    [p.parcel_code, p.survey_number, p.owner_name, p.village].some((t) => t.toLowerCase().includes(search.toLowerCase())))

  async function confirm() {
    setBusy(true); setErr(null)
    try {
      await api.post(`/projects/${id}/select-parcels/`, { parcel_ids: [...selected.keys()] })
      nav(`/projects/${id}`)
    } catch (e) { setErr(e as ApiError) } finally { setBusy(false) }
  }

  const p = project.data
  return (
    <Async loading={project.loading || parcels.loading} error={project.error ?? parcels.error}>
      {p && (<>
        <PageHeader title={`Select parcels — ${p.project_code}`}>
          <Link className={btn.secondary} to={`/projects/${p.id}`}>Back to project</Link>
        </PageHeader>
        <p className="mb-3 text-sm text-stone-600">Showing parcels in <b>{p.district_name}</b>. Click polygons or table rows to select or deselect. Dashed parcels are already part of this project.</p>
        <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
          <Card>
            <div className="mb-3"><MapLegend colorBy="verification" /></div>
            <ParcelMap parcels={parcels.data?.results ?? []} selectedIds={selectedIds} lockedIds={locked} onToggle={toggle} height="480px" />
          </Card>
          <div className="space-y-4">
            <Card title={`Selected parcels (${selected.size})`}>
              <ErrorBox error={err} />
              {selected.size === 0 ? <p className="text-sm text-stone-500">Nothing selected yet.</p> : (
                <ul className="mb-3 max-h-56 space-y-1 overflow-auto text-sm">
                  {[...selected.values()].map((s) => (
                    <li key={s.id} className="flex items-center justify-between gap-2"><span>{s.parcel_code} <span className="text-stone-500">· {acres(s.area_acres)} ac</span></span>
                      <button className="text-xs text-red-700 underline" onClick={() => toggle(s)} aria-label={`Remove ${s.parcel_code}`}>Remove</button></li>))}
                </ul>)}
              <p className="mb-3 text-sm font-medium">Total area: {acres(total)} acres</p>
              <button className={`${btn.primary} w-full`} disabled={!selected.size || busy} onClick={confirm}>{busy ? 'Creating cases…' : 'Confirm selection'}</button>
            </Card>
          </div>
        </div>
        <Card title="Parcel list" className="mt-4">
          <Input type="search" aria-label="Search parcels" placeholder="Search parcels" className="mb-3 max-w-sm" value={search} onChange={(e) => setSearch(e.target.value)} />
          <div className="max-h-80 overflow-auto"><table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-white text-xs uppercase text-stone-500"><tr><th className="p-2">Select</th><th className="p-2">Parcel</th><th className="p-2">Survey</th><th className="p-2">Owner</th><th className="p-2">Acres</th><th className="p-2">Verification</th></tr></thead>
            <tbody className="divide-y divide-stone-100">{filtered.map((r) => (
              <tr key={r.id} className={selected.has(r.id) ? 'bg-amber-50' : ''}>
                <td className="p-2"><input type="checkbox" aria-label={`Select ${r.parcel_code}`} checked={selected.has(r.id) || locked.has(r.id)} disabled={locked.has(r.id)} onChange={() => toggle(r)} /></td>
                <td className="p-2">{r.parcel_code}{locked.has(r.id) && <span className="ml-1 text-xs text-stone-500">({label('in project')})</span>}</td>
                <td className="p-2">{r.survey_number}</td><td className="p-2">{r.owner_name}</td><td className="p-2">{acres(r.area_acres)}</td><td className="p-2"><StatusBadge status={r.verification_status} /></td>
              </tr>))}</tbody>
          </table></div>
        </Card>
      </>)}
    </Async>
  )
}
