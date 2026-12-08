import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import Aurora from '../components/Aurora'
import api from '../services/api'

export default function Overview() {
  const [health, setHealth] = useState(null)
  const [stats, setStats] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [monitoringSummary, setMonitoringSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true)
        
        // Fetch health status
        const healthData = await api.getHealth()
        setHealth(healthData)
        
        // Fetch alert statistics
        const statsData = await api.getAlertStatistics()
        setStats(statsData)
        
        // Fetch recent alerts
        const alertsData = await api.listAlerts({ limit: 5 })
        setAlerts(alertsData.alerts || [])
        
        // Fetch monitoring summary for additional context
        const summaryData = await api.getMonitoringSummary()
        setMonitoringSummary(summaryData)
        
        setError(null)
      } catch (err) {
        console.error('Failed to fetch data:', err)
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [])

  return (
    <div className="min-h-screen" style={{ background: 'transparent' }}>
      {/* Aurora Background - Fixed behind header at page top */}
      <div className="fixed inset-x-0 top-0 h-[600px] pointer-events-none" style={{ zIndex: 0 }}>
        <Aurora
          colorStops={['#5227FF', '#7cff67', '#5227FF']}
          amplitude={1}
          blend={0.5}
          height={0.45}
          speed={1}
          glow={0.6}
          layers={1}
          direction="top"
          className="absolute inset-0"
        />
      </div>

      {/* Hero Section */}
      <section className="relative overflow-hidden" style={{ zIndex: 1 }}>
        {/* Hero Content */}
        <div className="relative z-10 max-w-7xl mx-auto px-6 py-20">
          <div className="text-center">
            <h1 className="text-6xl font-bold text-gray-900 mb-6">
              GeoSpectra
            </h1>
            <p className="text-2xl text-gray-700 mb-4">
              Geospatial Land Cover Monitoring
            </p>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto mb-8">
              Sentinel-2 satellite imagery analysis and change detection for environmental monitoring
            </p>

            {/* Status Badge */}
            {health && (
              <div className="inline-flex items-center space-x-3 bg-white/90 backdrop-blur-sm rounded-full px-6 py-3 shadow-lg">
                <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-sm font-medium text-gray-900">
                  {health.status === 'healthy' ? 'System Online' : 'System Status Unknown'}
                </span>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Error State */}
      {error && (
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-sm text-red-800">
              <strong>Connection Error:</strong> {error}
            </p>
            <p className="text-xs text-red-600 mt-1">
              Make sure the backend API is running on http://localhost:8000
            </p>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-6 py-12">
        {/* Statistics Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
          {/* Total Alerts */}
          <div className="card">
            <div className="text-sm font-medium text-gray-500 mb-2">Total Alerts</div>
            <div className="text-4xl font-bold text-gray-900 mb-1">
              {loading ? '...' : stats?.total_alerts || 0}
            </div>
            <p className="text-sm text-gray-600">
              Detected change candidates
            </p>
          </div>

          {/* By Status */}
          <div className="card">
            <div className="text-sm font-medium text-gray-500 mb-2">Under Review</div>
            <div className="text-4xl font-bold text-primary mb-1">
              {loading ? '...' : stats?.by_status?.under_review || 0}
            </div>
            <p className="text-sm text-gray-600">
              Active investigations
            </p>
          </div>

          {/* Affected Area */}
          <div className="card">
            <div className="text-sm font-medium text-gray-500 mb-2">Affected Area</div>
            <div className="text-4xl font-bold text-gray-900 mb-1">
              {loading ? '...' : stats?.total_affected_area_ha?.toFixed(2) || '0.00'}
              <span className="text-lg font-normal text-gray-500 ml-2">ha</span>
            </div>
            <p className="text-sm text-gray-600">
              Total detected change area
            </p>
          </div>
        </div>

        {/* Pilot Information */}
        <div className="card mb-12">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">Monitoring Area</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h3 className="font-semibold text-gray-900 mb-3">Bellandur Lake, Bengaluru</h3>
              <ul className="space-y-2 text-sm text-gray-600">
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Location:</strong> Karnataka, India</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Lake Area:</strong> {monitoringSummary?.metadata?.boundary_area_ha ? `${monitoringSummary.metadata.boundary_area_ha.toFixed(2)} ha` : 'Loading...'}</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Data Source:</strong> Sentinel-2 Level-2A</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>CRS:</strong> {monitoringSummary?.metadata?.crs || 'Loading...'}</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Resolution:</strong> {monitoringSummary?.metadata?.pixel_resolution_m ? `${monitoringSummary.metadata.pixel_resolution_m}m` : 'Loading...'} pixel size</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Buffer Zone:</strong> {monitoringSummary?.metadata?.buffer_distance_m ? `${monitoringSummary.metadata.buffer_distance_m}m` : 'Loading...'} monitoring area</span>
                </li>
              </ul>
            </div>
            <div>
              <h3 className="font-semibold text-gray-900 mb-3">Observation Dates</h3>
              <ul className="space-y-2 text-sm text-gray-600">
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Baseline:</strong> {monitoringSummary?.metadata?.dates?.['2020'] || 'Loading...'}</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Recent:</strong> {monitoringSummary?.metadata?.dates?.['2026'] || 'Loading...'}</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Method:</strong> Rule-based spectral indices</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Indices:</strong> NDVI, NDWI, MNDWI, NDBI</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Analysis Date:</strong> {monitoringSummary?.metadata?.analysis_date || 'Loading...'}</span>
                </li>
                <li className="flex items-start">
                  <span className="text-primary mr-2">•</span>
                  <span><strong>Candidates Detected:</strong> {monitoringSummary?.zone3_buffer?.changes_to_buildup?.polygon_count ?? 'Loading...'}</span>
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* Recent Alerts */}
        {alerts.length > 0 && (
          <div className="mb-12">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold text-gray-900">Recent Candidates</h2>
              <Link to="/alerts" className="text-primary hover:text-primary/80 font-medium">
                View all →
              </Link>
            </div>
            <div className="space-y-4">
              {alerts.map((alert) => (
                <div key={alert.alert_id} className="card flex items-center justify-between">
                  <div>
                    <div className="font-semibold text-gray-900 mb-1">
                      {alert.monitoring_area}
                    </div>
                    <div className="text-sm text-gray-600">
                      {alert.change_type} • {alert.area_ha.toFixed(2)} ha
                    </div>
                  </div>
                  <div className="text-right">
                    <div className={`inline-block px-3 py-1 rounded-full text-xs font-medium ${
                      alert.status === 'new' ? 'bg-blue-100 text-blue-800' :
                      alert.status === 'under_review' ? 'bg-yellow-100 text-yellow-800' :
                      alert.status === 'confirmed' ? 'bg-orange-100 text-orange-800' :
                      alert.status === 'dismissed' ? 'bg-gray-100 text-gray-800' :
                      'bg-green-100 text-green-800'
                    }`}>
                      {alert.status.replace('_', ' ')}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      {new Date(alert.created_at).toLocaleDateString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Quick Actions */}
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">Quick Actions</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <Link to="/explorer" className="card group hover:shadow-lg transition-all duration-200">
              <div className="text-primary text-2xl mb-3">🗺️</div>
              <h3 className="font-bold text-gray-900 mb-2 group-hover:text-primary transition-colors">
                Change Explorer
              </h3>
              <p className="text-sm text-gray-600">
                Interactive map workspace for investigating detected changes
              </p>
            </Link>

            <Link to="/alerts" className="card group hover:shadow-lg transition-all duration-200">
              <div className="text-primary text-2xl mb-3">📋</div>
              <h3 className="font-bold text-gray-900 mb-2 group-hover:text-primary transition-colors">
                Manage Alerts
              </h3>
              <p className="text-sm text-gray-600">
                Review, update status, and add investigation notes
              </p>
            </Link>

            <Link to="/analytics" className="card group hover:shadow-lg transition-all duration-200">
              <div className="text-primary text-2xl mb-3">📊</div>
              <h3 className="font-bold text-gray-900 mb-2 group-hover:text-primary transition-colors">
                View Analytics
              </h3>
              <p className="text-sm text-gray-600">
                Land cover statistics and change analysis
              </p>
            </Link>

            <Link to="/reports" className="card group hover:shadow-lg transition-all duration-200">
              <div className="text-primary text-2xl mb-3">📄</div>
              <h3 className="font-bold text-gray-900 mb-2 group-hover:text-primary transition-colors">
                Reports & Exports
              </h3>
              <p className="text-sm text-gray-600">
                Download data, visualizations, and investigation reports
              </p>
            </Link>
          </div>
        </div>

        {/* Important Notice */}
        <div className="mt-12 bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <h3 className="font-semibold text-gray-900 mb-2">⚠️ Important Notice</h3>
          <p className="text-sm text-gray-700 leading-relaxed">
            Detected changes are preliminary candidates identified through rule-based spectral analysis. 
            They require field verification before concluding any land use violations or environmental impacts. 
            The 2020-2026 comparison includes a seasonal mismatch that may affect vegetation-based classifications.
          </p>
        </div>
      </div>
    </div>
  )
}
