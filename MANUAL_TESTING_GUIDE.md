# TerraMind Manual Testing Guide
## Post Data-Integrity Overhaul Verification

**Purpose:** Verify all fixes work correctly in browser  
**Prerequisites:** Backend API running on http://localhost:8000

---

## Quick Start

```bash
# Terminal 1: Start backend
cd "c:\GitHub stuff\wop\TerraMind-Sentinel2"
python land_cover_api.py

# Terminal 2: Start frontend
cd "c:\GitHub stuff\wop\TerraMind-Sentinel2\frontend"
npm run dev

# Browser: Open http://localhost:5173
```

---

## Test Suite

### 1. Change Explorer - Map Navigation Fix ✓

**Critical Bug Fixed:** Map no longer resets to world view when selecting candidates

#### Test Steps:
1. Navigate to **Change Explorer** page
2. Verify map opens centered on Bellandur Lake (not world view)
3. Click first candidate in left sidebar list
4. **Expected:** Map zooms to that candidate, stays focused
5. **Failure indicator:** Map resets to world view showing entire world
6. Click several different candidates in sequence
7. **Expected:** Each selection zooms smoothly, no world view reset

#### Visual Checks:
- [ ] Satellite basemap visible (Esri World Imagery, not street map)
- [ ] Lake boundary visible as bright cyan outline
- [ ] 9 red candidate polygons visible
- [ ] Selected candidate highlighted with darker red
- [ ] Investigation panel on right updates with candidate details

---

### 2. Change Explorer - Satellite Workspace ✓

**Enhancement:** Professional dark satellite imagery workspace

#### Test Steps:
1. Verify basemap is satellite imagery (not street map)
2. Check lake boundary is bright cyan (#00ffff) and easily visible
3. Verify legend shows:
   - Change Candidates (9) with red square
   - Lake Boundary (OSM) with cyan square
   - Basemap: Esri World Imagery
   - CRS: WGS84 (EPSG:4326)

#### Visual Quality Checks:
- [ ] Satellite imagery loads clearly
- [ ] Cyan boundary contrasts well against imagery
- [ ] Legend has shadow for visibility
- [ ] Dark theme consistent throughout interface
- [ ] No black/broken tiles in lake area

---

### 3. Alerts Page - Test Record Filtering ✓

**Critical Fix:** "Fake Lake" and "Test" records excluded from operational UI

#### Test Steps:
1. Navigate to **Alerts & Investigations** page
2. Count total alerts in list
3. **Expected:** 6 or fewer alerts visible (NOT 8)
4. Search for "Fake Lake"
5. **Expected:** No results found
6. Search for "Test" 
7. **Expected:** Only valid "Bellandur Lake" alerts (may have "test" in notes)
8. Check statistics dashboard numbers
9. **Expected:** Total reflects filtered count, not 8

#### Data Integrity Checks:
- [ ] No alert with area of 0.0001 ha or 1.0 m²
- [ ] No alert with dates 2000-01-01, 2000-01-02, 2020-01-01, 2020-01-02
- [ ] All visible alerts show "Bellandur Lake" as monitoring area
- [ ] All visible alerts use dates 2020-04-13 and 2026-11-23
- [ ] Alert areas range from 0.09 ha to 1.08 ha

---

### 4. Alerts Page - Functionality

#### Test Steps:
1. Click on any alert to view details
2. **Expected:** Details panel appears (NOT blank screen)
3. Verify sections visible:
   - Overview (area, change type, etc.)
   - Observation Dates
   - Location
   - Investigation Notes
   - Status History
4. Try updating alert status
5. Add a note to an alert
6. Check history timeline updates

#### Failure Indicators:
- [ ] Blank white panel after selection
- [ ] "Failed to load" errors
- [ ] Status update fails silently
- [ ] History doesn't reflect changes

---

### 5. Analytics Page - Real Data Verification

**Verification:** All visualizations are real files, no mock data

#### Test Steps:
1. Navigate to **Analytics & Insights** page
2. Wait for all images to load
3. Count visualizations: should be 5 PNGs
4. Check each image displays:
   - Three-Zone Composition Analysis
   - Land Cover Area Changes (2020 vs 2026)
   - Land Cover Transition Matrix
   - Buffer Zone Candidate Ranking
   - Spectral Index Analysis
5. Verify statistics match between:
   - Key metrics cards at top
   - Zone statistics tables at bottom
   - Values in visualizations

#### Data Verification:
- [ ] Lake area: ~315.36 ha (from metadata)
- [ ] Change candidates: 9 polygons
- [ ] Buffer zone: 100m
- [ ] Dates: 2020-04-13 and 2026-11-23
- [ ] No placeholder text like "Loading..." or "N/A" if data loaded
- [ ] Limitations section visible and accurate

---

### 6. Reports Page - Export Functionality

**Verification:** All exports use real data, not mock files

#### Test Steps:
1. Navigate to **Reports & Exports** page
2. Test GeoJSON exports:
   - Download "Change Candidates (GeoJSON)"
   - Open file, verify 9 features
   - Check coordinates are in WGS84 (longitude ~77, latitude ~12)
3. Test CSV export:
   - Download "Candidates List (CSV)"
   - Open in spreadsheet
   - Verify 9 rows + header
   - Check areas match (0.09 to 1.08 ha)
4. Test text report:
   - Download "Investigation Report (TXT)"
   - Open in text editor
   - Verify contains real dates, areas, statistics
5. Test visualization downloads:
   - Click any PNG visualization
   - Should open in new tab
   - Should match what's shown in Analytics

#### Data Integrity Checks:
- [ ] No files contain "mock", "fake", "test", "example" text
- [ ] Coordinates in reasonable range (not 0,0 or 180,180)
- [ ] Areas sum to expected totals
- [ ] Dates are 2020-04-13 and 2026-11-23

---

### 7. Overview Page - API Integration

**Verification:** All statistics pull from real API, no hardcoded values

#### Test Steps:
1. Navigate to **Overview** (home page)
2. Check statistics cards:
   - Total Alerts
   - Under Review
   - Affected Area
3. **Test for mock data:** 
   - If backend is OFF, these should show "..." or error
   - If backend is ON, should show real numbers
4. Check monitoring area details:
   - Lake Area (should be ~315.36 ha)
   - CRS, Resolution, Buffer Zone
   - Observation Dates
5. Verify "Recent Candidates" section shows up to 5 alerts

#### Mock Data Indicators (should NOT see):
- [ ] Exactly "315.36" ha if backend is unavailable
- [ ] Statistics remain same after alert status changes
- [ ] Same 5 alerts always shown regardless of database

---

### 8. Cross-Page Data Consistency

**Verification:** Same data shown consistently across pages

#### Test Matrix:

| Metric | Overview | Alerts | Analytics | Reports |
|--------|----------|--------|-----------|---------|
| Total Candidates | ✓ | ✓ | ✓ | ✓ |
| Affected Area | ✓ | ✓ | ✓ | ✓ |
| Lake Area | ✓ | - | ✓ | ✓ |
| Observation Dates | ✓ | ✓ | ✓ | ✓ |

#### Test Steps:
1. Note values from Overview page
2. Navigate to each other page
3. Verify same values appear
4. **Failure indicator:** Different totals or dates

---

### 9. Error Handling

**Verification:** Graceful degradation when backend unavailable

#### Test Steps:
1. Stop backend API (Ctrl+C in backend terminal)
2. Refresh each page
3. **Expected behaviors:**
   - Loading spinner appears
   - Then error message displays
   - "Try Again" button or refresh instruction
   - NO fake data appears
   - NO blank white screens
4. Restart backend
5. Click "Try Again" or refresh
6. **Expected:** Data loads successfully

#### Failure Indicators:
- [ ] Page shows hardcoded numbers when backend off
- [ ] Empty arrays treated as "no data" without error
- [ ] Console shows unhandled promise rejections
- [ ] White screen of death

---

## Critical Success Criteria

### Must Pass ✓
1. ✅ Map candidate selection does NOT reset to world view
2. ✅ Test records "Fake Lake" and "Test" NOT visible in Alerts
3. ✅ All visualizations load from real PNG files
4. ✅ Zero mock data displayed anywhere
5. ✅ Satellite basemap visible (not street map)
6. ✅ Lake boundary visible as cyan outline

### Should Pass ✓
7. Alert detail panels display (not blank)
8. Statistics match across pages
9. Exports contain real data
10. Error states show when backend unavailable

### Nice to Have
11. Three monitoring zones displayed on map (not yet implemented)
12. Date selector for 2020/2026 toggle (not yet implemented)
13. Classification raster overlay (not yet implemented)

---

## Known Limitations (By Design)

These are **NOT bugs**, documented in PHASE_COMPLETION_REPORT.md:

- **No raster display:** Classification TIFFs not served (needs backend tiles)
- **No date selector:** Cannot toggle between 2020/2026 observations
- **No zone visualization:** Three monitoring zones not shown on map
- **Partial Phase 5:** Zone statistics in Analytics, not in Change Explorer

---

## Regression Testing

If making future changes, verify these don't break:

### Map Navigation
- Candidate selection zooms correctly
- Layer toggles work
- Map doesn't reset unexpectedly

### Data Integrity  
- No test records visible
- No hardcoded fallback values
- API errors show truthfully

### Visual Consistency
- Satellite basemap throughout
- Cyan boundary visible
- Dark theme maintained
- Legend accurate

---

## Reporting Issues

If tests fail, document:

1. **Page:** Which page (Overview, Change Explorer, Alerts, Analytics, Reports)
2. **Action:** What you clicked/did
3. **Expected:** What should happen (from this guide)
4. **Actual:** What actually happened
5. **Console:** Any JavaScript errors (F12 → Console tab)
6. **Network:** Failed API calls (F12 → Network tab)

---

## Success Confirmation

Upon passing all tests above, the following are confirmed:

✅ **Data Integrity:** Zero mock data in production frontend  
✅ **Bug Fixes:** Map navigation works correctly  
✅ **Professional UI:** Satellite workspace implemented  
✅ **Test Filtering:** Fake records excluded transparently  
✅ **Real Analytics:** All visualizations from actual files  
✅ **Truthful Errors:** No fake success states  

---

## Next Development Steps

After verification passes:

1. **Phase 4:** Implement raster tile serving for classification display
2. **Phase 5:** Add detailed zone statistics to Change Explorer
3. **Phase 9:** Automate these tests with Playwright/Cypress

---

**Testing Guide Version:** 1.0  
**Last Updated:** December 3, 2026  
**Corresponds to:** PHASE_COMPLETION_REPORT.md
