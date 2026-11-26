import { Route, Routes } from 'react-router-dom'
import { ProtectedLayout } from './components/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Parcels from './pages/Parcels'
import ParcelDetail from './pages/ParcelDetail'
import ParcelForm from './pages/ParcelForm'
import MapPage from './pages/MapPage'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import ProjectSelect from './pages/ProjectSelect'
import Cases from './pages/Cases'
import CaseDetailPage from './pages/CaseDetail'
import Reports from './pages/Reports'
import Profile from './pages/Profile'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<ProtectedLayout />}>
        <Route index element={<Dashboard />} />
        <Route path="parcels" element={<Parcels />} />
        <Route path="parcels/new" element={<ParcelForm />} />
        <Route path="parcels/:id" element={<ParcelDetail />} />
        <Route path="parcels/:id/edit" element={<ParcelForm />} />
        <Route path="map" element={<MapPage />} />
        <Route path="projects" element={<Projects />} />
        <Route path="projects/:id" element={<ProjectDetail />} />
        <Route path="projects/:id/select" element={<ProjectSelect />} />
        <Route path="cases" element={<Cases />} />
        <Route path="cases/:id" element={<CaseDetailPage />} />
        <Route path="reports" element={<Reports />} />
        <Route path="profile" element={<Profile />} />
        <Route path="*" element={<div className="p-8 text-center">Page not found.</div>} />
      </Route>
    </Routes>
  )
}
