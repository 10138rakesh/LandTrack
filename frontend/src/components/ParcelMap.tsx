import { useEffect, useMemo } from 'react'
import { MapContainer, Polygon, Popup, TileLayer, useMap } from 'react-leaflet'
import type { LatLngBoundsExpression } from 'leaflet'
import { Link } from 'react-router-dom'
import { CASE_COLORS, CASE_STATUSES, VERIFICATION, VERIFICATION_COLORS, acres, label, toLatLng } from '../lib'
import type { Parcel } from '../types'

export type ColorBy = 'verification' | 'acquisition'

function boundsOf(parcels: Parcel[]): LatLngBoundsExpression | null {
  const pts = parcels.flatMap((p) => toLatLng(p.geometry.coordinates[0]))
  return pts.length ? pts : null
}

/** Re-fit whenever the set of visible parcels changes (district filter) or `fitIds` is given. */
function FitBounds({ parcels }: { parcels: Parcel[] }) {
  const map = useMap()
  const key = parcels.map((p) => p.id).join(',')
  useEffect(() => {
    const b = boundsOf(parcels)
    if (b) map.fitBounds(b, { padding: [30, 30], maxZoom: 16 })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, map])
  return null
}

function colorFor(p: Parcel, by: ColorBy) {
  return by === 'acquisition' && p.acquisition_status ? CASE_COLORS[p.acquisition_status] : VERIFICATION_COLORS[p.verification_status]
}

export function MapLegend({ colorBy }: { colorBy: ColorBy }) {
  const items = colorBy === 'verification'
    ? VERIFICATION.map((s) => [label(s), VERIFICATION_COLORS[s]] as const)
    : [...CASE_STATUSES.map((s) => [label(s), CASE_COLORS[s]] as const), ['Not in a project', VERIFICATION_COLORS.UNVERIFIED] as const]
  return (
    <ul aria-label="Map legend" className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
      {items.map(([text, color]) => (
        <li key={text} className="flex items-center gap-1.5"><span aria-hidden className="inline-block h-3 w-3 rounded-sm border border-black/20" style={{ background: color }} />{text}</li>
      ))}
      <li className="flex items-center gap-1.5"><span aria-hidden className="inline-block h-3 w-3 rounded-sm border-2 border-amber-500 bg-amber-200" />Selected</li>
    </ul>
  )
}

interface Props {
  parcels: Parcel[]
  colorBy?: ColorBy
  selectedIds?: Set<number>
  lockedIds?: Set<number>
  onToggle?: (p: Parcel) => void
  height?: string
}

export default function ParcelMap({ parcels, colorBy = 'verification', selectedIds, lockedIds, onToggle, height = '520px' }: Props) {
  const polys = useMemo(() => parcels.map((p) => ({ p, pos: toLatLng(p.geometry.coordinates[0]) })), [parcels])
  return (
    <MapContainer center={[18.52, 73.8]} zoom={12} style={{ height }} className="w-full border border-stone-200" scrollWheelZoom>
      <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <FitBounds parcels={parcels} />
      {polys.map(({ p, pos }) => {
        const selected = selectedIds?.has(p.id)
        const locked = lockedIds?.has(p.id)
        const color = colorFor(p, colorBy)
        return (
          <Polygon key={p.id} positions={pos}
            pathOptions={selected
              ? { color: '#d97706', weight: 4, fillColor: '#fde68a', fillOpacity: 0.7 }
              : { color, weight: locked ? 1 : 2, fillColor: color, fillOpacity: locked ? 0.25 : 0.45, dashArray: locked ? '4' : undefined }}
            eventHandlers={onToggle && !locked ? { click: () => onToggle(p) } : undefined}>
            <Popup>
              <div className="min-w-48 text-sm">
                <div className="font-semibold">{p.parcel_code}</div>
                <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-2 gap-y-0.5">
                  <dt className="text-stone-500">Survey no.</dt><dd>{p.survey_number}</dd>
                  <dt className="text-stone-500">Village</dt><dd>{p.village}</dd>
                  <dt className="text-stone-500">Area</dt><dd>{acres(p.area_acres)} acres</dd>
                  <dt className="text-stone-500">Land type</dt><dd>{label(p.land_type)}</dd>
                  <dt className="text-stone-500">Verification</dt><dd>{label(p.verification_status)}</dd>
                  {p.acquisition_status && (<><dt className="text-stone-500">Acquisition</dt><dd>{label(p.acquisition_status)}</dd></>)}
                </dl>
                {locked && <p className="mt-1 text-xs text-stone-500">Already part of this project.</p>}
                <div className="mt-2 flex gap-3">
                  {onToggle && !locked && <button className="font-medium text-emerald-800 underline" onClick={() => onToggle(p)}>{selected ? 'Deselect' : 'Select'}</button>}
                  <Link className="text-emerald-800 underline" to={`/parcels/${p.id}`}>Details</Link>
                </div>
              </div>
            </Popup>
          </Polygon>
        )
      })}
    </MapContainer>
  )
}
