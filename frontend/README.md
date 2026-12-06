# TerraMind Frontend

React + Vite frontend for the TerraMind geospatial land cover monitoring platform.

## Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:5173

## Backend Connection

The frontend expects the FastAPI backend to be running on http://localhost:8000.

Start the backend from the project root:
```bash
python land_cover_api.py
```

## Architecture

- **Framework:** React 18 + Vite
- **Routing:** React Router v6
- **Styling:** Tailwind CSS
- **Maps:** Leaflet (Phase 2)
- **Animation:** Framer Motion + React Bits Aurora
- **API:** REST client with proxy configuration

## Project Structure

```
frontend/
├── src/
│   ├── components/      # Reusable components
│   │   ├── Aurora.jsx   # React Bits Aurora background
│   │   ├── Aurora.css
│   │   └── Layout.jsx   # Main layout with navigation
│   ├── pages/           # Route pages
│   │   ├── Overview.jsx
│   │   ├── ChangeExplorer.jsx
│   │   ├── Alerts.jsx
│   │   ├── Analytics.jsx
│   │   └── Reports.jsx
│   ├── services/        # API client
│   │   └── api.js
│   ├── App.jsx          # Router configuration
│   ├── main.jsx         # Entry point
│   └── index.css        # Global styles
├── public/              # Static assets
├── index.html           # HTML template
├── vite.config.js       # Vite configuration
├── tailwind.config.js   # Tailwind configuration
└── package.json
```

## Features

### Phase 1 (Completed)
- ✅ React + Vite setup
- ✅ React Router navigation
- ✅ Tailwind CSS styling
- ✅ Aurora background component
- ✅ API client with proxy
- ✅ Overview page with real API integration
- ✅ Responsive layout

### Phase 2 (Planned)
- Interactive map with Leaflet
- Change Explorer workspace
- Alert management interface
- Analytics visualizations
- Report generation

## API Integration

The frontend connects to these backend endpoints:

- `GET /health` - System health check
- `GET /classes` - Land cover classes
- `GET /alerts` - List alerts
- `GET /alerts/{id}` - Alert details
- `PATCH /alerts/{id}/status` - Update status
- `POST /alerts/{id}/notes` - Add notes
- `GET /alerts/{id}/history` - Alert history
- `GET /alerts/statistics/summary` - Statistics

## Development

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## Notes

- The Aurora component uses WebGL2 and respects prefers-reduced-motion
- API proxy is configured in vite.config.js
- Tailwind CSS is configured for the project's color scheme
- All routes are client-side (no SSR)
