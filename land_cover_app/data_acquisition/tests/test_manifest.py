"""Test manifest generation logic."""

import sys
from pathlib import Path
import json
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

try:
    from build_manifest import build_manifest, load_config
except ImportError:
    pytest.skip("Dependencies not installed", allow_module_level=True)


def test_manifest_structure():
    """Test that manifest has required structure."""
    # This is a lightweight test that checks manifest dict structure
    # without requiring actual data files
    
    expected_keys = [
        'manifest_version',
        'generated',
        'project',
        'purpose',
        'study_area',
        'date_range',
        'datasets',
        'attribution',
        'statistics'
    ]
    
    # Mock minimal config for structure test
    mock_config = {
        'study_area': {'name': 'Test', 'bbox': [0, 0, 1, 1]},
        'date_range': {'start': '2024-01-01', 'end': '2024-12-31'},
        'metadata': {
            'project': 'Test Project',
            'purpose': 'Testing',
            'attribution': {
                'sentinel2': 'Test',
                'osm': 'Test',
                'license': 'Test'
            }
        },
        'output': {
            'data_dir': '/tmp/nonexistent',
            'processed_dir': 'processed',
            'metadata_dir': 'metadata',
            'reports_dir': 'reports'
        }
    }
    
    # Build manifest (will have empty datasets)
    manifest = build_manifest(mock_config)
    
    # Check structure
    for key in expected_keys:
        assert key in manifest, f"Manifest missing key: {key}"
    
    assert isinstance(manifest['datasets'], dict)
    assert isinstance(manifest['statistics'], dict)


def test_manifest_statistics():
    """Test that statistics are calculated."""
    mock_config = {
        'study_area': {'name': 'Test', 'bbox': [0, 0, 1, 1]},
        'date_range': {'start': '2024-01-01', 'end': '2024-12-31'},
        'metadata': {
            'project': 'Test',
            'purpose': 'Test',
            'attribution': {'sentinel2': '', 'osm': '', 'license': ''}
        },
        'output': {
            'data_dir': '/tmp/nonexistent',
            'processed_dir': 'processed',
            'metadata_dir': 'metadata',
            'reports_dir': 'reports'
        }
    }
    
    manifest = build_manifest(mock_config)
    stats = manifest['statistics']
    
    assert 'total_datasets' in stats
    assert 'total_size_mb' in stats
    assert 'unique_dates' in stats
    assert isinstance(stats['total_datasets'], int)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
