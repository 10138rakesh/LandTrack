import { NavLink, Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { Loading, btn } from './ui'

const links = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/parcels', label: 'Parcels' },
  { to: '/map', label: 'Map' },
  { to: '/projects', label: 'Projects' },
  { to: '/cases', label: 'Cases' },
  { to: '/reports', label: 'Reports', staff: true },
]

export function ProtectedLayout() {
  const { user, loading, logout, isStaff } = useAuth()
  const loc = useLocation()
  if (loading) return <Loading />
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname }} />
  return (
    <div className="min-h-screen">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2.5">
          <span className="text-lg font-bold">LandTrack</span>
          <nav aria-label="Main" className="flex flex-1 flex-wrap gap-1">
            {links.filter((l) => !l.staff || isStaff).map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end}
                className={({ isActive }) => `rounded-md px-3 py-1.5 text-sm ${isActive ? 'bg-emerald-100 font-medium text-emerald-900' : 'hover:bg-stone-100'}`}>
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-3 text-sm">
            <NavLink to="/profile" className="hover:underline">
              {user.full_name}
              <span className="ml-2 text-xs text-stone-500">{user.role}{user.district ? ` · ${user.district.name}` : ''}</span>
            </NavLink>
            <button className={btn.secondary} onClick={logout}>Sign out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-5"><Outlet /></main>
      <footer className="px-4 pb-6 text-center text-xs text-stone-500">
        Prototype for demonstration. All names, records, map boundaries and statistics are synthetic.
      </footer>
    </div>
  )
}
