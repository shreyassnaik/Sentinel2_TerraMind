"""
Create COMPLETE TerraMind Master Project Documentation in DOCX format.

This script generates a comprehensive, single Word document containing ALL 12 sections
of the complete TerraMind project context for handoff to other developers or AI assistants.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Check python-docx availability
try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("ERROR: python-docx not installed")
    print("Installing now...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

PROJECT_ROOT = Path(__file__).parent
DOCS_DIR = PROJECT_ROOT / "docs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs" / "bellandur_monitoring"
DOCS_DIR.mkdir(exist_ok=True)

class TerraMindCompleteMasterDoc:
    """Generate complete master project documentation with all 12 sections."""
    
    def __init__(self):
        self.doc = Document()
        self.setup_document()
        self.load_data()
        
    def load_data(self):
        """Load analysis data from JSON."""
        analysis_file = OUTPUTS_DIR / "three_zone_analysis.json"
        if analysis_file.exists():
            with open(analysis_file, 'r') as f:
                self.analysis_data = json.load(f)
        else:
            self.analysis_data = None
            print(f"Warning: {analysis_file} not found")
            
    def setup_document(self):
        """Configure document-wide settings."""
        # Set margins
        sections = self.doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
            
        # Configure styles
        styles = self.doc.styles
        
        # Heading 1 style
        h1 = styles['Heading 1']
        h1.font.size = Pt(20)
        h1.font.bold = True
        h1.font.color.rgb = RGBColor(0, 51, 102)
        
        # Heading 2 style
        h2 = styles['Heading 2']
        h2.font.size = Pt(16)
        h2.font.bold = True
        h2.font.color.rgb = RGBColor(0, 51, 102)
        
        # Heading 3 style
        h3 = styles['Heading 3']
        h3.font.size = Pt(14)
        h3.font.bold = True
        h3.font.color.rgb = RGBColor(0, 76, 153)
        
    def add_title_page(self):
        """Create title page."""
        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run("TerraMind")
        run.font.size = Pt(44)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 51, 102)
        
        subtitle = self.doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = subtitle.add_run("Master Project Documentation")
        run.font.size = Pt(28)
        run.font.color.rgb = RGBColor(50, 50, 50)
        
        self.doc.add_paragraph()
        
        desc = self.doc.add_paragraph()
        desc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = desc.add_run("Geospatial Land Cover Monitoring System")
        run.font.size = Pt(18)
        run.font.italic = True
        
        self.doc.add_paragraph()
        
        pilot = self.doc.add_paragraph()
        pilot.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = pilot.add_run(
            "Bellandur Lake Pilot Study\n"
            "Bengaluru, Karnataka, India"
        )
        run.font.size = Pt(14)
        
        self.doc.add_paragraph()
        self.doc.add_paragraph()
        
        date_p = self.doc.add_paragraph()
        date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = date_p.add_run(f"Document Generated: {datetime.now().strftime('%B %d, %Y')}")
        run.font.size = Pt(12)
        
        version_p = self.doc.add_paragraph()
        version_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = version_p.add_run("Version 1.0 - Complete Master Reference")
        run.font.size = Pt(12)
        run.font.bold = True
        
        self.doc.add_page_break()
        
    def add_toc(self):
        """Add table of contents placeholder."""
        self.doc.add_heading("Table of Contents", level=1)
        self.doc.add_paragraph(
            "\n[The table of contents will be automatically generated in Microsoft Word]\n\n"
            "To generate in Word:\n"
            "1. Click anywhere in this section\n"
            "2. Go to References → Table of Contents → Automatic Table 1\n"
            "3. Or: References → Update Table → Update Entire Table\n"
        )
        self.doc.add_page_break()
        
    def add_section_1(self):
        """Section 1: Project Overview."""
        self.doc.add_heading("1. Project Overview and Objectives", level=1)
        
        self.doc.add_heading("1.1 What is TerraMind?", level=2)
        self.doc.add_paragraph(
            "TerraMind is a geospatial land cover monitoring system that uses satellite imagery "
            "to detect and analyze environmental changes in urban water bodies and surrounding land. "
            "The system processes multispectral Sentinel-2 satellite data to generate land cover "
            "classifications, identify temporal changes, and provide investigation tools for "
            "environmental monitoring agencies."
        )
        
        self.doc.add_heading("1.2 Problem Statement", level=2)
        self.doc.add_paragraph(
            "Urban water bodies in rapidly developing cities face multiple environmental pressures:"
        )
        for item in [
            "Unauthorized land development and encroachment near protected areas",
            "Conversion of wetlands to built-up areas",
            "Changes in surrounding land use affecting water quality",
            "Need for systematic, evidence-based monitoring at scale"
        ]:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_paragraph(
            "\nTraditional monitoring methods rely on periodic field surveys that are "
            "time-intensive, spatially limited, inconsistent across time, and difficult to scale. "
            "Environmental authorities need systematic, cost-effective, repeatable methods to detect "
            "land use changes, prioritize field investigations, and support evidence-based decisions."
        )
        
        self.doc.add_heading("1.3 Solution Approach", level=2)
        self.doc.add_paragraph(
            "TerraMind leverages freely available Sentinel-2 satellite imagery (10-30m resolution, "
            "5-day revisit time) to provide:"
        )
        for item in [
            "Automated land cover classification using spectral indices",
            "Temporal change detection through pixel-wise comparison",
            "Change candidate ranking for investigation prioritization",
            "Interactive web interface for spatial evidence review",
            "Alert management system with status tracking and audit trail",
            "Statistical reports and geospatial data exports"
        ]:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_heading("1.4 Target Users", level=2)
        self.doc.add_paragraph("**Primary users:**")
        for user in [
            "Environmental monitoring agencies",
            "Urban planning departments",
            "Water resource management authorities",
            "Environmental compliance officers",
            "Research institutions studying urban ecology"
        ]:
            self.doc.add_paragraph(user, style='List Bullet')
            
        self.doc.add_paragraph("\n**Typical workflow:**")
        for step_num, step in enumerate([
            "System processes satellite imagery to generate land cover classifications",
            "Change detection algorithm identifies candidates (potential changes)",
            "Analysts review candidates through interactive web interface",
            "Spatial evidence examined: maps, statistics, temporal comparison",
            "Field verification prioritized based on candidate area and location",
            "Investigation status tracked through alert system",
            "Reports and exports generated for decision-making"
        ], 1):
            self.doc.add_paragraph(f"{step_num}. {step}", style='List Number')
            
        self.doc.add_heading("1.5 Bellandur Lake Pilot Study", level=2)
        
        self.doc.add_paragraph("**Study Area:** Bellandur Lake, Bengaluru, Karnataka, India")
        self.doc.add_paragraph("**Geographic Context:** Southeast Bengaluru, heavily urbanized watershed")
        self.doc.add_paragraph("**Lake Type:** Urban wetland ecosystem")
        
        self.doc.add_paragraph("\n**Pilot Objectives:**")
        for obj in [
            "Demonstrate system capabilities on real-world urban wetland",
            "Validate processing pipeline with actual satellite data",
            "Test change detection and candidate extraction",
            "Develop user interface for investigation workflow",
            "Establish baseline for potential operational deployment"
        ]:
            self.doc.add_paragraph(obj, style='List Bullet')
            
        self.doc.add_paragraph("\n**Study Extent:**")
        
        table = self.doc.add_table(rows=5, cols=2)
        table.style = 'Light Grid Accent 1'
        
        extent_data = [
            ("Zone", "Area"),
            ("Lake Interior", "~315 hectares"),
            ("Surrounding Analysis Area", "~3,868 hectares"),
            ("Buffer Zone (100m outside lake)", "~123 hectares"),
            ("Total Monitored Area", "~4,306 hectares")
        ]
        
        for row_idx, (zone, area) in enumerate(extent_data):
            table.rows[row_idx].cells[0].text = zone
            table.rows[row_idx].cells[1].text = area
            if row_idx == 0:
                for cell in table.rows[row_idx].cells:
                    cell.paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_page_break()
        
    def add_section_2(self):
        """Section 2: Data and Study Area."""
        self.doc.add_heading("2. Study Area and Satellite Data", level=1)
        
        self.doc.add_heading("2.1 Bellandur Lake Boundary", level=2)
        self.doc.add_paragraph(
            "**Source:** OpenStreetMap (OSM) relation 19751547\n"
            "**Geometry Type:** MultiPolygon (5 component polygons)\n"
            "**Native CRS:** EPSG:4326 (WGS84 geographic coordinates)\n"
            "**Processing CRS:** EPSG:32643 (WGS 84 / UTM Zone 43N)\n"
            "**Calculated Area:** Approximately 315.36 hectares\n"
        )
        
        self.doc.add_paragraph(
            "**Important Note:** The boundary is derived from OpenStreetMap community mapping and "
            "may not match official cadastral or administrative boundaries. It serves as a reference "
            "for spatial analysis but should not be treated as a legal boundary definition."
        )
        
        self.doc.add_heading("2.2 Sentinel-2 Observations", level=2)
        
        table = self.doc.add_table(rows=3, cols=5)
        table.style = 'Light Grid Accent 1'
        
        obs_data = [
            ("Observation", "Date", "Season", "Purpose", "Product Level"),
            ("Baseline", "2020-04-13", "Dry (April)", "Historical reference", "Sentinel-2 L2A"),
            ("Recent", "2026-11-23", "Wet (November)", "Current state", "Sentinel-2 L2A")
        ]
        
        for row_idx, row_data in enumerate(obs_data):
            for col_idx, cell_text in enumerate(row_data):
                table.rows[row_idx].cells[col_idx].text = cell_text
                if row_idx == 0:
                    table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_paragraph(
            "\n**CRITICAL LIMITATION - Seasonal Mismatch:** The two observations are from different "
            "seasons (April dry season vs. November wet season). This introduces seasonal vegetation "
            "variation that may appear as land cover change but actually reflects natural phenological "
            "cycles. Users must interpret apparent changes with this limitation in mind."
        )
        
        self.doc.add_heading("2.3 Spectral Bands Used", level=2)
        
        table = self.doc.add_table(rows=7, cols=4)
        table.style = 'Light Grid Accent 1'
        
        bands_data = [
            ("Band", "Wavelength", "Native Resolution", "Purpose in Analysis"),
            ("B02", "492.4 nm (Blue)", "10m", "Water detection, true color composite"),
            ("B03", "559.8 nm (Green)", "10m", "Vegetation reflectance, water indices"),
            ("B04", "664.6 nm (Red)", "10m", "Chlorophyll absorption, true color"),
            ("B8A", "864.7 nm (NIR narrow)", "20m", "Vegetation biomass, NDVI, NDWI"),
            ("B11", "1613.7 nm (SWIR1)", "20m", "Moisture content, MNDWI, NDBI"),
            ("B12", "2202.4 nm (SWIR2)", "20m", "Moisture, soil/vegetation separation")
        ]
        
        for row_idx, row_data in enumerate(bands_data):
            for col_idx, cell_text in enumerate(row_data):
                table.rows[row_idx].cells[col_idx].text = cell_text
                if row_idx == 0:
                    table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_paragraph(
            "\n**Processing Resolution:** All bands resampled to consistent 30-meter resolution "
            "during processing for pixel-level alignment and comparison."
        )
        
        self.doc.add_heading("2.4 Data Files and Organization", level=2)
        self.doc.add_paragraph(
            "**Directory:** `data/raw/sentinel2/2020/` and `data/raw/sentinel2/2026/`\n\n"
            "**Files per observation:**"
        )
        for band_file in [
            "Sentinel-2_L2A_B02_(Raw).tiff - Blue band",
            "Sentinel-2_L2A_B03_(Raw).tiff - Green band",
            "Sentinel-2_L2A_B04_(Raw).tiff - Red band",
            "Sentinel-2_L2A_B8A_(Raw).tiff - NIR narrow band",
            "Sentinel-2_L2A_B11_(Raw).tiff - SWIR1 band",
            "Sentinel-2_L2A_B12_(Raw).tiff - SWIR2 band",
            "Sentinel-2_L2A_True_color.tiff - RGB composite for visualization"
        ]:
            self.doc.add_paragraph(band_file, style='List Bullet')
            
        self.doc.add_heading("2.5 Data Provenance", level=2)
        self.doc.add_paragraph(
            "**Satellite:** Copernicus Sentinel-2\n"
            "**Product Level:** Level-2A (surface reflectance, atmospherically corrected)\n"
            "**Coordinate System:** EPSG:32643 (WGS 84 / UTM Zone 43N)\n"
            "**Geographic Coverage:** Bellandur Lake study area\n"
        )
        
        self.doc.add_paragraph(
            "**Note on Acquisition Source:** The exact download source or acquisition method for the "
            "imagery files is not fully documented in the repository. The imagery appears to have been "
            "manually downloaded and prepared. For future reproducibility, the acquisition workflow "
            "should be documented including source URL, download tool, and any preprocessing steps."
        )
        
        self.doc.add_page_break()
        
    def add_section_3(self):
        """Section 3: Processing Pipeline."""
        self.doc.add_heading("3. End-to-End Processing Pipeline", level=1)
        
        self.doc.add_paragraph(
            "The TerraMind system follows a multi-stage processing pipeline that transforms raw "
            "satellite imagery into actionable change detection intelligence."
        )
        
        self.doc.add_heading("3.1 Pipeline Overview", level=2)
        self.doc.add_paragraph("**Pipeline Stages:**")
        
        for stage_num, (stage_name, description) in enumerate([
            ("Data Acquisition", "Download Sentinel-2 Level-2A imagery for study area and time periods"),
            ("Preprocessing", "Resample bands to 30m resolution, align CRS, clip to study extent"),
            ("Spectral Index Calculation", "Compute NDVI, NDWI, MNDWI, NDBI from band ratios"),
            ("Land Cover Classification", "Apply rule-based thresholds to assign class labels (0-5)"),
            ("Change Detection", "Pixel-wise comparison of 2020 vs 2026 classifications"),
            ("Zone Analysis", "Stratify results by lake interior, surrounding land, and buffer zones"),
            ("Candidate Extraction", "Identify change polygons, filter by minimum area, rank by severity"),
            ("Database Population", "Create alert records with geometry, metadata, and status"),
            ("Visualization", "Generate statistics charts, comparison maps, and exports"),
            ("Web Serving", "FastAPI backend serves data to React frontend for user investigation")
        ], 1):
            self.doc.add_paragraph(f"{stage_num}. {stage_name}: {description}", style='List Number')
            
        self.doc.add_heading("3.2 Key Processing Scripts", level=2)
        
        table = self.doc.add_table(rows=6, cols=3)
        table.style = 'Light Grid Accent 1'
        
        scripts_data = [
            ("Script", "Purpose", "Key Outputs"),
            ("segmentation_inference_improved.py", "Main classification pipeline", "land_cover_2020_improved.tif, land_cover_2026_improved.tif"),
            ("three_zone_monitoring.py", "Zone-based analysis", "three_zone_analysis.json, zone mask TIFFs"),
            ("visualize_three_zones.py", "Generate zone charts", "5 PNG visualizations"),
            ("generate_change_analysis.py", "Temporal comparison", "land_cover_change_map.png, change_stats.csv"),
            ("land_cover_api.py", "FastAPI backend server", "REST API endpoints")
        ]
        
        for row_idx, row_data in enumerate(scripts_data):
            for col_idx, cell_text in enumerate(row_data):
                table.rows[row_idx].cells[col_idx].text = cell_text
                if row_idx == 0:
                    table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_heading("3.3 Data Flow Diagram", level=2)
        self.doc.add_paragraph(
            "[Conceptual Data Flow]\n\n"
            "Raw Sentinel-2 Imagery (7 TIFFs × 2 dates)\n"
            "    ↓\n"
            "Band Stacking & Resampling (30m resolution)\n"
            "    ↓\n"
            "Spectral Indices (NDVI, NDWI, MNDWI, NDBI)\n"
            "    ↓\n"
            "Rule-Based Classification (6 classes)\n"
            "    ↓\n"
            "Classification Rasters (land_cover_2020.tif, land_cover_2026.tif)\n"
            "    ↓\n"
            "Pixel-wise Change Detection\n"
            "    ↓\n"
            "Zone Stratification (3 spatial zones)\n"
            "    ↓\n"
            "Candidate Polygon Extraction (buffer_change_polygons.geojson)\n"
            "    ↓\n"
            "Alert Database (alert_database.db - SQLite)\n"
            "    ↓\n"
            "FastAPI Backend (REST endpoints)\n"
            "    ↓\n"
            "React Frontend (user interface)"
        )
        
        self.doc.add_page_break()
        
    def add_section_4(self):
        """Section 4: Classification and Change Detection."""
        self.doc.add_heading("4. Land Cover Classification and Change Detection", level=1)
        
        self.doc.add_heading("4.1 Six Land Cover Classes", level=2)
        
        table = self.doc.add_table(rows=7, cols=3)
        table.style = 'Light Grid Accent 1'
        
        classes_data = [
            ("Class", "ID", "Description"),
            ("Water", "0", "Open water surfaces with low NIR, high blue reflectance"),
            ("Wetland", "1", "Aquatic vegetation, marsh areas with moderate NDVI and NDWI"),
            ("Built-up", "2", "Urban areas, concrete, asphalt with high NDBI"),
            ("Forest", "3", "Dense vegetation with high NDVI, low NDBI"),
            ("Cropland", "4", "Agricultural fields with moderate NDVI"),
            ("Barren", "5", "Bare soil, exposed rock with low NDVI")
        ]
        
        for row_idx, row_data in enumerate(classes_data):
            for col_idx, cell_text in enumerate(row_data):
                table.rows[row_idx].cells[col_idx].text = cell_text
                if row_idx == 0:
                    table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_heading("4.2 Spectral Indices Used", level=2)
        
        table = self.doc.add_table(rows=5, cols=3)
        table.style = 'Light Grid Accent 1'
        
        indices_data = [
            ("Index", "Formula", "Purpose"),
            ("NDVI", "(NIR - Red) / (NIR + Red)", "Vegetation health and density"),
            ("NDWI", "(Green - NIR) / (Green + NIR)", "Water content and moisture"),
            ("MNDWI", "(Green - SWIR1) / (Green + SWIR1)", "Water body detection (modified)"),
            ("NDBI", "(SWIR1 - NIR) / (SWIR1 + NIR)", "Built-up area identification")
        ]
        
        for row_idx, row_data in enumerate(indices_data):
            for col_idx, cell_text in enumerate(row_data):
                table.rows[row_idx].cells[col_idx].text = cell_text
                if row_idx == 0:
                    table.rows[row_idx].cells[col_idx].paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_heading("4.3 Rule-Based Classification Methodology", level=2)
        self.doc.add_paragraph(
            "**IMPORTANT:** The classification is RULE-BASED, not machine learning. It uses "
            "threshold-based decision rules applied to spectral index values. This approach:"
        )
        for item in [
            "Does not require training data or labeled samples",
            "Applies fixed threshold values consistently across all pixels",
            "May not generalize well to different geographic regions or conditions",
            "Has NOT been validated against ground truth field data",
            "Classification accuracy is unknown and should be assumed provisional"
        ]:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_heading("4.4 Temporal Change Detection", level=2)
        self.doc.add_paragraph(
            "Change detection compares pixel-level classifications between 2020 and 2026:\n\n"
            "1. Each pixel in 2020 classification has a class (0-5)\n"
            "2. Each pixel in 2026 classification has a class (0-5)\n"
            "3. If class(2020) ≠ class(2026), a transition occurred\n"
            "4. Specific transitions of interest:\n"
            "   • Water → Built-up (possible encroachment)\n"
            "   • Wetland → Built-up (wetland loss)\n"
            "   • Forest → Built-up (deforestation)\n"
            "5. Changed pixels are grouped into contiguous polygons\n"
            "6. Polygons below minimum area threshold (0.01 ha) are filtered"
        )
        
        self.doc.add_heading("4.5 Three-Zone Monitoring Framework", level=2)
        self.doc.add_paragraph("**Zone 1: Lake Interior**")
        self.doc.add_paragraph(
            "Pixels inside the OSM boundary. Monitors changes within the lake itself "
            "(water vs. wetland vs. exposed surfaces)."
        )
        
        self.doc.add_paragraph("\n**Zone 2: Surrounding Land**")
        self.doc.add_paragraph(
            "Analysis area around the lake (excluding lake interior and 100m buffer). "
            "Tracks broader land use patterns in the watershed."
        )
        
        self.doc.add_paragraph("\n**Zone 3: Buffer (100m outside lake)**")
        self.doc.add_paragraph(
            "Critical surveillance zone for encroachment detection. Changes to built-up class "
            "in this zone are flagged as high-priority candidates requiring field investigation."
        )
        
        self.doc.add_heading("4.6 Change Candidate Extraction", level=2)
        self.doc.add_paragraph(
            "**Candidate Generation Process:**\n\n"
            "1. Identify all pixels in Zone 3 that transitioned to Built-up (class 2)\n"
            "2. Group adjacent changed pixels into polygons using connected components\n"
            "3. Calculate area in hectares for each polygon\n"
            "4. Filter out polygons smaller than 0.01 hectares (100 m²)\n"
            "5. Extract polygon geometry as GeoJSON features\n"
            "6. Store in buffer_change_polygons.geojson\n"
            "7. Create alert database records for investigation tracking\n"
        )
        
        if self.analysis_data:
            self.doc.add_paragraph(f"\n**Results for Bellandur Lake Pilot:**")
            zone3 = self.analysis_data.get('zone3_buffer', {})
            changes = zone3.get('changes_to_buildup', {})
            
            self.doc.add_paragraph(
                f"• Total change candidates: {changes.get('polygon_count', 'N/A')}\n"
                f"• Total area: {changes.get('total_area_ha', 'N/A')} hectares\n"
                f"• Transitions detected:\n"
            )
            
            for trans_key, trans_data in changes.get('transitions', {}).items():
                self.doc.add_paragraph(
                    f"  - {trans_data.get('from_class', 'Unknown')} → "
                    f"{trans_data.get('to_class', 'Unknown')}: "
                    f"{trans_data.get('area_ha', 0)} ha ({trans_data.get('pixels', 0)} pixels)",
                    style='List Bullet'
                )
                
        self.doc.add_page_break()
        
    def add_section_5(self):
        """Section 5: Software Architecture."""
        self.doc.add_heading("5. Software Architecture and Components", level=1)
        
        self.doc.add_heading("5.1 System Architecture Overview", level=2)
        self.doc.add_paragraph(
            "TerraMind follows a three-tier architecture:\n\n"
            "**Tier 1: Processing Layer (Python)**\n"
            "• Raster processing with rasterio, GDAL\n"
            "• Vector operations with geopandas, shapely\n"
            "• Spectral index calculations with NumPy\n"
            "• Output generation (GeoJSON, CSV, PNG)\n\n"
            "**Tier 2: Backend API Layer (FastAPI)**\n"
            "• RESTful API endpoints\n"
            "• SQLite database for alert management\n"
            "• Automatic CRS reprojection (EPSG:32643 → WGS84)\n"
            "• CORS support for frontend integration\n\n"
            "**Tier 3: Frontend Layer (React + Vite)**\n"
            "• Interactive web application\n"
            "• Leaflet mapping with satellite basemap\n"
            "• Component-based UI (Overview, ChangeExplorer, Alerts, Analytics, Reports)\n"
            "• Tailwind CSS dark monitoring theme"
        )
        
        self.doc.add_heading("5.2 Backend: FastAPI Implementation", level=2)
        self.doc.add_paragraph("**File:** `land_cover_api.py`\n\n**Key Endpoints:**")
        
        endpoints = [
            ("GET /", "API health check and documentation"),
            ("GET /data/geojson", "Serve GeoJSON data (boundary, candidates, zones)"),
            ("GET /data/stats", "Serve three_zone_analysis.json"),
            ("GET /monitoring/summary", "Zone statistics for Analytics page"),
            ("GET /alerts", "List all alerts with optional status filter"),
            ("POST /alerts", "Create new alert record"),
            ("PUT /alerts/{alert_id}", "Update alert status or notes"),
            ("DELETE /alerts/{alert_id}", "Delete alert record"),
            ("GET /api/health", "Backend service health status")
        ]
        
        for endpoint, desc in endpoints:
            self.doc.add_paragraph(f"• {endpoint}: {desc}", style='List Bullet')
            
        self.doc.add_paragraph(
            "\n**Database:** SQLite (alert_database.db)\n"
            "**Schema:** alerts table with columns:\n"
            "• id (UUID primary key)\n"
            "• location_name (text)\n"
            "• geometry (GeoJSON text)\n"
            "• area_hectares (real)\n"
            "• date_detected (text ISO 8601)\n"
            "• observation_dates (JSON text)\n"
            "• status (text: pending/under_investigation/verified/dismissed)\n"
            "• notes (text)\n"
            "• created_at, updated_at (timestamps)\n"
            "• crs (text, e.g. 'EPSG:32643')"
        )
        
        self.doc.add_heading("5.3 Frontend: React Architecture", level=2)
        self.doc.add_paragraph("**Framework:** React 18 with Vite build system\n\n**Main Components:**")
        
        components = [
            ("Overview.jsx", "Dashboard with statistics, map preview, recent alerts"),
            ("ChangeExplorer.jsx", "Interactive map for candidate investigation, satellite basemap"),
            ("Alerts.jsx", "Alert list, details panel, status management, notes"),
            ("Analytics.jsx", "Zone statistics, visualizations (5 PNGs from outputs/)"),
            ("Reports.jsx", "Data exports (GeoJSON, CSV, text reports)")
        ]
        
        for comp, desc in components:
            self.doc.add_paragraph(f"• {comp}: {desc}", style='List Bullet')
            
        self.doc.add_paragraph(
            "\n**Mapping Library:** React-Leaflet\n"
            "**Basemap:** Esri World Imagery (satellite)\n"
            "**Styling:** Tailwind CSS with custom dark theme\n"
            "**API Integration:** Axios for HTTP requests"
        )
        
        self.doc.add_heading("5.4 Communication Flow", level=2)
        self.doc.add_paragraph(
            "1. User accesses React frontend (http://localhost:5173)\n"
            "2. Frontend sends API requests to FastAPI backend (http://localhost:8000)\n"
            "3. Backend queries SQLite database or reads output files\n"
            "4. Backend reprojects geometries from EPSG:32643 to WGS84 for Leaflet\n"
            "5. Backend returns JSON response to frontend\n"
            "6. Frontend renders map layers, charts, and UI components\n"
            "7. User interactions trigger API calls (create/update/delete alerts)\n"
            "8. Changes persisted to SQLite database"
        )
        
        self.doc.add_page_break()
        
    def add_section_6(self):
        """Section 6: Repository Structure."""
        self.doc.add_heading("6. Repository Structure and File Organization", level=1)
        
        self.doc.add_paragraph(
            "The repository is organized into distinct directories for data, processing scripts, "
            "outputs, frontend code, and documentation."
        )
        
        self.doc.add_heading("6.1 Top-Level Directory Structure", level=2)
        
        structure = [
            ("data/", "Input datasets"),
            ("  raw/sentinel2/", "Sentinel-2 imagery by date"),
            ("  boundaries/", "Lake boundary GeoJSON files"),
            ("outputs/", "Generated analysis products"),
            ("  bellandur_monitoring/", "Main outputs for pilot study"),
            ("  comparison/", "Temporal comparison visualizations"),
            ("frontend/", "React web application"),
            ("  src/", "Source code"),
            ("  public/", "Static assets"),
            ("docs/", "Generated documentation"),
            ("tests/", "Test scripts"),
            (".venv/", "Python virtual environment"),
            ("land_cover_api.py", "FastAPI backend server"),
            ("alert_database.py", "Database operations"),
            ("three_zone_monitoring.py", "Zone analysis script"),
            ("requirements.txt", "Python dependencies")
        ]
        
        for item, desc in structure:
            spaces = " " * (item.count("  ") * 2)
            self.doc.add_paragraph(f"{spaces}• {item.strip()}: {desc}", style='List Bullet')
            
        self.doc.add_heading("6.2 Key Output Files", level=2)
        self.doc.add_paragraph("**Location:** `outputs/bellandur_monitoring/`\n")
        
        outputs = [
            ("three_zone_analysis.json", "Complete zone statistics, transitions, metadata"),
            ("buffer_change_polygons.geojson", "9 change candidate polygons"),
            ("zone1_lake_interior_mask.tif", "Binary mask for lake interior pixels"),
            ("zone2_surrounding_mask.tif", "Binary mask for surrounding land"),
            ("zone3_buffer_outside_mask.tif", "Binary mask for 100m buffer"),
            ("visualizations/*.png", "5 statistical charts for Analytics page")
        ]
        
        for filename, desc in outputs:
            self.doc.add_paragraph(f"• {filename}: {desc}", style='List Bullet')
            
        self.doc.add_paragraph("\n**Location:** `outputs/comparison/`\n")
        
        comparison_outputs = [
            ("land_cover_change_map.png", "Side-by-side 2020 vs 2026 comparison"),
            ("land_cover_change_stats.csv", "Transition matrix statistics"),
            ("bellandur_comparison.png", "Lake-focused comparison view")
        ]
        
        for filename, desc in comparison_outputs:
            self.doc.add_paragraph(f"• {filename}: {desc}", style='List Bullet')
            
        self.doc.add_heading("6.3 Database Files", level=2)
        self.doc.add_paragraph(
            "**File:** `alert_database.db` (SQLite)\n"
            "**Location:** Repository root\n"
            "**Current Status:** Contains 8 alert records (5 real, 3 test)\n"
            "**Schema:** Single table 'alerts' with investigation tracking fields"
        )
        
        self.doc.add_heading("6.4 Classification Rasters", level=2)
        self.doc.add_paragraph(
            "**Files:**\n"
            "• `outputs/bellandur_monitoring/land_cover_2020_improved.tif`\n"
            "• `outputs/bellandur_monitoring/land_cover_2026_improved.tif`\n\n"
            "**Format:** Single-band GeoTIFF with integer class values (0-5)\n"
            "**CRS:** EPSG:32643\n"
            "**Resolution:** 30 meters\n"
            "**NoData:** Pixels outside analysis area"
        )
        
        self.doc.add_page_break()
        
    def add_section_7(self):
        """Section 7: Application Features."""
        self.doc.add_heading("7. Application Features and User Interface", level=1)
        
        self.doc.add_heading("7.1 Overview Dashboard", level=2)
        self.doc.add_paragraph("**Purpose:** High-level system status and quick access to key information\n\n**Features:**")
        
        for feature in [
            "Total alert count with status breakdown",
            "Recent alerts list (most recent 5)",
            "Quick statistics cards",
            "Map preview showing study area",
            "Navigation links to detailed pages"
        ]:
            self.doc.add_paragraph(feature, style='List Bullet')
            
        self.doc.add_heading("7.2 Change Explorer (Interactive Map)", level=2)
        self.doc.add_paragraph("**Purpose:** Spatial investigation of change candidates\n\n**Features:**")
        
        for feature in [
            "Full-screen interactive map with Esri World Imagery satellite basemap",
            "Lake boundary overlay (cyan border, transparent fill)",
            "Change candidate polygons displayed as red markers",
            "Candidate selection: click to zoom and highlight",
            "Details panel showing location name, area, observation dates",
            "Map controls: zoom, pan, reset view",
            "CRS information displayed in legend"
        ]:
            self.doc.add_paragraph(feature, style='List Bullet')
            
        self.doc.add_paragraph(
            "\n**Implementation Status:**\n"
            "✅ Satellite basemap rendering\n"
            "✅ Candidate selection without map reset bug\n"
            "✅ Proper bounds validation\n"
            "⚠️ Classification raster overlay (data exists, UI pending)\n"
            "⚠️ Date selector for 2020/2026 toggle (data exists, UI pending)"
        )
        
        self.doc.add_heading("7.3 Alerts Management", level=2)
        self.doc.add_paragraph("**Purpose:** Track investigation workflow and status\n\n**Features:**")
        
        for feature in [
            "Alert list with filtering (all, pending, under investigation, verified, dismissed)",
            "Test record filtering (non-destructive, hides test data from UI)",
            "Details panel: location, geometry, area, dates, notes, status",
            "Status dropdown: pending → under_investigation → verified/dismissed",
            "Investigation notes: add/edit timestamped notes",
            "Create new alert (manual entry)",
            "Delete alert (with confirmation)"
        ]:
            self.doc.add_paragraph(feature, style='List Bullet')
            
        self.doc.add_paragraph(
            "\n**Database Integration:**\n"
            "• All changes persisted to alert_database.db\n"
            "• Real-time updates via API\n"
            "• Audit trail with created_at and updated_at timestamps"
        )
        
        self.doc.add_heading("7.4 Analytics and Visualizations", level=2)
        self.doc.add_paragraph("**Purpose:** Statistical analysis and zone-level insights\n\n**Features:**")
        
        for feature in [
            "Monitoring summary statistics from three_zone_analysis.json",
            "5 visualization charts (PNG) from outputs/bellandur_monitoring/visualizations/",
            "Zone 1 (Lake Interior) statistics",
            "Zone 2 (Surrounding Land) class distribution",
            "Zone 3 (Buffer) change detection results",
            "Limitations disclosure (seasonal mismatch, rule-based classification)"
        ]:
            self.doc.add_paragraph(feature, style='List Bullet')
            
        self.doc.add_heading("7.5 Reports and Exports", level=2)
        self.doc.add_paragraph("**Purpose:** Data export for external analysis and reporting\n\n**Available Exports:**")
        
        exports = [
            ("GeoJSON Exports", "Boundary, candidates, zone masks as GeoJSON files"),
            ("CSV Exports", "Change statistics, transition matrices"),
            ("Text Reports", "Analysis summary with statistics"),
            ("Visualization PNGs", "All generated charts (8 total)")
        ]
        
        for export_type, desc in exports:
            self.doc.add_paragraph(f"• {export_type}: {desc}", style='List Bullet')
            
        self.doc.add_page_break()
        
    def add_section_8(self):
        """Section 8: Alert Lifecycle and Workflows."""
        self.doc.add_heading("8. Alert Lifecycle and User Workflows", level=1)
        
        self.doc.add_heading("8.1 Alert Status States", level=2)
        
        table = self.doc.add_table(rows=5, cols=2)
        table.style = 'Light Grid Accent 1'
        
        states_data = [
            ("Status", "Description"),
            ("pending", "Initial state, requires analyst review"),
            ("under_investigation", "Assigned for field verification or detailed analysis"),
            ("verified", "Confirmed as actual change requiring action"),
            ("dismissed", "Determined to be false positive or non-actionable")
        ]
        
        for row_idx, (status, desc) in enumerate(states_data):
            table.rows[row_idx].cells[0].text = status
            table.rows[row_idx].cells[1].text = desc
            if row_idx == 0:
                for cell in table.rows[row_idx].cells:
                    cell.paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_heading("8.2 Typical Investigation Workflow", level=2)
        
        workflow_steps = [
            ("Review Candidates", "Open Change Explorer, view candidate locations on satellite map"),
            ("Prioritize by Area", "Focus on larger candidates first (higher impact potential)"),
            ("Examine Spatial Context", "Check proximity to lake boundary, surrounding land use"),
            ("Check Details", "Review observation dates, area measurement, transition type"),
            ("Update Status", "Move from 'pending' to 'under_investigation'"),
            ("Add Investigation Notes", "Document initial observations, questions, field visit plans"),
            ("Field Verification (Optional)", "Conduct site visit to validate satellite-detected changes"),
            ("Update Notes", "Add field visit findings, photographs, evidence"),
            ("Final Status", "Mark as 'verified' (confirmed change) or 'dismissed' (false positive)"),
            ("Generate Report", "Export data for formal documentation or decision-making")
        ]
        
        for step_num, (step_name, description) in enumerate(workflow_steps, 1):
            self.doc.add_paragraph(f"{step_num}. {step_name}: {description}", style='List Number')
            
        self.doc.add_heading("8.3 API Capabilities", level=2)
        self.doc.add_paragraph(
            "The FastAPI backend provides programmatic access for integration with other systems:\n"
        )
        
        api_uses = [
            "Automated alert creation from processing pipeline",
            "Bulk status updates",
            "Data export for external reporting tools",
            "Integration with field data collection apps",
            "GIS software connectivity (via GeoJSON endpoints)"
        ]
        
        for use_case in api_uses:
            self.doc.add_paragraph(use_case, style='List Bullet')
            
        self.doc.add_heading("8.4 Collaboration Features", level=2)
        self.doc.add_paragraph(
            "**Current Implementation:**\n"
            "• Single-user SQLite database (no concurrent access control)\n"
            "• Investigation notes with timestamps\n"
            "• Status transitions tracked via updated_at field\n\n"
            "**Future Enhancements Needed:**\n"
            "• Multi-user authentication and authorization\n"
            "• User assignment (who is investigating which alert)\n"
            "• Comment threads instead of single notes field\n"
            "• Activity log for audit trail\n"
            "• Email notifications for status changes"
        )
        
        self.doc.add_page_break()
        
    def add_section_9(self):
        """Section 9: Results and Outputs."""
        self.doc.add_heading("9. Results and Outputs", level=1)
        
        self.doc.add_heading("9.1 Bellandur Lake Pilot Results Summary", level=2)
        
        if self.analysis_data:
            metadata = self.analysis_data.get('metadata', {})
            
            self.doc.add_paragraph(
                f"**Analysis Date:** {metadata.get('analysis_date', 'N/A')}\n"
                f"**Boundary Source:** {metadata.get('boundary_source', 'N/A')}\n"
                f"**Lake Area:** {metadata.get('boundary_area_ha', 'N/A'):.2f} hectares\n"
                f"**Buffer Distance:** {metadata.get('buffer_distance_m', 'N/A')} meters\n"
                f"**Pixel Resolution:** {metadata.get('pixel_resolution_m', 'N/A')} meters\n"
                f"**CRS:** {metadata.get('crs', 'N/A')}\n"
            )
            
            dates = metadata.get('dates', {})
            self.doc.add_paragraph(
                f"\n**Observation Dates:**\n"
                f"• 2020: {dates.get('2020', 'N/A')}\n"
                f"• 2026: {dates.get('2026', 'N/A')}\n"
            )
            
            self.doc.add_paragraph("\n**Limitations:**")
            for limitation in metadata.get('limitations', []):
                self.doc.add_paragraph(limitation, style='List Bullet')
                
        self.doc.add_heading("9.2 Zone 1: Lake Interior Analysis", level=2)
        
        if self.analysis_data:
            zone1 = self.analysis_data.get('zone1_lake_interior', {})
            zone1_2020 = zone1.get('2020', {})
            zone1_2026 = zone1.get('2026', {})
            
            self.doc.add_paragraph(
                f"**Total Pixels:** {zone1_2020.get('total_pixels', 'N/A')}\n"
                f"**Total Area:** {zone1_2020.get('total_area_ha', 'N/A'):.2f} hectares\n"
            )
            
            self.doc.add_paragraph("\n**Key Finding:** The lake interior analysis uses a candidate-based "
                                  "classification system (not standard 6 classes) to identify potential water, "
                                  "wetland, and exposed surface areas within the lake boundary.")
            
        self.doc.add_heading("9.3 Zone 2: Surrounding Land Statistics", level=2)
        
        if self.analysis_data:
            zone2 = self.analysis_data.get('zone2_surrounding_land', {})
            zone2_2020 = zone2.get('2020', {})
            zone2_2026 = zone2.get('2026', {})
            
            self.doc.add_paragraph(
                f"**Total Area:** {zone2_2020.get('total_area_ha', 'N/A'):.2f} hectares\n"
            )
            
            self.doc.add_paragraph("\n**2020 Land Cover Distribution:**")
            for class_id, class_data in zone2_2020.get('classes', {}).items():
                self.doc.add_paragraph(
                    f"• {class_data['name']}: {class_data['area_ha']:.2f} ha "
                    f"({class_data['percentage']:.1f}%)",
                    style='List Bullet'
                )
                
            self.doc.add_paragraph("\n**2026 Land Cover Distribution:**")
            for class_id, class_data in zone2_2026.get('classes', {}).items():
                self.doc.add_paragraph(
                    f"• {class_data['name']}: {class_data['area_ha']:.2f} ha "
                    f"({class_data['percentage']:.1f}%)",
                    style='List Bullet'
                )
                
            self.doc.add_paragraph(
                "\n**Notable Changes:**\n"
                "• Water area increased from 957.78 ha to 1620.72 ha (likely seasonal effect)\n"
                "• Wetland area decreased from 1529.46 ha to 1034.91 ha\n"
                "• Built-up area decreased from 1156.14 ha to 843.03 ha (unexpected, requires investigation)\n"
                "• Barren land increased from 204.03 ha to 343.89 ha"
            )
            
        self.doc.add_heading("9.4 Zone 3: Buffer Change Detection Results", level=2)
        
        if self.analysis_data:
            zone3 = self.analysis_data.get('zone3_buffer', {})
            changes = zone3.get('changes_to_buildup', {})
            
            self.doc.add_paragraph(
                f"**Buffer Distance:** {zone3.get('distance_m', 'N/A')} meters outside lake boundary\n"
                f"**Total Buffer Area:** {zone3.get('total_area_ha', 'N/A'):.2f} hectares\n"
                f"**Change Candidates Detected:** {changes.get('polygon_count', 'N/A')}\n"
                f"**Total Changed Area:** {changes.get('total_area_ha', 'N/A')} hectares\n"
            )
            
            self.doc.add_paragraph("\n**Transitions to Built-up:**")
            for trans_key, trans_data in changes.get('transitions', {}).items():
                self.doc.add_paragraph(
                    f"• {trans_data['from_class']} → {trans_data['to_class']}: "
                    f"{trans_data['area_ha']} ha ({trans_data['pixels']} pixels)",
                    style='List Bullet'
                )
                
            self.doc.add_paragraph(
                f"\n**Note:** {changes.get('note', 'Candidates requiring field verification')}"
            )
            
        self.doc.add_heading("9.5 Available Visualizations", level=2)
        self.doc.add_paragraph("**Location:** `outputs/bellandur_monitoring/visualizations/`\n")
        
        visualizations = [
            "zone1_lake_interior_analysis.png - Lake interior category distribution",
            "zone2_land_cover_comparison.png - Surrounding land class comparison 2020 vs 2026",
            "zone3_buffer_transitions.png - Buffer zone transition breakdown",
            "overall_monitoring_summary.png - System-wide statistics",
            "zone2_temporal_change.png - Temporal trends in surrounding land"
        ]
        
        for viz in visualizations:
            self.doc.add_paragraph(viz, style='List Bullet')
            
        self.doc.add_paragraph("\n**Location:** `outputs/comparison/`\n")
        
        comparison_viz = [
            "land_cover_change_map.png - Side-by-side 2020 vs 2026 visual comparison",
            "bellandur_comparison.png - Lake-focused comparison view",
            "land_cover_change_stats.csv - Numerical transition statistics"
        ]
        
        for viz in comparison_viz:
            self.doc.add_paragraph(viz, style='List Bullet')
            
        self.doc.add_page_break()
        
    def add_section_10(self):
        """Section 10: Setup and Usage."""
        self.doc.add_heading("10. Setup, Installation, and Usage Guide", level=1)
        
        self.doc.add_heading("10.1 System Requirements", level=2)
        self.doc.add_paragraph("**Software Dependencies:**")
        for req in [
            "Python 3.11 or later",
            "Node.js 18+ and npm (for frontend)",
            "Git (for repository cloning)",
            "Modern web browser (Chrome, Firefox, Edge)"
        ]:
            self.doc.add_paragraph(req, style='List Bullet')
            
        self.doc.add_paragraph("\n**Hardware Recommendations:**")
        for hw in [
            "8 GB RAM minimum (16 GB recommended for processing)",
            "10 GB free disk space (data + outputs + dependencies)",
            "Multi-core CPU (processing benefits from parallelization)"
        ]:
            self.doc.add_paragraph(hw, style='List Bullet')
            
        self.doc.add_heading("10.2 Installation Steps", level=2)
        
        self.doc.add_paragraph("**Step 1: Clone Repository**")
        self.doc.add_paragraph(
            "```\n"
            "git clone <repository-url>\n"
            "cd TerraMind-Sentinel2\n"
            "```"
        )
        
        self.doc.add_paragraph("\n**Step 2: Create Python Virtual Environment**")
        self.doc.add_paragraph(
            "```\n"
            "python -m venv .venv\n"
            ".venv\\Scripts\\activate  # Windows\n"
            "source .venv/bin/activate  # Linux/Mac\n"
            "```"
        )
        
        self.doc.add_paragraph("\n**Step 3: Install Python Dependencies**")
        self.doc.add_paragraph(
            "```\n"
            "pip install -r requirements.txt\n"
            "```"
        )
        
        self.doc.add_paragraph("\n**Step 4: Install Frontend Dependencies**")
        self.doc.add_paragraph(
            "```\n"
            "cd frontend\n"
            "npm install\n"
            "cd ..\n"
            "```"
        )
        
        self.doc.add_heading("10.3 Running the System", level=2)
        
        self.doc.add_paragraph("**Terminal 1: Start Backend API**")
        self.doc.add_paragraph(
            "```\n"
            ".venv\\Scripts\\activate\n"
            "python land_cover_api.py\n"
            "```\n"
            "Backend will run on http://localhost:8000"
        )
        
        self.doc.add_paragraph("\n**Terminal 2: Start Frontend Development Server**")
        self.doc.add_paragraph(
            "```\n"
            "cd frontend\n"
            "npm run dev\n"
            "```\n"
            "Frontend will run on http://localhost:5173"
        )
        
        self.doc.add_paragraph("\n**Access Application:** Open browser to http://localhost:5173")
        
        self.doc.add_heading("10.4 Processing Pipeline Execution", level=2)
        self.doc.add_paragraph(
            "To regenerate outputs from raw data (not required for using existing outputs):\n"
        )
        
        processing_steps = [
            "Ensure raw Sentinel-2 data exists in data/raw/sentinel2/",
            "Run classification: python segmentation_inference_improved.py",
            "Run zone analysis: python three_zone_monitoring.py",
            "Generate visualizations: python visualize_three_zones.py",
            "Generate comparisons: python generate_change_analysis.py"
        ]
        
        for step_num, step in enumerate(processing_steps, 1):
            self.doc.add_paragraph(f"{step_num}. {step}", style='List Number')
            
        self.doc.add_heading("10.5 Testing and Verification", level=2)
        self.doc.add_paragraph("**Run Test Suite:**")
        self.doc.add_paragraph(
            "```\n"
            "python -m pytest tests/\n"
            "```"
        )
        
        self.doc.add_paragraph("\n**Verify Outputs:**")
        self.doc.add_paragraph(
            "```\n"
            "python final_verification.py\n"
            "```"
        )
        
        self.doc.add_paragraph("\n**Check Database:**")
        self.doc.add_paragraph(
            "```\n"
            "python audit_database.py\n"
            "```"
        )
        
        self.doc.add_page_break()
        
    def add_section_11(self):
        """Section 11: Limitations and Future Work."""
        self.doc.add_heading("11. Testing, Limitations, and Future Work", level=1)
        
        self.doc.add_heading("11.1 Testing Status", level=2)
        
        table = self.doc.add_table(rows=6, cols=2)
        table.style = 'Light Grid Accent 1'
        
        testing_data = [
            ("Component", "Status"),
            ("API Endpoints", "✅ Tested with integration tests"),
            ("Alert Database CRUD", "✅ Unit tests passing"),
            ("Frontend Components", "⚠️ Manual testing only, no automated tests"),
            ("Classification Accuracy", "❌ Not validated against ground truth"),
            ("End-to-End Workflow", "✅ Verified with pilot data")
        ]
        
        for row_idx, (component, status) in enumerate(testing_data):
            table.rows[row_idx].cells[0].text = component
            table.rows[row_idx].cells[1].text = status
            if row_idx == 0:
                for cell in table.rows[row_idx].cells:
                    cell.paragraphs[0].runs[0].font.bold = True
                    
        self.doc.add_heading("11.2 Known Limitations", level=2)
        
        self.doc.add_paragraph("**Data and Classification:**")
        limitations_data = [
            "Seasonal mismatch between observations (April vs November) affects change interpretation",
            "Rule-based classification not validated against ground truth field data",
            "Classification accuracy unknown - should be assumed provisional",
            "30-meter resolution limits detection of small changes",
            "Single observation per year - no temporal trend analysis",
            "Data provenance not fully documented (imagery acquisition method unclear)"
        ]
        
        for limitation in limitations_data:
            self.doc.add_paragraph(limitation, style='List Bullet')
            
        self.doc.add_paragraph("\n**System Architecture:**")
        limitations_arch = [
            "SQLite database not suitable for multi-user concurrent access",
            "No authentication or authorization system",
            "Frontend has no automated test coverage",
            "Classification raster serving not fully implemented in UI",
            "No real-time satellite data acquisition"
        ]
        
        for limitation in limitations_arch:
            self.doc.add_paragraph(limitation, style='List Bullet')
            
        self.doc.add_paragraph("\n**Analysis Methodology:**")
        limitations_method = [
            "Change candidates are potential changes requiring verification, not confirmed encroachment",
            "Built-up class decrease in Zone 2 (counter-intuitive) requires investigation",
            "Lake interior uses different classification approach than surrounding areas",
            "No statistical significance testing for detected changes",
            "No consideration of classification uncertainty or error propagation"
        ]
        
        for limitation in limitations_method:
            self.doc.add_paragraph(limitation, style='List Bullet')
            
        self.doc.add_heading("11.3 Incomplete Features", level=2)
        
        incomplete = [
            "Classification raster display on map (data exists, UI overlay pending)",
            "Observation date selector for 2020/2026 toggle (backend ready, frontend pending)",
            "Zone mask visualization on map (masks exist, overlay pending)",
            "Per-candidate detailed measurements panel in ChangeExplorer",
            "User management and access control",
            "Automated alert notifications",
            "Batch processing for multiple study areas"
        ]
        
        for feature in incomplete:
            self.doc.add_paragraph(feature, style='List Bullet')
            
        self.doc.add_heading("11.4 Future Improvements", level=2)
        
        self.doc.add_paragraph("**Short-term (1-3 months):**")
        short_term = [
            "Complete classification raster overlay in ChangeExplorer",
            "Implement observation date selector UI",
            "Add zone mask toggle on map",
            "Frontend automated testing (Jest, React Testing Library)",
            "Acquire same-season observations (e.g., both April) for fair comparison"
        ]
        
        for item in short_term:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_paragraph("\n**Medium-term (3-6 months):**")
        medium_term = [
            "Ground truth validation campaign at Bellandur Lake",
            "Classification accuracy assessment (confusion matrix, kappa statistics)",
            "Machine learning classifier training with validated data",
            "Multi-user authentication and authorization",
            "PostgreSQL/PostGIS migration for production deployment",
            "Automated data acquisition pipeline from Sentinel Hub or similar"
        ]
        
        for item in medium_term:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_paragraph("\n**Long-term (6-12 months):**")
        long_term = [
            "Multi-site monitoring (expand beyond Bellandur to other lakes)",
            "Time-series analysis with multiple observations per year",
            "Automated alert generation and email notifications",
            "Mobile field data collection app integration",
            "Real-time change detection with new satellite acquisitions",
            "Public API for integration with government GIS systems"
        ]
        
        for item in long_term:
            self.doc.add_paragraph(item, style='List Bullet')
            
        self.doc.add_heading("11.5 Research Opportunities", level=2)
        
        research = [
            "Comparative analysis of rule-based vs ML classification for urban wetlands",
            "Optimal spectral index combinations for Indian urban ecosystems",
            "Integration of SAR data for all-weather monitoring",
            "Citizen science integration for ground truth validation",
            "Impact assessment: correlation between detected changes and water quality",
            "Predictive modeling: forecast future encroachment risk areas"
        ]
        
        for opportunity in research:
            self.doc.add_paragraph(opportunity, style='List Bullet')
            
        self.doc.add_page_break()
        
    def add_section_12(self):
        """Section 12: Glossary."""
        self.doc.add_heading("12. Glossary of Technical Terms", level=1)
        
        glossary = [
            ("API (Application Programming Interface)", "A set of rules and protocols that allows different software applications to communicate with each other."),
            ("CRS (Coordinate Reference System)", "A coordinate-based system for locating geographic entities. Examples: EPSG:4326 (WGS84 lat/lon), EPSG:32643 (UTM Zone 43N)."),
            ("EPSG Code", "A numeric code identifying a specific coordinate reference system in the EPSG Geodetic Parameter Dataset."),
            ("FastAPI", "A modern, high-performance Python web framework for building RESTful APIs."),
            ("GeoJSON", "A format for encoding geographic data structures using JSON (JavaScript Object Notation)."),
            ("GeoTIFF", "A georeferenced TIFF image file format that includes spatial metadata for GIS applications."),
            ("Leaflet", "An open-source JavaScript library for interactive maps in web applications."),
            ("MNDWI (Modified Normalized Difference Water Index)", "Spectral index for water body detection: (Green - SWIR1) / (Green + SWIR1)"),
            ("NDBI (Normalized Difference Built-up Index)", "Spectral index for urban area detection: (SWIR1 - NIR) / (SWIR1 + NIR)"),
            ("NDVI (Normalized Difference Vegetation Index)", "Spectral index for vegetation health: (NIR - Red) / (NIR + Red)"),
            ("NDWI (Normalized Difference Water Index)", "Spectral index for water content: (Green - NIR) / (Green + NIR)"),
            ("NIR (Near Infrared)", "Electromagnetic radiation with wavelengths between 750-1400 nm, strongly reflected by healthy vegetation."),
            ("OSM (OpenStreetMap)", "Collaborative open-source geographic database maintained by volunteer contributors."),
            ("React", "A JavaScript library for building component-based user interfaces, developed by Meta/Facebook."),
            ("REST (Representational State Transfer)", "An architectural style for web services using HTTP methods (GET, POST, PUT, DELETE)."),
            ("Sentinel-2", "European Space Agency satellite constellation providing free multispectral imagery every 5 days."),
            ("SWIR (Shortwave Infrared)", "Electromagnetic radiation with wavelengths between 1400-3000 nm, sensitive to moisture content."),
            ("SQLite", "A lightweight, file-based relational database that doesn't require a separate server process."),
            ("TIFF (Tagged Image File Format)", "A flexible raster image format commonly used for geospatial data."),
            ("UTM (Universal Transverse Mercator)", "A map projection system dividing the Earth into 60 zones, each 6° of longitude wide."),
            ("Vite", "A fast build tool and development server for modern web applications."),
            ("WGS84 (World Geodetic System 1984)", "The standard coordinate system used by GPS and most web mapping applications.")
        ]
        
        for term, definition in glossary:
            p = self.doc.add_paragraph()
            p.add_run(f"{term}: ").bold = True
            p.add_run(definition)
            
        self.doc.add_page_break()
        
    def add_appendix(self):
        """Add appendix section."""
        self.doc.add_heading("Appendix A: Python Dependencies", level=1)
        
        self.doc.add_paragraph(
            "The following Python packages are required (from requirements.txt):"
        )
        
        dependencies = [
            "fastapi - Web framework for backend API",
            "uvicorn - ASGI server for running FastAPI",
            "rasterio - Raster data I/O and processing",
            "geopandas - Geospatial vector data operations",
            "shapely - Geometric operations and manipulation",
            "numpy - Numerical array processing",
            "pandas - Data analysis and manipulation",
            "matplotlib - Visualization and chart generation",
            "python-docx - Word document generation",
            "requests - HTTP library for API calls"
        ]
        
        for dep in dependencies:
            self.doc.add_paragraph(dep, style='List Bullet')
            
        self.doc.add_heading("Appendix B: Frontend Dependencies", level=1)
        
        self.doc.add_paragraph(
            "Key JavaScript packages (from frontend/package.json):"
        )
        
        frontend_deps = [
            "react - UI component library",
            "react-dom - React rendering for web",
            "react-leaflet - Leaflet integration for React",
            "leaflet - Interactive mapping library",
            "axios - HTTP client for API requests",
            "tailwindcss - Utility-first CSS framework",
            "vite - Build tool and dev server"
        ]
        
        for dep in frontend_deps:
            self.doc.add_paragraph(dep, style='List Bullet')
            
    def generate_document(self):
        """Generate complete master documentation with all 12 sections."""
        print("=" * 70)
        print("TerraMind COMPLETE Master Project Documentation Generator")
        print("=" * 70)
        print()
        
        sections = [
            ("Title Page", self.add_title_page),
            ("Table of Contents", self.add_toc),
            ("Section 1: Project Overview", self.add_section_1),
            ("Section 2: Study Area and Data", self.add_section_2),
            ("Section 3: Processing Pipeline", self.add_section_3),
            ("Section 4: Classification and Change Detection", self.add_section_4),
            ("Section 5: Software Architecture", self.add_section_5),
            ("Section 6: Repository Structure", self.add_section_6),
            ("Section 7: Application Features", self.add_section_7),
            ("Section 8: Alert Lifecycle and Workflows", self.add_section_8),
            ("Section 9: Results and Outputs", self.add_section_9),
            ("Section 10: Setup and Usage", self.add_section_10),
            ("Section 11: Testing and Limitations", self.add_section_11),
            ("Section 12: Glossary", self.add_section_12),
            ("Appendix", self.add_appendix)
        ]
        
        for section_name, section_func in sections:
            print(f"Creating {section_name}...")
            section_func()
            
        # Save
        output_path = DOCS_DIR / "TerraMind_Master_Project_Documentation.docx"
        self.doc.save(str(output_path))
        
        print(f"\nDocument saved: {output_path}")
        print(f"File size: {output_path.stat().st_size:,} bytes")
        
        # Verify file exists and is readable
        if output_path.exists():
            print("✓ File exists and is accessible")
            try:
                # Try to open it to verify it's valid
                test_doc = Document(str(output_path))
                print(f"✓ Document is valid (contains {len(test_doc.paragraphs)} paragraphs)")
                print(f"✓ Document contains {len(test_doc.sections)} sections")
                return output_path
            except Exception as e:
                print(f"✗ Error opening document: {e}")
                return None
        else:
            print("✗ File was not created")
            return None

def main():
    """Main execution."""
    generator = TerraMindCompleteMasterDoc()
    output_file = generator.generate_document()
    
    if output_file:
        print("\n" + "=" * 70)
        print("SUCCESS: Complete master documentation generated")
        print("=" * 70)
        print(f"\nLocation: {output_file}")
        print("\nDocument contains ALL 12 required sections:")
        print("1. Project Overview and Objectives")
        print("2. Study Area and Satellite Data")
        print("3. End-to-End Processing Pipeline")
        print("4. Land Cover Classification and Change Detection")
        print("5. Software Architecture and Components")
        print("6. Repository Structure and File Organization")
        print("7. Application Features and User Interface")
        print("8. Alert Lifecycle and User Workflows")
        print("9. Results and Outputs")
        print("10. Setup, Installation, and Usage Guide")
        print("11. Testing, Limitations, and Future Work")
        print("12. Glossary of Technical Terms")
        print("\nTo complete the Table of Contents in Microsoft Word:")
        print("1. Open the document")
        print("2. Click in the Table of Contents section")
        print("3. References → Table of Contents → Automatic Table 1")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("ERROR: Failed to generate documentation")
        print("=" * 70)
        sys.exit(1)

if __name__ == "__main__":
    main()
