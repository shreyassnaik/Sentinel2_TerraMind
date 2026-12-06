"""Test API module imports and structure without starting the server."""
import sys

print("="*80)
print("[CHECK 1] API Module Structure Verification")
print("="*80)

check1_pass = True

# Test 1: Import API module
print("\n1. Import land_cover_api...")
try:
    import land_cover_api
    print("   [OK] Module imported successfully")
except Exception as e:
    print(f"   [FAIL] Import error: {e}")
    check1_pass = False
    sys.exit(1)

# Test 2: Check FastAPI app exists
print("\n2. Check FastAPI app object...")
try:
    app = land_cover_api.app
    print(f"   [OK] FastAPI app found: {type(app)}")
except Exception as e:
    print(f"   [FAIL] No app object: {e}")
    check1_pass = False

# Test 3: Check required endpoints
print("\n3. Check API routes...")
routes = [route.path for route in app.routes]
required_endpoints = ['/health', '/classes', '/analyze', '/status/{job_id}', '/download/{job_id}']

for endpoint in required_endpoints:
    if any(endpoint in route for route in routes):
        print(f"   [OK] {endpoint}")
    else:
        print(f"   [MISSING] {endpoint}")
        check1_pass = False

# Test 4: Check classification function
print("\n4. Check classification function...")
try:
    from land_cover_api import classify_pixels
    print(f"   [OK] classify_pixels function found")
except Exception as e:
    print(f"   [FAIL] Function not found: {e}")
    check1_pass = False

# Test 5: Check upload directory
print("\n5. Check upload directory...")
from pathlib import Path
upload_dir = Path('uploads')
jobs_dir = Path('jobs')

if upload_dir.exists():
    print(f"   [OK] uploads/ directory exists")
else:
    print(f"   [INFO] uploads/ directory not created yet (created on first use)")

if jobs_dir.exists():
    print(f"   [OK] jobs/ directory exists")
else:
    print(f"   [INFO] jobs/ directory not created yet (created on first use)")

print("\n" + "="*80)
if check1_pass:
    print("CHECK 1 RESULT: PASS (API structure valid, requires running server for full test)")
else:
    print("CHECK 1 RESULT: FAIL (API structure issues found)")
print("="*80)

print("\nNOTE: To run full API end-to-end tests:")
print("  1. Start API server: python land_cover_api.py")
print("  2. In another terminal: python test_api_workflow.py")
