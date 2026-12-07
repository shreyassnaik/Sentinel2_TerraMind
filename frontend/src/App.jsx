import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import ChangeExplorer from './pages/ChangeExplorer'
import Comparison from './pages/Comparison'
import Alerts from './pages/Alerts'
import Analytics from './pages/Analytics'
import Reports from './pages/Reports'

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="explorer" element={<ChangeExplorer />} />
          <Route path="comparison" element={<Comparison />} />
          <Route path="alerts" element={<Alerts />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="reports" element={<Reports />} />
        </Route>
      </Routes>
    </Router>
  )
}

export default App
