import { useState } from 'react';
import { CLASS_NAMES, CLASS_COLORS } from './classColors';

/**
 * Interactive Land Cover Transition Matrix Heatmap
 * Reproduces land_cover_transition_matrix.png with real data
 * 
 * Data source: transition_matrix.csv via /api/data/transition-matrix
 * Original: generate_additional_visualizations.py lines 175-258
 */

function TransitionMatrix({ transitionData }) {
  const [selectedCell, setSelectedCell] = useState(null);

  if (!transitionData || !transitionData.transitions) {
    return (
      <div className="bg-gray-50 rounded-lg p-8 text-center text-gray-500">
        <div className="text-4xl mb-2">📊</div>
        <div className="text-sm">No transition data available</div>
      </div>
    );
  }

  // Build 6x6 matrix from transition data
  const matrix = Array(6).fill(null).map(() => Array(6).fill({ pixels: 0, area_ha: 0 }));
  
  transitionData.transitions.forEach(t => {
    matrix[t.from_class_id][t.to_class_id] = {
      pixels: t.pixels,
      area_ha: t.area_ha,
      from_class: t.from_class,
      to_class: t.to_class
    };
  });

  // Find max value for color scaling (excluding diagonal)
  let maxValue = 0;
  for (let i = 0; i < 6; i++) {
    for (let j = 0; j < 6; j++) {
      if (i !== j && matrix[i][j].area_ha > maxValue) {
        maxValue = matrix[i][j].area_ha;
      }
    }
  }

  // Find largest transitions
  const largestTransitions = [];
  for (let i = 0; i < 6; i++) {
    for (let j = 0; j < 6; j++) {
      if (i !== j && matrix[i][j].area_ha > 1.0) {
        largestTransitions.push({
          from: CLASS_NAMES[i],
          to: CLASS_NAMES[j],
          area_ha: matrix[i][j].area_ha,
          from_id: i,
          to_id: j
        });
      }
    }
  }
  largestTransitions.sort((a, b) => b.area_ha - a.area_ha);

  // Get cell color based on value (log scale like original PNG)
  const getCellColor = (fromId, toId, value) => {
    if (value === 0) return '#f9fafb'; // gray-50
    
    // Diagonal (no change) - use class color with low opacity
    if (fromId === toId) {
      return CLASS_COLORS[fromId] + '40'; // 25% opacity
    }
    
    // Off-diagonal (actual transition) - yellow to red scale
    const logValue = Math.log10(value + 0.1);
    const maxLog = Math.log10(maxValue + 0.1);
    const intensity = Math.max(0, Math.min(1, logValue / maxLog));
    
    // YlOrRd colormap approximation
    if (intensity < 0.33) {
      return `rgb(255, ${255 - Math.floor(intensity * 3 * 100)}, 200)`;
    } else if (intensity < 0.67) {
      return `rgb(255, ${200 - Math.floor((intensity - 0.33) * 3 * 150)}, 50)`;
    } else {
      return `rgb(${255 - Math.floor((intensity - 0.67) * 3 * 55)}, 0, 0)`;
    }
  };

  const getTextColor = (value, fromId, toId) => {
    if (value === 0) return '#9ca3af'; // gray-400
    
    const logValue = Math.log10(value + 0.1);
    const maxLog = Math.log10(maxValue + 0.1);
    const intensity = logValue / maxLog;
    
    return intensity > 0.5 ? '#ffffff' : '#000000';
  };

  const handleCellClick = (fromId, toId, data) => {
    if (data.area_ha > 0) {
      setSelectedCell({ fromId, toId, data });
    }
  };

  return (
    <div className="space-y-6">
      {/* Matrix Heatmap */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Land Cover Transition Matrix (2020 → 2026)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <thead>
              <tr>
                <th className="border border-gray-300 bg-gray-100 p-2 text-xs font-semibold">
                  From \ To
                </th>
                {[0, 1, 2, 3, 4, 5].map(toId => (
                  <th 
                    key={toId} 
                    className="border border-gray-300 bg-gray-100 p-2 text-xs font-semibold text-center"
                    style={{ minWidth: '80px' }}
                  >
                    {CLASS_NAMES[toId]}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[0, 1, 2, 3, 4, 5].map(fromId => (
                <tr key={fromId}>
                  <td className="border border-gray-300 bg-gray-100 p-2 text-xs font-semibold">
                    {CLASS_NAMES[fromId]}
                  </td>
                  {[0, 1, 2, 3, 4, 5].map(toId => {
                    const cellData = matrix[fromId][toId];
                    const bgColor = getCellColor(fromId, toId, cellData.area_ha);
                    const textColor = getTextColor(cellData.area_ha, fromId, toId);
                    const isSelected = selectedCell?.fromId === fromId && selectedCell?.toId === toId;
                    
                    return (
                      <td
                        key={toId}
                        className={`border border-gray-300 p-2 text-center text-xs font-medium cursor-pointer transition-all ${
                          isSelected ? 'ring-2 ring-blue-500 ring-inset' : ''
                        } ${cellData.area_ha > 0 ? 'hover:opacity-80' : ''}`}
                        style={{ 
                          backgroundColor: bgColor,
                          color: textColor
                        }}
                        onClick={() => handleCellClick(fromId, toId, cellData)}
                        title={`${CLASS_NAMES[fromId]} → ${CLASS_NAMES[toId]}: ${cellData.area_ha.toFixed(2)} ha`}
                      >
                        {cellData.area_ha > 0.1 ? cellData.area_ha.toFixed(1) : ''}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-4 text-xs text-gray-600">
          <strong>Units:</strong> Hectares. Click on a cell to see transition details. 
          Color intensity shows transition magnitude (log scale).
        </div>
      </div>

      {/* Selected Transition Details */}
      {selectedCell && (
        <div className="bg-blue-50 border border-blue-300 rounded-lg p-4">
          <h4 className="font-semibold text-blue-900 mb-2">Selected Transition</h4>
          <div className="space-y-2 text-sm text-blue-800">
            <div className="flex items-center gap-2">
              <div 
                className="w-4 h-4 rounded border border-gray-400"
                style={{ backgroundColor: CLASS_COLORS[selectedCell.fromId] }}
              ></div>
              <span className="font-medium">{CLASS_NAMES[selectedCell.fromId]}</span>
              <span>→</span>
              <div 
                className="w-4 h-4 rounded border border-gray-400"
                style={{ backgroundColor: CLASS_COLORS[selectedCell.toId] }}
              ></div>
              <span className="font-medium">{CLASS_NAMES[selectedCell.toId]}</span>
            </div>
            <div><strong>Area:</strong> {selectedCell.data.area_ha.toFixed(2)} ha</div>
            <div><strong>Pixels:</strong> {selectedCell.data.pixels.toLocaleString()}</div>
            {selectedCell.fromId === selectedCell.toId && (
              <div className="mt-2 text-xs italic">This represents land that remained in the same class.</div>
            )}
            {selectedCell.fromId !== selectedCell.toId && (
              <div className="mt-2 text-xs italic">
                This represents land that transitioned from {CLASS_NAMES[selectedCell.fromId]} to {CLASS_NAMES[selectedCell.toId]}.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Largest Transitions Summary */}
      <div className="bg-white rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Largest Transitions (&gt; 1 ha)
        </h3>
        <div className="space-y-2">
          {largestTransitions.slice(0, 10).map((trans, idx) => (
            <div 
              key={idx}
              className="flex items-center justify-between p-3 bg-gray-50 hover:bg-gray-100 rounded-lg cursor-pointer transition-colors"
              onClick={() => handleCellClick(trans.from_id, trans.to_id, matrix[trans.from_id][trans.to_id])}
            >
              <div className="flex items-center gap-3">
                <span className="text-sm font-medium text-gray-500">#{idx + 1}</span>
                <div className="flex items-center gap-2">
                  <div 
                    className="w-3 h-3 rounded border border-gray-400"
                    style={{ backgroundColor: CLASS_COLORS[trans.from_id] }}
                  ></div>
                  <span className="text-sm font-medium">{trans.from}</span>
                  <span className="text-gray-400">→</span>
                  <div 
                    className="w-3 h-3 rounded border border-gray-400"
                    style={{ backgroundColor: CLASS_COLORS[trans.to_id] }}
                  ></div>
                  <span className="text-sm font-medium">{trans.to}</span>
                </div>
              </div>
              <span className="text-sm font-bold text-gray-900">{trans.area_ha.toFixed(2)} ha</span>
            </div>
          ))}
        </div>
      </div>

      {/* Data Source Note */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="text-xs text-blue-800">
          <strong>Data Source:</strong> Transition matrix calculated from pixel-level comparison of 2020 and 2026 
          classifications. Values represent actual land cover changes but may include seasonal effects. 
          High Water↔Wetland transitions likely reflect seasonal variation rather than permanent change.
        </div>
      </div>
    </div>
  );
}

export default TransitionMatrix;
