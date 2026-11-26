export type Role = 'Administrator' | 'District Officer' | 'Citizen'
export type VerificationStatus = 'UNVERIFIED' | 'VERIFIED' | 'DISPUTED'
export type LandType = 'AGRICULTURAL' | 'RESIDENTIAL' | 'COMMERCIAL' | 'OTHER'
export type ProjectStatus = 'DRAFT' | 'ACTIVE' | 'COMPLETED'
export type CaseStatus =
  | 'SUBMITTED' | 'UNDER_REVIEW' | 'DOCUMENTS_REQUIRED' | 'VERIFIED' | 'APPROVED' | 'REJECTED' | 'COMPLETED'
export type DocStatus = 'PENDING' | 'VERIFIED' | 'REJECTED'
export type DocType = 'OWNERSHIP_RECORD' | 'IDENTITY_PROOF' | 'OTHER'

export interface DistrictRef { id: number; name: string; code: string }
export interface User {
  id: number; username: string; email: string; first_name: string; last_name: string
  full_name: string; role: Role | null; district: DistrictRef | null; phone: string
}
export interface Paginated<T> { count: number; next: string | null; previous: string | null; results: T[] }
export interface District { id: number; name: string; code: string; parcel_count?: number; created_at: string }

export interface PolygonGeometry { type: 'Polygon'; coordinates: number[][][] }
export interface Parcel {
  id: number; parcel_code: string; survey_number: string; district: number; district_name: string
  district_code: string; village: string; owner_user: number | null; owner_name: string; owner_contact: string
  area_acres: string; land_type: LandType; geometry: PolygonGeometry; verification_status: VerificationStatus
  acquisition_status: CaseStatus | null; created_at: string; updated_at: string
}
export interface ParcelInput {
  survey_number: string; district: number | ''; village: string; owner_name: string; owner_contact: string
  area_acres: string; land_type: LandType; geometry: PolygonGeometry | null; verification_status?: VerificationStatus
}
export interface Project {
  id: number; project_code: string; name: string; description: string; purpose: string; district: number
  district_name: string; district_code: string; status: ProjectStatus; target_date: string | null
  created_at: string; parcel_count: number; total_area: string | null; status_counts: Partial<Record<CaseStatus, number>>
}
export interface CaseRow {
  id: number; project: number; project_code: string; project_name: string; parcel: number; parcel_code: string
  survey_number: string; village: string; owner_name: string; area_acres: string; land_type: LandType
  district: number; district_name: string; district_code: string; status: CaseStatus
  proposed_compensation: string | null; assigned_officer: number | null; assigned_officer_name: string | null
  review_remarks: string; created_at: string; updated_at: string; parcel_geometry: PolygonGeometry
}
export interface DocumentRow {
  id: number; document_type: DocType; original_name: string; verification_status: DocStatus
  uploaded_by_name: string; review_remarks: string; created_at: string
}
export interface CaseDetail extends CaseRow { documents: DocumentRow[] }
export interface HistoryRow {
  id: number; previous_status: CaseStatus | null; new_status: CaseStatus; remarks: string
  changed_by_name: string; created_at: string
}
export interface DistrictSummaryRow {
  district_id: number; code: string; name: string; parcels: number; parcel_area: number
  cases: number; acquisition_area: number; approved: number; pending: number
}
export interface ProjectSummaryRow {
  project_id: number; project_code: string; name: string; project_status: ProjectStatus; district_code: string
  total_cases: number; total_area: number; status_counts: Record<CaseStatus, number>
}
export interface DashboardSummary {
  total_parcels: number; active_projects: number; pending_cases: number; approved_cases: number
  total_cases: number; total_area_under_acquisition: number
  status_distribution: { status: CaseStatus; label: string; count: number }[]
  district_summary: DistrictSummaryRow[]; project_summary: ProjectSummaryRow[]
  recent_activity: {
    id: number; case_id: number; parcel_code: string; project_code: string; previous_status: CaseStatus | null
    new_status: CaseStatus; changed_by: string; remarks: string; created_at: string
  }[]
}
