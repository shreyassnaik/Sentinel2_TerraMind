import { Outlet, NavLink } from 'react-router-dom'
import { useState, useEffect } from 'react'
import Particles from './Particles'

// Central configuration for Particles background
// Easily edit these values to adjust density, color, speed, size, glow, and twinkle
const PARTICLES_CONFIG = {
  particleColors: ['#475569'],      // Darker slate color for visibility on light backgrounds
  particleCount: 400,                // Increased density for better visibility
  particleSpread: 10,                // Spatial distribution
  speed: 0.1,                        // Subtle animation speed
  particleBaseSize: 100,             // Base particle size
  glow: 0.5,                         // Moderate glow effect
  twinkle: 0.3,                      // Subtle twinkling
  moveParticlesOnHover: true,        // Enable hover interaction
  hoverEffect: 'parallax',           // Parallax effect on hover
};

export default function Layout() {
  const [isScrolled, setIsScrolled] = useState(false)

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 10)
    }
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const navLinks = [
    { to: '/', label: 'Overview' },
    { to: '/explorer', label: 'Change Explorer' },
    { to: '/comparison', label: 'Comparison' },
    { to: '/alerts', label: 'Alerts' },
    { to: '/analytics', label: 'Analytics' },
    { to: '/reports', label: 'Reports' },
    { to: '/lake-3d', label: '3D Lake' },
  ]

  return (
    <div className="min-h-screen relative" style={{ background: 'transparent' }}>
      {/* Global Particles Background - Fixed to viewport, behind all content */}
      <div className="fixed inset-0" style={{ zIndex: 0 }}>
        <Particles
          particleColors={PARTICLES_CONFIG.particleColors}
          particleCount={PARTICLES_CONFIG.particleCount}
          particleSpread={PARTICLES_CONFIG.particleSpread}
          speed={PARTICLES_CONFIG.speed}
          particleBaseSize={PARTICLES_CONFIG.particleBaseSize}
          glow={PARTICLES_CONFIG.glow}
          twinkle={PARTICLES_CONFIG.twinkle}
          moveParticlesOnHover={PARTICLES_CONFIG.moveParticlesOnHover}
          hoverEffect={PARTICLES_CONFIG.hoverEffect}
        />
      </div>

      {/* Floating Navigation Header */}
      <nav 
        className={`fixed left-1/2 -translate-x-1/2 transition-all duration-300 ${
          isScrolled 
            ? 'top-4 bg-white/95 backdrop-blur-md shadow-lg' 
            : 'top-6 bg-white/90 backdrop-blur-sm shadow-md'
        }`}
        style={{ 
          zIndex: 50,
          width: 'calc(100% - 4rem)',
          maxWidth: '1400px',
          borderRadius: '16px'
        }}
      >
        <div className="px-6 py-4">
          <div className="flex items-center justify-between">
            {/* Logo */}
            <NavLink to="/" className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-primary to-primary-light rounded-lg flex items-center justify-center shadow-sm">
                <span className="text-white font-bold text-xl">G</span>
              </div>
              <span className="text-xl font-bold text-gray-900">Geo-Spectra</span>
            </NavLink>

            {/* Navigation Links */}
            <div className="flex items-center space-x-1">
              {navLinks.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.to === '/'}
                  className={({ isActive }) =>
                    `px-4 py-2 rounded-lg font-medium transition-colors duration-200 ${
                      isActive
                        ? 'bg-primary/10 text-primary'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                    }`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </div>

            {/* Status Indicator */}
            <div className="flex items-center space-x-2 text-sm text-gray-500">
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
              <span>Live</span>
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="pt-28" style={{ position: 'relative', zIndex: 1 }}>
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-white/95 backdrop-blur-sm border-t border-gray-200 mt-20" style={{ position: 'relative', zIndex: 1 }}>
        <div className="max-w-7xl mx-auto px-6 py-12">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <div className="flex items-center space-x-3 mb-4">
                <div className="w-8 h-8 bg-gradient-to-br from-primary to-primary-light rounded-lg flex items-center justify-center">
                  <span className="text-white font-bold">G</span>
                </div>
                <span className="font-bold text-gray-900">Geo-Spectra</span>
              </div>
              <p className="text-sm text-gray-600">
                Geospatial land-cover monitoring and change investigation platform powered by Sentinel-2 satellite imagery.
              </p>
            </div>
            
            <div>
              <h4 className="font-semibold text-gray-900 mb-3">Platform</h4>
              <ul className="space-y-2 text-sm text-gray-600">
                <li>Pilot: Bellandur Lake, Bengaluru</li>
                <li>Data: Sentinel-2 Level-2A</li>
                <li>Method: Rule-based classification</li>
                <li>CRS: EPSG:32643 (UTM 43N)</li>
              </ul>
            </div>
            
            <div>
              <h4 className="font-semibold text-gray-900 mb-3">Technology</h4>
              <ul className="space-y-2 text-sm text-gray-600">
                <li>Backend: FastAPI + Python</li>
                <li>Database: SQLite</li>
                <li>Frontend: React + Vite</li>
                <li>Maps: Leaflet</li>
              </ul>
            </div>
          </div>
          
          <div className="mt-8 pt-8 border-t border-gray-200 text-center text-sm text-gray-500">
            <p>© 2026 Geo-Spectra. Environmental monitoring platform.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}
