"""Regenerate 2020 and 2026 classifications with improved method and re-run comparison."""
import sys
from pathlib import Path
import subprocess

print("="*80)
print("REGENERATING CLASSIFICATIONS WITH IMPROVED METHOD")
print("="*80)

# Step 1: Classify 2020 with improved method
print("\n1. Classifying 2020 imagery...")
result = subprocess.run([
    sys.executable,
    'segmentation_inference_improved.py',
    '--input', 'data/raw/sentinel2/2020',
    '--output', 'outputs/land_cover_2020_improved.tif',
    '--geojson', 'outputs/land_cover_2020_improved.geojson'
], capture_output=True, text=True)

print(result.stdout)
if result.returncode != 0:
    print(f"ERROR: {result.stderr}")
    sys.exit(1)

# Step 2: Classify 2026 with improved method
print("\n2. Classifying 2026 imagery...")
result = subprocess.run([
    sys.executable,
    'segmentation_inference_improved.py',
    '--input', 'data/raw/sentinel2/2026',
    '--output', 'outputs/land_cover_2026_improved.tif',
    '--geojson', 'outputs/land_cover_2026_improved.geojson'
], capture_output=True, text=True)

print(result.stdout)
if result.returncode != 0:
    print(f"ERROR: {result.stderr}")
    sys.exit(1)

# Step 3: Re-run comparison with improved classifications
print("\n3. Generating comparison...")
print("   Updating comparison script to use improved outputs...")

# Update compare_years.py to use improved files
import shutil
backup_path = Path('compare_years_original.py')
if not backup_path.exists():
    shutil.copy('compare_years.py', backup_path)
    print(f"   Backed up original: {backup_path}")

# Create updated comparison script
compare_script = Path('compare_years.py')
content = compare_script.read_text()

# Replace file paths
content = content.replace(
    'path_2020 = Path("outputs/land_cover_2020.tif")',
    'path_2020 = Path("outputs/land_cover_2020_improved.tif")'
)
content = content.replace(
    'path_2026 = Path("outputs/land_cover_2026_v2.tif")',
    'path_2026 = Path("outputs/land_cover_2026_improved.tif")'
)
content = content.replace(
    'Classification Method: Rule-based NDVI thresholding (NOT machine learning)',
    'Classification Method: Improved rule-based spectral indices (NDVI, NDWI, MNDWI, NDBI)'
)
content = content.replace(
    '(Rule-based NDVI)',
    '(Improved Spectral Indices)'
)

compare_script.write_text(content)
print(f"   Updated: {compare_script}")

# Run comparison
result = subprocess.run([sys.executable, 'compare_years.py'], capture_output=True, text=True)
print(result.stdout)
if result.returncode != 0:
    print(f"ERROR: {result.stderr}")
    sys.exit(1)

print("\n" + "="*80)
print("REGENERATION COMPLETE")
print("="*80)
print("\nOutputs:")
print("  - outputs/land_cover_2020_improved.tif")
print("  - outputs/land_cover_2020_improved.geojson")
print("  - outputs/land_cover_2020_improved.json")
print("  - outputs/land_cover_2026_improved.tif")
print("  - outputs/land_cover_2026_improved.geojson")
print("  - outputs/land_cover_2026_improved.json")
print("  - outputs/comparison/* (all 7 comparison files updated)")
