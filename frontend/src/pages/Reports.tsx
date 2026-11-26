import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, ApiError } from '../api/client'
import { Async, Card, ErrorBox, Field, Input, PageHeader, Select, Table, Td, btn } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { CASE_COLORS, CASE_STATUSES, acres, label } from '../lib'
import type { DashboardSummary, Paginated, Project } from '../types'

export default function Reports() {
  const districts = useDistricts()
  const [f, setF] = useState({ district: '', project: '', status: '', date_from: '', date_to: '' })
  const [err, setErr] = useState<ApiError | null>(null)
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })
  const projects = useApi(() => api.get<Paginated<Project>>('/projects/', { page_size: 200, district: f.district }), [f.district])
  const { data, loading, error } = useApi(() => api.get<DashboardSummary>('/dashboard/summary/', f), [f.district, f.project, f.status, f.date_from, f.date_to])

  const projectChart = data?.project_summary.map((p) => ({ name: p.project_code, ...p.status_counts })) ?? []
  return (
    <>
      <PageHeader title="Reports">
        <button className={btn.primary} onClick={() => api.download('/reports/cases.csv', f, 'acquisition-cases.csv').catch((e) => setErr(e))}>Export cases CSV</button>
      </PageHeader>
      <ErrorBox error={err} />
      <Card className="mb-4">
        <div className="grid gap-x-3 sm:grid-cols-2 lg:grid-cols-5">
          <Field label="District"><Select value={f.district} onChange={(e) => setF({ ...f, district: e.target.value, project: '' })}><option value="">All</option>{districts.map((d) => <option key={d.id} value={d.code}>{d.name}</option>)}</Select></Field>
          <Field label="Project"><Select value={f.project} onChange={set('project')}><option value="">All</option>{projects.data?.results.map((p) => <option key={p.id} value={p.id}>{p.project_code}</option>)}</Select></Field>
          <Field label="Case status"><Select value={f.status} onChange={set('status')}><option value="">All</option>{CASE_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</Select></Field>
          <Field label="From"><Input type="date" value={f.date_from} onChange={set('date_from')} /></Field>
          <Field label="To"><Input type="date" value={f.date_to} onChange={set('date_to')} /></Field>
        </div>
      </Card>
      <Async loading={loading && !data} error={error}>
        {data && (<>
          <Card title="District-wise summary" className="mb-4">
            <Table head={['District', 'Parcels', 'Parcel area (ac)', 'Cases', 'Pending', 'Approved', 'Acquisition area (ac)']}>
              {data.district_summary.map((d) => <tr key={d.code}><Td>{d.name}</Td><Td num>{d.parcels}</Td><Td num>{acres(d.parcel_area)}</Td><Td num>{d.cases}</Td><Td num>{d.pending}</Td><Td num>{d.approved}</Td><Td num>{acres(d.acquisition_area)}</Td></tr>)}
            </Table>
          </Card>
          <Card title="Project-wise status summary">
            {data.project_summary.length === 0 ? <p className="p-4 text-center text-sm text-stone-500">No project cases for this selection.</p> : (<>
              <div style={{ height: 260 }} className="mb-4"><ResponsiveContainer>
                <BarChart data={projectChart}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
                  {CASE_STATUSES.map((s) => <Bar key={s} dataKey={s} name={label(s)} stackId="a" fill={CASE_COLORS[s]} />)}
                </BarChart>
              </ResponsiveContainer></div>
              <Table head={['Project', 'Name', 'Cases', 'Area (ac)', ...CASE_STATUSES.map(label)]}>
                {data.project_summary.map((p) => <tr key={p.project_id}><Td>{p.project_code}</Td><Td>{p.name}</Td><Td num>{p.total_cases}</Td><Td num>{acres(p.total_area)}</Td>
                  {CASE_STATUSES.map((s) => <Td key={s} num>{p.status_counts[s]}</Td>)}</tr>)}
              </Table>
            </>)}
          </Card>
        </>)}
      </Async>
    </>
  )
}
