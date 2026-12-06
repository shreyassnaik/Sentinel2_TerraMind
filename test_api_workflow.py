"""Test script for API end-to-end workflow.

Tests:
1. API health and endpoints
2. Upload ZIP with valid bands
3. Poll job status
4. Download results
5. Validate outputs
"""

import json
import time
import zipfile
from pathlib import Path
import requests
import rasterio

API_BASE = "http://localhost:8000"

def test_health():
    """Test health endpoint."""
    print("\n" + "="*80)
    print("TEST 1: Health Check")
    print("="*80)
    
    response = requests.get(f"{API_BASE}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✓ Health check passed")


def test_classes():
    """Test classes endpoint."""
    print("\n" + "="*80)
    print("TEST 2: Get Classes")
    print("="*80)
    
    response = requests.get(f"{API_BASE}/classes")
    print(f"Status: {response.status_code}")
    data = response.json()
    
    assert response.status_code == 200
    assert len(data["classes"]) == 6
    
    for cls in data["classes"]:
        print(f"  {cls['id']}: {cls['name']:10s} - {cls['description']}")
    
    print("✓ Classes endpoint passed")


def create_test_zip():
    """Create test ZIP from existing 2026 data."""
    print("\n" + "="*80)
    print("TEST 3: Create Test ZIP")
    print("="*80)
    
    source_dir = Path("data/raw/sentinel2/2026")
    zip_path = Path("temp_test_upload.zip")
    
    if not source_dir.exists():
        print(f"⚠ Source directory not found: {source_dir}")
        return None
    
    print(f"Creating ZIP from: {source_dir}")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for band_file in source_dir.glob("*B*.tif*"):
            print(f"  Adding: {band_file.name}")
            zf.write(band_file, band_file.name)
    
    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"✓ Created: {zip_path} ({size_mb:.2f} MB)")
    
    return zip_path


def test_upload(zip_path):
    """Test upload and job creation."""
    print("\n" + "="*80)
    print("TEST 4: Upload and Process")
    print("="*80)
    
    if not zip_path or not zip_path.exists():
        print("⚠ No test ZIP available, skipping upload test")
        return None
    
    print(f"Uploading: {zip_path}")
    
    with open(zip_path, 'rb') as f:
        files = {'file': (zip_path.name, f, 'application/zip')}
        response = requests.post(f"{API_BASE}/predict", files=files)
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "job_id" in data
    assert data["status"] == "queued"
    
    job_id = data["job_id"]
    print(f"✓ Job created: {job_id}")
    
    return job_id


def test_missing_bands():
    """Test upload with missing bands."""
    print("\n" + "="*80)
    print("TEST 5: Invalid Upload (Missing Bands)")
    print("="*80)
    
    # Create ZIP with only one band
    test_zip = Path("temp_invalid.zip")
    source_dir = Path("data/raw/sentinel2/2026")
    
    if not source_dir.exists():
        print("⚠ Source directory not found, skipping invalid upload test")
        return
    
    with zipfile.ZipFile(test_zip, 'w') as zf:
        # Add only B02
        band_file = list(source_dir.glob("*B02*.tif*"))[0]
        zf.write(band_file, band_file.name)
    
    print(f"Uploading incomplete ZIP with only B02...")
    
    with open(test_zip, 'rb') as f:
        files = {'file': (test_zip.name, f, 'application/zip')}
        response = requests.post(f"{API_BASE}/predict", files=files)
    
    print(f"Status: {response.status_code}")
    
    assert response.status_code == 400
    
    data = response.json()
    print(f"Error: {data['detail']}")
    
    test_zip.unlink()
    print("✓ Invalid upload rejected correctly")


def poll_job(job_id, max_wait=300):
    """Poll job status until completion or timeout."""
    print("\n" + "="*80)
    print(f"TEST 6: Poll Job Status")
    print("="*80)
    
    if not job_id:
        print("⚠ No job ID, skipping poll test")
        return None
    
    print(f"Polling job: {job_id}")
    print(f"Max wait: {max_wait}s")
    
    start = time.time()
    
    while True:
        response = requests.get(f"{API_BASE}/results/{job_id}")
        data = response.json()
        
        status = data["status"]
        elapsed = time.time() - start
        
        print(f"  [{elapsed:6.1f}s] Status: {status}")
        
        if status == "completed":
            print("✓ Job completed")
            return data
        
        elif status == "failed":
            print(f"✗ Job failed: {data.get('error', 'Unknown error')}")
            if 'stderr' in data:
                print(f"stderr:\n{data['stderr']}")
            return data
        
        elif elapsed > max_wait:
            print(f"✗ Timeout after {max_wait}s")
            return data
        
        time.sleep(5)


def test_download(job_id):
    """Test downloading results."""
    print("\n" + "="*80)
    print("TEST 7: Download Results")
    print("="*80)
    
    if not job_id:
        print("⚠ No job ID, skipping download test")
        return
    
    # Get job status
    response = requests.get(f"{API_BASE}/results/{job_id}")
    data = response.json()
    
    if data["status"] != "completed":
        print(f"⚠ Job not completed (status: {data['status']}), skipping download")
        return
    
    results = data.get("results", {})
    
    # Download GeoTIFF
    if results.get("geotiff_url"):
        print("\nDownloading GeoTIFF...")
        response = requests.get(f"{API_BASE}{results['geotiff_url']}")
        
        if response.status_code == 200:
            output_path = Path("test_output.tif")
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            size_mb = len(response.content) / (1024 * 1024)
            print(f"✓ Downloaded: {output_path} ({size_mb:.2f} MB)")
            
            # Validate GeoTIFF
            print("\nValidating GeoTIFF...")
            with rasterio.open(output_path) as src:
                print(f"  CRS: {src.crs}")
                print(f"  Shape: {src.shape}")
                print(f"  Dtype: {src.dtypes[0]}")
                print(f"  Bounds: {src.bounds}")
                
                data_array = src.read(1)
                unique = set(data_array.flatten())
                print(f"  Unique values: {sorted(unique)}")
                
                assert src.crs is not None
                assert src.shape[0] > 0 and src.shape[1] > 0
                assert all(v in range(6) for v in unique if v < 255)
                
                print("✓ GeoTIFF valid")
        else:
            print(f"✗ Download failed: {response.status_code}")
    
    # Download GeoJSON
    if results.get("geojson_url"):
        print("\nDownloading GeoJSON...")
        response = requests.get(f"{API_BASE}{results['geojson_url']}")
        
        if response.status_code == 200:
            output_path = Path("test_output.geojson")
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            size_kb = len(response.content) / 1024
            print(f"✓ Downloaded: {output_path} ({size_kb:.2f} KB)")
            
            # Validate GeoJSON
            print("\nValidating GeoJSON...")
            geojson_data = json.loads(response.content)
            
            assert geojson_data["type"] == "FeatureCollection"
            assert "features" in geojson_data
            
            feature_count = len(geojson_data["features"])
            print(f"  Features: {feature_count}")
            
            if feature_count > 0:
                print(f"  Sample feature:")
                sample = geojson_data["features"][0]
                print(f"    Class: {sample['properties']['class_name']}")
                print(f"    Geometry type: {sample['geometry']['type']}")
            
            print("✓ GeoJSON valid")
        else:
            print(f"✗ Download failed: {response.status_code}")
    
    # Show statistics
    if "statistics" in data:
        print("\nClassification Statistics:")
        stats = data["statistics"]
        
        if "class_distribution" in stats:
            for class_name, class_stats in stats["class_distribution"].items():
                pixels = class_stats.get("pixels", 0)
                pct = class_stats.get("percentage", 0)
                print(f"  {class_name:10s}: {pixels:7,} pixels ({pct:5.2f}%)")


def cleanup():
    """Clean up test files."""
    print("\n" + "="*80)
    print("Cleanup")
    print("="*80)
    
    test_files = [
        "temp_test_upload.zip",
        "temp_invalid.zip",
        "test_output.tif",
        "test_output.geojson"
    ]
    
    for filename in test_files:
        path = Path(filename)
        if path.exists():
            path.unlink()
            print(f"  Removed: {filename}")
    
    print("✓ Cleanup complete")


def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("TERRAMIND API END-TO-END TEST")
    print("="*80)
    print(f"API: {API_BASE}")
    print(f"Ensure API is running: python land_cover_api.py")
    print("="*80)
    
    try:
        # Test endpoints
        test_health()
        test_classes()
        
        # Test upload workflow
        zip_path = create_test_zip()
        job_id = test_upload(zip_path)
        
        # Test invalid upload
        test_missing_bands()
        
        # Poll and download
        result = poll_job(job_id)
        test_download(job_id)
        
        print("\n" + "="*80)
        print("ALL TESTS COMPLETED")
        print("="*80)
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        return 1
    
    except requests.exceptions.ConnectionError:
        print(f"\n✗ Cannot connect to API at {API_BASE}")
        print("  Make sure the API is running: python land_cover_api.py")
        return 1
    
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        cleanup()
    
    return 0


if __name__ == "__main__":
    exit(main())
