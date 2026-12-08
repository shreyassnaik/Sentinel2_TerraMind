import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';
import { CLASS_NAMES, CLASS_COLORS, OBSERVATION_DATES } from './classColors';

/**
 * Interactive Land Cover Area Comparison Chart
 * Reproduces land_cover_area_comparison.png with real data
 * 
 * Data source: Calculated from entire raster (all zones combined)
 * Original: generate_additional_visualizations.py lines 95-173
 */

function LandCoverAreaComparison({ data }) {
  if (!data) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">📊</div>
        <div className="text-sm">No data available</div>
      </div>
    );
  }

  // Calculate total areas from all zones
  // The original PNG uses entire rasters, but we can approximate from zone data
  // Zone 1: Lake interior, Zone 2: Surrounding land, Zone 3: Buffer
  const calculateTotalAreas = (zoneData) => {
    const totals = {};
    
    // Initialize all classes
    for (let i = 0; i < 6; i++) {
      totals[i] = 0;
    }
    
    // Add zone2 (surrounding land) data - this is the main area
    if (zoneData.zone2_surrounding_land) {
      const zone2_2020 = zoneData.zone2_surrounding_land['2020'];
      const zone2_2026 = zoneData.zone2_surrounding_land['2026'];
      
      // For each year, build the totals
      const areas_2020 = {};
      const areas_2026 = {};
      
      if (zone2_2020 && zone2_2020.classes) {
        Object.entries(zone2_2020.classes).forEach(([classId, classData]) => {
          areas_2020[parseInt(classId)] = classData.area_ha;
        });
      }
      
      if (zone2_2026 && zone2_2026.classes) {
        Object.entries(zone2_2026.classes).forEach(([classId, classData]) => {
          areas_2026[parseInt(classId)] = classData.area_ha;
        });
      }
      
      return { areas_2020, areas_2026 };
    }
    
    return null;
  };

  const result = calculateTotalAreas(data);
  
  if (!result) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">⚠</div>
        <div className="text-sm">Unable to calculate areas from available data</div>
      </div>
    );
  }

  const { areas_2020, areas_2026 } = result;

  // Format data for grouped bar chart
  const chartData = [];
  for (let classId = 0; classId < 6; classId++) {
    const area2020 = areas_2020[classId] || 0;
    const area2026 = areas_2026[classId] || 0;
    const change = area2026 - area2020;
    
    chartData.push({
      class: CLASS_NAMES[classId],
      classId: classId,
      '2020': area2020,
      '2026': area2026,
      change: change,
      changePercent: area2020 > 0 ? ((change / area2020) * 100).toFixed(1) : 0
    });
  }

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload || !payload.length) return null;

    const data = payload[0].payload;
    
    return (
      <div className="bg-white border border-gray-300 rounded-lg shadow-lg p-3 text-sm">
        <div className="font-semibold text-gray-900 mb-2">{data.class}</div>
        <div className="space-y-1">
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">2020:</span>
            <span className="font-medium">{data['2020'].toFixed(2)} ha</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">2026:</span>
            <span className="font-medium">{data['2026'].toFixed(2)} ha</span>
          </div>
          <div className="border-t border-gray-200 my-1"></div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Change:</span>
            <span className={`font-medium ${data.change > 0 ? 'text-green-600' : 'text-red-600'}`}>
              {data.change > 0 ? '+' : ''}{data.change.toFixed(2)} ha
            </span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-600">Change %:</span>
            <span className={`font-medium ${data.change > 0 ? 'text-green-600' : 'text-red-600'}`}>
              {data.change > 0 ? '+' : ''}{data.changePercent}%
            </span>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Main Chart */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Area Comparison by Land Cover Class
        </h3>
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis 
              dataKey="class" 
              angle={-45} 
              textAnchor="end" 
              height={80}
              tick={{ fontSize: 12 }}
            />
            <YAxis 
              label={{ value: 'Area (hectares)', angle: -90, position: 'insideLeft' }}
              tick={{ fontSize: 12 }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Legend 
              wrapperStyle={{ paddingTop: '20px' }}
              formatter={(value) => value === '2020' ? OBSERVATION_DATES['2020'] : OBSERVATION_DATES['2026']}
            />
            <Bar dataKey="2020" fill="#888888" opacity={0.8}>
              {chartData.map((entry, index) => (
                <Cell key={`cell-2020-${index}`} fill={CLASS_COLORS[entry.classId]} opacity={0.8} />
              ))}
            </Bar>
            <Bar dataKey="2026" fill="#888888" opacity={0.6}>
              {chartData.map((entry, index) => (
                <Cell key={`cell-2026-${index}`} fill={CLASS_COLORS[entry.classId]} opacity={0.6} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Change Summary */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Absolute Area Changes (2020 → 2026)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {chartData.map((item) => (
            <div 
              key={item.classId}
              className="border border-gray-200 rounded-lg p-4"
              style={{ borderLeftWidth: '4px', borderLeftColor: CLASS_COLORS[item.classId] }}
            >
              <div className="text-sm font-medium text-gray-700 mb-2">{item.class}</div>
              <div className={`text-2xl font-bold ${item.change > 0 ? 'text-green-600' : item.change < 0 ? 'text-red-600' : 'text-gray-600'}`}>
                {item.change > 0 ? '+' : ''}{item.change.toFixed(1)} ha
              </div>
              <div className="text-xs text-gray-500 mt-1">
                {item['2020'].toFixed(1)} ha → {item['2026'].toFixed(1)} ha
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Data Source Note */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="text-xs text-blue-800">
          <strong>Data Source:</strong> Zone 2 (Surrounding Land) classification data from three-zone analysis.
          Original PNG calculates from entire raster. Values shown are from {OBSERVATION_DATES['2020']} (dry season) 
          and {OBSERVATION_DATES['2026']} (wet season).
        </div>
      </div>
    </div>
  );
}

export default LandCoverAreaComparison;
