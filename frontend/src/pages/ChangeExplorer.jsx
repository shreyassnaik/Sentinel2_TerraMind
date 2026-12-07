import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, GeoJSON, useMap } from 'react-leaflet';
import { api } from '../services/api';
import 'leaflet/dist/leaflet.css';

// Fix Leaflet default marker icons
import L from 'leaflet';
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Map controller component to handle fitBounds
function MapController({ selectedCandidate, boundaryData, mapKey }) {
  const map = useMap();

  useEffect(() => {
    // Priority 1: Zoom to selected candidate
    if (selectedCandidate && selectedCandidate.geometry) {
      try {
        const tempLayer = L.geoJSON(selectedCandidate.geometry);
        const bounds = tempLayer.getBounds();
        
        // Validate bounds before fitting
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [50, 50], maxZoom: 17 });
        } else {
          console.warn('Invalid candidate bounds, skipping zoom');
        }
      } catch (err) {
        console.error('Failed to zoom to candidate:', err);
      }
    } 
    // Priority 2: Initial load - fit to boundary
    else if (boundaryData && mapKey === 'initial') {
      try {
        const tempLayer = L.geoJSON(boundaryData);
        const bounds = tempLayer.getBounds();
        
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [50, 50], maxZoom: 14 });
        }
      } catch (err) {
        console.error('Failed to fit boundary:', err);
      }
    }
  }, [selectedCandidate, boundaryData, map, mapKey]);

  return null;
}

export default function ChangeExplorer() {
  const [candidatesData, setCandidatesData] = useState(null);
  const [boundaryData, setBoundaryData] = useState(null);
  const [monitoringSummary, setMonitoringSummary] = useState(null);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCandidates, setShowCandidates] = useState(true);
  const [showBoundary, setShowBoundary] = useState(true);
  const [sortBy, setSortBy] = useState('area'); // 'area' or 'type'
  const [mapKey, setMapKey] = useState('initial');

  // Load data on mount
  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        
        // Load candidates GeoJSON (now reprojected to WGS84 by backend)
        const candidates = await api.getGeoJSON('buffer_change_polygons.geojson');
        setCandidatesData(candidates);

        // Load boundary (already in WGS84)
        const boundary = await api.getGeoJSON('bellandur_boundary_osm_19751547.geojson');
        setBoundaryData(boundary);

        // Load monitoring summary
        const summary = await api.getMonitoringSummary();
        setMonitoringSummary(summary);

        setError(null);
      } catch (err) {
        console.error('Failed to load data:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  // Process and sort candidates
  const candidates = candidatesData?.features || [];
  const sortedCandidates = [...candidates].sort((a, b) => {
    if (sortBy === 'area') {
      return (b.properties.area_ha || 0) - (a.properties.area_ha || 0);
    }
    return a.properties.change_type?.localeCompare(b.properties.change_type || '');
  });

  // Style for candidate polygons
  const candidateStyle = (feature) => {
    const isSelected = selectedCandidate === feature;
    return {
      fillColor: '#ff4444',
      fillOpacity: isSelected ? 0.7 : 0.4,
      color: '#ff0000',
      weight: isSelected ? 3 : 2,
      opacity: isSelected ? 1 : 0.8,
    };
  };

  // Style for boundary - bright cyan for visibility on satellite
  const boundaryStyle = {
    fillColor: 'transparent',
    fillOpacity: 0,
    color: '#00ffff',
    weight: 3,
    opacity: 0.9,
  };

  // Handle candidate selection
  const handleCandidateClick = (candidate) => {
    setSelectedCandidate(candidate);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-dark/95 text-white flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-gray-400">Loading monitoring data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-dark/95 text-white flex items-center justify-center">
        <div className="text-center max-w-md">
          <div className="text-red-500 text-5xl mb-4">⚠</div>
          <h2 className="text-2xl font-bold mb-2">Failed to Load Data</h2>
          <p className="text-gray-400 mb-4">{error}</p>
          <p className="text-sm text-gray-500">
            Make sure the backend API is running at http://localhost:8000
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen bg-dark text-white flex flex-col">
      {/* Header */}
      <div className="bg-dark-surface border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Change Explorer</h1>
          <p className="text-sm text-gray-400">
            Bellandur Lake • {monitoringSummary?.metadata?.dates?.['2020']} → {monitoringSummary?.metadata?.dates?.['2026']}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowBoundary(!showBoundary)}
            className={`px-4 py-2 rounded-lg text-sm transition-colors ${
              showBoundary
                ? 'bg-blue-500/20 text-blue-400 border border-blue-500/50'
                : 'bg-gray-800 text-gray-400 border border-gray-700'
            }`}
          >
            {showBoundary ? '✓' : ''} Lake Boundary
          </button>
          <button
            onClick={() => setShowCandidates(!showCandidates)}
            className={`px-4 py-2 rounded-lg text-sm transition-colors ${
              showCandidates
                ? 'bg-red-500/20 text-red-400 border border-red-500/50'
                : 'bg-gray-800 text-gray-400 border border-gray-700'
            }`}
          >
            {showCandidates ? '✓' : ''} Change Candidates
          </button>
        </div>
      </div>

      <div className="flex-1 flex overflow-hidden">
        {/* Candidate Navigator Sidebar */}
        <div className="w-80 bg-dark-surface border-r border-gray-800 flex flex-col overflow-hidden">
          <div className="p-4 border-b border-gray-800">
            <h2 className="font-semibold mb-2">Change Candidates</h2>
            <p className="text-xs text-gray-400 mb-3">
              {candidates.length} candidate{candidates.length !== 1 ? 's' : ''} detected • Total {candidates.reduce((sum, c) => sum + (c.properties.area_ha || 0), 0).toFixed(2)} ha
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setSortBy('area')}
                className={`flex-1 px-3 py-1.5 rounded text-xs transition-colors ${
                  sortBy === 'area'
                    ? 'bg-primary text-white'
                    : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                }`}
              >
                By Area
              </button>
              <button
                onClick={() => setSortBy('type')}
                className={`flex-1 px-3 py-1.5 rounded text-xs transition-colors ${
                  sortBy === 'type'
                    ? 'bg-primary text-white'
                    : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                }`}
              >
                By Type
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto">
            {sortedCandidates.length === 0 ? (
              <div className="p-8 text-center text-gray-500">
                <div className="text-4xl mb-2">🗺</div>
                <div className="text-sm">No candidates detected</div>
              </div>
            ) : (
              sortedCandidates.map((candidate, index) => {
                const props = candidate.properties;
                const isSelected = selectedCandidate === candidate;
                
                return (
                  <button
                    key={index}
                    onClick={() => handleCandidateClick(candidate)}
                    className={`w-full text-left p-4 border-b border-gray-800 transition-colors ${
                      isSelected
                        ? 'bg-primary/10 border-l-4 border-l-primary'
                        : 'hover:bg-dark-elevated border-l-4 border-l-transparent'
                    }`}
                  >
                    <div className="flex justify-between items-start mb-2">
                      <span className="font-medium text-sm">Candidate #{index + 1}</span>
                      <span className="text-xs bg-red-500/20 text-red-400 px-2 py-0.5 rounded">
                        {props.area_ha?.toFixed(2)} ha
                      </span>
                    </div>
                    <div className="text-xs text-gray-400">
                      <div>{props.change_type || 'Unknown'}</div>
                      <div className="mt-1 text-gray-500">{props.area_m2?.toFixed(0)} m²</div>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Map Container */}
        <div className="flex-1 relative">
          <MapContainer
            center={[12.934, 77.652]}
            zoom={14}
            style={{ height: '100%', width: '100%', background: '#0a0a0a' }}
            className="z-0"
          >
            {/* Esri World Imagery - Satellite Basemap */}
            <TileLayer
              attribution='&copy; <a href="https://www.esri.com/">Esri</a> &mdash; Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community'
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              maxZoom={19}
            />

            {/* Lake Boundary */}
            {showBoundary && boundaryData && (
              <GeoJSON
                data={boundaryData}
                style={boundaryStyle}
              />
            )}

            {/* Change Candidates */}
            {showCandidates && candidatesData && (
              <GeoJSON
                data={candidatesData}
                style={candidateStyle}
                onEachFeature={(feature, layer) => {
                  layer.on({
                    click: () => handleCandidateClick(feature),
                  });
                }}
              />
            )}

            <MapController
              selectedCandidate={selectedCandidate}
              boundaryData={boundaryData}
              mapKey={mapKey}
            />
          </MapContainer>

          {/* Map Legend */}
          <div className="absolute bottom-6 left-6 bg-dark-surface border border-gray-700 rounded-lg p-4 text-sm z-[1000] shadow-lg">
            <div className="font-semibold mb-3 text-gray-100">Legend</div>
            <div className="space-y-2.5">
              <div className="flex items-center gap-2">
                <div className="w-6 h-4 bg-red-500/40 border-2 border-red-500 rounded"></div>
                <span className="text-xs text-gray-200">Change Candidates ({candidates.length})</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-6 h-4 border-2 border-cyan-400 rounded bg-transparent"></div>
                <span className="text-xs text-gray-200">Lake Boundary (OSM)</span>
              </div>
            </div>
            <div className="mt-3 pt-3 border-t border-gray-700">
              <div className="text-xs text-gray-400">
                <div className="font-medium text-gray-300 mb-1">Basemap</div>
                <div>Esri World Imagery</div>
                <div className="mt-1">CRS: WGS84 (EPSG:4326)</div>
              </div>
            </div>
          </div>
        </div>

        {/* Investigation Panel */}
        <div className="w-96 bg-dark-surface border-l border-gray-800 flex flex-col overflow-hidden">
          {selectedCandidate ? (
            <>
              <div className="p-4 border-b border-gray-800">
                <h2 className="font-semibold mb-1">Candidate Investigation</h2>
                <p className="text-xs text-gray-400">
                  Detected change requiring field verification
                </p>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-6">
                {/* Overview */}
                <div>
                  <h3 className="text-sm font-semibold mb-3 text-primary">Overview</h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-400">Change Type:</span>
                      <span className="font-medium">{selectedCandidate.properties.change_type}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Affected Area:</span>
                      <span className="font-medium">{selectedCandidate.properties.area_ha} ha</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Area (m²):</span>
                      <span className="font-medium">{selectedCandidate.properties.area_m2.toFixed(0)} m²</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Buffer Zone:</span>
                      <span className="font-medium">{selectedCandidate.properties.buffer_m}m from boundary</span>
                    </div>
                  </div>
                </div>

                {/* Evidence */}
                <div>
                  <h3 className="text-sm font-semibold mb-3 text-primary">Evidence</h3>
                  <div className="space-y-3 text-sm">
                    <div>
                      <div className="text-gray-400 mb-1">Observation Period:</div>
                      <div className="font-medium">
                        {monitoringSummary?.metadata?.dates?.['2020']} → {monitoringSummary?.metadata?.dates?.['2026']}
                      </div>
                    </div>
                    <div>
                      <div className="text-gray-400 mb-1">Detection Method:</div>
                      <div className="text-xs">Rule-based spectral index classification</div>
                    </div>
                    <div className="bg-yellow-900/20 border border-yellow-700/50 rounded p-2 text-xs">
                      <div className="font-semibold text-yellow-300 mb-1">⚠ Seasonal Mismatch</div>
                      <div className="text-yellow-200">
                        Comparing April 2020 (dry season) with November 2026 (wet season). 
                        Seasonal vegetation differences may influence results.
                      </div>
                    </div>
                  </div>
                </div>

                {/* Technical Details */}
                <div>
                  <h3 className="text-sm font-semibold mb-3 text-primary">Technical Details</h3>
                  <div className="space-y-2 text-xs">
                    <div>
                      <div className="text-gray-400 mb-1">Data Source:</div>
                      <div>Sentinel-2 imagery (10-30m resolution)</div>
                    </div>
                    <div>
                      <div className="text-gray-400 mb-1">Classification Indices:</div>
                      <div>NDVI, NDWI, MNDWI, NDBI</div>
                    </div>
                    <div>
                      <div className="text-gray-400 mb-1">Original CRS:</div>
                      <div>EPSG:32643 (UTM Zone 43N, reprojected to WGS84 for display)</div>
                    </div>
                    <div>
                      <div className="text-gray-400 mb-1">Detection Config:</div>
                      <div>Buffer: {selectedCandidate.properties.buffer_m}m, Min area: {monitoringSummary?.metadata?.min_change_area_ha} ha</div>
                    </div>
                  </div>
                </div>

                {/* Review Status */}
                <div>
                  <h3 className="text-sm font-semibold mb-3 text-primary">Review Status</h3>
                  <div className="bg-gray-800 rounded p-3 text-sm">
                    <div className="text-gray-400 mb-2">Status: <span className="text-yellow-400 font-medium">Unreviewed</span></div>
                    <p className="text-xs text-gray-500">
                      This is an algorithm-detected candidate. Field verification is required to confirm whether this represents 
                      actual unauthorized land use change.
                    </p>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center p-6 text-center">
              <div>
                <div className="text-gray-600 text-5xl mb-4">🗺</div>
                <h3 className="font-semibold mb-2">No Candidate Selected</h3>
                <p className="text-sm text-gray-400">
                  Select a change candidate from the list or click on the map to view investigation details.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
