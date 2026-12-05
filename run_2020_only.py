"""Run 2020 classification only."""
import sys
import subprocess
from pathlib import Path

print("="*80)
print("CLASSIFYING 2020 WITH IMPROVED METHOD")
print("="*80)

python_exe = Path(sys.executable)
script = Path('segmentation_inference_improved.py')

cmd = [
    str(python_exe),
    str(script),
    '--input', 'data/raw/sentinel2/2020',
    '--output', 'outputs/land_cover_2020_improved.tif',
    '--geojson', 'outputs/land_cover_2020_improved.geojson'
]

print(f"\nCommand: {' '.join(cmd)}\n")

result = subprocess.run(cmd, capture_output=False, text=True)

if result.returncode != 0:
    print(f"\nERROR: Classification failed with code {result.returncode}")
    sys.exit(1)

print("\n" + "="*80)
print("2020 CLASSIFICATION COMPLETE")
print("="*80)
