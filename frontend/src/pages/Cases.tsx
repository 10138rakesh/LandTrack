import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { Async, Card, Input, PageHeader, Pager, Select, StatusBadge, Table, Td } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { CASE_STATUSES, acres, fmtDate, label } from '../lib'
import type { CaseRow, Paginated, Project } from '../types'

const PAGE = 15

export default function Cases() {
  const districts = useDistricts()
  const [f, setF] = useState({ search: '', district: '', project: '', status: '' })
  const [page, setPage] = useState(1)
  const update = (k: keyof typeof f, v: string) => { setF({ ...f, [k]: v }); setPage(1) }
  const projects = useApi(() => api.get<Paginated<Project>>('/projects/', { page_size: 200 }), [])
  const { data, loading, error } = useApi(() => api.get<Paginated<CaseRow>>('/cases/', { ...f, page, page_size: PAGE }), [f.search, f.district, f.project, f.status, page])
  return (
    <>
      <PageHeader title="Acquisition cases" />
      <Card className="mb-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input type="search" aria-label="Search cases" placeholder="Search parcel, owner, village, project" value={f.search} onChange={(e) => update('search', e.target.value)} />
          <Select aria-label="District" value={f.district} onChange={(e) => update('district', e.target.value)}><option value="">All districts</option>{districts.map((d) => <option key={d.id} value={d.code}>{d.name}</option>)}</Select>
          <Select aria-label="Project" value={f.project} onChange={(e) => update('project', e.target.value)}><option value="">All projects</option>{projects.data?.results.map((p) => <option key={p.id} value={p.id}>{p.project_code}</option>)}</Select>
          <Select aria-label="Status" value={f.status} onChange={(e) => update('status', e.target.value)}><option value="">Any status</option>{CASE_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</Select>
        </div>
      </Card>
      <Card>
        <Async loading={loading} error={error} empty={data && data.count === 0 ? 'No cases match these filters.' : null}>
          {data && (<>
            <Table head={['Case', 'Project', 'Parcel', 'Village', 'Owner', 'Acres', 'Status', 'Updated']}>
              {data.results.map((c) => (
                <tr key={c.id}>
                  <Td><Link className="font-medium text-emerald-800 underline" to={`/cases/${c.id}`}>#{c.id}</Link></Td>
                  <Td>{c.project_code}</Td><Td>{c.parcel_code}</Td><Td>{c.village}</Td><Td>{c.owner_name}</Td>
                  <Td num>{acres(c.area_acres)}</Td><Td><StatusBadge status={c.status} /></Td><Td>{fmtDate(c.updated_at)}</Td>
                </tr>))}
            </Table>
            <Pager page={page} count={data.count} size={PAGE} onPage={setPage} />
          </>)}
        </Async>
      </Card>
    </>
  )
}
