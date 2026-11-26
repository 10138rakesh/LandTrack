import { useState } from 'react'
import { api } from '../api/client'
import ParcelMap, { MapLegend, type ColorBy } from '../components/ParcelMap'
import { Async, Card, PageHeader, Select } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import type { Paginated, Parcel } from '../types'

export default function MapPage() {
  const districts = useDistricts()
  const [district, setDistrict] = useState('')
  const [colorBy, setColorBy] = useState<ColorBy>('verification')
  const { data, loading, error } = useApi(() => api.get<Paginated<Parcel>>('/parcels/', { district, page_size: 1000 }), [district])
  return (
    <>
      <PageHeader title="Parcel map">
        <Select aria-label="District filter" value={district} onChange={(e) => setDistrict(e.target.value)}>
          <option value="">All districts</option>{districts.map((d) => <option key={d.id} value={d.code}>{d.name}</option>)}
        </Select>
        <Select aria-label="Colour by" value={colorBy} onChange={(e) => setColorBy(e.target.value as ColorBy)}>
          <option value="verification">Colour by verification</option><option value="acquisition">Colour by acquisition status</option>
        </Select>
      </PageHeader>
      <Card>
        <div className="mb-3"><MapLegend colorBy={colorBy} /></div>
        <Async loading={loading && !data} error={error} empty={data && data.count === 0 ? 'No parcels to show on the map.' : null}>
          {data && <ParcelMap parcels={data.results} colorBy={colorBy} height="560px" />}
        </Async>
        <p className="mt-2 text-xs text-stone-500">Click a polygon for details. Zoom and pan freely; changing the district refits the map.</p>
      </Card>
    </>
  )
}
