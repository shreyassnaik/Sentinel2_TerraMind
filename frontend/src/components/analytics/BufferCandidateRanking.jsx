import { useState, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

/**
 * Interactive Buffer Candidate Ranking Chart
 * Reproduces buffer_candidate_ranking.png with real data
 * 
 * Data source: buffer_change_polygons.geojson via /api/data/geojson/
 * Original: generate_additional_visualizations.py lines 260-336
 */

function BufferCandidateRanking({ candidatesData }) {
  const [sortBy, setSortBy] = useState('area'); // 'area' or 'id'
  const [sortOrder, setSortOrder] = useState('desc'); // 'asc' or 'desc'
  const [selectedCandidate, setSelectedCandidate] = useState(null);

  const candidates = useMemo(() => {
    if (!candidatesData || !candidatesData.features) return [];

    return candidatesData.features.map((feature, index) => {
      const props = feature.properties;
      
      // Calculate centroid for potential map display
      let centroidX = null;
      let centroidY = null;
      if (feature.geometry && feature.geometry.coordinates) {
        const coords = feature.geometry.coordinates[0][0];
        centroidX = coords[0];
        centroidY = coords[1];
      }

      return {
        id: index + 1,
        polygon_id: `P${(index + 1).toString().padStart(2, '0')}`,
        change_type: props.change_type || 'Unknown',
        area_ha: props.area_ha || 0,
        area_m2: props.area_m2 || 0,
        buffer_m: props.buffer_m || 100,
        centroid_x: centroidX,
        centroid_y: centroidY,
        geometry: feature.geometry
      };
    });
  }, [candidatesData]);

  const sortedCandidates = useMemo(() => {
    const sorted = [...candidates];
    
    if (sortBy === 'area') {
      sorted.sort((a, b) => sortOrder === 'desc' ? b.area_ha - a.area_ha : a.area_ha - b.area_ha);
    } else if (sortBy === 'id') {
      sorted.sort((a, b) => sortOrder === 'desc' ? b.id - a.id : a.id - b.id);
    }
    
    return sorted;
  }, [candidates, sortBy, sortOrder]);

  if (!candidates || candidates.length === 0) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">📊</div>
        <div className="text-sm">No candidate data available</div>
      </div>
    );
  }

  const totalArea = candidates.reduce((sum, c) => sum + c.area_ha, 0);
  const maxArea = Math.max(...candidates.map(c => c.area_ha));

  // Generate colors - red gradient based on rank
  const getBarColor = (area) => {
    const intensity = area / maxArea;
    const red = 200 + Math.floor(55 * intensity);
    const green = Math.floor(50 * (1 - intensity));
    return `rgb(${red}, ${green}, ${green})`;
  };

  const handleBarClick = (candidate) => {
    setSelectedCandidate(candidate);
  };

  const toggleSort = (field) => {
    if (sortBy === field) {
      setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(field);
      setSortOrder('desc');
    }
  };

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload || !payload.length) return null;

    const data = payload[0].payload;
    
    return (
      <div className="bg-white border border-gray-300 rounded-lg shadow-lg p-3 text-sm">
        <div className="font-semibold text-gray-900 mb-2">{data.polygon_id}</div>
        <div className="space-y-1">
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Area:</span>
            <span className="font-medium">{data.area_ha.toFixed(3)} ha</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Area (m²):</span>
            <span className="font-medium">{data.area_m2.toLocaleString()} m²</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Type:</span>
            <span className="font-medium">{data.change_type}</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Buffer:</span>
            <span className="font-medium">{data.buffer_m}m</span>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="bg-white rounded-lg p-4 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-700">Sort by:</span>
          <button
            onClick={() => toggleSort('area')}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              sortBy === 'area' 
                ? 'bg-primary text-white' 
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            Area {sortBy === 'area' && (sortOrder === 'desc' ? '↓' : '↑')}
          </button>
          <button
            onClick={() => toggleSort('id')}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              sortBy === 'id' 
                ? 'bg-primary text-white' 
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            ID {sortBy === 'id' && (sortOrder === 'desc' ? '↓' : '↑')}
          </button>
        </div>
        <div className="text-sm text-gray-600">
          <strong>{candidates.length}</strong> candidates, <strong>{totalArea.toFixed(2)}</strong> ha total
        </div>
      </div>

      {/* Ranking Chart */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Candidate Changes Ranked by Area
        </h3>
        <ResponsiveContainer width="100%" height={Math.max(300, candidates.length * 40)}>
          <BarChart 
            data={sortedCandidates} 
            layout="vertical" 
            margin={{ top: 20, right: 80, left: 60, bottom: 20 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis 
              type="number" 
              label={{ value: 'Area (hectares)', position: 'insideBottom', offset: -10 }}
            />
            <YAxis 
              type="category" 
              dataKey="polygon_id" 
              width={50}
              tick={{ fontSize: 12 }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="area_ha" onClick={handleBarClick}>
              {sortedCandidates.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={getBarColor(entry.area_ha)}
                  stroke="#000"
                  strokeWidth={1}
                  cursor="pointer"
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Selected Candidate Details */}
      {selectedCandidate && (
        <div className="bg-blue-50 border border-blue-300 rounded-lg p-4">
          <h4 className="font-semibold text-blue-900 mb-3">
            Selected Candidate: {selectedCandidate.polygon_id}
          </h4>
          <div className="grid grid-cols-2 gap-4 text-sm text-blue-800">
            <div>
              <div><strong>Area:</strong> {selectedCandidate.area_ha.toFixed(3)} ha ({selectedCandidate.area_m2.toLocaleString()} m²)</div>
              <div><strong>Change Type:</strong> {selectedCandidate.change_type}</div>
              <div><strong>Buffer Zone:</strong> {selectedCandidate.buffer_m}m from boundary</div>
            </div>
            <div>
              {selectedCandidate.centroid_x && selectedCandidate.centroid_y && (
                <div>
                  <div><strong>Centroid (UTM):</strong></div>
                  <div className="font-mono text-xs">
                    X: {selectedCandidate.centroid_x.toFixed(2)}<br />
                    Y: {selectedCandidate.centroid_y.toFixed(2)}
                  </div>
                </div>
              )}
            </div>
          </div>
          <div className="mt-3 text-xs text-blue-700 italic">
            Click on a bar to view candidate details. This is an algorithm-detected change requiring field verification.
          </div>
        </div>
      )}

      {/* Candidate Table */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Detailed Candidate List
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-300 bg-gray-50">
                <th className="text-left p-2 font-semibold">ID</th>
                <th className="text-left p-2 font-semibold">Change Type</th>
                <th className="text-right p-2 font-semibold">Area (ha)</th>
                <th className="text-right p-2 font-semibold">Area (m²)</th>
                <th className="text-center p-2 font-semibold">Buffer (m)</th>
              </tr>
            </thead>
            <tbody>
              {sortedCandidates.map((candidate, idx) => (
                <tr 
                  key={candidate.id}
                  className={`border-b border-gray-200 hover:bg-gray-50 cursor-pointer transition-colors ${
                    selectedCandidate?.id === candidate.id ? 'bg-blue-50' : ''
                  }`}
                  onClick={() => handleBarClick(candidate)}
                >
                  <td className="p-2 font-medium">{candidate.polygon_id}</td>
                  <td className="p-2 text-gray-700">{candidate.change_type}</td>
                  <td className="p-2 text-right font-medium">{candidate.area_ha.toFixed(3)}</td>
                  <td className="p-2 text-right text-gray-600">{candidate.area_m2.toLocaleString()}</td>
                  <td className="p-2 text-center text-gray-600">{candidate.buffer_m}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t-2 border-gray-300 font-semibold bg-gray-50">
                <td colSpan="2" className="p-2">Total</td>
                <td className="p-2 text-right">{totalArea.toFixed(3)} ha</td>
                <td className="p-2 text-right">{(totalArea * 10000).toLocaleString()} m²</td>
                <td className="p-2"></td>
              </tr>
            </tfoot>
          </table>
        </div>
      </div>

      {/* Important Note */}
      <div className="bg-yellow-50 border border-yellow-300 rounded-lg p-4">
        <div className="flex items-start gap-2">
          <div className="text-yellow-600 text-xl">⚠</div>
          <div className="text-xs text-yellow-800">
            <strong>Important:</strong> All candidates are algorithm-detected, not field-verified. 
            Detection of a transition to "Built-up" does not confirm illegal construction, mining, 
            or confirmed land-cover conversion. Field verification is required before any enforcement action. 
            Ranking is by area only and does not assess actual land use legality.
          </div>
        </div>
      </div>
    </div>
  );
}

export default BufferCandidateRanking;
