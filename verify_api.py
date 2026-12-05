#!/usr/bin/env python3
"""Verify API is accessible."""
import sys
try:
    import requests
    r = requests.get("http://localhost:8000/health", timeout=5)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.json()}")
    sys.exit(0 if r.status_code == 200 else 1)
except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)
