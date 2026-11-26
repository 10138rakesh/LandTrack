import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { Async, Card, PageHeader, Pager, Select, Input, StatusBadge, Table, Td, btn } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { LAND_TYPES, VERIFICATION, acres, label } from '../lib'
import type { Paginated, Parcel } from '../types'

const PAGE = 15

export default function Parcels() {
  const districts = useDistricts()
  const [f, setF] = useState({ search: '', district: '', land_type: '', status: '' })
  const [page, setPage] = useState(1)
  const update = (k: keyof typeof f, v: string) => { setF({ ...f, [k]: v }); setPage(1) }
  const { data, loading, error } = useApi(() => api.get<Paginated<Parcel>>('/parcels/', { ...f, page, page_size: PAGE }), [f.search, f.district, f.land_type, f.status, page])

  return (
    <>
      <PageHeader title="Parcel registry"><Link to="/parcels/new" className={btn.primary}>+ Register parcel</Link></PageHeader>
      <Card className="mb-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input type="search" placeholder="Search ID, survey no., owner, village, district" aria-label="Search parcels" value={f.search} onChange={(e) => update('search', e.target.value)} />
          <Select aria-label="District" value={f.district} onChange={(e) => update('district', e.target.value)}><option value="">All districts</option>{districts.map((d) => <option key={d.id} value={d.code}>{d.name}</option>)}</Select>
          <Select aria-label="Land type" value={f.land_type} onChange={(e) => update('land_type', e.target.value)}><option value="">Any land type</option>{LAND_TYPES.map((t) => <option key={t} value={t}>{label(t)}</option>)}</Select>
          <Select aria-label="Verification status" value={f.status} onChange={(e) => update('status', e.target.value)}><option value="">Any verification</option>{VERIFICATION.map((t) => <option key={t} value={t}>{label(t)}</option>)}</Select>
        </div>
      </Card>
      <Card>
        <Async loading={loading} error={error} empty={data && data.count === 0 ? 'No parcels match these filters.' : null}>
          {data && (<>
            <Table head={['Parcel', 'Survey no.', 'District', 'Village', 'Owner', 'Acres', 'Land type', 'Verification']}>
              {data.results.map((p) => (
                <tr key={p.id}>
                  <Td><Link className="font-medium text-emerald-800 underline" to={`/parcels/${p.id}`}>{p.parcel_code}</Link></Td>
                  <Td>{p.survey_number}</Td><Td>{p.district_name}</Td><Td>{p.village}</Td><Td>{p.owner_name}</Td>
                  <Td num>{acres(p.area_acres)}</Td><Td>{label(p.land_type)}</Td><Td><StatusBadge status={p.verification_status} /></Td>
                </tr>
              ))}
            </Table>
            <Pager page={page} count={data.count} size={PAGE} onPage={setPage} />
          </>)}
        </Async>
      </Card>
    </>
  )
}
