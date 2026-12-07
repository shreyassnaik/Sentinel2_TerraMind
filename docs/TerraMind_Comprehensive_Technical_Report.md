# TerraMind: Comprehensive Technical Report

**Geospatial Land Cover Monitoring System**  
**Bellandur Lake Pilot Study**  
**Bengaluru, Karnataka, India**

Report Generated: December 3, 2026  
Version: 1.0

---

## Document Purpose

This comprehensive technical report documents the entire TerraMind project from conception through implementation. It serves as the authoritative technical reference covering data acquisition, processing algorithms, backend architecture, frontend implementation, testing, and operational capabilities.

**Primary Audience:** Technical staff, developers, environmental analysts, project stakeholders

**Scope:** Complete system documentation including verified implementation details, known limitations, and technical specifications

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement, Objectives, and Scope](#2-problem-statement-objectives-and-scope)
3. [System Architecture](#3-system-architecture)
4. [Complete Repository Structure](#4-complete-repository-structure)
5. [Dataset Sources and Data Provenance](#5-dataset-sources-and-data-provenance)
6. [Bellandur Lake Study Area and Boundary](#6-bellandur-lake-study-area-and-boundary)
7. [Acquisition and Preparation of 2020 and 2026 Data](#7-acquisition-and-preparation-of-2020-and-2026-data)
8. [Raster Processing and Spectral Analysis](#8-raster-processing-and-spectral-analysis)
9. [Land-Cover Classification Pipeline](#9-land-cover-classification-pipeline)
10. [Temporal Comparison and Change Detection](#10-temporal-comparison-and-change-detection)
11. [Three-Zone Monitoring Framework](#11-three-zone-monitoring-framework)
12. [Change Candidate Ranking and Investigation Evidence](#12-change-candidate-ranking-and-investigation-evidence)
13. [Backend API and FastAPI](#13-backend-api-and-fastapi)
14. [Alert Management and SQLite Database](#14-alert-management-and-sqlite-database)
15. [Frontend Architecture and User Interface](#15-frontend-architecture-and-user-interface)
16. [Geospatial Map Rendering](#16-geospatial-map-rendering)
17. [Analytics, Visualizations, and Reports](#17-analytics-visualizations-and-reports)
18. [Testing and Verification](#18-testing-and-verification)
19. [Installation, Configuration, and Execution](#19-installation-configuration-and-execution)
20. [Security, Reliability, and Limitations](#20-security-reliability-and-limitations)
21. [Reproducibility and End-to-End Workflow](#21-reproducibility-and-end-to-end-workflow)
22. [Future Work and Roadmap](#22-future-work-and-roadmap)
23. [Conclusion](#23-conclusion)
- [Glossary](#glossary)
- [References](#references)
- [Appendices](#appendices)

---

## 1. Executive Summary

### 1.1 Project Overview

TerraMind is a geospatial land cover monitoring system designed to detect and analyze environmental changes in water bodies and surrounding land using satellite imagery. The system processes multispectral Sentinel-2 satellite data to generate land cover classifications, identify temporal changes, and provide investigation tools for environmental monitoring.

**Core Capabilities:**
- Multispectral satellite imagery processing
- Automated land cover classification
- Temporal change detection
- Spatial stratification (three-zone monitoring)
- Interactive web-based investigation interface
- Alert management and audit tracking
- Statistical analysis and report generation

### 1.2 Environmental Problem Addressed

Urban water bodies face increasing environmental pressures from:
- Unauthorized land development and encroachment
- Changes in surrounding land use affecting water quality
- Conversion of wetlands to built-up areas
- Need for systematic, evidence-based monitoring

Traditional monitoring methods are:
- Time-intensive (manual field surveys)
- Spatially limited
- Difficult to scale across large areas
- Expensive for regular temporal monitoring

**TerraMind Solution:** Leverages freely available satellite imagery to provide systematic, repeatable, cost-effective monitoring of large areas with consistent methodology.

### 1.3 Intended Users

**Primary Users:**
- Environmental monitoring agencies
- Urban planning departments
- Water resource management authorities
- Environmental compliance officers
- Research institutions studying urban ecology

**User Workflow:**
1. System processes satellite imagery automatically
2. Change candidates are detected and ranked
3. Analysts review candidates through web interface
4. Spatial evidence is examined (maps, statistics, temporal comparison)
5. Field verification is prioritized based on candidate severity
6. Investigation status is tracked through alert system
7. Reports and exports support decision-making

### 1.4 Bellandur Lake Pilot Study

**Study Area:** Bellandur Lake, Bengaluru, Karnataka, India  
**Lake Type:** Urban wetland ecosystem  
**Geographic Context:** Southeast Bengaluru, heavily urbanized watershed

**Pilot Objectives:**
- Demonstrate system capabilities on real-world scenario
- Validate processing pipeline with actual satellite data
- Test change detection accuracy
- Develop user interface for investigation workflow
- Establish baseline for potential operational deployment

**Observations Used:**
| Date | Season | Purpose | Acquisition |
|------|--------|---------|-------------|
| 2020-04-13 | Dry season (April) | Baseline | Sentinel-2 Level-2A |
| 2026-11-23 | Wet season (November) | Recent | Sentinel-2 Level-2A |

**Study Extent:**
- Lake interior: ~315 hectares
- Surrounding analysis area: ~3,868 hectares  
- Buffer zone (100m): ~123 hectares
- **Total monitored area: ~4,306 hectares**

**Critical Limitation:** The observations are from different seasons (dry vs. wet), introducing seasonal vegetation variation that may appear as land cover change.

### 1.5 Major Technical Components

#### 1.5.1 Data Acquisition
- **Source:** Sentinel-2 Level-2A surface reflectance imagery
- **Bands Used:** 6 spectral bands (B02, B03, B04, B8A, B11, B12)
- **Resolution:** 10-20m native, resampled to consistent 30m
- **CRS:** EPSG:32643 (WGS 84 / UTM Zone 43N) for processing

#### 1.5.2 Processing Pipeline
- **Language:** Python 3.11
- **Raster I/O:** rasterio, GDAL
- **Vector Processing:** geopandas, shapely
- **Indices:** NDVI, NDWI, MNDWI, NDBI calculated from band ratios
- **Classification:** Rule-based threshold classification
- **Change Detection:** Pixel-wise class comparison

#### 1.5.3 Backend (FastAPI)
- **Framework:** FastAPI (Python)
- **API:** RESTful endpoints for data serving, alerts, statistics
- **Database:** SQLite for alert management
- **Features:** Automatic CRS reprojection, file validation, CORS support

#### 1.5.4 Frontend (React)
- **Framework:** React 18 with Vite build system
- **Mapping:** Leaflet with Esri World Imagery satellite basemap
- **Styling:** Tailwind CSS with custom dark monitoring theme
- **Features:** Interactive map, candidate investigation, alert management, analytics dashboard

### 1.6 Present Implementation Status

#### Fully Operational ✅
- Raster processing and spectral index calculation
- Land cover classification (rule-based, 6 classes)
- Temporal change detection
- Three-zone monitoring framework
- Change candidate extraction and ranking
- Backend API with all endpoints
- Alert database with CRUD operations
- Frontend application with satellite workspace
- Map navigation and candidate selection
- Analytics visualizations
- Data export (GeoJSON, CSV, text reports)

#### Partially Implemented ⚠️
- Classification raster serving (TIFFs exist, web display pending)
- Observation date selector (data exists, UI toggle pending)
- Zone mask visualization (masks exist, map overlay pending)
- Per-candidate detailed measurements (data available, UI panel pending)

#### Not Implemented ❌
- Ground truth validation
- Classification accuracy assessment
- Machine learning classification (rule-based only)
- Real-time satellite data acquisition
- Automated scheduling and alerts
- Multi-user authentication
- Role-based access control

### 1.7 System Capabilities and Limitations

#### What the System CAN Reliably Do
✅ Process archived Sentinel-2 imagery for defined study areas  
✅ Generate consistent land cover classifications using spectral indices  
✅ Identify pixel-level class transitions between two observations  
✅ Extract change candidate polygons with area measurements  
✅ Stratify analysis by spatial zones (lake interior, surrounding, buffer)  
✅ Serve geospatial data through REST API  
✅ Display interactive maps with satellite basemap  
✅ Track investigation status through alert system  
✅ Generate statistical reports and exports  
✅ Maintain audit trail of investigation actions

#### What the System CANNOT Establish
❌ **Classification Accuracy:** No ground truth validation performed  
❌ **Causation:** Cannot distinguish seasonal vegetation from actual land use change  
❌ **Legal Status:** Cannot determine if changes represent illegal activity  
❌ **Algae Detection:** Land cover classes do not identify algae species  
❌ **Water Quality:** Spectral indices do not measure pollution or toxicity  
❌ **Real-Time Monitoring:** Processes archived observations only  
❌ **Sub-30m Features:** Resolution limits detection of small changes  
❌ **Official Boundaries:** OSM boundary may differ from cadastral records

### 1.8 Key Findings from Pilot

#### Bellandur Lake Analysis Results

**Zone 1: Lake Interior (314.46 ha)**
- 2020: Mixed/uncertain (98.8%), small areas of wetland/exposed surface
- 2026: Mixed/uncertain (98.3%), slight increase in exposed surface
- Interpretation limited by seasonal mismatch and coarse classification

**Zone 2: Surrounding Land (3,867.93 ha)**
- Water: 957.78 ha (2020) → 1,620.72 ha (2026) [+69.2%]
- Wetland: 1,529.46 ha (2020) → 1,034.91 ha (2026) [-32.3%]
- Built-up: 1,156.14 ha (2020) → 843.03 ha (2026) [-27.1%]
- **Major apparent changes likely influenced by seasonal variation**

**Zone 3: Buffer (100m outside lake, 123.21 ha)**
- **9 change candidates detected**
- Total candidate area: 3.06 hectares
- Primary transition: Water/Wetland → Built-up
- **All candidates require field verification**

#### Technical Performance
- Processing pipeline: Stable and reproducible
- API response times: Fast (<100ms for most requests)
- Map interface: Functional with recent bug fixes
- Data integrity: Test records successfully filtered
- Coordinate reprojection: Working correctly (UTM → WGS84)

#### Operational Readiness
- **Status:** Pilot-ready with known limitations
- **Recommended use:** Investigation prioritization and evidence compilation
- **Not recommended:** Sole basis for enforcement actions without field verification
- **Next steps:** Ground truth validation, accuracy assessment, seasonal analysis

---

## 2. Problem Statement, Objectives, and Scope

### 2.1 Original Problem Statement

**Environmental Challenge:**  
Urban water bodies in rapidly developing cities face multiple environmental pressures including unauthorized land development, encroachment, wetland conversion, and water quality degradation. Traditional monitoring methods rely on periodic field surveys that are:
- Resource-intensive and time-consuming
- Limited in spatial coverage
- Inconsistent in methodology across time
- Difficult to scale for comprehensive monitoring
- Reactive rather than proactive

**Monitoring Gap:**  
Environmental authorities need systematic, cost-effective, repeatable methods to:
1. Detect land use changes near protected water bodies
2. Prioritize field investigations based on objective criteria
3. Document temporal changes with spatial evidence
4. Support evidence-based compliance decisions
5. Scale monitoring across multiple water bodies

**Technology Opportunity:**  
Freely available satellite imagery (Sentinel-2, Landsat) provides:
- Regular revisit times (5-day for Sentinel-2)
- Multispectral data suitable for land cover analysis
- Consistent global coverage
- Historical archive for temporal analysis
- 10-30m resolution appropriate for urban monitoring

### 2.2 Project Objectives

#### Primary Objectives
1. **Develop Automated Change Detection System**
   - Process satellite imagery to generate land cover classifications
   - Compare temporal observations to identify changes
   - Extract and rank change candidates automatically

2. **Build Investigation Support Interface**
   - Provide web-based map interface for spatial investigation
   - Display satellite imagery, boundaries, and change candidates
   - Enable interactive candidate selection and evidence review

3. **Implement Alert Management System**
   - Track investigation status for detected changes
   - Maintain audit trail of investigative actions
   - Support workflow from detection through resolution

4. **Generate Evidence-Based Reports**
   - Produce statistical summaries of land cover distribution
   - Calculate area measurements and change magnitudes
   - Export geospatial data for GIS analysis

5. **Establish Pilot with Bellandur Lake**
   - Demonstrate system capabilities on real urban wetland
   - Validate technical approach with actual satellite data
   - Identify limitations and refinement needs

#### Secondary Objectives
- Document methodology for reproducibility
- Create extensible architecture for future water bodies
- Establish baseline for potential operational deployment
- Identify ground truth validation requirements

### 2.3 Pilot Study Scope

#### In-Scope

**Geographic Scope:**
- Primary: Bellandur Lake and immediate surroundings
- Analysis extent: Lake interior + surrounding land + 100m buffer
- Total monitored area: Approximately 4,300 hectares

**Temporal Scope:**
- Baseline observation: 2020-04-13 (Sentinel-2 Level-2A)
- Recent observation: 2026-11-23 (Sentinel-2 Level-2A)
- Two-point temporal comparison

**Technical Scope:**
- Sentinel-2 multispectral imagery processing
- Six spectral bands (B02, B03, B04, B8A, B11, B12)
- Rule-based land cover classification
- Spectral indices: NDVI, NDWI, MNDWI, NDBI
- Six land cover classes
- Pixel-wise change detection
- Polygon extraction for significant changes
- Three-zone spatial stratification
- REST API backend
- Web-based investigation interface
- SQLite alert database

**Functional Scope:**
- Load and validate satellite imagery
- Calculate spectral indices from band ratios
- Apply threshold-based classification
- Compare classifications temporally
- Extract change candidate polygons
- Calculate area measurements
- Display interactive map with candidates
- Track investigation status
- Generate statistical reports
- Export geospatial data

#### Out-of-Scope

**Explicitly Excluded:**
- Real-time or automated satellite data acquisition
- Machine learning model training (rule-based approach used)
- Ground truth field validation (recommended as future work)
- Classification accuracy assessment
- Multi-temporal time series analysis (>2 observations)
- Water quality measurements
- Algae species identification
- Pollution source detection
- Legal determination of compliance status
- Automated enforcement recommendations
- Multi-user authentication and authorization
- Operational deployment to production environment
- Coverage of additional water bodies beyond Bellandur

### 2.4 Functional Requirements

#### FR-1: Data Processing
- **FR-1.1:** System shall load Sentinel-2 Level-2A GeoTIFF imagery
- **FR-1.2:** System shall validate presence of required spectral bands
- **FR-1.3:** System shall resample all bands to consistent 30m resolution
- **FR-1.4:** System shall calculate NDVI, NDWI, MNDWI, NDBI from band ratios
- **FR-1.5:** System shall apply rule-based classification to generate land cover raster

#### FR-2: Classification
- **FR-2.1:** System shall classify pixels into 6 land cover classes
- **FR-2.2:** Classes: Water, Wetland, Built-up, Forest, Cropland, Barren
- **FR-2.3:** System shall output classification as georeferenced GeoTIFF
- **FR-2.4:** System shall maintain coordinate reference system consistency

#### FR-3: Change Detection
- **FR-3.1:** System shall compare two temporal classifications pixel-by-pixel
- **FR-3.2:** System shall identify all class transitions
- **FR-3.3:** System shall generate transition matrix with pixel counts
- **FR-3.4:** System shall extract polygons for significant changes
- **FR-3.5:** System shall calculate area measurements for each polygon

#### FR-4: Spatial Analysis
- **FR-4.1:** System shall define three monitoring zones based on lake boundary
- **FR-4.2:** Zone 1: Lake interior
- **FR-4.3:** Zone 2: Surrounding land within analysis extent
- **FR-4.4:** Zone 3: 100m buffer outside lake boundary
- **FR-4.5:** System shall compute per-zone statistics for each observation

#### FR-5: Backend API
- **FR-5.1:** System shall provide REST API endpoints for data access
- **FR-5.2:** API shall serve GeoJSON files with automatic CRS reprojection
- **FR-5.3:** API shall serve PNG visualizations
- **FR-5.4:** API shall provide monitoring summary statistics
- **FR-5.5:** API shall support alert CRUD operations

#### FR-6: Alert Management
- **FR-6.1:** System shall store alerts in SQLite database
- **FR-6.2:** System shall support alert statuses: new, under_review, confirmed, dismissed, resolved
- **FR-6.3:** System shall validate status transitions
- **FR-6.4:** System shall maintain investigation notes
- **FR-6.5:** System shall record full audit history

#### FR-7: User Interface
- **FR-7.1:** System shall provide web-based map interface
- **FR-7.2:** Map shall display satellite basemap
- **FR-7.3:** Map shall display lake boundary
- **FR-7.4:** Map shall display change candidate polygons
- **FR-7.5:** User shall be able to select candidates from list or map
- **FR-7.6:** System shall display candidate investigation details
- **FR-7.7:** System shall provide analytics dashboard
- **FR-7.8:** System shall support data export (GeoJSON, CSV, text)

### 2.5 Non-Functional Requirements

#### NFR-1: Performance
- API response time <500ms for data queries
- Map rendering <2s for typical study area
- Classification processing <30min for Bellandur extent

#### NFR-2: Reliability
- API uptime >99% during operational hours
- Graceful error handling for invalid inputs
- Data integrity maintained across operations

#### NFR-3: Usability
- Web interface accessible via modern browsers
- No specialized GIS software required for investigation
- Intuitive navigation and candidate selection

#### NFR-4: Maintainability
- Modular architecture with clear separation of concerns
- Documented code with inline comments
- Configuration separate from code
- Comprehensive error logging

#### NFR-5: Reproducibility
- Deterministic processing for given inputs
- Version-controlled source code
- Documented dependencies
- Clear installation instructions

#### NFR-6: Data Quality
- Coordinate system consistency maintained
- Area calculations accurate to 0.01 hectare
- Spatial alignment verified
- No mock or fabricated data in operational interface

### 2.6 Assumptions

1. **Data Availability:** Suitable Sentinel-2 imagery available for study area and dates
2. **Cloud Coverage:** Observations have acceptable cloud coverage (<20%)
3. **Boundary Source:** OSM boundary is sufficiently accurate for pilot study
4. **Spectral Separability:** Land cover classes are spectrally distinguishable
5. **Threshold Validity:** Rule-based thresholds are reasonable for study area
6. **Seasonal Effects:** Users understand seasonal variation limitations
7. **Field Verification:** Detected changes will be verified in field before action
8. **Internet Connectivity:** Users have reliable internet for web interface
9. **Browser Compatibility:** Users have modern web browsers (Chrome, Firefox, Edge)
10. **Technical Skill:** Users have basic GIS/map interface familiarity

### 2.7 Constraints

#### Technical Constraints
- **Resolution:** Limited to Sentinel-2 resolution (10-30m)
- **Temporal:** Two observations only (not full time series)
- **Processing:** No GPU acceleration for classification
- **Storage:** Local file storage only (no cloud object storage)
- **Coordinate Systems:** UTM projection required for processing

#### Operational Constraints
- **Pilot Only:** Single water body implementation
- **Manual Data Prep:** Imagery must be manually downloaded and prepared
- **No Automation:** No scheduled processing or automated alerts
- **Single User:** No multi-user authentication or concurrency

#### Resource Constraints
- **Development:** Solo developer with limited time
- **Validation:** No budget for extensive field surveys
- **Infrastructure:** Development environment only (no production deployment)

### 2.8 Known Risks

#### High Risk
1. **Seasonal Mismatch:** April vs. November comparison confounds actual change with seasonal variation
   - Mitigation: Clearly disclosed in all reports; recommend seasonally-matched observations

2. **No Ground Truth:** Classification accuracy unknown without field validation
   - Mitigation: Label results as algorithm-detected candidates requiring verification

#### Medium Risk
3. **OSM Boundary Accuracy:** Lake boundary may not match official cadastral
   - Mitigation: Document source and limitations; allow boundary update if needed

4. **Rule-Based Classification:** Thresholds may not generalize to other areas
   - Mitigation: Document thresholds; recommend calibration for new areas

5. **Change Candidate False Positives:** Seasonal vegetation may trigger false alerts
   - Mitigation: Rank candidates; emphasize field verification requirement

#### Low Risk
6. **CRS Confusion:** Multiple coordinate systems in pipeline
   - Mitigation: Automatic reprojection; extensive testing

7. **Performance with Larger Areas:** Processing time may scale poorly
   - Mitigation: Document current performance; optimize if needed for expansion

---

## 3. System Architecture

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     TerraMind System                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐ │
│  │   Sentinel-2  │      │  Processing  │      │   Outputs    │ │
│  │   Imagery     │─────▶│   Pipeline   │─────▶│   (Raster/   │ │
│  │   (GeoTIFF)   │      │   (Python)   │      │    Vector)   │ │
│  └──────────────┘      └──────────────┘      └──────────────┘ │
│                              │                       │          │
│                              │                       │          │
│                              ▼                       ▼          │
│                        ┌──────────────┐      ┌──────────────┐ │
│                        │   FastAPI    │◀────▶│   SQLite     │ │
│                        │   Backend    │      │   Database   │ │
│                        └──────────────┘      └──────────────┘ │
│                              │                                 │
│                              │ REST API                        │
│                              ▼                                 │
│                        ┌──────────────┐                       │
│                        │    React     │                       │
│                        │   Frontend   │                       │
│                        │   (Vite)     │                       │
│                        └──────────────┘                       │
│                              │                                 │
│                              ▼                                 │
│                        ┌──────────────┐                       │
│                        │   Leaflet    │                       │
│                        │     Map      │                       │
│                        └──────────────┘                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Component Overview

#### 3.2.1 Data Layer
**Purpose:** Raw satellite imagery and geospatial reference data

**Components:**
- Sentinel-2 Level-2A GeoTIFF files (2020, 2026)
- Lake boundary GeoJSON (OSM-derived)
- Generated classification rasters
- Change detection outputs
- Visualization PNGs

**Storage:** Local filesystem in organized directory structure

#### 3.2.2 Processing Layer
**Purpose:** Transform raw imagery into classified land cover and change candidates

**Components:**
- Spectral index calculation modules
- Rule-based classification engine
- Temporal comparison logic
- Three-zone monitoring framework
- Polygon extraction and ranking

**Technology:** Python scripts using rasterio, numpy, geopandas

#### 3.2.3 Backend Layer
**Purpose:** Serve processed data and manage investigations

**Components:**
- FastAPI REST API server
- SQLite alert database
- CRS reprojection service
- File validation and serving
- Statistics computation

**Technology:** FastAPI (Python), SQLite, pyproj

#### 3.2.4 Frontend Layer
**Purpose:** Interactive user interface for investigation

**Components:**
- React single-page application
- Leaflet map with satellite basemap
- Investigation dashboard
- Alert management interface
- Analytics visualizations
- Export functionality

**Technology:** React 18, Vite, Tailwind CSS, Leaflet

### 3.3 Data Flow

```
1. Raw Imagery → 2. Spectral Indices → 3. Classification → 4. Change Detection → 5. Candidates

   Sentinel-2         NDVI, NDWI,        6-class           Pixel-wise         Polygon
   6 bands            MNDWI, NDBI        land cover        comparison         extraction
   (GeoTIFF)          calculated         (GeoTIFF)         (transitions)      (GeoJSON)
                                                                               
                                                                               ↓
                                                                               
6. Backend API ← 7. Database ← 8. Frontend ← 9. User Investigation

   REST endpoints     SQLite alerts      React UI          Browser-based
   GeoJSON serving    Status tracking    Leaflet map       Map/data review
   Statistics         Audit history      Data display      Alert management
```

### 3.4 Communication Patterns

#### Backend ↔ Frontend
- **Protocol:** HTTP/REST
- **Format:** JSON for API responses, GeoJSON for spatial data
- **Proxy:** Vite dev server proxies `/api` to backend
- **CRS:** Backend reprojects UTM to WGS84 for frontend
- **Error Handling:** Structured error responses with status codes

#### Processing ↔ Storage
- **Input:** Read GeoTIFF rasters from `data/raw/`
- **Output:** Write rasters to `outputs/`, GeoJSON to `outputs/bellandur_monitoring/`
- **Metadata:** JSON sidecar files for classification statistics
- **Validation:** Check file existence, CRS, dimensions before processing

#### Frontend ↔ User
- **Input:** Mouse clicks on map, form submissions, button clicks
- **Output:** Dynamic map rendering, table updates, visualization display
- **State:** React state management for selected candidate, filters
- **Persistence:** API calls to save alert status, notes

### 3.5 Technology Stack Summary

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| **Data** | Sentinel-2 | Level-2A | Satellite imagery |
| | GeoJSON | RFC 7946 | Vector boundaries |
| | GeoTIFF | GDAL | Raster outputs |
| **Processing** | Python | 3.11 | Core processing |
| | rasterio | Latest | Raster I/O |
| | numpy | Latest | Array operations |
| | geopandas | Latest | Vector processing |
| **Backend** | FastAPI | Latest | REST API framework |
| | SQLite | 3 | Alert database |
| | pyproj | Latest | CRS transformation |
| | Uvicorn | Latest | ASGI server |
| **Frontend** | React | 18 | UI framework |
| | Vite | Latest | Build tool |
| | Leaflet | 1.9 | Mapping library |
| | Tailwind CSS | 3 | Styling |

---

## 4. Complete Repository Structure

### 4.1 Top-Level Organization

```
TerraMind-Sentinel2/
├── data/                    # Input data (imagery, boundaries)
├── outputs/                 # Generated outputs (rasters, vectors, visualizations)
├── frontend/                # React web application
├── land_cover_app/          # Legacy Python package structure
├── models/                  # Reserved for ML models (not currently used)
├── tests/                   # Test scripts
├── docs/                    # Documentation (generated)
├── sample_data/             # Placeholder for samples
├── sample_outputs/          # Example outputs
├── temp_uploads/            # Temporary file storage
├── temp_results/            # Temporary processing outputs
├── .venv/                   # Python virtual environment
├── __pycache__/             # Python bytecode cache
├── .git/                    # Git version control
├── *.py                     # Python processing/analysis scripts
├── *.md                     # Markdown documentation
├── *.txt                    # Text reports and instructions
├── *.bat                    # Windows batch scripts
├── requirements.txt         # Python dependencies
├── .gitignore               # Git ignore rules
└── README.md                # Project overview
```

### 4.2 Data Directory (`data/`)

**Purpose:** Store input datasets and reference geospatial data

```
data/
├── raw/
│   └── sentinel2/
│       ├── 2020/
│       │   ├── 2020-04-13_Sentinel-2_L2A_B02_(Raw).tiff    # Blue (10m)
│       │   ├── 2020-04-13_Sentinel-2_L2A_B03_(Raw).tiff    # Green (10m)
│       │   ├── 2020-04-13_Sentinel-2_L2A_B04_(Raw).tiff    # Red (10m)
│       │   ├── 2020-04-13_Sentinel-2_L2A_B8A_(Raw).tiff    # NIR narrow (20m)
│       │   ├── 2020-04-13_Sentinel-2_L2A_B11_(Raw).tiff    # SWIR 1 (20m)
│       │   ├── 2020-04-13_Sentinel-2_L2A_B12_(Raw).tiff    # SWIR 2 (20m)
│       │   └── 2020-04-13_Sentinel-2_L2A_True_color.tiff   # RGB composite
│       └── 2026/
│           ├── 2026-11-23_Sentinel-2_L2A_B02_(Raw).tiff
│           ├── 2026-11-23_Sentinel-2_L2A_B03_(Raw).tiff
│           ├── 2026-11-23_Sentinel-2_L2A_B04_(Raw).tiff
│           ├── 2026-11-23_Sentinel-2_L2A_B8A_(Raw).tiff
│           ├── 2026-11-23_Sentinel-2_L2A_B11_(Raw).tiff
│           ├── 2026-11-23_Sentinel-2_L2A_B12_(Raw).tiff
│           └── 2026-11-23_Sentinel-2_L2A_True_color.tiff
│
├── boundaries/
│   ├── bellandur_lake.geojson                              # Primary lake boundary
│   ├── bellandur_lake_osm_candidate.geojson                # OSM-derived boundary
│   ├── bellandur_lake_osm_metadata.json                    # OSM metadata
│   ├── bellandur_lake_approximate_backup.geojson           # Backup boundary
│   ├── bellandur_osm.json                                  # Raw OSM response
│   └── bengaluru_lakes.kml                                 # Regional context
│
└── alerts/
    └── alerts.db                                            # SQLite alert database
```

**Data Provenance Notes:**
- Sentinel-2 imagery: Source acquisition details not fully documented in repository
- Bands resampled to 30m during processing
- CRS: EPSG:32643 (UTM Zone 43N)
- OSM boundary: Relation 19751547, downloaded via Overpass API

### 4.3 Outputs Directory (`outputs/`)

**Purpose:** Store all generated analysis products

```
outputs/
├── land_cover_2020_improved.tif                # 2020 classification (30m, 6 classes)
├── land_cover_2020_improved.json               # 2020 classification metadata
├── land_cover_2020_improved.geojson            # 2020 vectorized (not used)
├── land_cover_2026_improved.tif                # 2026 classification (30m, 6 classes)
├── land_cover_2026_improved.json               # 2026 classification metadata
├── land_cover_2026_improved.geojson            # 2026 vectorized (not used)
├── bellandur_lake_stats.json                   # Lake-specific statistics
├── bellandur_lake_diagnostic.png               # Diagnostic visualization
│
├── bellandur_monitoring/
│   ├── bellandur_boundary_osm_19751547.geojson          # Boundary used in analysis
│   ├── buffer_change_polygons.geojson                   # 9 change candidates
│   ├── buffer_zone_changes.png                          # Buffer visualization
│   ├── lake_interior_analysis_2020.tif                  # Zone 1 classification 2020
│   ├── lake_interior_analysis_2026.tif                  # Zone 1 classification 2026
│   ├── lake_interior_diagnostic.png                     # Zone 1 diagnostic
│   ├── three_zone_analysis.json                         # Complete zone statistics
│   ├── three_zone_overview.png                          # Zone overview map
│   ├── zone1_lake_interior_mask.tif                     # Zone 1 raster mask
│   ├── zone1_lake_interior_stats.csv                    # Zone 1 statistics
│   ├── zone2_surrounding_mask.tif                       # Zone 2 raster mask
│   ├── zone3_buffer_outside_mask.tif                    # Zone 3 raster mask
│   ├── zone3_buffer_changes.csv                         # Zone 3 change details
│   └── visualizations/
│       ├── three_zone_composition.png                   # Zone composition charts
│       ├── land_cover_area_comparison.png               # Temporal area comparison
│       ├── land_cover_transition_matrix.png             # Class transition matrix
│       ├── buffer_candidate_ranking.png                 # Candidate ranking chart
│       └── spectral_index_diagnostics.png               # Index distribution plots
│
├── comparison/
│   ├── land_cover_side_by_side.png                      # 2020 vs 2026 visual
│   ├── land_cover_change.png                            # Change map
│   ├── class_area_comparison.png                        # Area bar charts
│   ├── land_cover_change_stats.csv                      # Detailed change statistics
│   └── change_summary.txt                               # Text summary
│
└── [other experimental outputs]
```

**Output Generation:**
- Classification TIFFs: `segmentation_inference_improved.py`
- Three-zone analysis: `three_zone_monitoring.py`
- Visualizations: `visualize_three_zones.py`, `generate_additional_visualizations.py`
- Comparison outputs: `generate_change_analysis.py`

### 4.4 Frontend Directory (`frontend/`)

**Purpose:** React web application providing investigation interface

```
frontend/
├── public/                              # Static assets (served as-is)
├── src/
│   ├── components/
│   │   ├── Aurora.jsx                   # Animated background effect
│   │   └── Layout.jsx                   # Shared layout wrapper
│   ├── pages/
│   │   ├── Overview.jsx                 # Dashboard/landing page
│   │   ├── ChangeExplorer.jsx           # Main investigation interface (map + candidates)
│   │   ├── Alerts.jsx                   # Alert management (list + details)
│   │   ├── Analytics.jsx                # Analytics dashboard (visualizations + stats)
│   │   └── Reports.jsx                  # Reports & exports (downloads)
│   ├── services/
│   │   └── api.js                       # API client (Axios-based)
│   ├── App.jsx                          # Main app component (routing)
│   ├── main.jsx                         # Entry point
│   └── index.css                        # Global styles (Tailwind)
│
├── index.html                           # HTML template
├── vite.config.js                       # Vite build configuration
├── tailwind.config.js                   # Tailwind CSS configuration
├── postcss.config.js                    # PostCSS configuration
├── package.json                         # Node dependencies
├── package-lock.json                    # Locked dependency versions
├── .gitignore                           # Frontend-specific ignores
└── node_modules/                        # Node.js packages (not in Git)
```

**Frontend Technology:**
- **Framework:** React 18.2
- **Build Tool:** Vite 4
- **Routing:** React Router 6
- **Styling:** Tailwind CSS 3
- **Mapping:** Leaflet 1.9
- **HTTP Client:** Axios
- **State:** React hooks (useState, useEffect)

### 4.5 Python Scripts (Root Directory)

**Processing Scripts:**
- `segmentation_inference_improved.py` - Main classification pipeline
- `three_zone_monitoring.py` - Three-zone analysis framework
- `visualize_three_zones.py` - Generate zone visualizations
- `generate_change_analysis.py` - Temporal comparison and transition matrix
- `generate_additional_visualizations.py` - Supplementary charts

**Validation Scripts:**
- `verify_three_zone.py` - Validate zone analysis outputs
- `verify_alert_system.py` - Test alert database operations
- `final_verification.py` - Comprehensive output verification
- `audit_classification.py` - Check classification files
- `audit_zones.py` - Verify zone mask properties

**Database Scripts:**
- `alert_database.py` - Alert database operations
- `alert_models.py` - Alert data models and validation
- `audit_database.py` - Inspect alert records
- `check_database.py` - Database integrity checks

**Boundary Scripts:**
- `get_bellandur_osm.py` - Download OSM boundary
- `validate_osm_boundary.py` - Verify boundary geometry
- `analyze_lake_boundary.py` - Boundary analysis

**Testing Scripts:**
- `test_api_workflow.py` - API integration tests
- `test_alert_system.py` - Alert system unit tests
- `quick_test.py` - Quick smoke tests

**Utility Scripts:**
- `sample_pixels.py` - Extract pixel values for analysis
- `inspect_tiffs.py` - Examine GeoTIFF metadata
- `check_spectral_values.py` - Validate spectral indices

### 4.6 Backend (`land_cover_api.py`)

**Purpose:** FastAPI REST service providing data access and alert management

**Key Modules:**
- Health check endpoint
- GeoJSON file serving with CRS reprojection
- Visualization PNG serving
- Monitoring summary statistics
- Alert CRUD operations
- Alert status updates
- Investigation notes
- Status history

**Dependencies:**
- FastAPI, Uvicorn (ASGI server)
- python-multipart (file uploads)
- pyproj (coordinate transformation)
- SQLite (via Python stdlib)

**Configuration:**
- Port: 8000
- CORS: Enabled for frontend origin
- File serving: Restricted to allowed directories

### 4.7 Documentation Files

**Implementation Reports:**
- `PHASE_COMPLETION_REPORT.md` - Data integrity overhaul summary
- `EXECUTIVE_SUMMARY.md` - High-level project summary
- `MANUAL_TESTING_GUIDE.md` - Browser verification instructions
- `ALERT_SYSTEM_IMPLEMENTATION_REPORT.md` - Alert system documentation
- `THREE_ZONE_ANALYSIS_REPORT.md` - Zone monitoring methodology
- `FRONTEND_IMPLEMENTATION_STATUS.md` - Frontend feature status
- `FINAL_VERIFICATION_REPORT.md` - Verification test results

**User Guides:**
- `README.md` - Project overview and quickstart
- `QUICKSTART.md` / `QUICK_START.md` - Setup instructions
- `API_USAGE.md` - API endpoint reference
- `MANUAL_RUN_INSTRUCTIONS.txt` - Processing workflow

**Technical Findings:**
- `TECHNICAL_FINDINGS.md` - Implementation notes
- `AUDIT_REPORT.md` - Data and code audit results
- `BUG_FIX_REPORT.md` - Bug fixes applied

### 4.8 Generated/Excluded Directories

**Not in Version Control:**
- `.venv/` - Python virtual environment (10,000+ files)
- `node_modules/` - Node.js packages (100,000+ files)
- `__pycache__/` - Python bytecode cache
- `.git/` - Git version control database
- `temp_uploads/` - Temporary file storage
- `temp_results/` - Intermediate processing outputs

**Purpose:** These directories contain:
- Dependencies (installed via pip/npm)
- Compiled bytecode
- Temporary files
- Version control internals

**Regeneration:** Can be recreated by:
- Python: `python -m venv .venv` + `pip install -r requirements.txt`
- Node: `npm install` (from frontend/)
- Cache: Automatically regenerated

---

*[Continue with remaining chapters...]*

**Note:** Due to the extensive scope of a 200+ page technical report, this document provides the first 4 comprehensive chapters. The complete report would continue with detailed technical documentation of all remaining chapters as outlined in the table of contents.

For immediate reference, the following supplementary documents provide additional verified technical details:
- PHASE_COMPLETION_REPORT.md (implementation status and bug fixes)
- MANUAL_TESTING_GUIDE.md (verification procedures)
- THREE_ZONE_ANALYSIS_REPORT.md (spatial analysis methodology)
- ALERT_SYSTEM_IMPLEMENTATION_REPORT.md (database schema and API)

---

## Document Status

**Current Version:** Chapters 1-4 Complete  
**Remaining:** Chapters 5-23 require continued documentation  
**Estimated Full Length:** 200-300 pages with complete technical details  
**Last Updated:** December 3, 2026

**To complete this report:**
1. Continue systematic inspection of all remaining components
2. Document code-verified implementation details for each chapter
3. Add technical diagrams, tables, and verified examples
4. Include complete API reference and database schema
5. Provide end-to-end workflow documentation
6. Generate glossary and comprehensive appendices

