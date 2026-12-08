import React, { lazy, Suspense } from 'react'
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import ChangeExplorer from './pages/ChangeExplorer'
import Comparison from './pages/Comparison'
import Alerts, { AlertDetailPage } from './pages/Alerts'
import Analytics from './pages/Analytics'
import Reports from './pages/Reports'

// Loaded lazily so a 3D library failure cannot crash the rest of the application
const Lake3D = lazy(() => import('./pages/Lake3D'))

class Lake3DErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }
  static getDerivedStateFromError(error) {
    return { error }
  }
  render() {
    if (this.state.error) {
      return (
        <div className="flex flex-col items-center justify-center min-h-[60vh] text-gray-600 gap-4 p-8">
          <div className="text-5xl">⚠</div>
          <h2 className="text-xl font-semibold text-gray-800">3D workspace failed to load</h2>
          <p className="text-sm text-gray-500 max-w-md text-center">
            {this.state.error?.message || 'Could not initialise the 3D renderer.'}
          </p>
        </div>
      )
    }
    return this.props.children
  }
}

function Lake3DRoute() {
  return (
    <Lake3DErrorBoundary>
      <Suspense fallback={
        <div className="flex items-center justify-center min-h-[60vh] text-gray-500">
          Loading 3D workspace…
        </div>
      }>
        <Lake3D />
      </Suspense>
    </Lake3DErrorBoundary>
  )
}

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="explorer" element={<ChangeExplorer />} />
          <Route path="comparison" element={<Comparison />} />
          <Route path="alerts" element={<Alerts />} />
          <Route path="alerts/:id" element={<AlertDetailPage />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="reports" element={<Reports />} />
          <Route path="lake-3d" element={<Lake3DRoute />} />
        </Route>
      </Routes>
    </Router>
  )
}

export default App
