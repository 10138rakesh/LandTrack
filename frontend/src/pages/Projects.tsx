import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import { Async, Card, ErrorBox, Field, Input, Modal, Notice, PageHeader, Pager, Select, StatusBadge, Table, Td, Textarea, btn } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { acres, fmtDate } from '../lib'
import type { Paginated, Project } from '../types'

const PAGE = 15

function CreateProjectModal({ onClose, onCreated }: { onClose: () => void; onCreated: (p: Project) => void }) {
  const { user } = useAuth()
  const districts = useDistricts()
  const [v, setV] = useState({ project_code: '', name: '', purpose: '', district: user?.district ? String(user.district.id) : '', description: '', target_date: '' })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<ApiError | null>(null)
  const set = (k: keyof typeof v) => (e: { target: { value: string } }) => setV({ ...v, [k]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    const errs: Record<string, string> = {}
    if (!v.project_code.trim()) errs.project_code = 'Reference number is required.'
    if (!v.name.trim()) errs.name = 'Name is required.'
    if (!v.purpose.trim()) errs.purpose = 'Purpose is required.'
    if (!v.district) errs.district = 'Select a district.'
    setErrors(errs)
    if (Object.keys(errs).length) return
    try {
      onCreated(await api.post<Project>('/projects/', { ...v, district: Number(v.district), target_date: v.target_date || null }))
    } catch (err) {
      const apiErr = err as ApiError
      if (apiErr.details) setErrors(Object.fromEntries(Object.keys(apiErr.details).map((k) => [k, apiErr.field(k) ?? ''])))
      setFormError(apiErr)
    }
  }
  return (
    <Modal title="New acquisition project" onClose={onClose}>
      <form onSubmit={submit} noValidate>
        <ErrorBox error={formError} />
        <Field label="Reference number" required error={errors.project_code}><Input value={v.project_code} onChange={set('project_code')} /></Field>
        <Field label="Name" required error={errors.name}><Input value={v.name} onChange={set('name')} /></Field>
        <Field label="Purpose" required error={errors.purpose} hint="e.g. Road, public facility, infrastructure"><Input value={v.purpose} onChange={set('purpose')} /></Field>
        <Field label="District" required error={errors.district}>
          <Select value={v.district} onChange={set('district')} disabled={user?.role === 'District Officer'}>
            <option value="">Select…</option>{districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </Select>
        </Field>
        <Field label="Target date" error={errors.target_date}><Input type="date" value={v.target_date} onChange={set('target_date')} /></Field>
        <Field label="Description" error={errors.description}><Textarea rows={3} value={v.description} onChange={set('description')} /></Field>
        <div className="flex justify-end gap-2"><button type="button" className={btn.secondary} onClick={onClose}>Cancel</button><button className={btn.primary}>Create project</button></div>
      </form>
    </Modal>
  )
}

export default function Projects() {
  const { isStaff } = useAuth()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const { data, loading, error, reload } = useApi(() => api.get<Paginated<Project>>('/projects/', { page, page_size: PAGE, search }), [page, search])
  return (
    <>
      <PageHeader title="Acquisition projects">{isStaff && <button className={btn.primary} onClick={() => setOpen(true)}>+ New project</button>}</PageHeader>
      {notice && <Notice>{notice}</Notice>}
      <Card className="mb-4"><Input type="search" aria-label="Search projects" placeholder="Search name or reference" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} /></Card>
      <Card>
        <Async loading={loading} error={error} empty={data && data.count === 0 ? 'No projects yet.' : null}>
          {data && (<>
            <Table head={['Reference', 'Name', 'District', 'Status', 'Parcels', 'Area (ac)', 'Target date']}>
              {data.results.map((p) => (
                <tr key={p.id}>
                  <Td><Link className="font-medium text-emerald-800 underline" to={`/projects/${p.id}`}>{p.project_code}</Link></Td>
                  <Td>{p.name}</Td><Td>{p.district_name}</Td><Td><StatusBadge status={p.status} /></Td>
                  <Td num>{p.parcel_count}</Td><Td num>{acres(p.total_area ?? 0)}</Td><Td>{fmtDate(p.target_date)}</Td>
                </tr>
              ))}
            </Table>
            <Pager page={page} count={data.count} size={PAGE} onPage={setPage} />
          </>)}
        </Async>
      </Card>
      {open && <CreateProjectModal onClose={() => setOpen(false)} onCreated={(p) => { setOpen(false); setNotice(`Project ${p.project_code} created.`); reload() }} />}
    </>
  )
}
