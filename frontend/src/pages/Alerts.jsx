import { useEffect, useState } from 'react';
import { api } from '../services/api';
import Aurora from '../components/Aurora';

const STATUS_LABELS = {
  new: 'New',
  under_review: 'Under Review',
  confirmed: 'Confirmed',
  dismissed: 'Dismissed',
  resolved: 'Resolved',
};

const STATUS_COLORS = {
  new: 'bg-blue-500/20 text-blue-400 border-blue-500/50',
  under_review: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50',
  confirmed: 'bg-orange-500/20 text-orange-400 border-orange-500/50',
  dismissed: 'bg-gray-500/20 text-gray-400 border-gray-500/50',
  resolved: 'bg-green-500/20 text-green-400 border-green-500/50',
};

const VALID_TRANSITIONS = {
  new: ['under_review', 'dismissed'],
  under_review: ['confirmed', 'dismissed', 'resolved'],
  confirmed: ['resolved'],
  dismissed: [],
  resolved: [],
};

function StatusBadge({ status }) {
  return (
    <span className={`px-3 py-1 rounded-full text-xs font-medium border ${STATUS_COLORS[status]}`}>
      {STATUS_LABELS[status]}
    </span>
  );
}

function AlertListItem({ alert, onClick, isSelected }) {
  return (
    <button
      onClick={() => onClick(alert)}
      className={`w-full text-left p-4 border-b border-gray-800 transition-colors ${
        isSelected
          ? 'bg-primary/10 border-l-4 border-l-primary'
          : 'hover:bg-gray-800/50 border-l-4 border-l-transparent'
      }`}
    >
      <div className="flex justify-between items-start mb-2">
        <div>
          <div className="font-medium mb-1">{alert.monitoring_area}</div>
          <div className="text-sm text-gray-400">{alert.change_type}</div>
        </div>
        <StatusBadge status={alert.status} />
      </div>
      <div className="flex justify-between items-center text-xs text-gray-500">
        <span>{alert.area_ha.toFixed(2)} ha</span>
        <span>{new Date(alert.created_at).toLocaleDateString()}</span>
      </div>
    </button>
  );
}

function AlertDetail({ alert, onRefresh, onClose }) {
  const [updating, setUpdating] = useState(false);
  const [addingNote, setAddingNote] = useState(false);
  const [newNote, setNewNote] = useState('');
  const [newStatus, setNewStatus] = useState('');
  const [statusNotes, setStatusNotes] = useState('');
  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadHistory();
  }, [alert.alert_id]);

  async function loadHistory() {
    setLoadingHistory(true);
    try {
      const response = await api.getAlertHistory(alert.alert_id);
      setHistory(response.history || []);
      setError(null);
    } catch (err) {
      console.error('Failed to load history:', err);
      setError('Failed to load history');
    } finally {
      setLoadingHistory(false);
    }
  }

  async function handleStatusUpdate() {
    if (!newStatus) return;

    setUpdating(true);
    setError(null);
    
    try {
      await api.updateAlertStatus(alert.alert_id, {
        new_status: newStatus,
        notes: statusNotes || undefined,
        changed_by: 'web_user',
      });

      setNewStatus('');
      setStatusNotes('');
      await onRefresh();
      await loadHistory();
    } catch (err) {
      console.error('Failed to update status:', err);
      setError(err.message || 'Failed to update status');
    } finally {
      setUpdating(false);
    }
  }

  async function handleAddNote() {
    if (!newNote.trim()) return;

    setAddingNote(true);
    setError(null);

    try {
      await api.addAlertNote(alert.alert_id, {
        note: newNote,
        author: 'web_user',
      });

      setNewNote('');
      await onRefresh();
      await loadHistory();
    } catch (err) {
      console.error('Failed to add note:', err);
      setError(err.message || 'Failed to add note');
    } finally {
      setAddingNote(false);
    }
  }

  const allowedTransitions = VALID_TRANSITIONS[alert.status] || [];

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-6 border-b border-gray-800">
        <div className="flex justify-between items-start mb-4">
          <div>
            <h2 className="text-2xl font-bold mb-2">{alert.monitoring_area}</h2>
            <p className="text-gray-400">Alert #{alert.alert_id.slice(0, 8)}</p>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors"
          >
            ✕
          </button>
        </div>
        <StatusBadge status={alert.status} />
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {error && (
          <div className="bg-red-900/20 border border-red-700 rounded-lg p-3 text-sm text-red-400">
            {error}
          </div>
        )}

        {/* Overview */}
        <section>
          <h3 className="font-semibold mb-3">Overview</h3>
          <div className="bg-gray-800/50 rounded-lg p-4 space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-400">Change Type:</span>
              <span className="font-medium">{alert.change_type}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Affected Area:</span>
              <span className="font-medium">{alert.area_ha.toFixed(2)} ha ({alert.area_m2.toFixed(0)} m²)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Detected:</span>
              <span className="font-medium">{new Date(alert.detected_at).toLocaleString()}</span>
            </div>
            {alert.boundary_source && (
              <div className="flex justify-between">
                <span className="text-gray-400">Boundary Source:</span>
                <span className="font-medium">{alert.boundary_source}</span>
              </div>
            )}
          </div>
        </section>

        {/* Observation Dates */}
        <section>
          <h3 className="font-semibold mb-3">Observation Period</h3>
          <div className="bg-gray-800/50 rounded-lg p-4 space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-400">First Observation:</span>
              <span className="font-medium">{alert.source_date_1}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Second Observation:</span>
              <span className="font-medium">{alert.source_date_2}</span>
            </div>
            <div className="bg-yellow-900/20 border border-yellow-700/50 rounded p-2 text-xs text-yellow-200 mt-2">
              Note: Seasonal difference between observations may affect classification results.
            </div>
          </div>
        </section>

        {/* Location */}
        {(alert.centroid_x && alert.centroid_y) && (
          <section>
            <h3 className="font-semibold mb-3">Location</h3>
            <div className="bg-gray-800/50 rounded-lg p-4 text-sm">
              <div className="flex justify-between mb-1">
                <span className="text-gray-400">Centroid:</span>
                <span className="font-mono text-xs">
                  {alert.centroid_x.toFixed(2)}, {alert.centroid_y.toFixed(2)}
                </span>
              </div>
              <div className="text-xs text-gray-500">CRS: {alert.crs}</div>
            </div>
          </section>
        )}

        {/* Current Notes */}
        {alert.notes && (
          <section>
            <h3 className="font-semibold mb-3">Current Notes</h3>
            <div className="bg-gray-800/50 rounded-lg p-4 text-sm whitespace-pre-wrap">
              {alert.notes}
            </div>
          </section>
        )}

        {/* Status Update */}
        {allowedTransitions.length > 0 && (
          <section>
            <h3 className="font-semibold mb-3">Update Status</h3>
            <div className="bg-gray-800/50 rounded-lg p-4 space-y-3">
              <div>
                <label className="block text-sm text-gray-400 mb-2">New Status</label>
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="w-full bg-dark-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-primary"
                  disabled={updating}
                >
                  <option value="">Select new status...</option>
                  {allowedTransitions.map(status => (
                    <option key={status} value={status}>
                      {STATUS_LABELS[status]}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-2">Status Change Notes (Optional)</label>
                <textarea
                  value={statusNotes}
                  onChange={(e) => setStatusNotes(e.target.value)}
                  placeholder="Explain the reason for this status change..."
                  className="w-full bg-dark-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-primary resize-none"
                  rows={3}
                  disabled={updating}
                />
              </div>
              <button
                onClick={handleStatusUpdate}
                disabled={!newStatus || updating}
                className="w-full bg-primary hover:bg-primary/90 disabled:bg-gray-700 disabled:cursor-not-allowed text-white py-2 px-4 rounded transition-colors text-sm font-medium"
              >
                {updating ? 'Updating...' : 'Update Status'}
              </button>
            </div>
          </section>
        )}

        {/* Add Note */}
        <section>
          <h3 className="font-semibold mb-3">Add Investigation Note</h3>
          <div className="bg-gray-800/50 rounded-lg p-4 space-y-3">
            <textarea
              value={newNote}
              onChange={(e) => setNewNote(e.target.value)}
              placeholder="Add observations, field visit notes, or other relevant information..."
              className="w-full bg-dark-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-primary resize-none"
              rows={4}
              disabled={addingNote}
            />
            <button
              onClick={handleAddNote}
              disabled={!newNote.trim() || addingNote}
              className="w-full bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:cursor-not-allowed text-white py-2 px-4 rounded transition-colors text-sm font-medium"
            >
              {addingNote ? 'Adding...' : 'Add Note'}
            </button>
          </div>
        </section>

        {/* History */}
        <section>
          <h3 className="font-semibold mb-3">History</h3>
          {loadingHistory ? (
            <div className="text-center py-4 text-gray-400 text-sm">Loading history...</div>
          ) : history.length === 0 ? (
            <div className="text-center py-4 text-gray-500 text-sm">No history records</div>
          ) : (
            <div className="space-y-3">
              {history.map((entry, index) => (
                <div key={index} className="bg-gray-800/50 rounded-lg p-4">
                  <div className="flex justify-between items-start mb-2">
                    <div className="font-medium text-sm">{entry.event_type}</div>
                    <div className="text-xs text-gray-500">
                      {new Date(entry.timestamp).toLocaleString()}
                    </div>
                  </div>
                  {entry.old_value && (
                    <div className="text-xs text-gray-400 mb-1">
                      From: <span className="font-medium">{entry.old_value}</span>
                    </div>
                  )}
                  {entry.new_value && (
                    <div className="text-xs text-gray-400 mb-1">
                      To: <span className="font-medium">{entry.new_value}</span>
                    </div>
                  )}
                  {entry.notes && (
                    <div className="text-sm mt-2 text-gray-300">{entry.notes}</div>
                  )}
                  {entry.changed_by && (
                    <div className="text-xs text-gray-500 mt-2">By: {entry.changed_by}</div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [statistics, setStatistics] = useState(null);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      setLoading(true);
      
      const params = {};
      if (filterStatus) params.status = filterStatus;

      const [alertsResponse, statsResponse] = await Promise.all([
        api.listAlerts(params),
        api.getAlertStatistics(),
      ]);

      setAlerts(alertsResponse.alerts || []);
      setStatistics(statsResponse);
      setError(null);
    } catch (err) {
      console.error('Failed to load alerts:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function refreshCurrentAlert() {
    if (!selectedAlert) return;
    
    try {
      const updated = await api.getAlert(selectedAlert.alert_id);
      setSelectedAlert(updated);
      
      // Also refresh the list
      await loadData();
    } catch (err) {
      console.error('Failed to refresh alert:', err);
    }
  }

  // Test record IDs to filter out (identified in Phase 1 audit)
  const TEST_RECORD_IDS = [
    'ccd8e80a-5e40-4b4d-8b84-0e28db9c1ee5', // "Fake Lake"
    'daf13547-78a4-4fc1-8d38-b5639c4fbc27', // "Test"
  ];

  // Filter to exclude test records based on ID
  const isTestRecord = (alert) => TEST_RECORD_IDS.includes(alert.alert_id);

  const filteredAlerts = alerts
    .filter(alert => !isTestRecord(alert)) // Exclude test records
    .filter(alert => {
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        return (
          alert.monitoring_area.toLowerCase().includes(term) ||
          alert.change_type.toLowerCase().includes(term) ||
          alert.alert_id.toLowerCase().includes(term)
        );
      }
      return true;
    });

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-gray-600">Loading alerts...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center max-w-md">
          <div className="text-red-500 text-5xl mb-4">⚠</div>
          <h2 className="text-2xl font-bold mb-2">Failed to Load Alerts</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={loadData}
            className="bg-primary hover:bg-primary/90 text-white py-2 px-6 rounded-lg transition-colors"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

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

      <div className="max-w-7xl mx-auto px-6 py-8" style={{ position: 'relative', zIndex: 1 }}>
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Alerts & Investigations</h1>
          <p className="text-gray-600">Manage and investigate detected land cover changes</p>
        </div>

        {/* Statistics Dashboard */}
        {statistics && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
            <div className="bg-white border border-gray-200 rounded-lg p-4">
              <div className="text-2xl font-bold text-gray-900">{statistics.total_alerts || 0}</div>
              <div className="text-sm text-gray-600">Total Alerts</div>
            </div>
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="text-2xl font-bold text-blue-700">{statistics.by_status?.new || 0}</div>
              <div className="text-sm text-blue-600">New</div>
            </div>
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <div className="text-2xl font-bold text-yellow-700">{statistics.by_status?.under_review || 0}</div>
              <div className="text-sm text-yellow-600">Under Review</div>
            </div>
            <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
              <div className="text-2xl font-bold text-orange-700">{statistics.by_status?.confirmed || 0}</div>
              <div className="text-sm text-orange-600">Confirmed</div>
            </div>
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <div className="text-2xl font-bold text-green-700">{statistics.by_status?.resolved || 0}</div>
              <div className="text-sm text-green-600">Resolved</div>
            </div>
          </div>
        )}

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Alert List */}
          <div className="lg:col-span-1">
            <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
              {/* Filters */}
              <div className="p-4 border-b border-gray-200 space-y-3">
                <input
                  type="text"
                  placeholder="Search alerts..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-primary"
                />
                <select
                  value={filterStatus}
                  onChange={(e) => {
                    setFilterStatus(e.target.value);
                    setLoading(true);
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-primary"
                >
                  <option value="">All Statuses</option>
                  <option value="new">New</option>
                  <option value="under_review">Under Review</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="dismissed">Dismissed</option>
                  <option value="resolved">Resolved</option>
                </select>
              </div>

              {/* List */}
              <div className="overflow-y-auto" style={{ maxHeight: 'calc(100vh - 400px)' }}>
                {filteredAlerts.length === 0 ? (
                  <div className="p-8 text-center text-gray-500">
                    <div className="text-4xl mb-2">📋</div>
                    <div className="text-sm">No alerts found</div>
                  </div>
                ) : (
                  filteredAlerts.map(alert => (
                    <AlertListItem
                      key={alert.alert_id}
                      alert={alert}
                      onClick={setSelectedAlert}
                      isSelected={selectedAlert?.alert_id === alert.alert_id}
                    />
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Alert Detail */}
          <div className="lg:col-span-2">
            <div className="bg-white border border-gray-200 rounded-lg overflow-hidden h-full">
              {selectedAlert ? (
                <AlertDetail
                  alert={selectedAlert}
                  onRefresh={refreshCurrentAlert}
                  onClose={() => setSelectedAlert(null)}
                />
              ) : (
                <div className="flex items-center justify-center h-full p-8 text-center">
                  <div>
                    <div className="text-gray-400 text-6xl mb-4">🔍</div>
                    <h3 className="text-xl font-semibold text-gray-900 mb-2">No Alert Selected</h3>
                    <p className="text-gray-600">
                      Select an alert from the list to view details and manage its investigation status.
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
