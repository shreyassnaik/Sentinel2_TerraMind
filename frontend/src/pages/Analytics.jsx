import { useEffect, useState } from 'react';
import { api } from '../services/api';
import Aurora from '../components/Aurora';

function VisualizationCard({ title, description, filename, imageUrl, limitations }) {
  const [imageError, setImageError] = useState(false);
  const [imageLoading, setImageLoading] = useState(true);

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
      <div className="p-4 border-b border-gray-200">
        <h3 className="font-semibold text-gray-900 mb-1">{title}</h3>
        <p className="text-sm text-gray-600">{description}</p>
      </div>
      
      <div className="relative bg-gray-50">
        {imageLoading && !imageError && (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
          </div>
        )}
        
        {imageError ? (
          <div className="p-8 text-center text-gray-500">
            <div className="text-4xl mb-2">📊</div>
            <div className="text-sm">Failed to load visualization</div>
            <div className="text-xs text-gray-400 mt-1">{filename}</div>
          </div>
        ) : (
          <img
            src={imageUrl}
            alt={title}
            className={`w-full h-auto ${imageLoading ? 'opacity-0' : 'opacity-100'} transition-opacity duration-300`}
            onLoad={() => setImageLoading(false)}
            onError={() => {
              setImageError(true);
              setImageLoading(false);
            }}
          />
        )}
      </div>

      {limitations && limitations.length > 0 && (
        <div className="p-4 bg-yellow-50 border-t border-yellow-200">
          <div className="text-xs font-semibold text-yellow-800 mb-2">⚠ Analysis Limitations</div>
          <ul className="text-xs text-yellow-700 space-y-1">
            {limitations.map((limitation, index) => (
              <li key={index}>• {limitation}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value, sublabel, trend, color = 'blue' }) {
  const colorClasses = {
    blue: 'bg-blue-50 border-blue-200 text-blue-700',
    green: 'bg-green-50 border-green-200 text-green-700',
    red: 'bg-red-50 border-red-200 text-red-700',
    yellow: 'bg-yellow-50 border-yellow-200 text-yellow-700',
    gray: 'bg-gray-50 border-gray-200 text-gray-700',
  };

  return (
    <div className={`border rounded-lg p-4 ${colorClasses[color]}`}>
      <div className="text-sm mb-1">{label}</div>
      <div className="text-2xl font-bold mb-1">{value}</div>
      {sublabel && <div className="text-xs opacity-75">{sublabel}</div>}
      {trend && <div className="text-xs mt-2 font-medium">{trend}</div>}
    </div>
  );
}

export default function Analytics() {
  const [monitoringSummary, setMonitoringSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        const summary = await api.getMonitoringSummary();
        setMonitoringSummary(summary);
        setError(null);
      } catch (err) {
        console.error('Failed to load monitoring summary:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-gray-600">Loading analytics...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center max-w-md">
          <div className="text-red-500 text-5xl mb-4">⚠</div>
          <h2 className="text-2xl font-bold mb-2">Failed to Load Analytics</h2>
          <p className="text-gray-600 mb-4">{error}</p>
        </div>
      </div>
    );
  }

  const metadata = monitoringSummary?.metadata || {};
  const zone2_2020 = monitoringSummary?.zone2_surrounding_land?.['2020'] || {};
  const zone2_2026 = monitoringSummary?.zone2_surrounding_land?.['2026'] || {};
  const zone3 = monitoringSummary?.zone3_buffer || {};

  // Calculate key metrics
  const totalAreaHa = metadata.boundary_area_ha?.toFixed(2) || 'N/A';
  const bufferDistance = zone3.distance_m || metadata.buffer_distance_m || 'N/A';
  const changePolygons = zone3.changes_to_buildup?.polygon_count || 0;
  const changeAreaHa = zone3.changes_to_buildup?.total_area_ha?.toFixed(2) || '0.00';

  // Calculate land cover changes for surrounding area
  const water2020 = zone2_2020.classes?.['0']?.area_ha || 0;
  const water2026 = zone2_2026.classes?.['0']?.area_ha || 0;
  const waterChange = ((water2026 - water2020) / water2020 * 100).toFixed(1);

  const builtup2020 = zone2_2020.classes?.['2']?.area_ha || 0;
  const builtup2026 = zone2_2026.classes?.['2']?.area_ha || 0;
  const builtupChange = ((builtup2026 - builtup2020) / builtup2020 * 100).toFixed(1);

  const wetland2020 = zone2_2020.classes?.['1']?.area_ha || 0;
  const wetland2026 = zone2_2026.classes?.['1']?.area_ha || 0;
  const wetlandChange = ((wetland2026 - wetland2020) / wetland2020 * 100).toFixed(1);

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
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Analytics & Insights</h1>
          <p className="text-gray-600">
            Land cover analysis for Bellandur Lake monitoring area
          </p>
          <p className="text-sm text-gray-500 mt-1">
            Observation period: {metadata.dates?.['2020']} → {metadata.dates?.['2026']}
          </p>
        </div>

        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <MetricCard
            label="Monitoring Area"
            value={`${totalAreaHa} ha`}
            sublabel={`Lake interior + ${bufferDistance}m buffer`}
            color="blue"
          />
          <MetricCard
            label="Change Candidates"
            value={changePolygons}
            sublabel={`${changeAreaHa} ha affected`}
            color="red"
          />
          <MetricCard
            label="Water Coverage"
            value={`${water2026.toFixed(0)} ha`}
            trend={waterChange > 0 ? `+${waterChange}%` : `${waterChange}%`}
            sublabel="Surrounding area 2026"
            color={waterChange > 0 ? 'blue' : 'red'}
          />
          <MetricCard
            label="Built-up Area"
            value={`${builtup2026.toFixed(0)} ha`}
            trend={builtupChange > 0 ? `+${builtupChange}%` : `${builtupChange}%`}
            sublabel="Surrounding area 2026"
            color={builtupChange > 0 ? 'red' : 'green'}
          />
        </div>

        {/* Analysis Period Notice */}
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-8">
          <div className="flex items-start gap-3">
            <div className="text-yellow-600 text-xl">⚠</div>
            <div>
              <div className="font-semibold text-yellow-800 mb-1">Important Analysis Context</div>
              <div className="text-sm text-yellow-700 space-y-1">
                <p><strong>Seasonal Mismatch:</strong> April 2020 (dry season) vs November 2026 (wet season) - vegetation and water levels differ</p>
                <p><strong>Classification Method:</strong> Rule-based spectral indices (NDVI, NDWI, MNDWI, NDBI) - no machine learning or ground truth validation</p>
                <p><strong>Resolution:</strong> 30m Sentinel-2 imagery - fine details may not be captured</p>
                <p><strong>Boundary Source:</strong> {metadata.boundary_source || 'OpenStreetMap'} (reference only, not legal cadastral)</p>
              </div>
            </div>
          </div>
        </div>

        {/* Visualizations Grid */}
        <div className="space-y-8">
          {/* Three Zone Composition */}
          <section>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Zone-Based Analysis</h2>
            <div className="grid grid-cols-1 gap-6">
              <VisualizationCard
                title="Three-Zone Composition Analysis"
                description="Spatial analysis divided into lake interior (Zone 1), surrounding land (Zone 2), and 100m buffer zone (Zone 3) showing land cover distribution and transitions."
                filename="three_zone_composition.png"
                imageUrl={api.getVisualizationUrl('three_zone_composition.png')}
                limitations={[
                  'Zone boundaries derived from OSM, not official cadastral data',
                  'Aquatic vegetation detection is provisional',
                  `30m resolution limits boundary precision`,
                ]}
              />
            </div>
          </section>

          {/* Land Cover Comparisons */}
          <section>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Land Cover Area Comparison</h2>
            <div className="grid grid-cols-1 gap-6">
              <VisualizationCard
                title="Land Cover Area Changes (2020 vs 2026)"
                description="Comparison of land cover class areas between the two observation periods, showing gains and losses in each category."
                filename="land_cover_area_comparison.png"
                imageUrl={api.getVisualizationUrl('land_cover_area_comparison.png')}
                limitations={[
                  'Seasonal difference affects vegetation-based classes',
                  'No correction for phenological variation',
                  'Wetland classification may include seasonal water variation',
                ]}
              />
            </div>
          </section>

          {/* Transition Matrix */}
          <section>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Land Cover Transitions</h2>
            <div className="grid grid-cols-1 gap-6">
              <VisualizationCard
                title="Land Cover Transition Matrix"
                description="Detailed matrix showing pixel-level transitions between land cover classes from 2020 to 2026, revealing change patterns and trajectories."
                filename="land_cover_transition_matrix.png"
                imageUrl={api.getVisualizationUrl('land_cover_transition_matrix.png')}
                limitations={[
                  'Transitions may include seasonal effects, not just actual land use change',
                  'Matrix shows pixel counts, not area-corrected transitions',
                  'High water-to-wetland transitions likely seasonal',
                ]}
              />
            </div>
          </section>

          {/* Buffer Zone Candidates */}
          <section>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Change Detection Results</h2>
            <div className="grid grid-cols-1 gap-6">
              <VisualizationCard
                title="Buffer Zone Candidate Ranking"
                description="Ranking of detected change candidates in the 100m buffer zone around the lake boundary, sorted by affected area and change severity."
                filename="buffer_candidate_ranking.png"
                imageUrl={api.getVisualizationUrl('buffer_candidate_ranking.png')}
                limitations={[
                  'All candidates are algorithm-detected, not field-verified',
                  'Ranking by area only - does not assess actual land use legality',
                  'Field verification required for all candidates',
                ]}
              />
            </div>
          </section>

          {/* Spectral Diagnostics */}
          <section>
            <h2 className="text-xl font-bold text-gray-900 mb-4">Spectral Index Diagnostics</h2>
            <div className="grid grid-cols-1 gap-6">
              <VisualizationCard
                title="Spectral Index Analysis"
                description="Distribution and behavior of key spectral indices (NDVI, NDWI, MNDWI, NDBI) used for classification, showing index ranges for each land cover class."
                filename="spectral_index_diagnostics.png"
                imageUrl={api.getVisualizationUrl('spectral_index_diagnostics.png')}
                limitations={[
                  'Index thresholds are rule-based, not data-driven',
                  'No accuracy validation against ground truth',
                  'Index behavior varies with atmospheric conditions',
                  'Seasonal variation affects all vegetation indices',
                ]}
              />
            </div>
          </section>
        </div>

        {/* Summary Statistics */}
        <div className="mt-8 bg-white border border-gray-200 rounded-lg p-6">
          <h2 className="text-xl font-bold text-gray-900 mb-4">Surrounding Land Statistics (Zone 2)</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* 2020 Data */}
            <div>
              <h3 className="font-semibold text-gray-700 mb-3">2020 (April - Dry Season)</h3>
              <div className="space-y-2 text-sm">
                {Object.entries(zone2_2020.classes || {}).map(([classId, data]) => (
                  <div key={classId} className="flex justify-between items-center py-2 border-b border-gray-100">
                    <span className="text-gray-600">{data.name}:</span>
                    <span className="font-medium">
                      {data.area_ha.toFixed(1)} ha ({data.percentage.toFixed(1)}%)
                    </span>
                  </div>
                ))}
                <div className="flex justify-between items-center py-2 font-semibold">
                  <span>Total:</span>
                  <span>{zone2_2020.total_area_ha?.toFixed(1)} ha</span>
                </div>
              </div>
            </div>

            {/* 2026 Data */}
            <div>
              <h3 className="font-semibold text-gray-700 mb-3">2026 (November - Wet Season)</h3>
              <div className="space-y-2 text-sm">
                {Object.entries(zone2_2026.classes || {}).map(([classId, data]) => (
                  <div key={classId} className="flex justify-between items-center py-2 border-b border-gray-100">
                    <span className="text-gray-600">{data.name}:</span>
                    <span className="font-medium">
                      {data.area_ha.toFixed(1)} ha ({data.percentage.toFixed(1)}%)
                    </span>
                  </div>
                ))}
                <div className="flex justify-between items-center py-2 font-semibold">
                  <span>Total:</span>
                  <span>{zone2_2026.total_area_ha?.toFixed(1)} ha</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Methodology Note */}
        <div className="mt-8 bg-gray-100 border border-gray-300 rounded-lg p-6">
          <h3 className="font-semibold text-gray-900 mb-3">Analysis Methodology</h3>
          <div className="text-sm text-gray-700 space-y-2">
            <p><strong>Data Source:</strong> Sentinel-2 MSI Level-2A imagery (10-30m resolution)</p>
            <p><strong>Bands Used:</strong> B02 (Blue), B03 (Green), B04 (Red), B8A (NIR), B11 (SWIR1), B12 (SWIR2)</p>
            <p><strong>Classification:</strong> Rule-based thresholding of spectral indices</p>
            <p><strong>Indices:</strong> NDVI (vegetation), NDWI (water), MNDWI (modified water), NDBI (built-up)</p>
            <p><strong>Coordinate System:</strong> {metadata.crs || 'EPSG:32643'} (UTM Zone 43N)</p>
            <p><strong>Minimum Change Area:</strong> {metadata.min_change_area_ha || 0.01} ha ({metadata.pixel_area_ha || 0.09} ha per pixel)</p>
          </div>
        </div>

        {/* Limitations Disclosure */}
        <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="font-semibold text-blue-900 mb-3">📋 Analysis Limitations & Disclaimers</h3>
          <ul className="text-sm text-blue-800 space-y-1">
            {metadata.limitations?.map((limitation, index) => (
              <li key={index}>• {limitation}</li>
            ))}
            <li>• No ground-truth validation or accuracy assessment conducted</li>
            <li>• Changes represent algorithm detections, not confirmed illegal activity</li>
            <li>• All candidates require field verification before action</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
