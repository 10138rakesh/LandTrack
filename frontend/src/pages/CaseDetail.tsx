import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import ParcelMap from '../components/ParcelMap'
import { Async, Card, ErrorBox, Field, Input, Notice, PageHeader, Select, StatusBadge, Table, Td, Textarea, btn } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { CASE_STATUSES, acres, fmtDateTime, label } from '../lib'
import type { CaseDetail, CaseStatus, DocStatus, DocType, DocumentRow, HistoryRow } from '../types'

function DocumentVerifyRow({ doc, onDone, onError }: { doc: DocumentRow; onDone: () => void; onError: (e: ApiError) => void }) {
  const [status, setStatus] = useState<DocStatus>(doc.verification_status)
  const [remarks, setRemarks] = useState(doc.review_remarks)
  async function save() {
    try { await api.patch(`/documents/${doc.id}/verify/`, { verification_status: status, review_remarks: remarks }); onDone() }
    catch (e) { onError(e as ApiError) }
  }
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select aria-label="Document status" className="!w-32" value={status} onChange={(e) => setStatus(e.target.value as DocStatus)}>
        {(['PENDING', 'VERIFIED', 'REJECTED'] as DocStatus[]).map((s) => <option key={s} value={s}>{label(s)}</option>)}
      </Select>
      <Input aria-label="Remarks" className="!w-44" placeholder="Remarks" value={remarks} onChange={(e) => setRemarks(e.target.value)} />
      <button className={btn.secondary} onClick={save}>Save</button>
    </div>
  )
}

export default function CaseDetailPage() {
  const { id } = useParams()
  const { isStaff } = useAuth()
  const c = useApi(() => api.get<CaseDetail>(`/cases/${id}/`), [id])
  const history = useApi(() => api.get<HistoryRow[]>(`/cases/${id}/history/`), [id])
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<ApiError | null>(null)
  const data = c.data
  const refresh = (text: string) => { setMsg(text); setErr(null); c.reload(); history.reload() }

  // review form
  const [review, setReview] = useState<{ status: CaseStatus; remarks: string; comp: string } | null>(null)
  const rv = review ?? { status: data?.status ?? 'SUBMITTED', remarks: '', comp: data?.proposed_compensation ?? '' }
  const [reviewErr, setReviewErr] = useState<ApiError | null>(null)
  async function submitReview(e: FormEvent) {
    e.preventDefault(); setReviewErr(null)
    if (['REJECTED', 'DOCUMENTS_REQUIRED'].includes(rv.status) && rv.status !== data?.status && !rv.remarks.trim()) {
      return setReviewErr(new ApiError(400, 'validation_error', 'Remarks are required when rejecting a case or requesting documents.', null))
    }
    try {
      await api.patch(`/cases/${id}/`, { status: rv.status, remarks: rv.remarks, proposed_compensation: rv.comp === '' ? null : rv.comp })
      setReview(null); refresh('Case updated.')
    } catch (e2) { setReviewErr(e2 as ApiError) }
  }

  // upload form
  const [docType, setDocType] = useState<DocType>('OWNERSHIP_RECORD')
  const [file, setFile] = useState<File | null>(null)
  const [uploadErr, setUploadErr] = useState<string | null>(null)
  async function upload(e: FormEvent) {
    e.preventDefault(); setUploadErr(null)
    if (!file) return setUploadErr('Choose a file to upload.')
    if (file.size > 5 * 1024 * 1024) return setUploadErr('File is too large (maximum 5 MB).')
    const body = new FormData(); body.append('document_type', docType); body.append('file', file)
    try { await api.post(`/cases/${id}/documents/`, body); setFile(null); (e.target as HTMLFormElement).reset(); refresh('Document uploaded.') }
    catch (e2) { const a = e2 as ApiError; setUploadErr(a.field('file') ?? a.message) }
  }

  return (
    <Async loading={c.loading && !data} error={c.error}>
      {data && (<>
        <PageHeader title={`Case #${data.id}`}><StatusBadge status={data.status} /><Link className={btn.secondary} to="/cases">All cases</Link></PageHeader>
        {msg && <Notice>{msg}</Notice>}<ErrorBox error={err} />
        <div className="grid gap-4 lg:grid-cols-2">
          <Card title="Parcel and project">
            <dl className="grid grid-cols-[max-content_1fr] gap-x-6 gap-y-1.5 text-sm">
              <dt className="text-stone-500">Project</dt><dd><Link className="text-emerald-800 underline" to={`/projects/${data.project}`}>{data.project_code}</Link> — {data.project_name}</dd>
              <dt className="text-stone-500">Parcel</dt><dd><Link className="text-emerald-800 underline" to={`/parcels/${data.parcel}`}>{data.parcel_code}</Link> (survey {data.survey_number})</dd>
              <dt className="text-stone-500">Location</dt><dd>{data.village}, {data.district_name}</dd>
              <dt className="text-stone-500">Owner</dt><dd>{data.owner_name}</dd>
              <dt className="text-stone-500">Area</dt><dd>{acres(data.area_acres)} acres · {label(data.land_type)}</dd>
              <dt className="text-stone-500">Proposed compensation</dt><dd>{data.proposed_compensation ? Number(data.proposed_compensation).toLocaleString() : '—'}</dd>
              <dt className="text-stone-500">Assigned officer</dt><dd>{data.assigned_officer_name ?? 'Unassigned'}</dd>
              <dt className="text-stone-500">Latest remarks</dt><dd>{data.review_remarks || '—'}</dd>
            </dl>
          </Card>
          <Card title="Status timeline">
            <Async loading={history.loading && !history.data} error={history.error}>
              <ol className="space-y-3 border-l-2 border-stone-200 pl-4">
                {history.data?.map((h) => (
                  <li key={h.id} className="relative text-sm">
                    <span aria-hidden className="absolute -left-[23px] top-1.5 h-2.5 w-2.5 rounded-full bg-emerald-700" />
                    <div className="flex flex-wrap items-center gap-1.5">{h.previous_status && <><StatusBadge status={h.previous_status} /><span aria-hidden>→</span></>}<StatusBadge status={h.new_status} /></div>
                    <div className="text-xs text-stone-500">{fmtDateTime(h.created_at)} · {h.changed_by_name}</div>
                    {h.remarks && <p className="mt-0.5">{h.remarks}</p>}
                  </li>))}
              </ol>
            </Async>
          </Card>
        </div>

        <Card title="Documents" className="mt-4">
          {data.documents.length === 0 ? <p className="mb-3 text-sm text-stone-500">No documents uploaded yet.</p> : (
            <Table head={['Type', 'File', 'Uploaded', 'Status', 'Remarks', ...(isStaff ? ['Verify'] : [])]}>
              {data.documents.map((d) => (
                <tr key={d.id}>
                  <Td>{label(d.document_type)}</Td>
                  <Td><button className="text-emerald-800 underline" onClick={() => api.download(`/documents/${d.id}/download/`, undefined, d.original_name || 'document').catch((e) => setErr(e))}>{d.original_name || 'Download'}</button></Td>
                  <Td>{fmtDateTime(d.created_at)} by {d.uploaded_by_name}</Td><Td><StatusBadge status={d.verification_status} /></Td><Td>{d.review_remarks || '—'}</Td>
                  {isStaff && <Td><DocumentVerifyRow doc={d} onDone={() => refresh('Document verification updated.')} onError={setErr} /></Td>}
                </tr>))}
            </Table>)}
          <form onSubmit={upload} className="mt-4 flex flex-wrap items-end gap-3" noValidate>
            <Field label="Document type"><Select value={docType} onChange={(e) => setDocType(e.target.value as DocType)}>
              {(['OWNERSHIP_RECORD', 'IDENTITY_PROOF', 'OTHER'] as DocType[]).map((t) => <option key={t} value={t}>{label(t)}</option>)}</Select></Field>
            <Field label="File (PDF, JPG or PNG, max 5 MB)" error={uploadErr ?? undefined}><input type="file" accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="text-sm" /></Field>
            <button className={`${btn.primary} mb-3`}>Upload</button>
          </form>
        </Card>

        {isStaff && (
          <Card title="Officer review" className="mt-4">
            <form onSubmit={submitReview} className="max-w-xl" noValidate>
              <ErrorBox error={reviewErr} />
              <Field label="Status"><Select value={rv.status} onChange={(e) => setReview({ ...rv, status: e.target.value as CaseStatus })}>{CASE_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</Select></Field>
              <Field label="Proposed compensation"><Input type="number" min="0" step="0.01" value={rv.comp} onChange={(e) => setReview({ ...rv, comp: e.target.value })} /></Field>
              <Field label="Remarks" hint="Required when rejecting or requesting documents."><Textarea rows={3} value={rv.remarks} onChange={(e) => setReview({ ...rv, remarks: e.target.value })} /></Field>
              <button className={btn.primary}>Save review</button>
            </form>
          </Card>)}
        <Card title="Parcel boundary" className="mt-4">
          <ParcelMap height="260px" parcels={[{ id: data.parcel, parcel_code: data.parcel_code, survey_number: data.survey_number, village: data.village, area_acres: data.area_acres, land_type: data.land_type, verification_status: 'VERIFIED', acquisition_status: data.status, geometry: data.parcel_geometry } as never]} colorBy="acquisition" />
        </Card>
      </>)}
    </Async>
  )
}
