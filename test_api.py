"""Test the Land-Cover Classification API."""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint."""
    print("\n1. Testing /health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("   ✓ Health check passed")


def test_classes():
    """Test classes endpoint."""
    print("\n2. Testing /classes endpoint...")
    response = requests.get(f"{BASE_URL}/classes")
    print(f"   Status: {response.status_code}")
    data = response.json()
    print(f"   Number of classes: {len(data['classes'])}")
    for cls in data['classes']:
        print(f"     - {cls['id']}: {cls['name']}")
    assert response.status_code == 200
    assert len(data['classes']) == 6
    print("   ✓ Classes endpoint passed")


def test_root():
    """Test root endpoint."""
    print("\n3. Testing / (root) endpoint...")
    response = requests.get(BASE_URL)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    assert response.status_code == 200
    print("   ✓ Root endpoint passed")


if __name__ == "__main__":
    print("="*80)
    print("API INTEGRATION TESTS")
    print("="*80)
    print("\n⚠ Make sure API is running: python land_cover_api.py")
    print(f"   Testing API at: {BASE_URL}\n")
    
    try:
        test_root()
        test_health()
        test_classes()
        
        print("\n" + "="*80)
        print("✓ ALL TESTS PASSED")
        print("="*80)
        
    except requests.exceptions.ConnectionError:
        print("\n✗ ERROR: Cannot connect to API")
        print("  Start the API first: python land_cover_api.py")
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
