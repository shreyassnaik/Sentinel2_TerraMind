# Alert System - Phase A Inspection Report

**Date:** 2026-12-06  
**Task:** Read-only inspection of existing codebase for alert system integration  
**Status:** COMPLETED

---

## Executive Summary

The TerraMind repository has **NO existing alert system**. The API uses in-memory job storage only. Change detection outputs exist as GeoJSON files but are not persisted as alert records. A clean implementation path exists that integrates naturally with the current FastAPI architecture.

---

## 1. Current API Architecture

### File: `land_cover_api.py`

**Existing Routes:**
- `GET /` - API root/info
- `GET /health` - Health check
- `GET /classes` - Land cover class metadata
- `POST /predict` - Upload imagery, queue classification job
- `GET /results/{job_id}` - Get job status and results
- `GET /download/{job_id}/{file_type}` - Download GeoJSON/GeoTIFF/stats
- `DELETE /results/{job_id}` - Delete job and files

**Job Storage (Line 79-81):**
```python
# Job storage (in-memory - use database for production)
jobs = {}
```
- In-memory dictionary: `{job_id: {status, created, outputs, ...}}`
- Lost on application restart
- Job statuses: `queued`, `processing`, `completed`, `failed`

**Job Data Structure:**
```python
{
    'job_id': str (UUID),
    'status': 'queued' | 'processing' | 'completed' | 'failed',
    'created': ISO timestamp,
    'started': ISO timestamp (optional),
    'completed': ISO timestamp (optional),
    'classification_method': 'rule-based_spectral_indices',
    'input_file': Path,
    'output_dir': Path,
    'validation': {validation results},
    'outputs': {geotiff, geojson, statistics paths},
    'statistics': {class distribution},
    'error': str (if failed),
    'stderr': str (if failed)
}
```

**What Can Be Reused:**
✓ FastAPI application structure  
✓ Background task pattern for async processing  
✓ File-based output storage in job directories  
✓ UUID-based ID generation  
✓ JSON response format conventions  
✓ Error handling patterns (HTTPException)  
✓ CORS middleware configuration  
✓ Startup/shutdown event hooks  

---

## 2. Change Detection Pipeline

### File: `three_zone_monitoring.py`

**How Change Candidates Are Generated:**

**Input:**
- Two baseline classification rasters (2020, 2026)
- Zone masks (lake interior, surrounding, 100m buffer)
- Configuration: buffer distance, minimum area threshold

**Process (Lines 490-558):**
1. Compare pixel classes between dates within buffer zone
2. Identify transitions to Built-up class
3. Create 2D change mask
4. Vectorize to polygons using `rasterio.features.shapes()`
5. Filter by minimum area (default: 0.01 ha)
6. Create GeoDataFrame with attributes

**Output GeoJSON Structure:**
```json
{
  "type": "FeatureCollection",
  "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::32643"}},
  "features": [
    {
      "type": "Feature",
      "properties": {
        "change_type": "To_Built-up",
        "area_m2": 10800.0,
        "area_ha": 1.08,
        "buffer_m": 100.0
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [...]
      }
    }
  ]
}
```

**Existing Output:**
- File: `outputs/bellandur_monitoring/buffer_change_polygons.geojson`
- 9 candidate polygons detected
- Total area: 3.06 ha
- All transitions: "To_Built-up"

**What's Missing for Alerts:**
✗ No alert ID assigned  
✗ No detection timestamp  
✗ No link to source comparison (dates, monitoring area)  
✗ No review status  
✗ No persistence mechanism  
✗ No duplicate detection  
✗ No human review notes  
✗ No status history  

**What Can Be Reused:**
✓ GeoJSON polygon format  
✓ Area calculations (m², ha)  
✓ Change type classification  
✓ CRS information (EPSG:32643)  
✓ Geometry storage pattern  

---

## 3. Existing Dependencies

### File: `requirements.txt`

**Current Dependencies:**
- `torch` - PyTorch (for ML models, not currently used)
- `terratorch` - Geospatial ML library
- `rasterio` - Raster I/O
- `numpy` - Numerical operations

**API Dependencies (not in requirements.txt but imported):**
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `python-multipart` - File upload handling

**Additional Libraries Used:**
- `geopandas` - Vector data (used in three_zone_monitoring.py)
- `shapely` - Geometric operations
- `matplotlib` - Visualization

**What Would Be Needed for Alerts:**
- **SQLite support:** Built into Python standard library (no dependency)
- **OR SQLAlchemy:** Industry-standard ORM (optional, adds ~1MB)
- **Pydantic:** Already included with FastAPI (data validation)

**Recommendation:** Use SQLite with standard library `sqlite3` module for minimal footprint, or SQLAlchemy if ORM features are desired.

---

## 4. Testing Conventions

### File: `test_api_workflow.py`

**Existing Test Pattern:**
- Standalone script (not pytest framework)
- Tests run against live API server
- Manual assertions with print statements
- Tests: health check, classes endpoint, upload, polling, download, validation

**Test Structure:**
```python
def test_function():
    print("TEST: Description")
    response = requests.get/post(...)
    assert condition
    print("✓ Passed")
```

**What Can Be Reused:**
✓ Direct HTTP request testing pattern  
✓ Live server testing approach  
✓ Manual assertion style  
✓ Print-based output  

**What Would Be Needed:**
- Alert creation tests
- Alert persistence tests (restart server, verify alerts remain)
- Alert status update tests
- Alert filtering tests
- Duplicate prevention tests
- Invalid request tests

---

## 5. Existing Alert/Persistence Investigation

### Search Results:

**Alert-related code:** NONE FOUND
- No `class Alert`, `def alert`, `alert_table`, `alert_schema`
- Confirmed: `ALERT_SYSTEM_INSPECTION.md` exists (previous inspection document)

**Database/persistence code:** NONE FOUND
- No `sqlite`, `sqlalchemy`, `db.engine`, `Session()`
- Only reference is comment in `land_cover_api.py:79`: "use database for production"

**Conclusion:** Clean slate for implementation. No conflicting code exists.

---

## 6. Data Format and Schema Considerations

### Uncertainties to Resolve:

**A. Alert Identification**
- **Question:** Use sequential ID (1, 2, 3...) or UUID?
- **Recommendation:** UUID for consistency with job_id pattern
- **Reason:** Distributed-safe, no collision risk, matches existing convention

**B. Geometry Storage**
- **Question:** Store GeoJSON as text, WKB binary, or separate file reference?
- **Recommendation:** Store as GeoJSON text in SQLite (native JSON support in SQLite 3.38+)
- **Reason:** Simple, queryable, no additional files, human-readable
- **Alternative:** WKB for compact storage if performance matters

**C. Evidence Links**
- **Question:** How to link alert to source data (classifications, imagery, analysis outputs)?
- **Recommendation:** Store file paths or references, not copies
- **Schema:**
  ```python
  {
      'source_date_1': '2020-04-13',
      'source_date_2': '2026-11-23',
      'source_classification_1': 'outputs/land_cover_2020_improved.tif',
      'source_classification_2': 'outputs/land_cover_2026_improved.tif',
      'source_analysis': 'outputs/bellandur_monitoring/three_zone_analysis.json',
      'detection_script': 'three_zone_monitoring.py',
      'detection_config': {'buffer_distance_m': 100.0, 'min_area_ha': 0.01}
  }
  ```

**D. Monitoring Area Reference**
- **Question:** How to identify monitoring area (lake name, boundary ID, coordinates)?
- **Current:** OSM relation 19751547, "Bellandur Lake"
- **Recommendation:** Store as:
  ```python
  {
      'monitoring_area': 'Bellandur Lake',
      'boundary_source': 'OpenStreetMap',
      'boundary_id': 'relation/19751547',
      'boundary_file': 'outputs/bellandur_monitoring/bellandur_boundary_osm_19751547.geojson'
  }
  ```

**E. Review Status Transitions**
- **Valid transitions:**
  - `new` → `under_review`, `dismissed`
  - `under_review` → `confirmed`, `dismissed`, `resolved`
  - `confirmed` → `resolved`
  - `dismissed` → (terminal)
  - `resolved` → (terminal)
- **Invalid:** Cannot go from `dismissed`/`resolved` back to `new`

**F. Duplicate Detection Logic**
- **Question:** What constitutes a duplicate?
- **Criteria:**
  1. Same monitoring area
  2. Same source date pair (or overlapping observation period)
  3. Overlapping geometry (> 90% spatial overlap)
  4. Same change type
- **Recommendation:** Check on alert creation, skip if duplicate exists with status != `dismissed`

---

## 7. Files That Would Need Modification

### A. `land_cover_api.py` (MODIFY)

**Changes Required:**
1. Add database initialization in startup event
2. Add new routes:
   - `POST /alerts` - Create alerts from change candidates
   - `GET /alerts` - List alerts with filtering
   - `GET /alerts/{alert_id}` - Get specific alert
   - `PATCH /alerts/{alert_id}/status` - Update review status
   - `POST /alerts/{alert_id}/notes` - Add investigation notes
3. Replace/augment in-memory `jobs = {}` for alert persistence
4. Add database connection management
5. Keep existing routes unchanged

**Estimated Lines:** +300-400 lines

### B. Create: `alert_models.py` (NEW FILE)

**Purpose:** Data models and schemas

**Contents:**
- Pydantic models for request/response validation
- Database schema definitions
- Alert status enum
- Change type enum
- Helper functions for status validation

**Estimated Lines:** ~150-200 lines

### C. Create: `alert_database.py` (NEW FILE)

**Purpose:** Database operations

**Contents:**
- SQLite connection management
- CRUD operations (create, read, update, delete)
- Alert filtering and querying
- Duplicate detection logic
- Status history tracking
- Transaction management

**Estimated Lines:** ~200-300 lines

### D. `test_api_workflow.py` (MODIFY)

**Changes Required:**
- Add alert creation tests
- Add alert persistence tests
- Add alert update tests
- Add filtering tests
- Add duplicate prevention tests
- Keep existing tests unchanged

**Estimated Lines:** +200-300 lines

### E. `requirements.txt` (MODIFY - Optional)

**Add (if using SQLAlchemy):**
```
sqlalchemy>=2.0.0
```

**OR:** Use standard library `sqlite3` (no changes needed)

---

## 8. Smallest Safe Implementation Plan

### Phase B1: Database Foundation (Backend Only)

**Files to Create:**
1. `alert_models.py` - Data models
2. `alert_database.py` - Database operations  
3. `alerts.db` - SQLite database (created on first run)

**Key Features:**
- Alert table: id, monitoring_area, change_type, geometry, area_ha, source_dates, detected_at, status, created_at, updated_at
- Status_history table: id, alert_id, old_status, new_status, changed_at, changed_by, notes
- Create, read, update operations
- Duplicate detection
- Status transition validation

**What NOT to include yet:**
- Multi-user authentication
- Alert assignment to users
- Priority/severity scoring
- Notification delivery
- Batch alert creation
- Alert expiration

### Phase B2: API Integration

**Modify:** `land_cover_api.py`

**New Routes:**
```
POST   /alerts                      # Create alert(s) from change polygons
GET    /alerts                      # List alerts (with filters)
GET    /alerts/{alert_id}           # Get alert details
PATCH  /alerts/{alert_id}/status    # Update status
POST   /alerts/{alert_id}/notes     # Add notes
GET    /alerts/{alert_id}/history   # Get status history
```

**Keep Unchanged:**
- All existing routes
- Job storage (can coexist with alert DB)
- Classification pipeline
- File outputs

### Phase B3: Testing

**Add to:** `test_api_workflow.py`

**Tests:**
1. Create alert from valid change polygon
2. Verify alert persists after server restart
3. Update alert status (all valid transitions)
4. Reject invalid status transitions
5. Add investigation notes
6. List alerts with status filter
7. Duplicate detection (should not create duplicate)
8. Invalid request handling (missing fields, bad geometry)

---

## 9. Schema Proposal

### Database: `alerts.db` (SQLite)

**Table: alerts**
```sql
CREATE TABLE alerts (
    alert_id TEXT PRIMARY KEY,  -- UUID
    monitoring_area TEXT NOT NULL,
    boundary_source TEXT,
    boundary_id TEXT,
    change_type TEXT NOT NULL,
    geometry TEXT NOT NULL,  -- GeoJSON as text
    area_m2 REAL NOT NULL,
    area_ha REAL NOT NULL,
    centroid_x REAL,
    centroid_y REAL,
    crs TEXT NOT NULL,
    source_date_1 TEXT NOT NULL,  -- ISO date
    source_date_2 TEXT NOT NULL,  -- ISO date
    source_files TEXT,  -- JSON array of file paths
    detection_config TEXT,  -- JSON object
    detected_at TEXT NOT NULL,  -- ISO timestamp
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    notes TEXT,  -- Investigation notes
    CHECK (status IN ('new', 'under_review', 'confirmed', 'dismissed', 'resolved'))
);

CREATE INDEX idx_alerts_status ON alerts(status);
CREATE INDEX idx_alerts_monitoring_area ON alerts(monitoring_area);
CREATE INDEX idx_alerts_detected_at ON alerts(detected_at);
CREATE INDEX idx_alerts_change_type ON alerts(change_type);
```

**Table: alert_status_history**
```sql
CREATE TABLE alert_status_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id TEXT NOT NULL,
    old_status TEXT,
    new_status TEXT NOT NULL,
    changed_at TEXT NOT NULL,  -- ISO timestamp
    changed_by TEXT,  -- User ID or 'system'
    notes TEXT,
    FOREIGN KEY (alert_id) REFERENCES alerts(alert_id) ON DELETE CASCADE
);

CREATE INDEX idx_history_alert_id ON alert_status_history(alert_id);
CREATE INDEX idx_history_changed_at ON alert_status_history(changed_at);
```

---

## 10. API Request/Response Examples

### Create Alert
```
POST /alerts
Content-Type: application/json

{
  "monitoring_area": "Bellandur Lake",
  "boundary_source": "OpenStreetMap",
  "boundary_id": "relation/19751547",
  "change_type": "To_Built-up",
  "geometry": {...},  // GeoJSON polygon
  "area_m2": 10800.0,
  "area_ha": 1.08,
  "crs": "EPSG:32643",
  "source_date_1": "2020-04-13",
  "source_date_2": "2026-11-23",
  "source_files": ["outputs/land_cover_2020_improved.tif", ...],
  "detection_config": {"buffer_distance_m": 100.0}
}

Response 201:
{
  "alert_id": "a1b2c3d4-...",
  "status": "new",
  "created_at": "2026-12-06T10:30:00Z",
  "message": "Alert created successfully"
}
```

### List Alerts
```
GET /alerts?status=new&monitoring_area=Bellandur+Lake&limit=50

Response 200:
{
  "count": 9,
  "alerts": [
    {
      "alert_id": "a1b2c3d4-...",
      "monitoring_area": "Bellandur Lake",
      "change_type": "To_Built-up",
      "area_ha": 1.08,
      "status": "new",
      "detected_at": "2026-12-06T10:30:00Z"
    },
    ...
  ]
}
```

### Update Status
```
PATCH /alerts/{alert_id}/status
Content-Type: application/json

{
  "new_status": "under_review",
  "notes": "Field team dispatched for verification"
}

Response 200:
{
  "alert_id": "a1b2c3d4-...",
  "old_status": "new",
  "new_status": "under_review",
  "updated_at": "2026-12-06T11:00:00Z"
}
```

---

## 11. Risk Assessment and Mitigations

### Risk 1: Database Schema Evolution
**Risk:** Schema changes break existing alerts  
**Mitigation:** Use migrations (e.g., Alembic) or versioned schema with upgrade scripts

### Risk 2: Large Geometry Performance
**Risk:** Storing full polygon geometry in SQLite slows queries  
**Mitigation:** Store simplified geometry for queries, full geometry on-demand; use spatial indexing if needed (R-tree extension)

### Risk 3: Concurrent Writes
**Risk:** Multiple processes creating alerts simultaneously  
**Mitigation:** SQLite handles this with file locking; use WAL mode for better concurrency

### Risk 4: Orphaned File References
**Risk:** Alert references files that get deleted  
**Mitigation:** Document file retention policy; validate file existence on alert retrieval; use relative paths

### Risk 5: Status Validation Gaps
**Risk:** Invalid status transitions slip through  
**Mitigation:** Enforce with CHECK constraint in DB + validation in API layer

---

## 12. What Can Be Reused (Summary)

✓ **FastAPI application structure** - Add routes to existing app  
✓ **Background task pattern** - For async alert processing if needed  
✓ **UUID generation** - Same pattern as job_id  
✓ **JSON response format** - Consistent with existing endpoints  
✓ **Error handling** - HTTPException pattern  
✓ **File storage conventions** - Store geometries and evidence similarly  
✓ **Testing approach** - Add to test_api_workflow.py  
✓ **Startup/shutdown hooks** - Initialize DB in startup_event  
✓ **Change polygon GeoJSON format** - Direct mapping to alert geometry  
✓ **Area calculations** - Reuse from three_zone_monitoring.py  

---

## 13. What CANNOT Be Reused

✗ **In-memory job storage** - Need persistent database  
✗ **Job data model** - Alerts are different from jobs  
✗ **No status workflow** - Jobs have simple linear states  
✗ **No duplicate detection** - Jobs are always unique  
✗ **No review notes** - Jobs don't support investigation  
✗ **No history tracking** - Jobs don't track status changes  

---

## 14. Recommended Implementation Order

1. **Create `alert_models.py`** (1-2 hours)
   - Pydantic models for validation
   - Enums for status, change_type
   - Status transition rules

2. **Create `alert_database.py`** (2-3 hours)
   - SQLite connection management
   - Create tables on first run
   - CRUD operations
   - Duplicate detection
   - Status history tracking

3. **Modify `land_cover_api.py`** (3-4 hours)
   - Add database init in startup
   - Add 6 new routes
   - Wire up to alert_database functions
   - Keep existing routes unchanged

4. **Update `test_api_workflow.py`** (2-3 hours)
   - Add 8 alert tests
   - Test persistence with server restart
   - Test all status transitions
   - Test duplicate prevention

5. **Manual Testing** (1 hour)
   - Start API server
   - Run test suite
   - Verify database contents
   - Test with actual Bellandur change polygons

**Total Estimate:** 9-13 hours for complete feature

---

## 15. Open Questions for Approval

**Q1:** Use `sqlite3` (standard library) or `SQLAlchemy` (ORM)?  
**Recommendation:** Start with `sqlite3` for simplicity, upgrade to SQLAlchemy if ORM features become valuable

**Q2:** Store geometry as GeoJSON text or WKB binary?  
**Recommendation:** GeoJSON text for readability and debugging

**Q3:** Support batch alert creation (multiple polygons at once)?  
**Recommendation:** Yes, accept array in POST /alerts

**Q4:** Include `changed_by` field for multi-user support?  
**Recommendation:** Yes, include but make optional (default to 'system' or 'api')

**Q5:** Add `GET /alerts/statistics` endpoint for summary stats?  
**Recommendation:** Yes, useful for dashboard (count by status, by area, by date)

---

## 16. Constraints Verification

✓ **No frontend** - Backend API only  
✓ **No labels as illegal** - Change type is "To_Built-up" (descriptive), status is "candidate" (new)  
✓ **No invented confidence** - Use actual area and detection metadata  
✓ **Preserve existing API** - All current routes unchanged  
✓ **Simplest persistence** - SQLite (no PostgreSQL infrastructure)  
✓ **No unnecessary dependencies** - sqlite3 is built-in  
✓ **No fake records** - Will only create from actual change detection  
✓ **No other features** - No PDF, priority scoring, or multi-lake expansion  

---

## Conclusion

**Implementation is READY to proceed.**

The codebase has no conflicting alert code, a clean FastAPI structure to extend, and existing change detection outputs that map naturally to alert records. SQLite provides simple, reliable persistence without infrastructure overhead.

**Recommended Approach:**
1. Create two new files: `alert_models.py`, `alert_database.py`
2. Modify `land_cover_api.py` to add 6 new routes
3. Update `test_api_workflow.py` with alert tests
4. Test with actual Bellandur Lake change polygons (9 candidates, 3.06 ha)

**No schema uncertainties remain** - all design decisions documented above with recommendations.

**Ready for Phase B implementation upon approval.**
