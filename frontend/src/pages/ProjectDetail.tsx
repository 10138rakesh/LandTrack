import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import { Async, Card, ErrorBox, Notice, PageHeader, Stat, StatusBadge, Table, Td, btn } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { CASE_STATUSES, acres, fmtDate, label } from '../lib'
import type { CaseRow, Paginated, Project, ProjectStatus } from '../types'

export default function ProjectDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const { isStaff } = useAuth()
  const project = useApi(() => api.get<Project>(`/projects/${id}/`), [id])
  const cases = useApi(() => api.get<Paginated<CaseRow>>(`/projects/${id}/cases/`, { page_size: 500 }), [id])
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<ApiError | null>(null)
  const p = project.data

  async function setStatus(status: ProjectStatus) {
    setErr(null)
    try { await api.patch(`/projects/${id}/`, { status }); setMsg(`Project marked ${label(status).toLowerCase()}.`); project.reload() }
    catch (e) { setErr(e as ApiError) }
  }
  async function remove() {
    if (!confirm('Delete this project?')) return
    try { await api.del(`/projects/${id}/`); nav('/projects') } catch (e) { setErr(e as ApiError) }
  }

  return (
    <Async loading={project.loading && !p} error={project.error}>
      {p && (<>
        <PageHeader title={`${p.project_code} — ${p.name}`}>
          {isStaff && p.status !== 'COMPLETED' && <Link className={btn.primary} to={`/projects/${p.id}/select`}>Select parcels on map</Link>}
          {isStaff && p.status === 'DRAFT' && <button className={btn.secondary} onClick={() => setStatus('ACTIVE')}>Activate</button>}
          {isStaff && p.status !== 'COMPLETED' && <button className={btn.secondary} onClick={() => setStatus('COMPLETED')}>Mark completed</button>}
          {isStaff && <button className={btn.danger} onClick={remove}>Delete</button>}
        </PageHeader>
        {msg && <Notice>{msg}</Notice>}<ErrorBox error={err} />
        <div className="mb-4 grid gap-3 sm:grid-cols-4">
          <Stat title="Status" value={<StatusBadge status={p.status} />} />
          <Stat title="Affected parcels" value={p.parcel_count} />
          <Stat title="Total selected area" value={`${acres(p.total_area ?? 0)} ac`} />
          <Stat title="Target date" value={fmtDate(p.target_date)} />
        </div>
        <Card title="Details" className="mb-4">
          <p className="text-sm"><b>Purpose:</b> {p.purpose} · <b>District:</b> {p.district_name}</p>
          {p.description && <p className="mt-2 text-sm text-stone-700">{p.description}</p>}
          <div className="mt-3 flex flex-wrap gap-2">{CASE_STATUSES.filter((s) => p.status_counts[s]).map((s) => <span key={s} className="text-xs"><StatusBadge status={s} /> × {p.status_counts[s]}</span>)}</div>
        </Card>
        <Card title="Affected parcels and case statuses">
          <Async loading={cases.loading} error={cases.error} empty={cases.data && cases.data.count === 0 ? 'No parcels selected yet.' : null}>
            {cases.data && (
              <Table head={['Case', 'Parcel', 'Village', 'Owner', 'Acres', 'Status']}>
                {cases.data.results.map((c) => (
                  <tr key={c.id}><Td><Link className="text-emerald-800 underline" to={`/cases/${c.id}`}>#{c.id}</Link></Td><Td>{c.parcel_code}</Td><Td>{c.village}</Td><Td>{c.owner_name}</Td><Td num>{acres(c.area_acres)}</Td><Td><StatusBadge status={c.status} /></Td></tr>
                ))}
              </Table>)}
          </Async>
        </Card>
      </>)}
    </Async>
  )
}
