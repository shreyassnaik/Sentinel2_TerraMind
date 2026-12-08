import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';
import { CLASS_NAMES, CLASS_COLORS } from './classColors';

/**
 * Interactive Three-Zone Composition Chart
 * Reproduces three_zone_composition.png with real data
 * 
 * Data source: three_zone_analysis.json zones
 * Original: generate_additional_visualizations.py lines 338-440
 */

function ThreeZoneComposition({ data }) {
  if (!data) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">📊</div>
        <div className="text-sm">No zone data available</div>
      </div>
    );
  }

  const zone2_2026 = data.zone2_surrounding_land?.['2026'];
  const zone3 = data.zone3_buffer;

  if (!zone2_2026 || !zone3) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">⚠</div>
        <div className="text-sm">Incomplete zone data</div>
      </div>
    );
  }

  // Build chart data for stacked composition
  const zones = [
    {
      name: 'Surrounding Land (Zone 2)',
      data: zone2_2026,
      totalArea: zone2_2026.total_area_ha
    },
    {
      name: '100m Buffer (Zone 3)',
      data: { classes: {}, total_area_ha: zone3.total_area_ha },
      totalArea: zone3.total_area_ha,
      isBuffer: true
    }
  ];

  // For percentage stacked chart
  const percentageData = zones.map(zone => {
    const item = {
      zone: zone.name,
      totalArea: zone.totalArea
    };
    
    if (zone.data.classes) {
      Object.entries(zone.data.classes).forEach(([classId, classData]) => {
        const id = parseInt(classId);
        item[CLASS_NAMES[id]] = classData.percentage || 0;
        item[`${CLASS_NAMES[id]}_area`] = classData.area_ha || 0;
      });
    }
    
    // Fill in missing classes with 0
    for (let i = 0; i < 6; i++) {
      if (!(CLASS_NAMES[i] in item)) {
        item[CLASS_NAMES[i]] = 0;
        item[`${CLASS_NAMES[i]}_area`] = 0;
      }
    }
    
    return item;
  });

  // For absolute area chart
  const absoluteData = zones.map(zone => {
    const item = {
      zone: zone.name,
      totalArea: zone.totalArea
    };
    
    if (zone.data.classes) {
      Object.entries(zone.data.classes).forEach(([classId, classData]) => {
        const id = parseInt(classId);
        item[CLASS_NAMES[id]] = classData.area_ha || 0;
      });
    }
    
    // Fill in missing classes with 0
    for (let i = 0; i < 6; i++) {
      if (!(CLASS_NAMES[i] in item)) {
        item[CLASS_NAMES[i]] = 0;
      }
    }
    
    return item;
  });

  const CustomTooltip = ({ active, payload, isPercentage }) => {
    if (!active || !payload || !payload.length) return null;

    const zoneData = payload[0].payload;
    
    return (
      <div className="bg-white border border-gray-300 rounded-lg shadow-lg p-3 text-sm max-w-xs">
        <div className="font-semibold text-gray-900 mb-2">{zoneData.zone}</div>
        <div className="text-xs text-gray-600 mb-2">Total: {zoneData.totalArea.toFixed(1)} ha</div>
        <div className="space-y-1">
          {payload.reverse().map((entry, idx) => {
            const className = entry.dataKey;
            const areaKey = `${className}_area`;
            const area = zoneData[areaKey] !== undefined ? zoneData[areaKey] : zoneData[className];
            const percentage = zoneData[className];
            
            return (
              <div key={idx} className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <div 
                    className="w-3 h-3 rounded border border-gray-300"
                    style={{ backgroundColor: entry.fill }}
                  ></div>
                  <span className="text-xs">{className}:</span>
                </div>
                <span className="text-xs font-medium">
                  {isPercentage ? (
                    `${percentage.toFixed(1)}%`
                  ) : (
                    `${(area || 0).toFixed(1)} ha`
                  )}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Percentage Composition */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Zone Composition by Land Cover Class (Percentage)
        </h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={percentageData} layout="vertical" margin={{ top: 20, right: 30, left: 150, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis type="number" domain={[0, 100]} label={{ value: 'Percentage (%)', position: 'insideBottom', offset: -10 }} />
            <YAxis type="category" dataKey="zone" width={140} tick={{ fontSize: 12 }} />
            <Tooltip content={<CustomTooltip isPercentage={true} />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            {[0, 1, 2, 3, 4, 5].map(classId => (
              <Bar 
                key={classId}
                dataKey={CLASS_NAMES[classId]} 
                stackId="a" 
                fill={CLASS_COLORS[classId]}
                stroke="#374151"
                strokeWidth={0.5}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
        <div className="mt-4 flex items-center justify-end gap-6 text-xs text-gray-600">
          {percentageData.map((zone, idx) => (
            <div key={idx}>
              <strong>{zone.zone}:</strong> {zone.totalArea.toFixed(0)} ha
            </div>
          ))}
        </div>
      </div>

      {/* Absolute Areas */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Zone Composition by Land Cover Class (Absolute Area)
        </h3>
        <ResponsiveContainer width="100%" height={350}>
          <BarChart data={absoluteData} margin={{ top: 20, right: 30, left: 20, bottom: 80 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis 
              dataKey="zone" 
              angle={-20} 
              textAnchor="end" 
              height={100}
              tick={{ fontSize: 11 }}
            />
            <YAxis label={{ value: 'Area (hectares)', angle: -90, position: 'insideLeft' }} />
            <Tooltip content={<CustomTooltip isPercentage={false} />} />
            <Legend wrapperStyle={{ paddingTop: '10px' }} />
            {[0, 1, 2, 3, 4, 5].map(classId => (
              <Bar 
                key={classId}
                dataKey={CLASS_NAMES[classId]} 
                fill={CLASS_COLORS[classId]}
                stroke="#374151"
                strokeWidth={0.5}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Zone Details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <h4 className="font-semibold text-gray-900 mb-3">Zone 2: Surrounding Land</h4>
          <div className="space-y-2 text-sm">
            {zone2_2026.classes && Object.entries(zone2_2026.classes)
              .sort((a, b) => b[1].area_ha - a[1].area_ha)
              .map(([classId, classData]) => {
                const id = parseInt(classId);
                return (
                  <div key={id} className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div 
                        className="w-3 h-3 rounded border border-gray-400"
                        style={{ backgroundColor: CLASS_COLORS[id] }}
                      ></div>
                      <span className="text-gray-700">{classData.name}:</span>
                    </div>
                    <span className="font-medium">
                      {classData.area_ha.toFixed(1)} ha ({classData.percentage.toFixed(1)}%)
                    </span>
                  </div>
                );
              })}
            <div className="border-t border-gray-200 mt-2 pt-2 flex justify-between font-semibold">
              <span>Total:</span>
              <span>{zone2_2026.total_area_ha.toFixed(1)} ha</span>
            </div>
          </div>
        </div>

        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <h4 className="font-semibold text-gray-900 mb-3">Zone 3: 100m Buffer</h4>
          <div className="space-y-2 text-sm">
            <div className="text-gray-700">
              <div><strong>Distance:</strong> {zone3.distance_m}m from lake boundary</div>
              <div><strong>Total Area:</strong> {zone3.total_area_ha.toFixed(2)} ha</div>
              <div><strong>Total Pixels:</strong> {zone3.total_pixels.toLocaleString()}</div>
            </div>
            {zone3.changes_to_buildup && (
              <div className="mt-3 pt-3 border-t border-gray-200">
                <div className="font-medium text-gray-900 mb-2">Changes to Built-up:</div>
                <div className="text-gray-700">
                  <div><strong>Candidates:</strong> {zone3.changes_to_buildup.polygon_count}</div>
                  <div><strong>Total Change Area:</strong> {zone3.changes_to_buildup.total_area_ha.toFixed(2)} ha</div>
                  <div className="text-xs text-yellow-700 mt-2 italic">
                    {zone3.changes_to_buildup.note}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Data Source Note */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="text-xs text-blue-800">
          <strong>Zone Definitions:</strong> Zone 1 (Lake Interior - not shown), Zone 2 (Surrounding Land), 
          Zone 3 (100m Buffer outside lake boundary). Zones are mutually exclusive. 
          Data represents 2026 (November, wet season) classification. Zone boundaries derived from OSM, 
          not official cadastral data.
        </div>
      </div>
    </div>
  );
}

export default ThreeZoneComposition;
