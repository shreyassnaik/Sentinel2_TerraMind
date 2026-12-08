import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { MapContainer, TileLayer, GeoJSON } from 'react-leaflet';
import { api } from '../services/api';
import Aurora from '../components/Aurora';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// ─── Constants ────────────────────────────────────────────────────────────────

const STATUS_LABELS = {
  new: 'New',
  under_review: 'Under Review',
  confirmed: 'Confirmed',
  dismissed: 'Dismissed',
  resolved: 'Resolved',
};

const STATUS_COLORS = {
  new: 'bg-blue-100 text-blue-800 border border-blue-200',
  under_review: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
  confirmed: 'bg-orange-100 text-orange-800 border border-orange-200',
  dismissed: 'bg-gray-100 text-gray-600 border border-gray-200',
  resolved: 'bg-green-100 text-green-800 border border-green-200',
};

// Class labels and colours matching the classification pipeline
const CLASS_COLORS = {
  Water:    { bg: '#0000FF', text: '#ffffff' },
  Wetland:  { bg: '#00FFFF', text: '#000000' },
  'Built-up': { bg: '#FF0000', text: '#ffffff' },
  Forest:   { bg: '#228B22', text: '#ffffff' },
  Cropland: { bg: '#FFFF00', text: '#000000' },
  Barren:   { bg: '#D2691E', text: '#ffffff' },
};

// Valid status transitions (mirrors backend)
const VALID_TRANSITIONS = {
  new: ['under_review', 'dismissed'],
  under_review: ['confirmed', 'dismissed', 'resolved'],
  confirmed: ['resolved'],
  dismissed: [],
  resolved: [],
};

// ─── Shared helpers ───────────────────────────────────────────────────────────

function StatusBadge({ status }) {
  return (
    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${STATUS_COLORS[status] ?? 'bg-gray-100 text-gray-600 border border-gray-200'}`}>
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}

function ClassChip({ label }) {
  const col = CLASS_COLORS[label];
  if (!col) return <span className="font-semibold">{label}</span>;
  return (
    <span
      className="inline-block px-2 py-0.5 rounded text-xs font-bold"
      style={{ backgroundColor: col.bg, color: col.text }}
    >
      {label}
    </span>
  );
}

/** Parse a change_type like "Water→Built-up" or "To_Built-up" into { from, to }. */
function parseChangeType(changeType) {
  if (!changeType) return { from: null, to: null };
  if (changeType.includes('→')) {
    const [from, to] = changeType.split('→').map(s => s.trim());
    return { from, to };
  }
  if (changeType.startsWith('To_')) {
    return { from: null, to: changeType.replace('To_', '').replace(/-/g, ' ') };
  }
  return { from: null, to: changeType };
}

// ─── UTM Zone 43N (EPSG:32643) → WGS84 reprojection ─────────────────────────
// Pure-JS inverse Transverse Mercator. Zone 43N: central meridian 75°E, k0=0.9996.
// Accurate to <1 m for the Bellandur area; no external library needed.

function utmToWgs84(easting, northing) {
  const k0 = 0.9996;
  const a  = 6378137.0;
  const f  = 1 / 298.257223563;
  const e2 = 2 * f - f * f;
  const e4 = e2 * e2;
  const e6 = e4 * e2;
  const e1 = (1 - Math.sqrt(1 - e2)) / (1 + Math.sqrt(1 - e2));

  const lon0 = 75 * Math.PI / 180; // central meridian for zone 43
  const x = easting - 500000;
  const y = northing; // northern hemisphere — no false northing subtraction

  const M = y / k0;
  const mu = M / (a * (1 - e2/4 - 3*e4/64 - 5*e6/256));

  const phi1 = mu
    + (3*e1/2 - 27*e1*e1*e1/32) * Math.sin(2*mu)
    + (21*e1*e1/16 - 55*e1*e1*e1*e1/32) * Math.sin(4*mu)
    + (151*e1*e1*e1/96) * Math.sin(6*mu)
    + (1097*e1*e1*e1*e1/512) * Math.sin(8*mu);

  const N1  = a / Math.sqrt(1 - e2 * Math.sin(phi1)**2);
  const T1  = Math.tan(phi1)**2;
  const C1  = e2 / (1 - e2) * Math.cos(phi1)**2;
  const R1  = a * (1 - e2) / Math.pow(1 - e2 * Math.sin(phi1)**2, 1.5);
  const D   = x / (N1 * k0);

  const lat = phi1
    - (N1 * Math.tan(phi1) / R1) * (
        D*D/2
      - (5 + 3*T1 + 10*C1 - 4*C1*C1 - 9*e2/(1-e2)) * D*D*D*D/24
      + (61 + 90*T1 + 298*C1 + 45*T1*T1 - 252*e2/(1-e2) - 3*C1*C1) * D*D*D*D*D*D/720
    );

  const lon = lon0 + (
      D
    - (1 + 2*T1 + C1) * D*D*D/6
    + (5 - 2*C1 + 28*T1 - 3*C1*C1 + 8*e2/(1-e2) + 24*T1*T1) * D*D*D*D*D/120
  ) / Math.cos(phi1);

  return [lon * 180 / Math.PI, lat * 180 / Math.PI]; // [lng, lat]
}

/** Reproject a GeoJSON geometry's coordinates from UTM 43N to WGS84 in-place (returns new object). */
function reprojectGeometry(geom) {
  function reprojectRing(ring) {
    return ring.map(([x, y]) => utmToWgs84(x, y));
  }
  if (geom.type === 'Polygon') {
    return { ...geom, coordinates: geom.coordinates.map(reprojectRing) };
  }
  if (geom.type === 'MultiPolygon') {
    return { ...geom, coordinates: geom.coordinates.map(poly => poly.map(reprojectRing)) };
  }
  if (geom.type === 'Point') {
    return { ...geom, coordinates: utmToWgs84(geom.coordinates[0], geom.coordinates[1]) };
  }
  return geom; // unsupported type — return as-is
}

// ─── Alert detail map panel ───────────────────────────────────────────────────

function AlertMap({ alert }) {
  if (!alert.geometry) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-lg flex items-center justify-center h-48 text-sm text-gray-500">
        No geometry available
      </div>
    );
  }

  let geoJsonData = null;
  try {
    const geom = typeof alert.geometry === 'string' ? JSON.parse(alert.geometry) : alert.geometry;

    // Detect UTM: easting values for Bellandur are ~700,000–900,000 (well outside ±180)
    const firstCoord = geom?.coordinates?.[0]?.[0];
    const firstX = Array.isArray(firstCoord) ? firstCoord[0] : firstCoord;
    const isUtm = firstX != null && Math.abs(firstX) > 180;

    const wgs84Geom = isUtm ? reprojectGeometry(geom) : geom;
    geoJsonData = { type: 'Feature', geometry: wgs84Geom, properties: {} };
  } catch (err) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-lg flex items-center justify-center h-48 text-sm text-gray-500">
        Could not parse geometry
      </div>
    );
  }

  return (
    <div className="rounded-lg overflow-hidden border border-gray-200" style={{ height: 240 }}>
      <MapContainer
        bounds={L.geoJSON(geoJsonData).getBounds().pad(0.3)}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={false}
        zoomControl={true}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />
        <GeoJSON
          data={geoJsonData}
          style={{ color: '#ef4444', weight: 2, fillColor: '#ef4444', fillOpacity: 0.25 }}
        />
      </MapContainer>
    </div>
  );
}

// ─── Full alert detail panel ──────────────────────────────────────────────────

function AlertDetailPanel({ alert, onRefresh, onClose }) {
  const [updating, setUpdating] = useState(false);
  const [addingNote, setAddingNote] = useState(false);
  const [newNote, setNewNote] = useState('');
  const [newStatus, setNewStatus] = useState('');
  const [statusNotes, setStatusNotes] = useState('');
  const [history, setHistory] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [actionSuccess, setActionSuccess] = useState(null);

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    try {
      const response = await api.getAlertHistory(alert.alert_id);
      // Backend returns: { alert_id, history: [{history_id, alert_id, old_status, new_status, changed_at, changed_by, notes}] }
      setHistory(response.history ?? []);
    } catch (err) {
      console.error('Failed to load history:', err);
    } finally {
      setLoadingHistory(false);
    }
  }, [alert.alert_id]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  async function handleStatusUpdate() {
    if (!newStatus) return;
    setUpdating(true);
    setActionError(null);
    setActionSuccess(null);
    try {
      await api.updateAlertStatus(alert.alert_id, {
        new_status: newStatus,
        notes: statusNotes || undefined,
        changed_by: 'web_user',
      });
      setNewStatus('');
      setStatusNotes('');
      setActionSuccess('Status updated successfully.');
      await onRefresh();
      await loadHistory();
    } catch (err) {
      setActionError(err.message || 'Failed to update status.');
    } finally {
      setUpdating(false);
    }
  }

  async function handleAddNote() {
    if (!newNote.trim()) return;
    setAddingNote(true);
    setActionError(null);
    setActionSuccess(null);
    try {
      await api.addAlertNote(alert.alert_id, { note: newNote, author: 'web_user' });
      setNewNote('');
      setActionSuccess('Note added.');
      await onRefresh();
      await loadHistory();
    } catch (err) {
      setActionError(err.message || 'Failed to add note.');
    } finally {
      setAddingNote(false);
    }
  }

  const allowedTransitions = VALID_TRANSITIONS[alert.status] ?? [];
  const { from: classFrom, to: classTo } = parseChangeType(alert.change_type);

  return (
    <div className="flex flex-col h-full text-gray-900">
      {/* ── Header ── */}
      <div className="px-6 py-5 border-b border-gray-200 bg-white sticky top-0 z-10">
        <div className="flex justify-between items-start gap-4">
          <div className="min-w-0">
            <h2 className="text-xl font-bold leading-tight truncate">{alert.monitoring_area}</h2>
            <p className="text-xs text-gray-400 mt-0.5 font-mono">ID: {alert.alert_id}</p>
          </div>
          {onClose && (
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-700 transition-colors flex-shrink-0 text-lg"
              aria-label="Close detail"
            >
              ✕
            </button>
          )}
        </div>
        <div className="mt-3 flex items-center gap-3 flex-wrap">
          <StatusBadge status={alert.status} />
          <span className="text-xs text-gray-500">{alert.area_ha?.toFixed(2) ?? '—'} ha affected</span>
        </div>
      </div>

      {/* ── Scrollable body ── */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-gray-50">

        {/* Feedback banners */}
        {actionError && (
          <div className="bg-red-50 border border-red-300 rounded-lg px-4 py-3 text-sm text-red-700 flex justify-between">
            <span>{actionError}</span>
            <button onClick={() => setActionError(null)} className="ml-4 font-bold">×</button>
          </div>
        )}
        {actionSuccess && (
          <div className="bg-green-50 border border-green-300 rounded-lg px-4 py-3 text-sm text-green-700 flex justify-between">
            <span>{actionSuccess}</span>
            <button onClick={() => setActionSuccess(null)} className="ml-4 font-bold">×</button>
          </div>
        )}

        {/* ── A. Summary ── */}
        <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
            Alert Summary
          </div>
          <dl className="divide-y divide-gray-100 text-sm">
            <Row label="Change type" value={alert.change_type} />
            <Row label="Area" value={alert.area_ha != null ? `${alert.area_ha.toFixed(2)} ha (${alert.area_m2 != null ? Math.round(alert.area_m2).toLocaleString() : '—'} m²)` : '—'} />
            <Row label="Comparison period" value={
              alert.source_date_1 && alert.source_date_2
                ? `${alert.source_date_1} → ${alert.source_date_2}`
                : '—'
            } />
            <Row label="Record created" value={alert.created_at ? new Date(alert.created_at).toLocaleString() : '—'} />
            {alert.boundary_source && <Row label="Boundary source" value={`${alert.boundary_source}${alert.boundary_id ? ` (${alert.boundary_id})` : ''}`} />}
            {alert.candidate_key && <Row label="Candidate key" value={<span className="font-mono text-xs">{alert.candidate_key}</span>} />}
          </dl>
        </section>

        {/* ── B. Spatial evidence ── */}
        <section>
          <h3 className="font-semibold text-sm text-gray-700 mb-2">Spatial Evidence</h3>
          <AlertMap alert={alert} />
        </section>

        {/* ── C. Change explanation ── */}
        <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
            Classification-Derived Change
          </div>
          <div className="p-4 space-y-3">
            <div className="flex items-center gap-3 text-sm">
              {classFrom
                ? <><ClassChip label={classFrom} /><span className="text-gray-400">→</span><ClassChip label={classTo ?? alert.change_type} /></>
                : <><span className="text-gray-500">Previous class unknown</span><span className="text-gray-400">→</span><ClassChip label={classTo ?? alert.change_type} /></>
              }
            </div>
            <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-3 space-y-1">
              <p className="font-semibold">⚠ Candidate — not confirmed change</p>
              <p>
                This record is derived from a rule-based spectral comparison between the{' '}
                <strong>April 2020 (pre-monsoon)</strong> and{' '}
                <strong>November 2026 (post-monsoon)</strong> observations.
                Seasonal differences in vegetation, water levels, and atmospheric conditions
                can produce apparent spectral changes that do not represent real land-cover change.
                Field verification is required before treating this as confirmed.
              </p>
            </div>
            {alert.crs && (
              <p className="text-xs text-gray-400">Geometry CRS: {alert.crs}</p>
            )}
          </div>
        </section>

        {/* ── D. Investigation workflow ── */}

        {/* Status update */}
        {allowedTransitions.length > 0 && (
          <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
              Update Review Status
            </div>
            <div className="p-4 space-y-3">
              <select
                value={newStatus}
                onChange={e => setNewStatus(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary bg-white"
                disabled={updating}
              >
                <option value="">Select new status…</option>
                {allowedTransitions.map(s => (
                  <option key={s} value={s}>{STATUS_LABELS[s]}</option>
                ))}
              </select>
              <textarea
                value={statusNotes}
                onChange={e => setStatusNotes(e.target.value)}
                placeholder="Reason for this status change (optional)…"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary resize-none"
                rows={2}
                disabled={updating}
              />
              <button
                onClick={handleStatusUpdate}
                disabled={!newStatus || updating}
                className="w-full bg-primary hover:bg-primary/90 disabled:bg-gray-200 disabled:text-gray-400 disabled:cursor-not-allowed text-white py-2 px-4 rounded-lg transition-colors text-sm font-medium"
              >
                {updating ? 'Updating…' : 'Update Status'}
              </button>
            </div>
          </section>
        )}

        {/* Current notes */}
        {alert.notes && (
          <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
              Investigation Notes
            </div>
            <pre className="p-4 text-sm whitespace-pre-wrap font-sans text-gray-700">{alert.notes}</pre>
          </section>
        )}

        {/* Add note */}
        <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
            Add Investigation Note
          </div>
          <div className="p-4 space-y-3">
            <textarea
              value={newNote}
              onChange={e => setNewNote(e.target.value)}
              placeholder="Field visit observations, evidence, or other notes…"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary resize-none"
              rows={3}
              disabled={addingNote}
            />
            <button
              onClick={handleAddNote}
              disabled={!newNote.trim() || addingNote}
              className="w-full bg-gray-700 hover:bg-gray-600 disabled:bg-gray-200 disabled:text-gray-400 disabled:cursor-not-allowed text-white py-2 px-4 rounded-lg transition-colors text-sm font-medium"
            >
              {addingNote ? 'Adding…' : 'Add Note'}
            </button>
          </div>
        </section>

        {/* History timeline */}
        <section className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 font-semibold text-sm text-gray-700">
            Activity History
          </div>
          <div className="p-4">
            {loadingHistory ? (
              <p className="text-sm text-gray-400 text-center py-2">Loading…</p>
            ) : history.length === 0 ? (
              <p className="text-sm text-gray-400 text-center py-2">No history records</p>
            ) : (
              <ol className="relative border-l border-gray-200 space-y-4 ml-2">
                {history.map((entry, i) => {
                  // Backend fields: history_id, alert_id, old_status, new_status, changed_at, changed_by, notes
                  const label = entry.old_status
                    ? `${STATUS_LABELS[entry.old_status] ?? entry.old_status} → ${STATUS_LABELS[entry.new_status] ?? entry.new_status}`
                    : `Created · ${STATUS_LABELS[entry.new_status] ?? entry.new_status}`;
                  return (
                    <li key={entry.history_id ?? i} className="ml-4">
                      <div className="absolute -left-1.5 mt-1 h-3 w-3 rounded-full border border-white bg-gray-300" />
                      <div className="text-xs text-gray-400 mb-0.5">
                        {entry.changed_at ? new Date(entry.changed_at).toLocaleString() : '—'}
                        {entry.changed_by ? ` · ${entry.changed_by}` : ''}
                      </div>
                      <p className="text-sm font-medium text-gray-800">{label}</p>
                      {entry.notes && (
                        <p className="text-sm text-gray-600 mt-0.5">{entry.notes}</p>
                      )}
                    </li>
                  );
                })}
              </ol>
            )}
          </div>
        </section>

      </div>
    </div>
  );
}

function Row({ label, value }) {
  return (
    <div className="flex justify-between items-start gap-4 px-4 py-2.5 text-sm">
      <span className="text-gray-500 flex-shrink-0">{label}</span>
      <span className="text-gray-900 text-right">{value ?? '—'}</span>
    </div>
  );
}

// ─── Alert list item ──────────────────────────────────────────────────────────

function AlertListItem({ alert, isSelected, onSelect }) {
  return (
    <button
      onClick={() => onSelect(alert.alert_id)}
      className={`w-full text-left px-4 py-3 border-b border-gray-100 transition-colors ${
        isSelected
          ? 'bg-primary/5 border-l-4 border-l-primary'
          : 'hover:bg-gray-50 border-l-4 border-l-transparent'
      }`}
    >
      <div className="flex justify-between items-start gap-2 mb-1.5">
        <span className="font-medium text-sm text-gray-900 leading-tight">{alert.monitoring_area}</span>
        <StatusBadge status={alert.status} />
      </div>
      <div className="text-xs text-gray-500 mb-1">{alert.change_type}</div>
      <div className="flex justify-between text-xs text-gray-400">
        <span>{alert.area_ha?.toFixed(2) ?? '—'} ha</span>
        <span>{alert.created_at ? new Date(alert.created_at).toLocaleDateString() : '—'}</span>
      </div>
    </button>
  );
}

// ─── Standalone detail page (direct URL /alerts/:id) ─────────────────────────

export function AlertDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [alert, setAlert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchAlert = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getAlert(id);
      setAlert(data);
    } catch (err) {
      setError(err.message || 'Alert not found');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { fetchAlert(); }, [fetchAlert]);

  return (
    <div className="min-h-screen" style={{ background: 'transparent' }}>
      <div className="fixed inset-x-0 top-0 h-[600px] pointer-events-none" style={{ zIndex: 0 }}>
        <Aurora colorStops={['#5227FF', '#7cff67', '#5227FF']} amplitude={1} blend={0.5} height={0.45} speed={1} glow={0.6} layers={1} direction="top" className="absolute inset-0" />
      </div>

      <div className="max-w-3xl mx-auto px-6 py-8" style={{ position: 'relative', zIndex: 1 }}>
        {/* Back link */}
        <Link to="/alerts" className="inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-900 mb-6 transition-colors">
          ← Back to Alerts
        </Link>

        {loading && (
          <div className="bg-white border border-gray-200 rounded-xl p-16 text-center">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary mx-auto mb-4" />
            <p className="text-gray-500 text-sm">Loading alert…</p>
          </div>
        )}

        {error && (
          <div className="bg-white border border-red-200 rounded-xl p-10 text-center">
            <div className="text-4xl mb-3">⚠️</div>
            <h2 className="text-lg font-bold text-gray-900 mb-2">Could not load alert</h2>
            <p className="text-gray-600 text-sm mb-6">{error}</p>
            <div className="flex justify-center gap-3">
              <button onClick={fetchAlert} className="bg-primary text-white px-5 py-2 rounded-lg text-sm hover:bg-primary/90 transition-colors">
                Retry
              </button>
              <button onClick={() => navigate('/alerts')} className="bg-gray-100 text-gray-700 px-5 py-2 rounded-lg text-sm hover:bg-gray-200 transition-colors">
                Back to list
              </button>
            </div>
          </div>
        )}

        {alert && !loading && (
          <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
            <AlertDetailPanel alert={alert} onRefresh={fetchAlert} onClose={null} />
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Main Alerts list page ────────────────────────────────────────────────────

export default function Alerts() {
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState([]);
  const [statistics, setStatistics] = useState(null);
  const [selectedAlertId, setSelectedAlertId] = useState(null);
  const [selectedAlert, setSelectedAlert] = useState(null);    // full detail object
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [listError, setListError] = useState(null);
  const [detailError, setDetailError] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  // Load list + stats whenever filter changes
  const loadList = useCallback(async () => {
    setLoadingList(true);
    setListError(null);
    try {
      const params = {};
      if (filterStatus) params.status = filterStatus;
      const [alertsRes, statsRes] = await Promise.all([
        api.listAlerts(params),
        api.getAlertStatistics(),
      ]);
      setAlerts(alertsRes.alerts ?? []);
      setStatistics(statsRes);
    } catch (err) {
      setListError(err.message || 'Failed to load alerts');
    } finally {
      setLoadingList(false);
    }
  }, [filterStatus]);

  useEffect(() => { loadList(); }, [loadList]);

  // Load full alert detail when selection changes
  useEffect(() => {
    if (!selectedAlertId) {
      setSelectedAlert(null);
      return;
    }
    let cancelled = false;
    setLoadingDetail(true);
    setDetailError(null);
    api.getAlert(selectedAlertId)
      .then(data => { if (!cancelled) { setSelectedAlert(data); setLoadingDetail(false); } })
      .catch(err => { if (!cancelled) { setDetailError(err.message || 'Failed to load alert'); setLoadingDetail(false); } });
    return () => { cancelled = true; };
  }, [selectedAlertId]);

  // Refresh current detail + relist
  const refreshCurrent = useCallback(async () => {
    await loadList();
    if (selectedAlertId) {
      try {
        const data = await api.getAlert(selectedAlertId);
        setSelectedAlert(data);
      } catch (_) {}
    }
  }, [loadList, selectedAlertId]);

  const filteredAlerts = alerts.filter(a => {
    if (!searchTerm) return true;
    const t = searchTerm.toLowerCase();
    return (
      a.monitoring_area?.toLowerCase().includes(t) ||
      a.change_type?.toLowerCase().includes(t) ||
      a.alert_id?.toLowerCase().includes(t)
    );
  });

  return (
    <div className="min-h-screen" style={{ background: 'transparent' }}>
      {/* Aurora */}
      <div className="fixed inset-x-0 top-0 h-[600px] pointer-events-none" style={{ zIndex: 0 }}>
        <Aurora colorStops={['#5227FF', '#7cff67', '#5227FF']} amplitude={1} blend={0.5} height={0.45} speed={1} glow={0.6} layers={1} direction="top" className="absolute inset-0" />
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8" style={{ position: 'relative', zIndex: 1 }}>

        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Alerts &amp; Investigations</h1>
          <p className="text-gray-600">Review and investigate candidate land-cover changes detected between the 2020 and 2026 observations.</p>
        </div>

        {/* Statistics */}
        {statistics && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4 mb-8">
            {[
              { label: 'Total', value: statistics.total_alerts ?? 0, cls: 'bg-white border-gray-200 text-gray-900' },
              { label: 'New', value: statistics.by_status?.new ?? 0, cls: 'bg-blue-50 border-blue-200 text-blue-800' },
              { label: 'Under Review', value: statistics.by_status?.under_review ?? 0, cls: 'bg-yellow-50 border-yellow-200 text-yellow-800' },
              { label: 'Confirmed', value: statistics.by_status?.confirmed ?? 0, cls: 'bg-orange-50 border-orange-200 text-orange-800' },
              { label: 'Resolved', value: statistics.by_status?.resolved ?? 0, cls: 'bg-green-50 border-green-200 text-green-800' },
            ].map(({ label, value, cls }) => (
              <div key={label} className={`border rounded-lg p-4 ${cls}`}>
                <div className="text-2xl font-bold">{value}</div>
                <div className="text-xs mt-0.5 opacity-75">{label}</div>
              </div>
            ))}
          </div>
        )}

        {/* List error */}
        {listError && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6 flex justify-between items-center">
            <span className="text-red-700 text-sm">{listError}</span>
            <button onClick={loadList} className="text-sm text-red-700 underline ml-4">Retry</button>
          </div>
        )}

        {/* Two-column layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

          {/* Left: list */}
          <div className="lg:col-span-1">
            <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
              {/* Filters */}
              <div className="p-4 border-b border-gray-100 space-y-3">
                <input
                  type="text"
                  placeholder="Search alerts…"
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-primary"
                />
                <select
                  value={filterStatus}
                  onChange={e => setFilterStatus(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-primary bg-white"
                >
                  <option value="">All statuses</option>
                  <option value="new">New</option>
                  <option value="under_review">Under Review</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="dismissed">Dismissed</option>
                  <option value="resolved">Resolved</option>
                </select>
              </div>

              {/* Items */}
              <div className="overflow-y-auto" style={{ maxHeight: 'calc(100vh - 420px)', minHeight: 120 }}>
                {loadingList ? (
                  <div className="p-8 text-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-2" />
                    <p className="text-gray-400 text-sm">Loading…</p>
                  </div>
                ) : filteredAlerts.length === 0 ? (
                  <div className="p-8 text-center text-gray-400">
                    <div className="text-3xl mb-2">📋</div>
                    <p className="text-sm">No alerts match the current filter.</p>
                  </div>
                ) : (
                  filteredAlerts.map(a => (
                    <AlertListItem
                      key={a.alert_id}
                      alert={a}
                      isSelected={selectedAlertId === a.alert_id}
                      onSelect={setSelectedAlertId}
                    />
                  ))
                )}
              </div>
            </div>
          </div>

          {/* Right: detail */}
          <div className="lg:col-span-2">
            <div className="bg-white border border-gray-200 rounded-xl overflow-hidden" style={{ minHeight: 400 }}>
              {!selectedAlertId ? (
                <div className="flex flex-col items-center justify-center h-full p-12 text-center" style={{ minHeight: 400 }}>
                  <div className="text-5xl mb-4 text-gray-300">🔍</div>
                  <h3 className="text-lg font-semibold text-gray-700 mb-2">Select an alert</h3>
                  <p className="text-gray-400 text-sm max-w-xs">
                    Click any alert in the list to view its full details and investigation workflow.
                  </p>
                </div>
              ) : loadingDetail ? (
                <div className="flex flex-col items-center justify-center h-full p-12" style={{ minHeight: 400 }}>
                  <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary mb-4" />
                  <p className="text-gray-400 text-sm">Loading alert details…</p>
                </div>
              ) : detailError ? (
                <div className="flex flex-col items-center justify-center h-full p-12 text-center" style={{ minHeight: 400 }}>
                  <div className="text-4xl mb-3">⚠️</div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">Could not load alert</h3>
                  <p className="text-gray-500 text-sm mb-6">{detailError}</p>
                  <button
                    onClick={() => setSelectedAlertId(selectedAlertId)} // retrigger effect
                    className="bg-primary text-white px-5 py-2 rounded-lg text-sm hover:bg-primary/90"
                  >
                    Retry
                  </button>
                </div>
              ) : selectedAlert ? (
                <AlertDetailPanel
                  alert={selectedAlert}
                  onRefresh={refreshCurrent}
                  onClose={() => { setSelectedAlertId(null); setSelectedAlert(null); }}
                />
              ) : null}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
