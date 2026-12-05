# Technical Validation Report: Land-Cover Classification Comparison

**Date**: Analysis of existing 2020 vs 2026 comparison  
**Study Area**: Bellandur-Varthur Lakes, Bengaluru, Karnataka, India  
**Repository**: TerraMind-Sentinel2

---

## Executive Summary

The comparison outputs exist and are technically complete (7 files generated), but the underlying classification has **4 critical problems** that compromise result trustworthiness. Improved classification method created and ready to regenerate.

---

## 1. Existing Outputs Verification

### ✅ All Comparison Files Exist

Located in `outputs/comparison/`:
1. `land_cover_2020.png` - 2020 map
2. `land_cover_2026.png` - 2026 map  
3. `land_cover_side_by_side.png` - Side-by-side comparison
4. `land_cover_change.png` - Change map
5. `class_area_comparison.png` - Bar chart
6. `land_cover_change_stats.csv` - Quantitative stats
7. `change_summary.txt` - Summary report

### Current Results (from CSV):

| Class      | 2020 (ha) | 2020 (%) | 2026 (ha) | 2026 (%) | Change (ha) | Change (%) |
|------------|-----------|----------|-----------|----------|-------------|------------|
| Forest     | 903.51    | 20.98    | 1095.84   | 25.45    | +192.33     | +4.47      |
| Cropland   | 201.15    | 4.67     | 82.17     | 1.91     | -118.98     | -2.76      |
| Built-up   | 2836.80   | 65.89    | 2151.09   | 49.96    | -685.71     | -15.93     |
| Water      | 185.67    | 4.31     | 260.64    | 6.05     | +74.97      | +1.74      |
| **Wetland**| **0.00**  | **0.00** | **0.00**  | **0.00** | **0.00**    | **0.00**   |
| Other      | 178.47    | 4.15     | 715.86    | 16.63    | +537.39     | +12.48     |

**Total Area**: 4305.60 hectares  
**Changed Pixels**: 54.2% (!!)  
**Resolution**: 30m UTM (EPSG:32643)

---

## 2. Critical Problems Identified

### ❌ Problem 1: Wetland Class Never Detected

**Evidence**: 0 pixels in both years

**Root Cause**: No wetland detection rules in `segmentation_inference.py`. Code has:
- Water detection: `(nir < -0.5) & (swir1 < -0.5)`
- Forest detection: `ndvi > 0.3`
- Built-up detection: `ndvi < 0.1`
- Cropland detection: `0.1 < ndvi <= 0.3`
- **NO wetland rules**

**Impact**: Study area includes Bellandur-Varthur **Lakes** (wetland ecosystem), but classification cannot detect them. This is a fundamental failure for a lake-focused study.

### ❌ Problem 2: Thresholds Applied to Normalized Data

**Root Cause**: Classification uses thresholds on **normalized** reflectance:
```python
# After normalization: (value - mean) / std
# Thresholds like ndvi > 0.3 no longer correspond to physical NDVI
ndvi = (nir - red) / (nir + red + 1e-8)  # nir, red are normalized!
```

**Problem**: 
- Physical NDVI range: -1 to +1
- Normalized NDVI range: arbitrary (depends on `NORM_MEANS`, `NORM_STDS`)
- Thresholds are **meaningless** after normalization

**Impact**: Classification is unstable across different scenes, seasons, or sensor calibrations.

### ❌ Problem 3: Excessive Change Rate (54.2%)

**Evidence**: Over half the pixels changed class between years

**Expected Change**: For 6-year urban area ~5-15% realistic change  
**Observed Change**: 54.2%

**Causes**:
1. **Seasonal phenology**: April 2020 (post-monsoon, green) vs November 2026 (pre-monsoon, dry)
2. **Unstable classifier**: Arbitrary NDVI=0.3 threshold catches seasonal NDVI shifts
3. **Built-up confusion**: 15.93% loss in built-up unlikely without demolition

**Impact**: Changes reflect **classification noise** more than actual land-cover change.

### ❌ Problem 4: Poor Class Discrimination

**Built-up vs Bare Soil**: Both have low NDVI
- Current rule: `ndvi < 0.1` → built-up
- Problem: Bare soil, roads, quarries, dry fields also have low NDVI
- Missing: NDBI (Normalized Difference Built-up Index) using SWIR

**Water vs Shadows**: Both have low NIR/SWIR
- Current rule: `(nir < -0.5) & (swir1 < -0.5)`
- Problem: Urban shadows can mimic water signature
- Missing: MNDWI (Modified NDWI) using GREEN-SWIR1

**Forest vs Cropland**: Arbitrary NDVI threshold
- Current rule: `ndvi > 0.3` → forest, `0.1 < ndvi ≤ 0.3` → cropland
- Problem: Mature crops can exceed 0.3, young forest can be below 0.3
- Missing: Texture, phenology, or ML model

---

## 3. Source Imagery Validation

### 2020 Data
- **Path**: `data/raw/sentinel2/2020/`
- **Bands**: 6 required bands (B02, B03, B04, B8A, B11, B12)
- **Resolution**: 279×396 pixels at 10-20m native resolution
- **CRS**: EPSG:4326 (WGS84 geographic)
- **Date**: April 13, 2020 (from filename pattern)
- **Reflectance Range**: 0-1 (normalized, likely Top-of-Atmosphere)

### 2026 Data
- **Path**: `data/raw/sentinel2/2026/`
- **Bands**: 6 required bands  
- **Resolution**: 279×396 pixels
- **CRS**: EPSG:4326
- **Date**: November 23, 2026 (from filename pattern)
- **Reflectance Range**: 0-1

### ✅ Imagery Compatibility
- ✓ Same dimensions (279×396)
- ✓ Same CRS (EPSG:4326)
- ✓ Same bands available
- ✓ Both resampled to 30m UTM for classification

### ⚠ Seasonal Incompatibility
- 2020: **April** (post-monsoon, vegetation green, lakes full)
- 2026: **November** (pre-monsoon, vegetation dry, lakes low)

**Impact**: NDVI naturally lower in November. Seasonal NDVI drop misinterpreted as forest→other or cropland→built-up conversion.

---

## 4. Improved Classification Method

### Created: `segmentation_inference_improved.py`

**Key Improvements**:

#### ✅ 1. Wetland Detection Added
```python
wetland_mask = (mndwi > 0.1) & (mndwi <= 0.3) & (ndvi > 0.1) & (ndvi < 0.4)
```
Detects areas with moderate water signal + vegetation (aquatic plants, marshes).

#### ✅ 2. Indices Calculated on Raw Reflectance
```python
# BEFORE normalization, ensuring physical thresholds:
ndvi = (nir - red) / (nir + red + eps)       # -1 to +1
mndwi = (green - swir1) / (green + swir1)    # -1 to +1  
ndbi = (swir1 - nir) / (swir1 + nir)         # -1 to +1
```

#### ✅ 3. Better Class Discrimination
- **Water**: MNDWI > 0.3 (better than NIR/SWIR)
- **Built-up**: NDBI > 0.0 + low NDVI + high SWIR
- **Forest**: NDVI > 0.4 (stricter threshold)
- **Cropland**: 0.2 < NDVI ≤ 0.4 (excludes sparse vegetation)

#### ✅ 4. Decision Tree Order
1. Water (highest confidence)
2. Wetland (water+vegetation)
3. Built-up (NDBI-based)
4. Forest (dense vegetation)
5. Cropland (moderate vegetation)
6. Other (everything else)

### Still Rule-Based

**NOT Machine Learning**: This is still a rule-based classifier using spectral thresholds. It's more robust than the original, but not as accurate as a trained model.

**Limitations**:
- Arbitrary thresholds (empirically reasonable, not data-driven)
- No texture or temporal information
- Seasonal effects partially mitigated but not eliminated
- No uncertainty quantification

---

## 5. Regeneration Plan

### Files Created for Execution:

1. **`segmentation_inference_improved.py`** - Improved classifier
2. **`regenerate_comparison_improved.py`** - Regeneration script
3. **`run_regeneration.bat`** - One-click execution
4. **`validate_comparison.py`** - Validation checks
5. **`run_validation.bat`** - Validation execution

### Execution Steps:

```cmd
# Option 1: Full regeneration + validation
run_regeneration.bat

# Option 2: Step-by-step (if PowerShell allows)
.venv\Scripts\python.exe regenerate_comparison_improved.py
.venv\Scripts\python.exe validate_comparison.py
```

### Expected Outcomes:

**New Outputs**:
- `outputs/land_cover_2020_improved.tif`
- `outputs/land_cover_2020_improved.geojson`
- `outputs/land_cover_2026_improved.tif`
- `outputs/land_cover_2026_improved.geojson`
- `outputs/comparison/*` (all 7 files regenerated)

**Expected Changes**:
1. Wetland class will now have >0 pixels (should detect lake margins)
2. Built-up will be more stable (using NDBI, not just NDVI)
3. Change rate should decrease (better spectral discrimination)
4. "Other" class will shrink (better allocation to built-up/cropland)

---

## 6. Remaining Limitations

### Cannot Be Fixed with Rule-Based Methods:

1. **Seasonal Effects**: November vs April NDVI still differs
   - **Solution**: Acquire same-season imagery or use phenology-normalized indices
   
2. **Shadows vs Water**: Can still confuse in deep urban canyons
   - **Solution**: Sun angle correction or ML model with contextual features

3. **Young Forest vs Mature Cropland**: NDVI alone insufficient
   - **Solution**: Texture analysis, multi-temporal NDVI, or ML model

4. **Bare Soil Variability**: Laterite vs sand vs construction
   - **Solution**: Soil-adjusted vegetation indices or hyperspectral data

5. **No Accuracy Validation**: No ground truth labels
   - **Solution**: Field survey, high-res imagery interpretation, or existing land-cover maps

### Next Single Highest-Priority Task:

**Integrate Pretrained ML Model** (`anjanid/land-cover-ca`)

**Why**:
- Trained on Karnataka region (same geographic area)
- Uses deep learning features (texture, context, multi-scale)
- Published model with documented performance
- Already downloaded ~1.5GB weights

**Blockers**:
1. Model configuration file needed (`config.json`)
2. Exact preprocessing pipeline unclear (band order, normalization)
3. Class mapping may differ from our 6 classes
4. Torch/CUDA compatibility needs verification

**Quickest Path**:
1. Download `config.json` and `norm_stats.json` from model repo
2. Inspect model's expected input shape and preprocessing
3. Create adapter to map model outputs to our 6 classes
4. Run inference on both years
5. Compare ML results vs improved rule-based results

**Estimated Effort**: 2-4 hours if model is well-documented

---

## 7. Conclusions

### What's Working:
✅ Comparison pipeline is technically complete (7 outputs)  
✅ Spatial alignment is correct (same grid, CRS, resolution)  
✅ Area calculations are mathematically correct  
✅ GeoJSON export works  
✅ Visualization is clear and readable

### What's Broken:
❌ Wetland class non-functional (0% detection)  
❌ Thresholds applied to wrong data scale  
❌ 54.2% change rate indicates classification noise  
❌ Built-up class unreliable (confuses bare soil)  
❌ Seasonal effects not accounted for

### What's Fixed (Ready to Deploy):
✅ Improved classifier with wetland detection  
✅ Indices calculated on raw reflectance (stable thresholds)  
✅ Better spectral discrimination (MNDWI, NDBI)  
✅ Regeneration scripts ready  
✅ Validation checks automated

### Action Required:
**Run `run_regeneration.bat`** to regenerate with improved method.

After regeneration, report:
- New class area measurements
- Change rate (should be <30%)
- Wetland percentage (should be >0%)
- Validation check results

---

**Analysis Date**: Generated during TerraMind Application 5 development  
**Analyst**: Automated technical validation  
**Next Review**: After regeneration with improved classifier
