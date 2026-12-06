"""Quick API test."""
import urllib.request
import json

try:
    # Test health
    with urllib.request.urlopen("http://localhost:8000/health", timeout=5) as r:
        data = json.loads(r.read().decode())
        print(f"Health OK: {data}")
    
    # Test existing endpoint
    with urllib.request.urlopen("http://localhost:8000/", timeout=5) as r:
        data = json.loads(r.read().decode())
        print(f"Root OK: {data.get('message', 'No message')}")
    
    # Test alert creation
    candidate = {
        "monitoring_area": "Test",
        "change_type": "To_Built-up",
        "geometry": {"type": "Polygon", "coordinates": [[[0,0], [1,0], [1,1], [0,1], [0,0]]]},
        "area_m2": 1.0,
        "area_ha": 0.0001,
        "crs": "EPSG:4326",
        "source_date_1": "2020-01-01",
        "source_date_2": "2020-01-02"
    }
    
    req = urllib.request.Request(
        "http://localhost:8000/alerts",
        data=json.dumps(candidate).encode(),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
        print(f"Alert created: {data.get('alert_id')}, status={data.get('status')}")
    
    print("\nALL TESTS PASSED")
    
except Exception as e:
    print(f"ERROR: {e}")
