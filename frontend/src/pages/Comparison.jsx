import { useState, useRef, useEffect } from 'react';
import { Calendar, Info, MoveHorizontal } from 'lucide-react';
import Aurora from '../components/Aurora';
import { api } from '../services/api';

export default function Comparison() {
  const [viewMode, setViewMode] = useState('swipe'); // 'swipe' or 'side-by-side'
  const [dividerPosition, setDividerPosition] = useState(50);
  const [isDragging, setIsDragging] = useState(false);
  const [imagesLoaded, setImagesLoaded] = useState({ before: false, after: false });
  const [imageErrors, setImageErrors] = useState({ before: false, after: false });
  const containerRef = useRef(null);

  // Handle mouse/touch drag
  const handleMove = (clientX) => {
    if (!containerRef.current) return;
    
    const rect = containerRef.current.getBoundingClientRect();
    const x = clientX - rect.left;
    const percentage = (x / rect.width) * 100;
    
    // Clamp between 0 and 100
    setDividerPosition(Math.max(0, Math.min(100, percentage)));
  };

  const handleMouseDown = () => {
    setIsDragging(true);
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleMouseMove = (e) => {
    if (!isDragging) return;
    handleMove(e.clientX);
  };

  const handleTouchMove = (e) => {
    if (!isDragging) return;
    e.preventDefault();
    handleMove(e.touches[0].clientX);
  };

  useEffect(() => {
    if (isDragging) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      document.addEventListener('touchmove', handleTouchMove, { passive: false });
      document.addEventListener('touchend', handleMouseUp);
      
      return () => {
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
        document.removeEventListener('touchmove', handleTouchMove);
        document.removeEventListener('touchend', handleMouseUp);
      };
    }
  }, [isDragging]);

  const beforeImageUrl = api.getComparisonUrl('land_cover_2020.png') + '?v=2';
  const afterImageUrl = api.getComparisonUrl('land_cover_2026.png') + '?v=2';

  const allImagesLoaded = imagesLoaded.before && imagesLoaded.after;
  const anyImageError = imageErrors.before || imageErrors.after;

  return (
    <div className="min-h-screen" style={{ background: 'transparent' }}>
      {/* Aurora Background */}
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
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Before/After Comparison
          </h1>
          <p className="text-gray-600">
            Interactive swipe comparison of Bellandur Lake satellite imagery
          </p>
        </div>

        {/* Info Card */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <div className="flex items-start gap-3">
            <Info className="w-5 h-5 text-blue-600 mt-0.5 flex-shrink-0" />
            <div className="text-sm text-blue-900">
              <p className="font-medium mb-1">Scientific Context</p>
              <p>
                These observations are from different seasons: <strong>April 2020</strong> (pre-monsoon) 
                and <strong>November 2026</strong> (post-monsoon). Seasonal differences in vegetation, 
                water levels, and atmospheric conditions influence the visual appearance. Not all 
                visible differences represent confirmed land-cover change.
              </p>
            </div>
          </div>
        </div>

        {/* View Mode Controls */}
        <div className="bg-white rounded-lg border border-gray-200 p-4 mb-6">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div>
              <h3 className="text-sm font-semibold text-gray-900 mb-1">View Mode</h3>
              <p className="text-xs text-gray-600">Choose how to compare the two observations</p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setViewMode('swipe')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'swipe'
                    ? 'bg-primary text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                <div className="flex items-center gap-2">
                  <MoveHorizontal className="w-4 h-4" />
                  <span>Swipe</span>
                </div>
              </button>
              <button
                onClick={() => setViewMode('side-by-side')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  viewMode === 'side-by-side'
                    ? 'bg-primary text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  <span>Side by Side</span>
                </div>
              </button>
            </div>
          </div>
        </div>

        {/* Comparison Container */}
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          {/* Instructions */}
          <div className="bg-gray-50 border-b border-gray-200 px-6 py-4">
            <div className="flex items-center justify-between">
              {viewMode === 'swipe' ? (
                <>
                  <div className="flex items-center gap-2 text-sm text-gray-600">
                    <MoveHorizontal className="w-4 h-4" />
                    <span>Drag the divider left or right to compare images</span>
                  </div>
                  <div className="text-sm font-medium text-gray-700">
                    {dividerPosition.toFixed(0)}% / {(100 - dividerPosition).toFixed(0)}%
                  </div>
                </>
              ) : (
                <div className="flex items-center gap-2 text-sm text-gray-600">
                  <Calendar className="w-4 h-4" />
                  <span>Both observations displayed side by side</span>
                </div>
              )}
            </div>
          </div>

          {/* Swipe Comparison View */}
          {viewMode === 'swipe' && (
            <div 
              ref={containerRef}
              className="relative bg-gray-900 select-none"
              style={{ 
                aspectRatio: '16/10',
                cursor: isDragging ? 'ew-resize' : 'default'
              }}
            >
              {/* Loading State */}
              {!allImagesLoaded && !anyImageError && (
                <div className="absolute inset-0 flex items-center justify-center bg-gray-900">
                  <div className="text-center text-white">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto mb-4"></div>
                    <p className="text-sm">Loading satellite imagery...</p>
                  </div>
                </div>
              )}

              {/* Error State */}
              {anyImageError && (
                <div className="absolute inset-0 flex items-center justify-center bg-gray-900">
                  <div className="text-center text-white max-w-md px-4">
                    <div className="text-4xl mb-4">⚠️</div>
                    <p className="text-lg font-semibold mb-2">Failed to Load Images</p>
                    <p className="text-sm text-gray-400">
                      {imageErrors.before && 'Could not load 2020 image. '}
                      {imageErrors.after && 'Could not load 2026 image. '}
                      Please ensure the backend server is running.
                    </p>
                  </div>
                </div>
              )}

              {/* After Image (2026) - Full width background */}
              <div className="absolute inset-0">
                <img
                  src={afterImageUrl}
                  alt="2026 Satellite Imagery"
                  className="w-full h-full object-cover"
                  style={{ display: imagesLoaded.after ? 'block' : 'none' }}
                  onLoad={() => setImagesLoaded(prev => ({ ...prev, after: true }))}
                  onError={() => setImageErrors(prev => ({ ...prev, after: true }))}
                />
                {/* After Label */}
                {imagesLoaded.after && (
                  <div className="absolute top-4 right-4 bg-black/70 backdrop-blur-sm text-white px-4 py-2 rounded-lg">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      <div>
                        <div className="text-xs text-gray-300">After</div>
                        <div className="font-semibold">Nov 23, 2026</div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Before Image (2020) - Clipped by divider */}
              <div 
                className="absolute inset-0 overflow-hidden"
                style={{ clipPath: `inset(0 ${100 - dividerPosition}% 0 0)` }}
              >
                <img
                  src={beforeImageUrl}
                  alt="2020 Satellite Imagery"
                  className="w-full h-full object-cover"
                  style={{ display: imagesLoaded.before ? 'block' : 'none' }}
                  onLoad={() => setImagesLoaded(prev => ({ ...prev, before: true }))}
                  onError={() => setImageErrors(prev => ({ ...prev, before: true }))}
                />
                {/* Before Label */}
                {imagesLoaded.before && (
                  <div className="absolute top-4 left-4 bg-black/70 backdrop-blur-sm text-white px-4 py-2 rounded-lg">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      <div>
                        <div className="text-xs text-gray-300">Before</div>
                        <div className="font-semibold">Apr 13, 2020</div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Draggable Divider */}
              {allImagesLoaded && !anyImageError && (
                <>
                  {/* Divider Line */}
                  <div
                    className="absolute top-0 bottom-0 w-1 bg-white shadow-2xl cursor-ew-resize z-10"
                    style={{ 
                      left: `${dividerPosition}%`,
                      transform: 'translateX(-50%)'
                    }}
                    onMouseDown={handleMouseDown}
                    onTouchStart={handleMouseDown}
                  >
                    {/* Divider Handle */}
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-10 h-10 bg-white rounded-full shadow-lg flex items-center justify-center cursor-ew-resize border-2 border-gray-300">
                      <MoveHorizontal className="w-5 h-5 text-gray-700" />
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {/* Side-by-Side Comparison View */}
          {viewMode === 'side-by-side' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-0">
              {/* Before Image (2020) */}
              <div className="relative bg-gray-900" style={{ aspectRatio: '16/10' }}>
                {!imagesLoaded.before && !imageErrors.before && (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-white"></div>
                  </div>
                )}
                {imageErrors.before ? (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <p className="text-white text-sm">Failed to load 2020 image</p>
                  </div>
                ) : (
                  <img
                    src={beforeImageUrl}
                    alt="2020 Satellite Imagery"
                    className="w-full h-full object-cover"
                    style={{ display: imagesLoaded.before ? 'block' : 'none' }}
                    onLoad={() => setImagesLoaded(prev => ({ ...prev, before: true }))}
                    onError={() => setImageErrors(prev => ({ ...prev, before: true }))}
                  />
                )}
                {imagesLoaded.before && (
                  <div className="absolute top-4 left-4 bg-black/70 backdrop-blur-sm text-white px-4 py-2 rounded-lg">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      <div>
                        <div className="text-xs text-gray-300">Before</div>
                        <div className="font-semibold">Apr 13, 2020</div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* After Image (2026) */}
              <div className="relative bg-gray-900" style={{ aspectRatio: '16/10' }}>
                {!imagesLoaded.after && !imageErrors.after && (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-white"></div>
                  </div>
                )}
                {imageErrors.after ? (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <p className="text-white text-sm">Failed to load 2026 image</p>
                  </div>
                ) : (
                  <img
                    src={afterImageUrl}
                    alt="2026 Satellite Imagery"
                    className="w-full h-full object-cover"
                    style={{ display: imagesLoaded.after ? 'block' : 'none' }}
                    onLoad={() => setImagesLoaded(prev => ({ ...prev, after: true }))}
                    onError={() => setImageErrors(prev => ({ ...prev, after: true }))}
                  />
                )}
                {imagesLoaded.after && (
                  <div className="absolute top-4 right-4 bg-black/70 backdrop-blur-sm text-white px-4 py-2 rounded-lg">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      <div>
                        <div className="text-xs text-gray-300">After</div>
                        <div className="font-semibold">Nov 23, 2026</div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Metadata Footer */}
          <div className="bg-gray-50 border-t border-gray-200 px-6 py-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div>
                <div className="font-semibold text-gray-900 mb-2">2020 Observation</div>
                <div className="space-y-1 text-gray-600">
                  <div>📅 Date: April 13, 2020</div>
                  <div>🌱 Season: Pre-monsoon</div>
                  <div>🛰️ Source: Sentinel-2 L2A</div>
                </div>
              </div>
              <div>
                <div className="font-semibold text-gray-900 mb-2">2026 Observation</div>
                <div className="space-y-1 text-gray-600">
                  <div>📅 Date: November 23, 2026</div>
                  <div>🍂 Season: Post-monsoon</div>
                  <div>🛰️ Source: Sentinel-2 L2A</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Additional Information */}
        <div className="mt-6 bg-white rounded-lg border border-gray-200 p-6">
          <h3 className="font-semibold text-gray-900 mb-3">About This Comparison</h3>
          <div className="text-sm text-gray-600 space-y-2">
            <p>
              This tool displays true-color satellite imagery from Sentinel-2 observations of 
              Bellandur Lake, Bengaluru. The images have been processed to the same geographical 
              extent and are spatially aligned for direct visual comparison.
            </p>
            <p>
              <strong>Interpreting differences:</strong> Visual changes may result from land-cover 
              change, seasonal vegetation patterns, water level variations, atmospheric conditions, 
              or sensor characteristics. For confirmed land-cover change analysis, refer to the 
              <a href="/explorer" className="text-primary hover:underline ml-1">Change Explorer</a> and 
              <a href="/alerts" className="text-primary hover:underline ml-1">Alerts</a> modules.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
