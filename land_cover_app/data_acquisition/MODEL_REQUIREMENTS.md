# Land-Cover Model Requirements: anjanid/land-cover-ca

## Model Overview
- **Source:** https://huggingface.co/anjanid/land-cover-ca
- **Architecture:** TerraTorch SemanticSegmentationTask with UNet decoder on Prithvi-EO-2.0-300M backbone
- **Training Data:** Ontario, Canada (Lake Simcoe watershed)
- **Classes:** 6 classes - forest, cropland, built_up, water, wetland, other

## Input Requirements

### Bands (Exact Order Required)
1. **BLUE** (B02) - 10m native
2. **GREEN** (B03) - 10m native  
3. **RED** (B04) - 10m native
4. **NIR_NARROW** (B8A) - 20m native → resample to 30m
5. **SWIR_1** (B11) - 20m native → resample to 30m
6. **SWIR_2** (B12) - 20m native → resample to 30m

### Resolution
- **Target:** 30m (all bands resampled to 30m)
- **Note:** Model was trained on 30m Sentinel-2 composites

### Preprocessing Pipeline
1. **Load** Sentinel-2 L2A surface reflectance bands
2. **Resample** all bands to 30m resolution (bilinear interpolation recommended)
3. **Handle nodata:** Set nodata reflectance values to 0
4. **Normalize** each band using training statistics:
   - Formula: `(value - mean) / std`
   - Statistics from `norm_stats.json` (download from model repo)
5. **Stack** bands in correct order (BLUE, GREEN, RED, NIR_NARROW, SWIR_1, SWIR_2)
6. **Tensor shape:** `(batch, 6, height, width)` with dtype float32

### Normalization Statistics
Download `norm_stats.json` from model repository containing:
- Per-band means
- Per-band standard deviations

**Example structure:**
```json
{
  "means": [mean_B02, mean_B03, mean_B04, mean_B8A, mean_B11, mean_B12],
  "stds": [std_B02, std_B03, std_B04, std_B8A, std_B11, std_B12]
}
```

## Output

### Classes (in index order)
0. **forest**
1. **cropland**
2. **built_up**
3. **water**
4. **wetland**
5. **other**

### Output Shape
- **Tensor:** `(batch, 6, height, width)` - logits for each class
- **Prediction:** Apply `argmax(dim=1)` to get class indices

## Model Loading

### Files Required
- `land_cover_ca_v2_fp16.safetensors` - Model weights (fp16)
- `terratorch_config.yaml` - Model configuration
- `norm_stats.json` - Normalization statistics

### Loading Steps
```python
from terratorch import SemanticSegmentationTask
import yaml

# Load config
with open('terratorch_config.yaml') as f:
    config = yaml.safe_load(f)

# Build task (without pretrained backbone)
config['backbone_pretrained'] = False
task = SemanticSegmentationTask(**config)

# Load weights
state_dict = load_file('land_cover_ca_v2_fp16.safetensors')
# Convert fp16 to fp32
state_dict = {k: v.float() for k, v in state_dict.items()}
task.load_state_dict(state_dict, strict=True)

task.eval()
```

## Important Limitations

### 1. Geographic Generalization
- Trained only on Ontario, Canada data
- Performance on Karnataka, India is **unknown and untested**
- Different vegetation, climate, and land-use patterns
- May require fine-tuning for Indian context

### 2. Cloud Sensitivity
- Requires cloud-masked summer composites
- Smoke and haze can bias results
- Use Sentinel-2 SCL (Scene Classification Layer) for cloud masking

### 3. Seasonal Variation
- Trained on summer composites (Ontario growing season)
- Karnataka dry season (Jan-Mar) may differ from training data
- Best results expected with similar phenological stage

### 4. Class Balance
- Wetland and "other" classes are poorly mapped (low IoU)
- Forest/cropland/water/built-up are more reliable

## Preprocessing Workflow for Karnataka Data

### Step 1: Download Required Bands
```
Sentinel-2 L2A scene covering Bellandur-Varthur:
- B02.tif (Blue, 10m)
- B03.tif (Green, 10m)
- B04.tif (Red, 10m)
- B8A.tif (NIR Narrow, 20m)
- B11.tif (SWIR 1, 20m)
- B12.tif (SWIR 2, 20m)
- SCL.tif (Scene Classification, 20m) - optional for cloud masking
```

### Step 2: Resample to 30m
```python
import rasterio
from rasterio.enums import Resampling

for band_path in band_files:
    with rasterio.open(band_path) as src:
        # Resample to 30m
        data = src.read(
            out_shape=(src.height // 3, src.width // 3),  # Adjust for 30m
            resampling=Resampling.bilinear
        )
```

### Step 3: Handle Nodata and Normalize
```python
import numpy as np
import json

# Load normalization stats
with open('norm_stats.json') as f:
    stats = json.load(f)

# For each band
data[data == nodata_value] = 0  # Set nodata to 0
normalized = (data - stats['means'][i]) / stats['stds'][i]
```

### Step 4: Stack and Create Tensor
```python
import torch

# Stack bands: B02, B03, B04, B8A, B11, B12
stacked = np.stack([b02, b03, b04, b8a, b11, b12], axis=0)

# Convert to tensor
tensor = torch.from_numpy(stacked).float().unsqueeze(0)  # Add batch dim
```

### Step 5: Run Inference
```python
with torch.no_grad():
    output = task(tensor)  # Shape: (1, 6, H, W)
    prediction = output.argmax(dim=1)  # Shape: (1, H, W)

# Get class map
class_map = prediction.squeeze(0).cpu().numpy()
```

### Step 6: Post-Process and Export
```python
# Map to class names
class_names = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']

# Save as GeoTIFF with proper georeferencing
with rasterio.open('land_cover_prediction.tif', 'w', ...) as dst:
    dst.write(class_map, 1)
```

## Validation Checklist

Before running inference:
- [ ] All 6 bands downloaded (B02, B03, B04, B8A, B11, B12)
- [ ] Bands resampled to 30m resolution
- [ ] Nodata values handled (set to 0)
- [ ] Bands normalized with correct statistics
- [ ] Bands stacked in correct order
- [ ] Tensor shape is `(1, 6, H, W)`, dtype float32
- [ ] Model weights downloaded
- [ ] TerraTorch configuration loaded
- [ ] Model in eval mode

## Expected Results for Karnataka

### Likely Accurate Classes
- **Water:** Bellandur and Varthur lakes should be well-detected
- **Built-up:** Urban areas of Bengaluru should be recognizable
- **Cropland:** Agricultural areas may map reasonably

### Uncertain Classes
- **Forest:** Indian dry deciduous forest differs from Ontario forests
- **Wetland:** Different wetland types, likely poor detection
- **Other:** Catch-all class with low training accuracy

### Recommended Actions
1. **Visual validation:** Compare predictions against satellite RGB imagery
2. **Ground truth comparison:** If available, compare with existing Karnataka land-cover maps
3. **Consider fine-tuning:** For production use, fine-tune model on Karnataka training data
