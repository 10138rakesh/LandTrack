import { Card, PageHeader } from '../components/ui'
import { useAuth } from '../hooks/useAuth'

export default function Profile() {
  const { user } = useAuth()
  if (!user) return null
  const rows: [string, string][] = [
    ['Username', user.username], ['Name', user.full_name], ['Email', user.email || '—'], ['Phone', user.phone || '—'],
    ['Role (group)', user.role ?? 'No role assigned'],
    ['Assigned district', user.district ? `${user.district.name} (${user.district.code})` : 'Not assigned'],
  ]
  return (
    <>
      <PageHeader title="My profile" />
      <Card><dl className="grid max-w-xl grid-cols-[max-content_1fr] gap-x-6 gap-y-2 text-sm">
        {rows.map(([k, v]) => (<><dt key={k} className="text-stone-500">{k}</dt><dd key={k + 'v'}>{v}</dd></>))}
      </dl></Card>
    </>
  )
}
