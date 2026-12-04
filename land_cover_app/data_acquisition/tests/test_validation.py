"""Test dataset validation logic."""

import sys
from pathlib import Path
import tempfile
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from validate_dataset import validate_geotiff
except ImportError:
    pytest.skip("Dependencies not installed", allow_module_level=True)


def create_test_geotiff(output_path, shape=(100, 100), crs='EPSG:4326', has_data=True):
    """Create a temporary GeoTIFF for testing."""
    if has_data:
        data = np.random.rand(*shape).astype(np.float32)
    else:
        data = np.full(shape, np.nan, dtype=np.float32)
    
    transform = from_origin(77.65, 12.98, 0.0001, 0.0001)
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=shape[0],
        width=shape[1],
        count=1,
        dtype=data.dtype,
        crs=crs,
        transform=transform
    ) as dst:
        dst.write(data, 1)


def test_validate_valid_geotiff():
    """Test validation of a valid GeoTIFF."""
    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    
    try:
        create_test_geotiff(tmp_path)
        config = {'study_area': {'bbox': [77.6, 12.9, 77.8, 13.0]}}
        
        result = validate_geotiff(tmp_path, config)
        
        assert result['status'] == 'PASS'
        assert result['checks']['exists'] == True
        assert result['checks']['readable'] == True
        assert result['checks']['has_crs'] == True
        assert result['checks']['has_transform'] == True
        assert result['checks']['has_data'] == True
        assert result['checks']['not_all_nan'] == True
        
    finally:
        tmp_path.unlink()


def test_validate_missing_file():
    """Test validation of non-existent file."""
    fake_path = Path('/nonexistent/file.tif')
    config = {}
    
    result = validate_geotiff(fake_path, config)
    
    assert result['status'] == 'FAIL'
    assert result['checks']['exists'] == False


def test_validate_all_nan_data():
    """Test validation of GeoTIFF with all NaN data."""
    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    
    try:
        create_test_geotiff(tmp_path, has_data=False)
        config = {}
        
        result = validate_geotiff(tmp_path, config)
        
        assert result['status'] == 'FAIL'
        assert result['checks']['not_all_nan'] == False
        
    finally:
        tmp_path.unlink()


def test_validate_aoi_intersection():
    """Test AOI intersection check."""
    with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    
    try:
        create_test_geotiff(tmp_path)
        
        # AOI that intersects raster bounds
        config = {'study_area': {'bbox': [77.6, 12.9, 77.8, 13.0]}}
        result = validate_geotiff(tmp_path, config)
        assert result['checks']['intersects_aoi'] == True
        
        # AOI that doesn't intersect
        config = {'study_area': {'bbox': [0.0, 0.0, 1.0, 1.0]}}
        result = validate_geotiff(tmp_path, config)
        assert result['checks']['intersects_aoi'] == False
        
    finally:
        tmp_path.unlink()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
