import type { CaseStatus, LandType, VerificationStatus } from './types'

export const CASE_STATUSES: CaseStatus[] = [
  'SUBMITTED', 'UNDER_REVIEW', 'DOCUMENTS_REQUIRED', 'VERIFIED', 'APPROVED', 'REJECTED', 'COMPLETED',
]
export const LAND_TYPES: LandType[] = ['AGRICULTURAL', 'RESIDENTIAL', 'COMMERCIAL', 'OTHER']
export const VERIFICATION: VerificationStatus[] = ['UNVERIFIED', 'VERIFIED', 'DISPUTED']

export const label = (v?: string | null) =>
  v ? v.replace(/_/g, ' ').toLowerCase().replace(/^\w/, (c) => c.toUpperCase()) : '—'
export const acres = (v: string | number | null | undefined) =>
  v === null || v === undefined ? '—' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 2 })
export const fmtDate = (v?: string | null) => (v ? new Date(v).toLocaleDateString(undefined, { dateStyle: 'medium' }) : '—')
export const fmtDateTime = (v?: string | null) => (v ? new Date(v).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—')

// Colours are paired with text labels everywhere they are used, never the only signal.
export const CASE_COLORS: Record<CaseStatus, string> = {
  SUBMITTED: '#3b82f6', UNDER_REVIEW: '#6366f1', DOCUMENTS_REQUIRED: '#f59e0b', VERIFIED: '#14b8a6',
  APPROVED: '#16a34a', REJECTED: '#dc2626', COMPLETED: '#6b7280',
}
export const VERIFICATION_COLORS: Record<VerificationStatus, string> = {
  UNVERIFIED: '#a8a29e', VERIFIED: '#16a34a', DISPUTED: '#dc2626',
}

/** GeoJSON [lon, lat] ring -> Leaflet [lat, lon] positions. */
export const toLatLng = (ring: number[][]): [number, number][] => ring.map(([lon, lat]) => [lat, lon])
