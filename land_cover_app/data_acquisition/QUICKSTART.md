# Quick Start: Download Karnataka Sentinel-2 Imagery

## Simple Download Script

Use `download_karnataka_sentinel2.py` for straightforward satellite data acquisition.

### 1. Install Dependencies

```powershell
pip install pystac-client planetary-computer requests pyyaml
```

### 2. List Available Scenes

```powershell
cd land_cover_app\data_acquisition
python scripts\download_karnataka_sentinel2.py
```

This searches Microsoft Planetary Computer for Sentinel-2 scenes covering Bellandur-Varthur (Jan-Mar 2024, <20% cloud cover) and displays:
- Scene ID and date
- Cloud cover percentage
- Band availability
- Estimated download size

### 3. Download a Scene

Select a scene by number:

```powershell
python scripts\download_karnataka_sentinel2.py --scene-num 1
```

You'll be asked to confirm before downloading starts.

### 4. Output

Downloaded bands are saved to:
```
data/raw/sentinel2/<SCENE_ID>/
  ├── B02.tif          # Blue (10m native)
  ├── B03.tif          # Green (10m native)
  ├── B04.tif          # Red (10m native)
  ├── B8A.tif          # NIR Narrow (20m native)
  ├── B11.tif          # SWIR 1 (20m native)
  ├── B12.tif          # SWIR 2 (20m native)
  └── download_metadata.json
```

**Important:** Bands B8A, B11, B12 are natively 20m resolution and must be resampled to 10m before stacking for the model.

## Options

```powershell
# List only (no download)
python scripts\download_karnataka_sentinel2.py --list-only

# Adjust cloud cover threshold
python scripts\download_karnataka_sentinel2.py --cloud-max 30

# Download specific scene
python scripts\download_karnataka_sentinel2.py --scene-num 2
```

## Study Area

- **Location:** Bellandur-Varthur Lakes, Bengaluru Urban, Karnataka
- **Bounding Box:** 77.65°E - 77.75°E, 12.90°N - 12.98°N
- **Tile:** T43PGS (UTM Zone 43N)
- **Date Range:** 2024-01-01 to 2024-03-31
- **Cloud Threshold:** <20% (configurable)

## Next Steps

After downloading imagery:

1. **Resample 20m bands to 10m** using `prepare_imagery.py` or similar
2. **Stack bands** in model-required order: B02, B03, B04, B8A, B11, B12
3. **Verify alignment** - check CRS, transform, nodata handling
4. **Proceed to model inference** with prepared 6-band stack

## Configuration

Edit the script's configuration constants if needed:
- `STUDY_AREA`: Change bbox, dates, cloud threshold
- `REQUIRED_BANDS`: Modify band list (default: B02, B03, B04, B8A, B11, B12)
- `DOWNLOAD_CONFIG`: Adjust size limits, timeouts, retry behavior
- `OUTPUT_DIR`: Change output location (default: `data/raw/sentinel2`)
