# TerraMind-Sentinel2 Alert System Inspection Report

**Date:** 2026-12-06  
**Scope:** Existing alert generation, notification, and management capabilities

---

## Executive Summary

**NO ALERT SYSTEM CURRENTLY IMPLEMENTED**

The TerraMind-Sentinel2 repository contains **change detection** that produces candidate polygons, but has **no alert generation, notification delivery, or alert management system**.

---

## Detailed Findings

### 1. Alert Generation
**Status: NOT IMPLEMENTED**

**Evidence:**
- Searched all Python files for: `alert`, `notification`, `notify`, `email`, `sms`, `webhook`
- **Result:** Zero matches for alert-related code
- Only match was documentation text in `discover_reference_data.py` line 54: "Download link provided via email" (describing external BHUVAN service, not our system)

**What exists instead:**
- `three_zone_monitoring.py` creates **change polygons** (GeoJSON)
- Change detection identifies transitions (e.g., Water → Built-up)
- Results saved to: `outputs/bellandur_monitoring/buffer_change_polygons.geojson`

**What is missing:**
- No structured alert record creation
- No alert metadata (severity, confidence, priority)
- No alert ID or timestamp tracking
- No alert categorization or tagging

---

### 2. Threshold-Based Detection
**Status: PARTIALLY IMPLEMENTED (thresholds exist for classification, NOT for alerts)**

**Evidence:**

**Spectral Classification Thresholds:**
- File: `three_zone_monitoring.py`, lines 346-350
- Thresholds defined for lake interior classification:
  - Open Water: `MNDWI > 0.3 AND NDVI < 0.2`
  - Wetland: `0.1 < MNDWI ≤ 0.3 AND 0.1 < NDVI < 0.5`
  - Vegetation-Associated Water: `MNDWI > 0.0 AND NDVI > 0.3`
  - Exposed Surface: `MNDWI < 0.0 AND NDVI < 0.2`

**Change Detection Thresholds:**
- File: `three_zone_monitoring.py`, line 37
- Minimum change area: `MIN_CHANGE_AREA_HA` (default: 0.01 ha)
- Used to filter small polygons (line 537)
- Purpose: Reduce noise, NOT trigger alerts

**What is missing:**
- No alert threshold configuration (e.g., "trigger alert if change > X ha")
- No severity levels (critical/warning/info)
- No rate-of-change thresholds
- No multi-condition alert rules (e.g., "encroachment AND near protected area")

---

### 3. Severity or Confidence Scoring
**Status: NOT IMPLEMENTED**

**Evidence:**
- Searched for: `severity`, `confidence`, `score`
- **Result:** Only found "low-confidence pixels" in comments (not implemented scoring)
- File: `segmentation_inference_improved.py`, line 8: "Added quality flags for low-confidence pixels" (comment only, no actual implementation found)

**What exists:**
- Change polygons have `area_ha` and `area_m2` attributes
- Classification outputs have pixel counts and percentages
- No confidence or quality scores attached

**What is missing:**
- No alert severity (Critical/High/Medium/Low)
- No detection confidence score (0-1 or percentage)
- No classification uncertainty metrics
- No spatial/temporal confidence assessment

---

### 4. Persistent Alert Storage
**Status: NOT IMPLEMENTED**

**Evidence:**
- File: `land_cover_api.py`, line 79-81:
  ```python
  # Job storage (in-memory - use database for production)
  jobs = {}
  ```
- API uses in-memory dictionary for job tracking
- No database integration (searched for: `database`, `db`, `sqlite`, `postgres`)

**What exists:**
- Change polygons saved to GeoJSON files
- Analysis statistics saved to JSON files
- Job data stored in memory (lost on restart)

**What is missing:**
- No persistent alert database
- No alert history table
- No time-series tracking of repeated detections
- No alert deduplication
- No multi-user alert assignment

---

### 5. Notification Delivery
**Status: NOT IMPLEMENTED**

**Evidence:**
- Zero code for email, SMS, push notifications, or webhooks
- No integration with notification services (Twilio, SendGrid, SNS, etc.)
- No notification queue or delivery tracking

**What exists:**
- Files written to disk: GeoJSON, GeoTIFF, PNG, CSV, JSON
- User must manually check output directory

**What is missing:**
- Email notifications
- SMS/text alerts
- Push notifications (mobile apps)
- Webhook delivery (Slack, Teams, custom endpoints)
- Notification templates
- Delivery status tracking (sent/failed/bounced)
- User notification preferences

---

### 6. Alert Acknowledgement/Review/Resolution
**Status: NOT IMPLEMENTED**

**Evidence:**
- Searched for: `acknowledge`, `review`, `resolve`, `approve`
- Found only test status checks (PASS/FAIL) and job status polling
- File: `test_api_workflow.py`, line 148: `poll_job()` function polls job completion status, NOT alert status

**What exists:**
- API job status: `queued`, `processing`, `completed`, `failed`
- File: `land_cover_api.py`, function `get_results()` returns job status

**What is missing:**
- Alert workflow states (new/acknowledged/investigating/resolved/false-positive)
- User assignment to alerts
- Review notes or comments
- Resolution tracking
- Alert disposition (confirmed/dismissed)
- Escalation rules

---

### 7. API Alert Endpoints
**Status: NOT IMPLEMENTED**

**Evidence:**
- File: `land_cover_api.py` - Examined all endpoints
- **Existing endpoints:**
  - `GET /` - Service info
  - `GET /health` - Health check
  - `GET /classes` - Classification metadata
  - `POST /predict` - Upload and classify imagery
  - `GET /results/{job_id}` - Get job results
  - `GET /download/{job_id}/{file_type}` - Download outputs
  - `DELETE /results/{job_id}` - Delete job results

**What is missing:**
- `GET /alerts` - List active alerts
- `GET /alerts/{alert_id}` - Get alert details
- `POST /alerts/{alert_id}/acknowledge` - Acknowledge alert
- `PUT /alerts/{alert_id}/status` - Update alert status
- `GET /alerts/history` - Alert history
- `POST /alerts/subscribe` - Subscribe to alerts
- `GET /alerts/statistics` - Alert summary stats

---

## Capability Summary Table

| Capability | Status | Evidence |
|------------|--------|----------|
| **Alert Generation** | NOT IMPLEMENTED | No code creates structured alert records |
| **Threshold-Based Detection** | PARTIAL (classification only) | Thresholds exist for spectral indices and minimum area, but not for triggering alerts |
| **Severity Scoring** | NOT IMPLEMENTED | No severity levels assigned to detections |
| **Confidence Scoring** | NOT IMPLEMENTED | No confidence metrics calculated |
| **Persistent Storage** | NOT IMPLEMENTED | In-memory job storage only; no alert database |
| **Alert History** | NOT IMPLEMENTED | No time-series tracking of alerts |
| **Email Notifications** | NOT IMPLEMENTED | No email integration |
| **SMS Notifications** | NOT IMPLEMENTED | No SMS integration |
| **Webhook Notifications** | NOT IMPLEMENTED | No webhook delivery |
| **Alert Acknowledgement** | NOT IMPLEMENTED | No workflow states beyond job status |
| **Alert Review** | NOT IMPLEMENTED | No review or commenting system |
| **Alert Resolution** | NOT IMPLEMENTED | No resolution tracking |
| **API Alert Endpoints** | NOT IMPLEMENTED | No `/alerts` endpoints exist |

---

## What DOES Exist (Distinctions)

### 1. Change Detection (Implemented)
- **File:** `three_zone_monitoring.py`
- **Function:** Lines 490-558 - Creates change polygons
- **Output:** `buffer_change_polygons.geojson` with 9 polygons (3.06 ha total)
- **Attributes:** `change_type`, `area_m2`, `area_ha`, `buffer_m`
- **Purpose:** Identify spatial extent of class transitions
- **NOT an alert:** Just geometry + attributes, no notification or workflow

### 2. Change Statistics (Implemented)
- **File:** `three_zone_monitoring.py`
- **Output:** `three_zone_analysis.json`
- **Contains:**
  - Transition counts: Water→Built-up (12 px), Wetland→Built-up (22 px)
  - Total change: 34 pixels (3.06 ha)
  - Metadata: dates, resolution, limitations
- **Purpose:** Summary statistics for analysis
- **NOT an alert:** Static JSON file, no alert metadata

### 3. Job Status Tracking (Implemented)
- **File:** `land_cover_api.py`, lines 79-81, 243-363
- **Status values:** `queued`, `processing`, `completed`, `failed`
- **Storage:** In-memory dictionary `jobs = {}`
- **Purpose:** Track classification job progress
- **NOT an alert system:** Only job execution status, not change detection alerts

---

## Recommendation: Minimal Useful Alert System

Build on the existing Bellandur buffer-change analysis with these components:

### Phase 1: Alert Generation (Minimal)
**Effort: 2-4 hours**

**Add to `three_zone_monitoring.py`:**
```python
def generate_alerts(change_polygons, threshold_ha=1.0):
    """Generate structured alerts from change polygons."""
    alerts = []
    
    for idx, row in change_polygons.iterrows():
        area_ha = row['area_ha']
        
        # Determine severity
        if area_ha >= 5.0:
            severity = "CRITICAL"
        elif area_ha >= 2.0:
            severity = "HIGH"
        elif area_ha >= 1.0:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        # Only generate alerts above threshold
        if area_ha >= threshold_ha:
            alert = {
                'alert_id': f"BUF_{uuid.uuid4().hex[:8]}",
                'timestamp': datetime.utcnow().isoformat(),
                'severity': severity,
                'type': 'buffer_encroachment',
                'location': 'Bellandur Lake Buffer (100m)',
                'change_type': row['change_type'],
                'area_ha': area_ha,
                'geometry': mapping(row.geometry),
                'status': 'NEW',
                'confidence': 'PROVISIONAL'  # Rule-based, not validated
            }
            alerts.append(alert)
    
    return alerts
```

**Output:** Save to `buffer_alerts.json`

---

### Phase 2: Alert API Endpoint (Minimal)
**Effort: 1-2 hours**

**Add to `land_cover_api.py`:**
```python
@app.get("/alerts")
async def get_alerts(
    status: str = None,
    severity: str = None,
    limit: int = 50
):
    """Get list of active alerts."""
    # Load from buffer_alerts.json
    alerts = load_alerts()
    
    # Filter
    if status:
        alerts = [a for a in alerts if a['status'] == status]
    if severity:
        alerts = [a for a in alerts if a['severity'] == severity]
    
    return {
        "count": len(alerts),
        "alerts": alerts[:limit]
    }

@app.get("/alerts/{alert_id}")
async def get_alert_detail(alert_id: str):
    """Get detailed information for a specific alert."""
    alerts = load_alerts()
    alert = next((a for a in alerts if a['alert_id'] == alert_id), None)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return alert
```

---

### Phase 3: Simple Notification (Minimal)
**Effort: 2-3 hours**

**Add webhook notification:**
```python
import requests

def notify_alerts(alerts, webhook_url):
    """Send alerts to webhook endpoint."""
    for alert in alerts:
        if alert['severity'] in ['CRITICAL', 'HIGH']:
            payload = {
                'text': f"🚨 {alert['severity']} Alert: {alert['type']}",
                'details': f"Location: {alert['location']}",
                'area': f"{alert['area_ha']:.2f} ha detected",
                'timestamp': alert['timestamp']
            }
            
            try:
                response = requests.post(webhook_url, json=payload)
                alert['notification_status'] = 'SENT'
            except Exception as e:
                alert['notification_status'] = 'FAILED'
                alert['notification_error'] = str(e)
```

**Configuration:** Add `WEBHOOK_URL` to environment variables or config file

---

### Why This Approach?

**Builds on existing work:**
- Uses buffer_change_polygons.geojson that already exists
- Leverages three_zone_monitoring.py infrastructure
- Requires minimal new dependencies

**Delivers immediate value:**
- Structured alert records with severity
- API endpoint for external systems
- Basic notification for critical changes

**Foundation for future:**
- Easy to add persistent storage (SQLite, PostgreSQL)
- Simple to extend with email/SMS
- Clear path to acknowledgement workflow

**Realistic scope:**
- 5-9 hours total implementation
- No database setup required initially
- File-based storage sufficient for MVP

---

## What NOT to Build Yet

**Don't implement these until alerts are being used:**
1. Complex alert rules engine
2. Machine learning confidence scoring
3. Multi-channel notification orchestration
4. Alert deduplication across time
5. Full alert workflow (investigate/escalate/close)
6. User management and permissions
7. Alert dashboard UI

---

## Files That Would Be Created/Modified

**New files:**
- `alerts/buffer_alerts.json` - Alert storage
- `alerts/alert_generator.py` - Alert generation logic
- `alerts/alert_notifier.py` - Webhook notification

**Modified files:**
- `three_zone_monitoring.py` - Add alert generation call after change detection
- `land_cover_api.py` - Add `/alerts` and `/alerts/{alert_id}` endpoints
- `requirements.txt` - Add `requests` (if not already present)

**Configuration:**
- `.env` or `config.json` - Add `ALERT_WEBHOOK_URL`, `ALERT_THRESHOLD_HA`, `ALERT_SEVERITY_LEVELS`

---

## Conclusion

**Current State:** Change detection exists, but NO alert system.

**Recommendation:** Implement minimal 3-phase alert system (5-9 hours) that:
1. Generates structured alerts from existing change polygons
2. Exposes alerts via API endpoint
3. Sends webhook notifications for critical/high severity

This provides immediate operational value while maintaining architectural simplicity.
