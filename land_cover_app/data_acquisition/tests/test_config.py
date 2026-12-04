"""Test configuration loading and validation."""

import sys
from pathlib import Path
import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

try:
    import yaml
    from discover_sentinel2 import Sentinel2Discoverer
except ImportError:
    pytest.skip("Dependencies not installed", allow_module_level=True)


def test_config_exists():
    """Test that config file exists."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    assert config_path.exists(), "config.yaml not found"


def test_config_loads():
    """Test that config file is valid YAML."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    assert isinstance(config, dict), "Config must be a dictionary"


def test_config_has_required_fields():
    """Test that config has all required top-level fields."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    required_fields = ['study_area', 'date_range', 'sentinel2', 'output']
    for field in required_fields:
        assert field in config, f"Missing required config field: {field}"


def test_bbox_format():
    """Test that bounding box has correct format."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    bbox = config['study_area']['bbox']
    assert len(bbox) == 4, "BBox must have 4 values"
    assert bbox[0] < bbox[2], "West must be less than East"
    assert bbox[1] < bbox[3], "South must be less than North"


def test_date_range_valid():
    """Test that date range is valid."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    from datetime import datetime
    start = datetime.fromisoformat(config['date_range']['start'])
    end = datetime.fromisoformat(config['date_range']['end'])
    
    assert start < end, "Start date must be before end date"


def test_cloud_cover_range():
    """Test that cloud cover max is valid."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    cloud_max = config['sentinel2']['cloud_cover_max']
    assert 0 <= cloud_max <= 100, "Cloud cover must be 0-100"


def test_required_bands_present():
    """Test that required bands are specified."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    bands = config['sentinel2']['required_bands']
    assert len(bands) == 6, "Should have 6 required bands"
    assert 'B02' in bands, "Should include B02"
    assert 'B03' in bands, "Should include B03"
    assert 'B04' in bands, "Should include B04"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
