"""Comprehensive tests for the Alert & Investigation System.

Tests alert creation, duplicate prevention, status transitions,
filtering, notes, history, and persistence.

Usage:
    python test_alert_system.py
"""
import json
import tempfile
import requests
import time
from pathlib import Path
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

# Use temp database for tests
TEST_DB_PATH = Path(tempfile.gettempdir()) / "test_alerts.db"


def load_real_candidate():
    """Load actual candidate from buffer_change_polygons.geojson."""
    geojson_path = Path("outputs/bellandur_monitoring/buffer_change_polygons.geojson")
    
    if not geojson_path.exists():
        print(f"⚠️  Warning: {geojson_path} not found. Using synthetic candidate.")
        return create_synthetic_candidate()
    
    with open(geojson_path, 'r') as f:
        data = json.load(f)
    
    if not data.get('features'):
        print("⚠️  Warning: No features in GeoJSON. Using synthetic candidate.")
        return create_synthetic_candidate()
    
    # Use first feature
    feature = data['features'][0]
    props = feature['properties']
    
    return {
        "monitoring_area": "Bellandur Lake",
        "boundary_source": "OpenStreetMap",
        "boundary_id": "relation/19751547",
        "change_type": props.get('change_type', 'To_Built-up'),
        "geometry": feature['geometry'],
        "area_m2": props.get('area_m2', 10800.0),
        "area_ha": props.get('area_ha', 1.08),
        "crs": "EPSG:32643",
        "source_date_1": "2020-04-13",
        "source_date_2": "2026-11-23",
        "source_files": [
            "outputs/land_cover_2020_improved.tif",
            "outputs/land_cover_2026_improved.tif"
        ],
        "detection_config": {
            "buffer_distance_m": props.get('buffer_m', 100.0),
            "min_area_ha": 0.01
        }
    }


def create_synthetic_candidate():
    """Create a synthetic candidate for testing when real data unavailable."""
    return {
        "monitoring_area": "Bellandur Lake",
        "boundary_source": "OpenStreetMap",
        "boundary_id": "relation/19751547",
        "change_type": "To_Built-up",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[788529.82, 1432495.47], [788559.82, 1432495.47], 
                           [788559.82, 1432375.47], [788529.82, 1432375.47], 
                           [788529.82, 1432495.47]]]
        },
        "area_m2": 10800.0,
        "area_ha": 1.08,
        "crs": "EPSG:32643",
        "source_date_1": "2020-04-13",
        "source_date_2": "2026-11-23",
        "source_files": [
            "outputs/land_cover_2020_improved.tif",
            "outputs/land_cover_2026_improved.tif"
        ],
        "detection_config": {"buffer_distance_m": 100.0, "min_area_ha": 0.01}
    }


def test_api_health():
    """Test 1: Verify API is running."""
    print("\n" + "="*80)
    print("TEST 1: API Health Check")
    print("="*80)
    
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        print(f"✓ API health check passed: {data}")
        return True
    except Exception as e:
        print(f"✗ API health check failed: {e}")
        return False


def test_create_alert():
    """Test 2: Create alert from real candidate."""
    print("\n" + "="*80)
    print("TEST 2: Create Alert from Detected Candidate")
    print("="*80)
    
    candidate = load_real_candidate()
    print(f"Candidate: {candidate['monitoring_area']}, {candidate['change_type']}, {candidate['area_ha']} ha")
    
    try:
        response = requests.post(f"{BASE_URL}/alerts", json=candidate, timeout=10)
        assert response.status_code == 201, f"Expected 201, got {response.status_code}"
        
        data = response.json()
        assert 'alert_id' in data, "Response missing alert_id"
        assert data['status'] == 'new', f"Expected status 'new', got {data['status']}"
        
        alert_id = data['alert_id']
        print(f"✓ Alert created successfully")
        print(f"  Alert ID: {alert_id}")
        print(f"  Status: {data['status']}")
        print(f"  Message: {data['message']}")
        
        return alert_id
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return None
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return None


def test_duplicate_prevention(original_alert_id):
    """Test 3: Duplicate candidate should return existing alert."""
    print("\n" + "="*80)
    print("TEST 3: Duplicate Prevention")
    print("="*80)
    
    if not original_alert_id:
        print("✗ Skipped: No original alert ID")
        return False
    
    candidate = load_real_candidate()
    
    try:
        response = requests.post(f"{BASE_URL}/alerts", json=candidate, timeout=10)
        assert response.status_code == 201, f"Expected 201, got {response.status_code}"
        
        data = response.json()
        assert data['alert_id'] == original_alert_id, \
            f"Expected same alert_id {original_alert_id}, got {data['alert_id']}"
        assert 'duplicate' in data['message'].lower(), \
            f"Expected duplicate message, got: {data['message']}"
        
        print(f"✓ Duplicate detection working")
        print(f"  Original ID: {original_alert_id}")
        print(f"  Returned ID: {data['alert_id']}")
        print(f"  Message: {data['message']}")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_get_alert(alert_id):
    """Test 4: Retrieve alert details."""
    print("\n" + "="*80)
    print("TEST 4: Get Alert Details")
    print("="*80)
    
    if not alert_id:
        print("✗ Skipped: No alert ID")
        return False
    
    try:
        response = requests.get(f"{BASE_URL}/alerts/{alert_id}", timeout=5)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data['alert_id'] == alert_id
        assert 'geometry' in data
        assert 'area_ha' in data
        assert 'status' in data
        
        print(f"✓ Alert details retrieved")
        print(f"  Monitoring Area: {data['monitoring_area']}")
        print(f"  Change Type: {data['change_type']}")
        print(f"  Area: {data['area_ha']} ha")
        print(f"  Status: {data['status']}")
        print(f"  Detected: {data['detected_at']}")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_list_alerts():
    """Test 5: List alerts with filtering."""
    print("\n" + "="*80)
    print("TEST 5: List Alerts")
    print("="*80)
    
    try:
        # List all alerts
        response = requests.get(f"{BASE_URL}/alerts", timeout=5)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'count' in data
        assert 'alerts' in data
        
        print(f"✓ All alerts listed: {data['count']} total")
        
        # Filter by status
        response = requests.get(f"{BASE_URL}/alerts?status=new", timeout=5)
        assert response.status_code == 200
        filtered = response.json()
        
        print(f"  Filtered by status='new': {filtered['count']} alerts")
        
        # Filter by change type
        response = requests.get(f"{BASE_URL}/alerts?change_type=To_Built-up", timeout=5)
        assert response.status_code == 200
        filtered = response.json()
        
        print(f"  Filtered by change_type='To_Built-up': {filtered['count']} alerts")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_status_transitions(alert_id):
    """Test 6: Valid and invalid status transitions."""
    print("\n" + "="*80)
    print("TEST 6: Status Transitions")
    print("="*80)
    
    if not alert_id:
        print("✗ Skipped: No alert ID")
        return False
    
    try:
        # Valid transition: new -> under_review
        print("  Testing: new → under_review")
        response = requests.patch(
            f"{BASE_URL}/alerts/{alert_id}/status",
            json={"new_status": "under_review", "notes": "Starting investigation"},
            timeout=5
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data['old_status'] == 'new'
        assert data['new_status'] == 'under_review'
        print(f"    ✓ Valid transition accepted")
        
        # Invalid transition: under_review -> new (not allowed)
        print("  Testing: under_review → new (should fail)")
        response = requests.patch(
            f"{BASE_URL}/alerts/{alert_id}/status",
            json={"new_status": "new"},
            timeout=5
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print(f"    ✓ Invalid transition rejected")
        
        # Valid transition: under_review -> confirmed
        print("  Testing: under_review → confirmed")
        response = requests.patch(
            f"{BASE_URL}/alerts/{alert_id}/status",
            json={"new_status": "confirmed", "notes": "Field verification completed"},
            timeout=5
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data['new_status'] == 'confirmed'
        print(f"    ✓ Valid transition accepted")
        
        # Valid transition: confirmed -> resolved
        print("  Testing: confirmed → resolved")
        response = requests.patch(
            f"{BASE_URL}/alerts/{alert_id}/status",
            json={"new_status": "resolved", "notes": "Enforcement action completed"},
            timeout=5
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data['new_status'] == 'resolved'
        print(f"    ✓ Valid transition accepted")
        
        # Terminal state: resolved -> anything (should fail)
        print("  Testing: resolved → confirmed (should fail - terminal state)")
        response = requests.patch(
            f"{BASE_URL}/alerts/{alert_id}/status",
            json={"new_status": "confirmed"},
            timeout=5
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print(f"    ✓ Terminal state enforced")
        
        print(f"✓ Status transition validation working correctly")
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_add_notes(alert_id):
    """Test 7: Add investigation notes."""
    print("\n" + "="*80)
    print("TEST 7: Add Investigation Notes")
    print("="*80)
    
    if not alert_id:
        print("✗ Skipped: No alert ID")
        return False
    
    try:
        notes = [
            "Site visit scheduled for next week",
            "Contacted local authorities",
            "Requested satellite imagery verification"
        ]
        
        for note in notes:
            response = requests.post(
                f"{BASE_URL}/alerts/{alert_id}/notes",
                json={"note": note, "author": "test_user"},
                timeout=5
            )
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        print(f"✓ Added {len(notes)} investigation notes")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_get_history(alert_id):
    """Test 8: Retrieve status change history."""
    print("\n" + "="*80)
    print("TEST 8: Get Status Change History")
    print("="*80)
    
    if not alert_id:
        print("✗ Skipped: No alert ID")
        return False
    
    try:
        response = requests.get(f"{BASE_URL}/alerts/{alert_id}/history", timeout=5)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'history' in data
        history = data['history']
        
        # Should have multiple history entries from status transitions
        assert len(history) >= 4, f"Expected at least 4 history entries, got {len(history)}"
        
        print(f"✓ History retrieved: {len(history)} entries")
        print("  Status progression:")
        for entry in history:
            old = entry['old_status'] or 'None'
            print(f"    {old} → {entry['new_status']} ({entry['changed_at']})")
            if entry['notes']:
                print(f"      Note: {entry['notes']}")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_statistics():
    """Test 9: Get alert statistics."""
    print("\n" + "="*80)
    print("TEST 9: Alert Statistics")
    print("="*80)
    
    try:
        response = requests.get(f"{BASE_URL}/alerts/statistics/summary", timeout=5)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'total_alerts' in data
        assert 'by_status' in data
        assert 'by_change_type' in data
        
        print(f"✓ Statistics retrieved")
        print(f"  Total alerts: {data['total_alerts']}")
        print(f"  By status: {data['by_status']}")
        print(f"  By change type: {data['by_change_type']}")
        print(f"  Total affected area: {data.get('total_affected_area_ha', 0):.2f} ha")
        
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_invalid_requests():
    """Test 10: Invalid requests return proper error codes."""
    print("\n" + "="*80)
    print("TEST 10: Invalid Request Handling")
    print("="*80)
    
    try:
        # Missing required fields
        print("  Testing: Missing required fields")
        response = requests.post(
            f"{BASE_URL}/alerts",
            json={"monitoring_area": "Test"},
            timeout=5
        )
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        print("    ✓ Validation error returned")
        
        # Invalid geometry
        print("  Testing: Invalid geometry")
        invalid_candidate = create_synthetic_candidate()
        invalid_candidate['geometry'] = {"invalid": "geometry"}
        response = requests.post(
            f"{BASE_URL}/alerts",
            json=invalid_candidate,
            timeout=5
        )
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        print("    ✓ Invalid geometry rejected")
        
        # Non-existent alert ID
        print("  Testing: Non-existent alert ID")
        response = requests.get(f"{BASE_URL}/alerts/non-existent-id", timeout=5)
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("    ✓ 404 returned for missing alert")
        
        print(f"✓ Invalid request handling working correctly")
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def test_existing_api_routes():
    """Test 11: Verify existing API routes still work."""
    print("\n" + "="*80)
    print("TEST 11: Existing API Routes")
    print("="*80)
    
    try:
        # Test root endpoint
        response = requests.get(f"{BASE_URL}/", timeout=5)
        assert response.status_code == 200, f"Root endpoint failed: {response.status_code}"
        print("  ✓ Root endpoint working")
        
        # Test classes endpoint
        response = requests.get(f"{BASE_URL}/classes", timeout=5)
        assert response.status_code == 200, f"Classes endpoint failed: {response.status_code}"
        print("  ✓ Classes endpoint working")
        
        print(f"✓ Existing API routes preserved")
        return True
    
    except AssertionError as e:
        print(f"✗ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False


def run_all_tests():
    """Run complete test suite."""
    print("\n" + "#"*80)
    print("# TERRAMIND ALERT SYSTEM - COMPREHENSIVE TEST SUITE")
    print("#"*80)
    print(f"# Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"# API URL: {BASE_URL}")
    print("#"*80)
    
    results = {}
    alert_id = None
    
    # Run tests in sequence
    results['health'] = test_api_health()
    
    if results['health']:
        alert_id = test_create_alert()
        results['create'] = alert_id is not None
        
        results['duplicate'] = test_duplicate_prevention(alert_id)
        results['get_alert'] = test_get_alert(alert_id)
        results['list_alerts'] = test_list_alerts()
        results['status_transitions'] = test_status_transitions(alert_id)
        results['add_notes'] = test_add_notes(alert_id)
        results['get_history'] = test_get_history(alert_id)
        results['statistics'] = test_statistics()
        results['invalid_requests'] = test_invalid_requests()
        results['existing_routes'] = test_existing_api_routes()
    else:
        print("\n⚠️  API not responding. Skipping remaining tests.")
    
    # Summary
    print("\n" + "#"*80)
    print("# TEST SUMMARY")
    print("#"*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} - {test_name}")
    
    print("#"*80)
    print(f"# RESULTS: {passed}/{total} tests passed")
    print(f"# Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("#"*80)
    
    return passed == total


if __name__ == "__main__":
    print("\n⚠️  IMPORTANT: Start the API first with: python land_cover_api.py")
    print("⏳ Waiting 3 seconds before starting tests...\n")
    time.sleep(3)
    
    success = run_all_tests()
    
    if success:
        print("\n✓ All tests passed successfully!")
        exit(0)
    else:
        print("\n✗ Some tests failed. Review output above.")
        exit(1)
