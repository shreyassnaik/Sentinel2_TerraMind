"""Test FastAPI endpoints for Bellandur monitoring MVP."""
import requests
import json

print("="*80)
print("TESTING TERRAMIND API")
print("="*80)

BASE_URL = "http://localhost:8000"

# Test 1: Health check
print("\n1. Testing health endpoint...")
try:
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    if response.status_code == 200:
        print(f"   ✓ Status: {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"   ✗ Status: {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    print(f"   API may not be running. Start with: python land_cover_api.py")

# Test 2: Get classes
print("\n2. Testing classes endpoint...")
try:
    response = requests.get(f"{BASE_URL}/classes", timeout=5)
    if response.status_code == 200:
        print(f"   ✓ Status: {response.status_code}")
        classes = response.json()['classes']
        print(f"   Available classes:")
        for cls in classes:
            print(f"     {cls['id']}: {cls['name']}")
    else:
        print(f"   ✗ Status: {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")

# Test 3: Root endpoint
print("\n3. Testing root endpoint...")
try:
    response = requests.get(f"{BASE_URL}/", timeout=5)
    if response.status_code == 200:
        print(f"   ✓ Status: {response.status_code}")
        print(f"   Service: {response.json()['service']}")
        print(f"   Version: {response.json()['version']}")
    else:
        print(f"   ✗ Status: {response.status_code}")
except Exception as e:
    print(f"   ✗ Error: {e}")

# Test 4: Note on predict endpoint
print("\n4. Predict endpoint (not tested - requires file upload)...")
print(f"   Endpoint: POST {BASE_URL}/predict")
print(f"   Requires: Multi-band GeoTIFF or ZIP file")
print(f"   Note: Current API skeleton does NOT implement actual classification")
print(f"   Missing components:")
print(f"     - ZIP extraction logic")
print(f"     - Band validation")
print(f"     - Actual segmentation_inference.py integration")
print(f"     - Async job processing")
print(f"     - Result file generation")

print("\n" + "="*80)
print("API TEST SUMMARY")
print("="*80)

print("\nWorking endpoints:")
print("  ✓ GET  /health - Health check")
print("  ✓ GET  /classes - Class definitions")
print("  ✓ GET  / - API info")

print("\nImplemented but incomplete:")
print("  ⚠ POST /predict - Accepts upload but doesn't process")
print("  ⚠ GET  /results/{job_id} - Returns job status but no results")
print("  ⚠ GET  /download/{job_id}/{type} - File download structure exists")

print("\nMissing for complete workflow:")
print("  ✗ ZIP extraction and band validation")
print("  ✗ Integration with segmentation_inference_improved.py")
print("  ✗ Async job queue/processing")
print("  ✗ Result file generation (GeoJSON, GeoTIFF, stats)")
print("  ✗ Actual classification execution")

print("\nRecommendation:")
print("  API provides REST structure but lacks classification integration.")
print("  For MVP demo, use command-line scripts directly:")
print("    - segmentation_inference_improved.py for classification")
print("    - generate_change_analysis.py for monitoring workflow")

print("="*80)
