import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { Async, Card, Field, PageHeader, Select, Stat, Input, Table, Td, StatusBadge } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { CASE_COLORS, CASE_STATUSES, acres, fmtDateTime, label } from '../lib'
import type { DashboardSummary, Paginated, Project } from '../types'

export default function Dashboard() {
  const districts = useDistricts()
  const [f, setF] = useState({ district: '', project: '', status: '', date_from: '', date_to: '' })
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })
  const projects = useApi(() => api.get<Paginated<Project>>('/projects/', { page_size: 200, district: f.district }), [f.district])
  const { data, loading, error } = useApi(() => api.get<DashboardSummary>('/dashboard/summary/', f), [f.district, f.project, f.status, f.date_from, f.date_to])

  const pie = data?.status_distribution.filter((s) => s.count > 0) ?? []
  return (
    <>
      <PageHeader title="Dashboard" />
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
          <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <Stat title="Total parcels" value={data.total_parcels} />
            <Stat title="Active projects" value={data.active_projects} />
            <Stat title="Submitted / pending cases" value={data.pending_cases} />
            <Stat title="Approved cases" value={data.approved_cases} />
            <Stat title="Area under acquisition" value={`${acres(data.total_area_under_acquisition)} ac`} hint="Excludes rejected cases" />
          </div>
          <div className="mb-4 grid gap-4 lg:grid-cols-2">
            <Card title="Case status distribution">
              {pie.length === 0 ? <p className="p-6 text-center text-sm text-stone-500">No cases for this selection.</p> : (
                <div style={{ height: 280 }}><ResponsiveContainer>
                  <PieChart><Pie data={pie} dataKey="count" nameKey="label" innerRadius={55} outerRadius={95} paddingAngle={2}>
                    {pie.map((s) => <Cell key={s.status} fill={CASE_COLORS[s.status]} />)}
                  </Pie><Tooltip /><Legend /></PieChart>
                </ResponsiveContainer></div>)}
            </Card>
            <Card title="District-wise acquisition totals">
              <div style={{ height: 280 }}><ResponsiveContainer>
                <BarChart data={data.district_summary}><CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="code" /><YAxis allowDecimals={false} /><Tooltip /><Legend />
                  <Bar dataKey="parcels" name="Parcels" fill="#a8a29e" /><Bar dataKey="cases" name="Cases" fill="#047857" />
                </BarChart>
              </ResponsiveContainer></div>
            </Card>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="District summary">
              <Table head={['District', 'Parcels', 'Cases', 'Pending', 'Approved', 'Area (ac)']}>
                {data.district_summary.map((d) => (
                  <tr key={d.code}><Td>{d.name}</Td><Td num>{d.parcels}</Td><Td num>{d.cases}</Td><Td num>{d.pending}</Td><Td num>{d.approved}</Td><Td num>{acres(d.acquisition_area)}</Td></tr>
                ))}
              </Table>
            </Card>
            <Card title="Recent activity">
              {data.recent_activity.length === 0 ? <p className="text-sm text-stone-500">No activity yet.</p> : (
                <ul className="space-y-2 text-sm">
                  {data.recent_activity.map((a) => (
                    <li key={a.id} className="flex flex-wrap items-center gap-x-2">
                      <Link className="font-medium text-emerald-800 underline" to={`/cases/${a.case_id}`}>{a.parcel_code}</Link>
                      <StatusBadge status={a.new_status} />
                      <span className="text-xs text-stone-500">{a.changed_by} · {fmtDateTime(a.created_at)}</span>
                    </li>
                  ))}
                </ul>)}
            </Card>
          </div>
        </>)}
      </Async>
    </>
  )
}
