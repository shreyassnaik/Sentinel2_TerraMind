"""Test live API endpoints."""
import requests
import time

BASE_URL = "http://localhost:8000"

print("Testing API at", BASE_URL)
print("="*80)

# Test 1: Health
print("\n1. GET /health")
try:
    r = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        print(f"   Response: {r.json()}")
        print("   ✓ PASS")
    else:
        print("   ✗ FAIL")
except Exception as e:
    print(f"   ✗ ERROR: {e}")

# Test 2: Classes
print("\n2. GET /classes")
try:
    r = requests.get(f"{BASE_URL}/classes")
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"   Classes: {len(data['classes'])}")
        print("   ✓ PASS")
    else:
        print("   ✗ FAIL")
except Exception as e:
    print(f"   ✗ ERROR: {e}")

# Test 3: Root
print("\n3. GET /")
try:
    r = requests.get(BASE_URL)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        print("   ✓ PASS")
    else:
        print("   ✗ FAIL")
except Exception as e:
    print(f"   ✗ ERROR: {e}")

print("\n" + "="*80)
print("Basic API tests complete")
