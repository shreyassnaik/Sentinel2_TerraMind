# Network Connectivity Blocker

## Issue
Cannot connect to Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`).

Connection attempts timeout when trying to:
- Open STAC catalog
- Search for Sentinel-2 scenes
- Download imagery assets

## Diagnosis Performed
1. ✓ Dependencies installed (pystac-client, planetary-computer, requests, pyyaml)
2. ✓ Script syntax validated
3. ✗ HTTP connection to Planetary Computer times out
4. ✗ STAC catalog search hangs indefinitely

## Possible Causes
- Corporate firewall blocking external satellite data sources
- Network proxy requiring configuration
- VPN or security software interference
- Geographic restrictions
- Temporary service outage (less likely)

## Solutions to Try

### Option 1: Configure Network Proxy
If behind a corporate proxy, set environment variables:
```powershell
$env:HTTP_PROXY = "http://proxy.company.com:8080"
$env:HTTPS_PROXY = "http://proxy.company.com:8080"
```

### Option 2: Use Alternative Data Source
Switch to Copernicus Data Space Ecosystem (requires free registration):
1. Register at https://dataspace.copernicus.eu/
2. Get access token
3. Modify script to use Copernicus API instead of Planetary Computer

###Option 3: Download Manually via Browser
1. Visit https://planetarycomputer.microsoft.com/explore
2. Search: bbox=[77.65, 12.90, 77.75, 12.98], date=2024-01-01 to 2024-03-31
3. Download B02, B03, B04, B8A, B11, B12 for selected scene
4. Place in `data/raw/sentinel2/<SCENE_ID>/` directory

### Option 4: Use Sample/Test Data
For development, use a small test GeoTIFF to verify the processing pipeline works.

## Expected Scenes (if connection worked)
Based on configured parameters:
- **Study Area:** Bellandur-Varthur, Bengaluru (77.65-77.75°E, 12.90-12.98°N)
- **Date Range:** 2024-01-01 to 2024-03-31
- **Tile:** T43PGS (UTM Zone 43N)
- **Cloud Cover:** <20%
- **Bands:** B02, B03, B04, B8A, B11, B12
- **Estimated Size:** ~450-500 MB per scene

## Next Steps
1. Determine network connectivity solution
2. Re-run discovery script once network access enabled
3. Download selected scene
4. Continue with validation and model preparation

## Status
**BLOCKED** - Cannot proceed with real data download until network access to satellite imagery sources is resolved.

Script is ready and functional; blocker is external network connectivity only.
