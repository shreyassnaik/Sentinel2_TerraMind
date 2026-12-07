import { useEffect, useState } from 'react';
import { api } from '../services/api';
import Aurora from '../components/Aurora';
import { 
  Map, 
  Mountain, 
  BarChart3, 
  FileText, 
  FileJson, 
  Table2, 
  TrendingUp, 
  PieChart, 
  Network, 
  Target, 
  Sparkles, 
  Image, 
  Map as MapIcon,
  Download,
  AlertTriangle
} from 'lucide-react';

function ExportCard({ title, description, items, onExport, loading }) {
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
      <p className="text-sm text-gray-600 mb-4">{description}</p>
      <div className="space-y-2">
        {items.map((item, index) => (
          <button
            key={index}
            onClick={() => onExport(item)}
            disabled={loading}
            className="w-full text-left px-4 py-3 bg-gray-50 hover:bg-gray-100 disabled:bg-gray-100 disabled:cursor-not-allowed border border-gray-200 rounded-lg transition-colors flex items-center justify-between group"
          >
            <div className="flex items-center gap-3">
              <div className="text-primary flex-shrink-0">
                {item.icon}
              </div>
              <div>
                <div className="font-medium text-gray-900">{item.name}</div>
                <div className="text-xs text-gray-500">{item.subtitle}</div>
              </div>
            </div>
            <Download 
              size={18} 
              className="text-primary opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0" 
            />
          </button>
        ))}
      </div>
    </div>
  );
}

function ReportPreview({ data, type }) {
  if (!data) return null;

  if (type === 'monitoring-summary') {
    const metadata = data.metadata || {};
    const zone3 = data.zone3_buffer || {};
    
    return (
      <div className="bg-gray-50 rounded-lg p-6 font-mono text-xs space-y-4">
        <div>
          <div className="font-bold text-gray-900 mb-2">TERRAMIND MONITORING REPORT</div>
          <div className="text-gray-700">Analysis Date: {metadata.analysis_date}</div>
          <div className="text-gray-700">Monitoring Area: Bellandur Lake</div>
          <div className="text-gray-700">Boundary Source: {metadata.boundary_source}</div>
        </div>
        
        <div className="border-t border-gray-300 pt-4">
          <div className="font-bold text-gray-900 mb-2">OBSERVATION PERIOD</div>
          <div className="text-gray-700">First: {metadata.dates?.['2020']}</div>
          <div className="text-gray-700">Second: {metadata.dates?.['2026']}</div>
          <div className="text-yellow-700 mt-2">⚠ Seasonal difference: April (dry) vs November (wet)</div>
        </div>

        <div className="border-t border-gray-300 pt-4">
          <div className="font-bold text-gray-900 mb-2">KEY FINDINGS</div>
          <div className="text-gray-700">Total monitoring area: {metadata.boundary_area_ha?.toFixed(2)} ha</div>
          <div className="text-gray-700">Buffer zone distance: {zone3.distance_m}m</div>
          <div className="text-gray-700">Change candidates detected: {zone3.changes_to_buildup?.polygon_count || 0}</div>
          <div className="text-gray-700">Total change area: {zone3.changes_to_buildup?.total_area_ha?.toFixed(2) || 0} ha</div>
        </div>

        <div className="border-t border-gray-300 pt-4">
          <div className="font-bold text-gray-900 mb-2">METHODOLOGY</div>
          <div className="text-gray-700">Classification: Rule-based spectral indices</div>
          <div className="text-gray-700">Resolution: {metadata.pixel_resolution_m}m Sentinel-2</div>
          <div className="text-gray-700">CRS: {metadata.crs}</div>
          <div className="text-gray-700">Min detection area: {metadata.min_change_area_ha} ha</div>
        </div>

        <div className="border-t border-gray-300 pt-4">
          <div className="font-bold text-gray-900 mb-2">LIMITATIONS</div>
          {metadata.limitations?.map((limitation, index) => (
            <div key={index} className="text-gray-700">• {limitation}</div>
          ))}
        </div>
      </div>
    );
  }

  if (type === 'candidates') {
    return (
      <div className="bg-gray-50 rounded-lg p-6 font-mono text-xs">
        <div className="text-gray-700">GeoJSON Feature Collection</div>
        <div className="text-gray-700 mt-2">Type: {data.type}</div>
        <div className="text-gray-700">Features: {data.features?.length || 0}</div>
        <div className="text-gray-700">CRS: {data.crs?.properties?.name || 'Not specified'}</div>
        <div className="mt-4 bg-white rounded p-3 overflow-auto max-h-40">
          <pre className="text-gray-600">{JSON.stringify(data, null, 2).slice(0, 500)}...</pre>
        </div>
      </div>
    );
  }

  return null;
}

export default function Reports() {
  const [monitoringSummary, setMonitoringSummary] = useState(null);
  const [candidatesData, setCandidatesData] = useState(null);
  const [boundaryData, setBoundaryData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState(null);
  const [selectedPreview, setSelectedPreview] = useState(null);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        
        const [summary, candidates, boundary] = await Promise.all([
          api.getMonitoringSummary(),
          api.getGeoJSON('buffer_change_polygons.geojson'),
          api.getGeoJSON('bellandur_boundary_osm_19751547.geojson'),
        ]);

        setMonitoringSummary(summary);
        setCandidatesData(candidates);
        setBoundaryData(boundary);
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

  function downloadFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  async function handleExport(item) {
    setExporting(true);
    
    try {
      if (item.type === 'geojson-candidates') {
        const content = JSON.stringify(candidatesData, null, 2);
        downloadFile(content, 'bellandur_change_candidates.geojson', 'application/geo+json');
      } 
      else if (item.type === 'geojson-boundary') {
        const content = JSON.stringify(boundaryData, null, 2);
        downloadFile(content, 'bellandur_lake_boundary.geojson', 'application/geo+json');
      }
      else if (item.type === 'json-summary') {
        const content = JSON.stringify(monitoringSummary, null, 2);
        downloadFile(content, 'bellandur_monitoring_summary.json', 'application/json');
      }
      else if (item.type === 'text-report') {
        const report = generateTextReport(monitoringSummary, candidatesData);
        downloadFile(report, 'bellandur_monitoring_report.txt', 'text/plain');
      }
      else if (item.type === 'csv-candidates') {
        const csv = generateCandidatesCSV(candidatesData);
        downloadFile(csv, 'bellandur_change_candidates.csv', 'text/csv');
      }
      else if (item.type === 'visualization') {
        // Open visualization in new tab
        window.open(api.getVisualizationUrl(item.filename), '_blank');
      }
      else if (item.type === 'comparison') {
        // Open comparison image in new tab
        window.open(api.getComparisonUrl(item.filename), '_blank');
      }
    } catch (err) {
      console.error('Export failed:', err);
      alert(`Export failed: ${err.message}`);
    } finally {
      setExporting(false);
    }
  }

  function generateTextReport(summary, candidates) {
    const metadata = summary?.metadata || {};
    const zone2_2020 = summary?.zone2_surrounding_land?.['2020'] || {};
    const zone2_2026 = summary?.zone2_surrounding_land?.['2026'] || {};
    const zone3 = summary?.zone3_buffer || {};
    
    let report = '';
    report += '================================================================================\n';
    report += '                    TERRAMIND MONITORING REPORT\n';
    report += '                        Bellandur Lake Pilot\n';
    report += '================================================================================\n\n';
    
    report += 'ANALYSIS METADATA\n';
    report += '--------------------------------------------------------------------------------\n';
    report += `Analysis Date:        ${metadata.analysis_date}\n`;
    report += `Boundary Source:      ${metadata.boundary_source}\n`;
    report += `Boundary Area:        ${metadata.boundary_area_ha?.toFixed(2)} ha\n`;
    report += `Buffer Distance:      ${metadata.buffer_distance_m}m\n`;
    report += `Coordinate System:    ${metadata.crs}\n`;
    report += `Pixel Resolution:     ${metadata.pixel_resolution_m}m\n`;
    report += `Min Change Area:      ${metadata.min_change_area_ha} ha\n\n`;
    
    report += 'OBSERVATION PERIOD\n';
    report += '--------------------------------------------------------------------------------\n';
    report += `First Observation:    ${metadata.dates?.['2020']} (Dry season)\n`;
    report += `Second Observation:   ${metadata.dates?.['2026']} (Wet season)\n`;
    report += `⚠ LIMITATION: Seasonal mismatch affects vegetation-based classifications\n\n`;
    
    report += 'CHANGE DETECTION SUMMARY\n';
    report += '--------------------------------------------------------------------------------\n';
    report += `Candidates Detected:  ${zone3.changes_to_buildup?.polygon_count || 0}\n`;
    report += `Total Change Area:    ${zone3.changes_to_buildup?.total_area_ha?.toFixed(2) || 0} ha\n`;
    report += `Change Type:          To Built-up (from water/wetland)\n`;
    report += `Status:               Requires field verification\n\n`;
    
    if (candidates?.features) {
      report += 'DETECTED CANDIDATES\n';
      report += '--------------------------------------------------------------------------------\n';
      candidates.features.forEach((feature, index) => {
        const props = feature.properties;
        report += `\nCandidate #${index + 1}\n`;
        report += `  Change Type:    ${props.change_type}\n`;
        report += `  Area:           ${props.area_ha} ha (${props.area_m2} m²)\n`;
        report += `  Buffer Zone:    ${props.buffer_m}m from boundary\n`;
      });
      report += '\n';
    }
    
    report += 'SURROUNDING LAND STATISTICS (Zone 2)\n';
    report += '--------------------------------------------------------------------------------\n';
    report += '2020 (April - Dry Season):\n';
    Object.entries(zone2_2020.classes || {}).forEach(([_, data]) => {
      report += `  ${data.name.padEnd(20)} ${data.area_ha.toFixed(1).padStart(8)} ha  (${data.percentage.toFixed(1)}%)\n`;
    });
    report += `  ${'Total'.padEnd(20)} ${zone2_2020.total_area_ha?.toFixed(1).padStart(8)} ha\n\n`;
    
    report += '2026 (November - Wet Season):\n';
    Object.entries(zone2_2026.classes || {}).forEach(([_, data]) => {
      report += `  ${data.name.padEnd(20)} ${data.area_ha.toFixed(1).padStart(8)} ha  (${data.percentage.toFixed(1)}%)\n`;
    });
    report += `  ${'Total'.padEnd(20)} ${zone2_2026.total_area_ha?.toFixed(1).padStart(8)} ha\n\n`;
    
    report += 'METHODOLOGY\n';
    report += '--------------------------------------------------------------------------------\n';
    report += 'Data Source:          Sentinel-2 MSI Level-2A imagery\n';
    report += 'Bands Used:           B02, B03, B04, B8A, B11, B12\n';
    report += 'Classification:       Rule-based spectral index thresholds\n';
    report += 'Indices:              NDVI, NDWI, MNDWI, NDBI\n';
    report += 'Validation:           None - requires ground truth\n\n';
    
    report += 'LIMITATIONS & DISCLAIMERS\n';
    report += '--------------------------------------------------------------------------------\n';
    metadata.limitations?.forEach(limitation => {
      report += `• ${limitation}\n`;
    });
    report += '• No accuracy assessment or ground truth validation conducted\n';
    report += '• All candidates are algorithm-detected, not field-verified\n';
    report += '• Results do not confirm illegal activity or land use violations\n';
    report += '• Field verification required before any enforcement action\n\n';
    
    report += '================================================================================\n';
    report += 'Report generated by TerraMind on ' + new Date().toISOString() + '\n';
    report += '================================================================================\n';
    
    return report;
  }

  function generateCandidatesCSV(candidates) {
    if (!candidates?.features) return '';
    
    let csv = 'candidate_id,change_type,area_ha,area_m2,buffer_m,centroid_x,centroid_y\n';
    
    candidates.features.forEach((feature, index) => {
      const props = feature.properties;
      // Calculate centroid (simple approach - use first coordinate)
      const coords = feature.geometry.coordinates[0][0];
      const centroidX = coords[0];
      const centroidY = coords[1];
      
      csv += `${index + 1},${props.change_type},${props.area_ha},${props.area_m2},${props.buffer_m},${centroidX},${centroidY}\n`;
    });
    
    return csv;
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-gray-600">Loading report data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: 'transparent' }}>
        <div className="text-center max-w-md">
          <div className="text-red-500 mb-4 flex justify-center">
            <FileText size={64} strokeWidth={1.5} />
          </div>
          <h2 className="text-2xl font-bold mb-2">Failed to Load Data</h2>
          <p className="text-gray-600 mb-4">{error}</p>
        </div>
      </div>
    );
  }

  const geospatialExports = [
    {
      icon: <Map size={24} />,
      name: 'Change Candidates (GeoJSON)',
      subtitle: `${candidatesData?.features?.length || 0} polygons`,
      type: 'geojson-candidates',
    },
    {
      icon: <Mountain size={24} />,
      name: 'Lake Boundary (GeoJSON)',
      subtitle: 'OSM reference boundary',
      type: 'geojson-boundary',
    },
  ];

  const dataExports = [
    {
      icon: <BarChart3 size={24} />,
      name: 'Monitoring Summary (JSON)',
      subtitle: 'Complete analysis data',
      type: 'json-summary',
    },
    {
      icon: <FileText size={24} />,
      name: 'Investigation Report (TXT)',
      subtitle: 'Human-readable report',
      type: 'text-report',
    },
    {
      icon: <Table2 size={24} />,
      name: 'Candidates List (CSV)',
      subtitle: 'Spreadsheet format',
      type: 'csv-candidates',
    },
  ];

  const visualizationExports = [
    {
      icon: <PieChart size={24} />,
      name: 'Three-Zone Composition',
      subtitle: 'PNG visualization',
      type: 'visualization',
      filename: 'three_zone_composition.png',
    },
    {
      icon: <TrendingUp size={24} />,
      name: 'Land Cover Area Comparison',
      subtitle: 'PNG visualization',
      type: 'visualization',
      filename: 'land_cover_area_comparison.png',
    },
    {
      icon: <Network size={24} />,
      name: 'Transition Matrix',
      subtitle: 'PNG visualization',
      type: 'visualization',
      filename: 'land_cover_transition_matrix.png',
    },
    {
      icon: <Target size={24} />,
      name: 'Buffer Candidate Ranking',
      subtitle: 'PNG visualization',
      type: 'visualization',
      filename: 'buffer_candidate_ranking.png',
    },
    {
      icon: <Sparkles size={24} />,
      name: 'Spectral Index Diagnostics',
      subtitle: 'PNG visualization',
      type: 'visualization',
      filename: 'spectral_index_diagnostics.png',
    },
  ];

  const comparisonExports = [
    {
      icon: <Image size={24} />,
      name: 'Side-by-Side Comparison',
      subtitle: 'PNG image',
      type: 'comparison',
      filename: 'land_cover_side_by_side.png',
    },
    {
      icon: <MapIcon size={24} />,
      name: 'Land Cover Change Map',
      subtitle: 'PNG image',
      type: 'comparison',
      filename: 'land_cover_change.png',
    },
    {
      icon: <BarChart3 size={24} />,
      name: 'Class Area Comparison Chart',
      subtitle: 'PNG image',
      type: 'comparison',
      filename: 'class_area_comparison.png',
    },
  ];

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
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Reports & Exports</h1>
          <p className="text-gray-600">
            Download monitoring data, visualizations, and investigation reports
          </p>
        </div>

        {/* Preview Section */}
        <div className="mb-8">
          <div className="bg-white border border-gray-200 rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Report Preview</h2>
            <div className="flex gap-3 mb-4">
              <button
                onClick={() => setSelectedPreview('monitoring-summary')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  selectedPreview === 'monitoring-summary'
                    ? 'bg-primary text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Monitoring Report
              </button>
              <button
                onClick={() => setSelectedPreview('candidates')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  selectedPreview === 'candidates'
                    ? 'bg-primary text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                GeoJSON Data
              </button>
              <button
                onClick={() => setSelectedPreview(null)}
                className="px-4 py-2 rounded-lg text-sm font-medium bg-gray-100 text-gray-700 hover:bg-gray-200 transition-colors"
              >
                Clear Preview
              </button>
            </div>
            
            {selectedPreview ? (
              <ReportPreview
                data={selectedPreview === 'monitoring-summary' ? monitoringSummary : candidatesData}
                type={selectedPreview}
              />
            ) : (
              <div className="text-center py-12 text-gray-500">
                <FileText size={48} className="mx-auto mb-2" strokeWidth={1.5} />
                <div className="text-sm">Select a preview option above</div>
              </div>
            )}
          </div>
        </div>

        {/* Export Categories */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Geospatial Data */}
          <ExportCard
            title="Geospatial Data"
            description="Export GeoJSON files for use in GIS software"
            items={geospatialExports}
            onExport={handleExport}
            loading={exporting}
          />

          {/* Structured Data */}
          <ExportCard
            title="Structured Data"
            description="Export monitoring results in various formats"
            items={dataExports}
            onExport={handleExport}
            loading={exporting}
          />

          {/* Visualizations */}
          <ExportCard
            title="Analysis Visualizations"
            description="Download PNG charts and diagrams"
            items={visualizationExports}
            onExport={handleExport}
            loading={exporting}
          />

          {/* Comparison Images */}
          <ExportCard
            title="Comparison Images"
            description="Download temporal comparison visualizations"
            items={comparisonExports}
            onExport={handleExport}
            loading={exporting}
          />
        </div>

        {/* Export Notes */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <FileJson size={24} className="text-blue-700 flex-shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-blue-900 mb-3">Export Information</h3>
              <div className="text-sm text-blue-800 space-y-2">
                <p><strong>GeoJSON Files:</strong> Coordinate system is {monitoringSummary?.metadata?.crs || 'EPSG:32643'} (UTM Zone 43N). May require reprojection for web mapping.</p>
                <p><strong>CSV Files:</strong> UTF-8 encoding, comma-separated values, includes header row.</p>
                <p><strong>Text Reports:</strong> Plain text format, monospaced font recommended for proper alignment.</p>
                <p><strong>PNG Images:</strong> High-resolution visualizations suitable for reports and presentations.</p>
                <p><strong>JSON Data:</strong> Complete structured data including metadata, statistics, and limitations.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Usage Notice */}
        <div className="mt-6 bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <div className="flex items-start gap-3">
            <AlertTriangle size={24} className="text-yellow-700 flex-shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-yellow-900 mb-3">Data Usage Notice</h3>
              <div className="text-sm text-yellow-800 space-y-1">
                <p>• All exported data represents algorithm-generated candidates, not confirmed violations</p>
                <p>• Field verification is required before any enforcement action</p>
                <p>• Seasonal mismatch between observations affects classification accuracy</p>
                <p>• No ground-truth validation has been conducted</p>
                <p>• OSM boundary data is for reference only, not legal cadastral boundaries</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
