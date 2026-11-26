import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { CircleMarker, MapContainer, Polygon, Polyline, TileLayer, useMapEvents } from 'react-leaflet'
import { api, ApiError } from '../api/client'
import { Async, Card, ErrorBox, Field, Input, PageHeader, Select, Textarea, btn } from '../components/ui'
import { useApi, useDistricts } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { LAND_TYPES, VERIFICATION, label } from '../lib'
import type { LandType, Parcel, PolygonGeometry, VerificationStatus } from '../types'

type Pt = [number, number] // [lon, lat]

function ClickCapture({ onAdd }: { onAdd: (p: Pt) => void }) {
  useMapEvents({ click: (e) => onAdd([Number(e.latlng.lng.toFixed(6)), Number(e.latlng.lat.toFixed(6))]) })
  return null
}

const toGeometry = (pts: Pt[]): PolygonGeometry | null => (pts.length >= 3 ? { type: 'Polygon', coordinates: [[...pts, pts[0]]] } : null)

/** Validates the GeoJSON structure client-side (mirrors the backend rules). */
function checkGeometry(text: string): { geometry?: PolygonGeometry; error?: string } {
  let g: any
  try { g = JSON.parse(text) } catch { return { error: 'Geometry is not valid JSON.' } }
  if (g?.type !== 'Polygon' || !Array.isArray(g.coordinates?.[0])) return { error: 'Geometry must be a GeoJSON Polygon.' }
  const ring: unknown[] = g.coordinates[0]
  if (ring.length < 4) return { error: 'A polygon ring needs at least 4 positions.' }
  const ok = ring.every((c) => Array.isArray(c) && c.length >= 2 && Math.abs(c[0]) <= 180 && Math.abs(c[1]) <= 90)
  if (!ok) return { error: 'Coordinates must be [longitude, latitude] within valid ranges.' }
  const [a, b] = [ring[0] as number[], ring[ring.length - 1] as number[]]
  if (a[0] !== b[0] || a[1] !== b[1]) return { error: 'The ring must be closed (first and last position equal).' }
  return { geometry: g }
}

export default function ParcelForm() {
  const { id } = useParams()
  const editing = !!id
  const nav = useNavigate()
  const { user, isStaff } = useAuth()
  const districts = useDistricts()
  const existing = useApi(() => (editing ? api.get<Parcel>(`/parcels/${id}/`) : Promise.resolve(null)), [id])

  const [v, setV] = useState({
    survey_number: '', district: user?.district ? String(user.district.id) : '', village: '', owner_name: user?.role === 'Citizen' ? user.full_name : '',
    owner_contact: '', area_acres: '', land_type: 'AGRICULTURAL' as LandType, verification_status: 'UNVERIFIED' as VerificationStatus,
  })
  const [geoText, setGeoText] = useState('')
  const [pts, setPts] = useState<Pt[]>([])
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<ApiError | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const p = existing.data
    if (!p) return
    setV({ survey_number: p.survey_number, district: String(p.district), village: p.village, owner_name: p.owner_name, owner_contact: p.owner_contact,
      area_acres: p.area_acres, land_type: p.land_type, verification_status: p.verification_status })
    setGeoText(JSON.stringify(p.geometry))
    setPts(p.geometry.coordinates[0].slice(0, -1) as Pt[])
  }, [existing.data])

  const set = (k: keyof typeof v) => (e: { target: { value: string } }) => setV({ ...v, [k]: e.target.value })
  const drawn = useMemo(() => toGeometry(pts), [pts])
  const addPoint = (p: Pt) => { const next = [...pts, p]; setPts(next); const g = toGeometry(next); setGeoText(g ? JSON.stringify(g) : '') }
  const clearPts = () => { setPts([]); setGeoText('') }
  const undo = () => { const next = pts.slice(0, -1); setPts(next); const g = toGeometry(next); setGeoText(g ? JSON.stringify(g) : '') }
  const mapPts = pts.map(([lon, lat]) => [lat, lon] as [number, number])

  async function submit(e: FormEvent) {
    e.preventDefault()
    const errs: Record<string, string> = {}
    if (!v.survey_number.trim()) errs.survey_number = 'Survey number is required.'
    if (!v.district) errs.district = 'Select a district.'
    if (!v.village.trim()) errs.village = 'Village is required.'
    if (!v.owner_name.trim()) errs.owner_name = 'Owner name is required.'
    if (!(Number(v.area_acres) > 0)) errs.area_acres = 'Area must be a positive number.'
    const g = checkGeometry(geoText)
    if (g.error) errs.geometry = g.error
    setErrors(errs); setFormError(null)
    if (Object.keys(errs).length) return
    setBusy(true)
    try {
      const body = { ...v, district: Number(v.district), geometry: g.geometry, ...(isStaff ? {} : { verification_status: undefined }) }
      const saved = editing ? await api.patch<Parcel>(`/parcels/${id}/`, body) : await api.post<Parcel>('/parcels/', body)
      nav(`/parcels/${saved.id}`)
    } catch (err) {
      const apiErr = err as ApiError
      if (apiErr.details) setErrors(Object.fromEntries(Object.keys(apiErr.details).map((k) => [k, apiErr.field(k) ?? ''])))
      setFormError(apiErr)
    } finally { setBusy(false) }
  }

  return (
    <Async loading={editing && existing.loading} error={existing.error}>
      <PageHeader title={editing ? 'Edit parcel' : 'Register a land parcel'} />
      <form onSubmit={submit} noValidate>
        <ErrorBox error={formError} />
        <div className="grid gap-4 lg:grid-cols-2">
          <Card title="Parcel details">
            <Field label="Survey number" required error={errors.survey_number}><Input value={v.survey_number} onChange={set('survey_number')} /></Field>
            <Field label="District" required error={errors.district}>
              <Select value={v.district} onChange={set('district')} disabled={user?.role === 'District Officer'}>
                <option value="">Select…</option>{districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </Select>
            </Field>
            <Field label="Village" required error={errors.village}><Input value={v.village} onChange={set('village')} /></Field>
            <Field label="Owner name" required error={errors.owner_name}><Input value={v.owner_name} onChange={set('owner_name')} /></Field>
            <Field label="Owner contact" error={errors.owner_contact}><Input value={v.owner_contact} onChange={set('owner_contact')} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Area (acres)" required error={errors.area_acres}><Input type="number" step="0.0001" min="0" value={v.area_acres} onChange={set('area_acres')} /></Field>
              <Field label="Land type" error={errors.land_type}><Select value={v.land_type} onChange={set('land_type')}>{LAND_TYPES.map((t) => <option key={t} value={t}>{label(t)}</option>)}</Select></Field>
            </div>
            {isStaff && <Field label="Verification status"><Select value={v.verification_status} onChange={set('verification_status')}>{VERIFICATION.map((t) => <option key={t} value={t}>{label(t)}</option>)}</Select></Field>}
          </Card>
          <Card title="Boundary">
            <p className="mb-2 text-xs text-stone-500">Click the map to add corners (at least 3), or paste a GeoJSON Polygon below. Coordinates are [longitude, latitude].</p>
            <MapContainer center={mapPts[0] ?? [18.52, 73.8]} zoom={13} style={{ height: 280 }} className="mb-2 w-full border border-stone-200">
              <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              <ClickCapture onAdd={addPoint} />
              {drawn ? <Polygon positions={mapPts} pathOptions={{ color: '#047857' }} /> : mapPts.length > 1 && <Polyline positions={mapPts} pathOptions={{ color: '#047857' }} />}
              {mapPts.map((p, i) => <CircleMarker key={i} center={p} radius={4} pathOptions={{ color: '#047857' }} />)}
            </MapContainer>
            <div className="mb-3 flex gap-2">
              <button type="button" className={btn.secondary} onClick={undo} disabled={!pts.length}>Undo point</button>
              <button type="button" className={btn.secondary} onClick={clearPts} disabled={!pts.length}>Clear</button>
            </div>
            <Field label="GeoJSON geometry" required error={errors.geometry}>
              <Textarea rows={5} className="font-mono text-xs" spellCheck={false} value={geoText}
                onChange={(e) => { setGeoText(e.target.value); const r = checkGeometry(e.target.value); setPts(r.geometry ? (r.geometry.coordinates[0].slice(0, -1) as Pt[]) : []) }} />
            </Field>
          </Card>
        </div>
        <div className="mt-4 flex gap-2">
          <button className={btn.primary} disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Register parcel'}</button>
          <button type="button" className={btn.secondary} onClick={() => nav(-1)}>Cancel</button>
        </div>
      </form>
    </Async>
  )
}
