"""Simple alert API test without external dependencies.

Uses only standard library modules to test alert endpoints.
"""
import json
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = "http://localhost:8000"


def make_request(method, url, data=None):
    """Make HTTP request using stdlib urllib."""
    headers = {'Content-Type': 'application/json'}
    
    if data:
        data = json.dumps(data).encode('utf-8')
    
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            body = response.read().decode('utf-8')
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.reason}
    except Exception as e:
        return None, {"error": str(e)}


def load_candidate():
    """Load real candidate or create synthetic one."""
    geojson_path = Path("outputs/bellandur_monitoring/buffer_change_polygons.geojson")
    
    if geojson_path.exists():
        with open(geojson_path, 'r') as f:
            data = json.load(f)
            if data.get('features'):
                feature = data['features'][0]
                props = feature['properties']
                print(f"✓ Loaded real candidate from {geojson_path}")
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
    
    print("⚠️  Using synthetic candidate (real data not found)")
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


def test_health():
    """Test API health."""
    print("\n1. Testing API health...")
    status, data = make_request("GET", f"{BASE_URL}/health")
    if status == 200:
        print(f"   ✓ Health check passed: {data}")
        return True
    else:
        print(f"   ✗ Health check failed: {status}")
        return False


def test_create_alert():
    """Test alert creation."""
    print("\n2. Creating alert from candidate...")
    candidate = load_candidate()
    status, data = make_request("POST", f"{BASE_URL}/alerts", candidate)
    
    if status == 201 and 'alert_id' in data:
        print(f"   ✓ Alert created: {data['alert_id']}")
        print(f"     Status: {data['status']}")
        print(f"     Message: {data['message']}")
        return data['alert_id']
    else:
        print(f"   ✗ Failed to create alert: {status} - {data}")
        return None


def test_duplicate(alert_id):
    """Test duplicate prevention."""
    print("\n3. Testing duplicate prevention...")
    candidate = load_candidate()
    status, data = make_request("POST", f"{BASE_URL}/alerts", candidate)
    
    if status == 201 and data['alert_id'] == alert_id:
        print(f"   ✓ Duplicate detected and handled correctly")
        print(f"     Message: {data['message']}")
        return True
    else:
        print(f"   ✗ Duplicate handling failed")
        return False


def test_get_alert(alert_id):
    """Test retrieving alert."""
    print("\n4. Getting alert details...")
    status, data = make_request("GET", f"{BASE_URL}/alerts/{alert_id}")
    
    if status == 200:
        print(f"   ✓ Alert retrieved")
        print(f"     Area: {data['area_ha']} ha")
        print(f"     Change: {data['change_type']}")
        print(f"     Status: {data['status']}")
        return True
    else:
        print(f"   ✗ Failed to get alert: {status}")
        return False


def test_list_alerts():
    """Test listing alerts."""
    print("\n5. Listing alerts...")
    status, data = make_request("GET", f"{BASE_URL}/alerts")
    
    if status == 200 and 'count' in data:
        print(f"   ✓ Found {data['count']} alert(s)")
        return True
    else:
        print(f"   ✗ Failed to list alerts: {status}")
        return False


def test_status_update(alert_id):
    """Test status updates."""
    print("\n6. Testing status transitions...")
    
    # Valid: new -> under_review
    status, data = make_request("PATCH", f"{BASE_URL}/alerts/{alert_id}/status", {
        "new_status": "under_review",
        "notes": "Starting investigation"
    })
    if status != 200:
        print(f"   ✗ Failed valid transition: {status}")
        return False
    print(f"   ✓ Valid transition: new → under_review")
    
    # Invalid: under_review -> new
    status, data = make_request("PATCH", f"{BASE_URL}/alerts/{alert_id}/status", {
        "new_status": "new"
    })
    if status != 400:
        print(f"   ✗ Invalid transition should have been rejected")
        return False
    print(f"   ✓ Invalid transition rejected correctly")
    
    # Valid: under_review -> confirmed
    status, data = make_request("PATCH", f"{BASE_URL}/alerts/{alert_id}/status", {
        "new_status": "confirmed",
        "notes": "Field verified"
    })
    if status != 200:
        print(f"   ✗ Failed valid transition: {status}")
        return False
    print(f"   ✓ Valid transition: under_review → confirmed")
    
    return True


def test_add_note(alert_id):
    """Test adding notes."""
    print("\n7. Adding investigation note...")
    status, data = make_request("POST", f"{BASE_URL}/alerts/{alert_id}/notes", {
        "note": "Test investigation note",
        "author": "test_user"
    })
    
    if status == 200:
        print(f"   ✓ Note added successfully")
        return True
    else:
        print(f"   ✗ Failed to add note: {status}")
        return False


def test_history(alert_id):
    """Test getting history."""
    print("\n8. Getting status history...")
    status, data = make_request("GET", f"{BASE_URL}/alerts/{alert_id}/history")
    
    if status == 200 and 'history' in data:
        print(f"   ✓ Found {len(data['history'])} history entries")
        for entry in data['history']:
            old = entry['old_status'] or 'None'
            print(f"      {old} → {entry['new_status']}")
        return True
    else:
        print(f"   ✗ Failed to get history: {status}")
        return False


def test_statistics():
    """Test statistics endpoint."""
    print("\n9. Getting statistics...")
    status, data = make_request("GET", f"{BASE_URL}/alerts/statistics/summary")
    
    if status == 200:
        print(f"   ✓ Statistics retrieved")
        print(f"      Total: {data['total_alerts']}")
        print(f"      By status: {data['by_status']}")
        return True
    else:
        print(f"   ✗ Failed to get statistics: {status}")
        return False


def main():
    """Run all tests."""
    print("="*80)
    print("TERRAMIND ALERT SYSTEM - API TESTS")
    print("="*80)
    
    results = []
    alert_id = None
    
    # Run tests
    results.append(("Health Check", test_health()))
    
    if results[0][1]:  # If health check passed
        alert_id = test_create_alert()
        results.append(("Create Alert", alert_id is not None))
        
        if alert_id:
            results.append(("Duplicate Prevention", test_duplicate(alert_id)))
            results.append(("Get Alert", test_get_alert(alert_id)))
            results.append(("List Alerts", test_list_alerts()))
            results.append(("Status Updates", test_status_update(alert_id)))
            results.append(("Add Note", test_add_note(alert_id)))
            results.append(("Get History", test_history(alert_id)))
            results.append(("Statistics", test_statistics()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} - {name}")
    
    print("="*80)
    print(f"RESULT: {passed}/{total} tests passed")
    print("="*80)
    
    return passed == total


if __name__ == "__main__":
    import sys
    success = main()
    
    # Write results to file for verification
    with open("test_results.txt", "w") as f:
        f.write(f"Test completed: {'SUCCESS' if success else 'FAILED'}\n")
    
    sys.exit(0 if success else 1)
