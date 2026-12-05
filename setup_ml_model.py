"""Download and setup the anjanid/land-cover-ca pretrained ML model."""
import sys
from pathlib import Path
import json
import subprocess

print("="*80)
print("SETTING UP PRETRAINED ML MODEL: anjanid/land-cover-ca")
print("="*80)

# Create model directory
model_dir = Path("models/land_cover_ca_v2")
model_dir.mkdir(parents=True, exist_ok=True)
print(f"\nModel directory: {model_dir}")

# Download model files using huggingface-cli
model_files = [
    "land_cover_ca_v2_fp16.safetensors",
    "norm_stats.json",
    "terratorch_config.yaml",
    "config.yaml"
]

print("\nChecking for existing files...")
all_exist = True
for filename in model_files:
    filepath = model_dir / filename
    if filepath.exists():
        print(f"  [EXISTS] {filename} ({filepath.stat().st_size} bytes)")
    else:
        print(f"  [MISSING] {filename}")
        all_exist = False

if all_exist:
    print("\nAll model files already downloaded.")
else:
    print("\nDownloading model files from HuggingFace...")
    print("This will download ~300MB total")
    
    for filename in model_files:
        filepath = model_dir / filename
        if filepath.exists():
            print(f"  Skip {filename} (already exists)")
            continue
        
        url = f"https://huggingface.co/anjanid/land-cover-ca/resolve/main/{filename}"
        print(f"  Downloading {filename}...")
        
        # Use curl to download
        result = subprocess.run([
            "curl", "-L", "-o", str(filepath), url
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"    ERROR: {result.stderr}")
            sys.exit(1)
        
        if filepath.exists():
            size_mb = filepath.stat().st_size / (1024*1024)
            print(f"    Downloaded {filename} ({size_mb:.2f} MB)")
        else:
            print(f"    ERROR: File not created: {filepath}")
            sys.exit(1)

# Verify norm_stats.json
print("\nVerifying normalization statistics...")
norm_stats_path = model_dir / "norm_stats.json"
with open(norm_stats_path, 'r') as f:
    norm_stats = json.load(f)

print(f"  Bands: {norm_stats['bands']}")
print(f"  Classes: {norm_stats['classes']}")
print(f"  Means: {[f'{m:.4f}' for m in norm_stats['mean']]}")
print(f"  Stds: {[f'{s:.4f}' for s in norm_stats['std']]}")

# Check if terratorch is installed
print("\nChecking terratorch installation...")
try:
    import terratorch
    print(f"  terratorch version: {terratorch.__version__}")
except ImportError:
    print("  terratorch NOT installed")
    print("\n  Installing terratorch...")
    result = subprocess.run([
        sys.executable, "-m", "pip", "install", "terratorch"
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"    ERROR: {result.stderr}")
        print("\n  Trying alternative: install from source...")
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", "git+https://github.com/IBM/terratorch.git"
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"    ERROR: {result.stderr}")
            print("\n  BLOCKER: Cannot install terratorch")
            print("  Manual installation required:")
            print("    pip install terratorch")
            sys.exit(1)
    
    print("  terratorch installed successfully")

# Check safetensors
print("\nChecking safetensors library...")
try:
    import safetensors
    print(f"  safetensors installed")
except ImportError:
    print("  Installing safetensors...")
    result = subprocess.run([
        sys.executable, "-m", "pip", "install", "safetensors"
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"    ERROR: {result.stderr}")
        sys.exit(1)
    
    print("  safetensors installed")

print("\n" + "="*80)
print("MODEL SETUP COMPLETE")
print("="*80)
print(f"\nModel files:")
for filename in model_files:
    filepath = model_dir / filename
    if filepath.exists():
        print(f"  {filepath}")

print("\nReady for ML inference!")
