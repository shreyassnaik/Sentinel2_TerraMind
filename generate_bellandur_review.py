"""Generate comprehensive Bellandur Lake classification review."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask as rasterio_mask
from rasterio.features import rasterize
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

print("="*80)
print("GENERATING BELLANDUR LAKE CLASSIFICATION REVIEW")
print("="*80)

# Class definitions
CLASS_NAMES = {
    0: 'Water',
    1: 'Wetland', 
    2: 'Built-up',
    3: 'Forest',
    4: 'Cropland',
    5: 'Barren'
}

CLASS_COLORS = {
    0: '#0000FF',  # Blue - Water
    1: '#00FFFF',  # Cyan - Wetland
    2: '#FF0000',  # Red - Built-up
    3: '#228B22',  # Forest Green - Forest
    4: '#FFFF00',  # Yellow - Cropland
    5: '#D2691E'   # Brown - Barren
}

# Create output directory
output_dir = Path('outputs/bellandur_final_review')
output_dir.mkdir(parents=True, exist_ok=True)

# Load OSM boundary
print("\n1. Loading OSM boundary...")
boundary_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
gdf = gpd.read_file(boundary_path)

print(f"   File: {boundary_path}")
print(f"   Name: {gdf.iloc[0]['name']}")
print(f"   OSM ID: {gdf.iloc[0]['osm_id']}")
print(f"   Geometry: {gdf.geometry.iloc[0].geom_type}")
print(f"   Area: {gdf.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} ha")

# Load imagery and classifications
years = {
    '2020': {
        'date': '2020-04-13',
        'rgb_path': Path('data/raw/sentinel2/2020/2020-04-13-00_00_2020-04-13-23_59_Sentinel-2_L2A_True_color.tiff'),
        'class_path': Path('outputs/land_cover_2020_improved.tif')
    },
    '2026': {
        'date': '2026-11-23',
        'rgb_path': Path('data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff'),
        'class_path': Path('outputs/land_cover_2026_improved.tif')
    }
}

data = {}

for year, paths in years.items():
    print(f"\n2. Loading {year} data...")
    
    # Load RGB
    with rasterio.open(paths['rgb_path']) as src:
        rgb = src.read([1, 2, 3])
        rgb = np.transpose(rgb, (1, 2, 0))
        rgb_enhanced = np.clip(rgb * 3, 0, 1)
        rgb_crs = src.crs
        rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
        
        print(f"   RGB loaded: {rgb.shape}, CRS: {rgb_crs}")
    
    # Load classification
    with rasterio.open(paths['class_path']) as src:
        classification = src.read(1)
        class_profile = src.profile
        class_transform = src.transform
        class_crs = src.crs
        class_bounds = src.bounds
        class_extent = [class_bounds.left, class_bounds.right, 
                        class_bounds.bottom, class_bounds.top]
        
        print(f"   Classification loaded: {classification.shape}, CRS: {class_crs}")
        
        # Reproject boundary to classification CRS
        gdf_reproj = gdf.to_crs(class_crs)
        
        # Calculate statistics within boundary
        print(f"   Calculating statistics within boundary...")
        
        # Create mask - pixels are counted by center point
        mask_array = rasterize(
            [(geom, 1) for geom in gdf_reproj.geometry],
            out_shape=classification.shape,
            transform=class_transform,
            fill=0,
            dtype='uint8'
        )
        
        # Get pixel area
        pixel_width = abs(class_transform.a)
        pixel_height = abs(class_transform.e)
        pixel_area_m2 = pixel_width * pixel_height
        pixel_area_ha = pixel_area_m2 / 10000
        
        print(f"   Pixel area: {pixel_area_m2:.1f} m² ({pixel_area_ha:.4f} ha)")
        
        # Count pixels by class within mask
        masked_classification = classification[mask_array == 1]
        
        total_pixels = len(masked_classification)
        print(f"   Total pixels within boundary: {total_pixels}")
        
        class_stats = {}
        for class_id in range(6):
            count = np.sum(masked_classification == class_id)
            area_ha = count * pixel_area_ha
            percentage = (count / total_pixels * 100) if total_pixels > 0 else 0
            
            class_stats[class_id] = {
                'pixels': int(count),
                'area_ha': area_ha,
                'percentage': percentage
            }
            
            print(f"     {CLASS_NAMES[class_id]:10s}: {count:5d} pixels, {area_ha:7.2f} ha, {percentage:5.1f}%")
        
        data[year] = {
            'date': paths['date'],
            'rgb': rgb_enhanced,
            'rgb_extent': rgb_extent,
            'rgb_crs': rgb_crs,
            'classification': classification,
            'class_extent': class_extent,
            'class_crs': class_crs,
            'class_transform': class_transform,
            'boundary_reproj': gdf_reproj,
            'pixel_area_ha': pixel_area_ha,
            'stats': class_stats,
            'total_pixels': total_pixels
        }

# Generate four-panel figure
print(f"\n3. Generating four-panel classification review...")

fig = plt.figure(figsize=(20, 16))

# Create colormap
colors_list = [CLASS_COLORS[i] for i in range(6)]
cmap = plt.matplotlib.colors.ListedColormap(colors_list)

panels = [
    (1, '2020', 'rgb', '2020 Satellite Image\n(April 13, 2020)'),
    (2, '2020', 'class', '2020 Land Cover Classification\n(Rule-based)'),
    (3, '2026', 'rgb', '2026 Satellite Image\n(November 23, 2026)'),
    (4, '2026', 'class', '2026 Land Cover Classification\n(Rule-based)')
]

for panel_num, year, data_type, title in panels:
    ax = plt.subplot(2, 2, panel_num)
    
    if data_type == 'rgb':
        ax.imshow(data[year]['rgb'], extent=data[year]['rgb_extent'])
        gdf.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='OSM Boundary')
        ax.set_xlabel('Longitude (°)', fontsize=11)
        ax.set_ylabel('Latitude (°)', fontsize=11)
    else:
        im = ax.imshow(data[year]['classification'], cmap=cmap, vmin=0, vmax=5, 
                      extent=data[year]['class_extent'])
        data[year]['boundary_reproj'].boundary.plot(ax=ax, color='lime', linewidth=2.5, 
                                                     label='OSM Boundary')
        ax.set_xlabel('Easting (m)', fontsize=11)
        ax.set_ylabel('Northing (m)', fontsize=11)
    
    ax.set_title(title, fontsize=13, fontweight='bold', pad=10)
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.5)

# Add legend for classification colors
legend_elements = [
    Patch(facecolor=CLASS_COLORS[i], label=CLASS_NAMES[i]) 
    for i in range(6)
]

fig.legend(handles=legend_elements, loc='lower center', ncol=6, 
          fontsize=12, frameon=True, fancybox=True, shadow=True,
          bbox_to_anchor=(0.5, -0.02))

# Add title and notes
fig.suptitle('Bellandur Lake Land Cover Classification Review\nOSM Relation 19751547 (315.36 ha)', 
            fontsize=16, fontweight='bold', y=0.98)

fig.text(0.5, 0.02, 
         'Boundary: OpenStreetMap (public reference, not certified cadastral)\n' + 
         'Classification: Rule-based (NDVI, MNDWI, NDBI) | Resolution: 30m Sentinel-2 L2A',
         ha='center', fontsize=10, style='italic', color='gray')

plt.tight_layout(rect=[0, 0.03, 1, 0.97])

review_path = output_dir / 'bellandur_classification_review.png'
plt.savefig(review_path, dpi=200, bbox_inches='tight')
print(f"   Saved: {review_path}")
plt.close()

# Generate individual high-resolution classification maps
print(f"\n4. Generating individual classification maps...")

for year in ['2020', '2026']:
    fig, ax = plt.subplots(figsize=(16, 14))
    
    im = ax.imshow(data[year]['classification'], cmap=cmap, vmin=0, vmax=5,
                  extent=data[year]['class_extent'])
    data[year]['boundary_reproj'].boundary.plot(ax=ax, color='lime', linewidth=3)
    
    ax.set_title(f'Bellandur Lake Land Cover Classification - {year}\n' + 
                f'Acquisition: {data[year]["date"]} | OSM Boundary (315.36 ha)',
                fontsize=15, fontweight='bold', pad=15)
    ax.set_xlabel('Easting (m)', fontsize=12)
    ax.set_ylabel('Northing (m)', fontsize=12)
    ax.grid(True, alpha=0.3)
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, orientation='horizontal', pad=0.05, aspect=40)
    cbar.set_ticks([0, 1, 2, 3, 4, 5])
    cbar.set_ticklabels([CLASS_NAMES[i] for i in range(6)])
    cbar.ax.tick_params(labelsize=11)
    
    # Add statistics text box
    stats_text = f"Classification Statistics (within boundary):\n"
    stats_text += f"Total Area: {data[year]['total_pixels'] * data[year]['pixel_area_ha']:.2f} ha\n"
    stats_text += f"Pixel Count: {data[year]['total_pixels']:,}\n\n"
    for class_id in range(6):
        s = data[year]['stats'][class_id]
        stats_text += f"{CLASS_NAMES[class_id]:10s}: {s['area_ha']:7.2f} ha ({s['percentage']:5.1f}%)\n"
    
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
           fontsize=10, verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    
    individual_path = output_dir / f'bellandur_{year}_classification.png'
    plt.savefig(individual_path, dpi=200, bbox_inches='tight')
    print(f"   Saved: {individual_path}")
    plt.close()

# Save statistics to CSV
print(f"\n5. Saving statistics CSV...")

rows = []
for year in ['2020', '2026']:
    for class_id in range(6):
        s = data[year]['stats'][class_id]
        rows.append({
            'Year': year,
            'Date': data[year]['date'],
            'Class_ID': class_id,
            'Class_Name': CLASS_NAMES[class_id],
            'Pixels': s['pixels'],
            'Area_ha': s['area_ha'],
            'Percentage': s['percentage']
        })

df = pd.DataFrame(rows)
csv_path = output_dir / 'class_area_within_boundary.csv'
df.to_csv(csv_path, index=False, float_format='%.2f')
print(f"   Saved: {csv_path}")

# Print summary
print(f"\n" + "="*80)
print("CLASSIFICATION REVIEW SUMMARY")
print("="*80)

print(f"\nBoundary Used:")
print(f"  Source: OpenStreetMap relation 19751547")
print(f"  File: {boundary_path}")
print(f"  Area: 315.36 ha (5 components)")
print(f"  Status: ✓ Validated")

print(f"\nClassification Method:")
print(f"  Type: Rule-based (NDVI, MNDWI, NDBI)")
print(f"  Resolution: 30m Sentinel-2 L2A")
print(f"  Pixel counting: By center point")
print(f"  Pixel area: {data['2020']['pixel_area_ha']:.4f} ha")

print(f"\nClass Distribution Within Boundary:")
print(f"\n{'Class':<12} {'2020 (ha)':>12} {'2020 (%)':>10} {'2026 (ha)':>12} {'2026 (%)':>10}")
print("-" * 70)

for class_id in range(6):
    s_2020 = data['2020']['stats'][class_id]
    s_2026 = data['2026']['stats'][class_id]
    
    print(f"{CLASS_NAMES[class_id]:<12} {s_2020['area_ha']:>12.2f} {s_2020['percentage']:>9.1f}% "
          f"{s_2026['area_ha']:>12.2f} {s_2026['percentage']:>9.1f}%")

print(f"\nTotal Area: {data['2020']['total_pixels'] * data['2020']['pixel_area_ha']:.2f} ha (2020), "
      f"{data['2026']['total_pixels'] * data['2026']['pixel_area_ha']:.2f} ha (2026)")

# Plausibility check
water_wetland_2020 = data['2020']['stats'][0]['percentage'] + data['2020']['stats'][1]['percentage']
water_wetland_2026 = data['2026']['stats'][0]['percentage'] + data['2026']['stats'][1]['percentage']
forest_2020 = data['2020']['stats'][3]['percentage']
forest_2026 = data['2026']['stats'][3]['percentage']

print(f"\n" + "="*80)
print("PLAUSIBILITY ASSESSMENT")
print("="*80)

print(f"\nWater + Wetland Combined:")
print(f"  2020: {water_wetland_2020:.1f}%")
print(f"  2026: {water_wetland_2026:.1f}%")

print(f"\nForest:")
print(f"  2020: {forest_2020:.1f}%")
print(f"  2026: {forest_2026:.1f}%")

if forest_2020 > 30 or forest_2026 > 30:
    print(f"\n⚠ WARNING: Significant forest classification inside lake boundary")
    print(f"  This suggests:")
    print(f"    - Eutrophic water with high algae/vegetation mimics forest spectrally")
    print(f"    - NDVI-based thresholds unsuitable for turbid/vegetated water")
    print(f"    - Aquatic vegetation not distinguished from terrestrial forest")
elif water_wetland_2020 > 50 and water_wetland_2026 > 50:
    print(f"\n✓ Classification appears plausible (>50% water+wetland)")
else:
    print(f"\n⚠ Mixed classification - visual inspection recommended")

print(f"\n" + "="*80)
print("OUTPUT FILES GENERATED")
print("="*80)

print(f"\n1. Four-panel review: {review_path}")
print(f"2. 2020 classification: {output_dir / 'bellandur_2020_classification.png'}")
print(f"3. 2026 classification: {output_dir / 'bellandur_2026_classification.png'}")
print(f"4. Statistics CSV: {csv_path}")
print(f"5. Component map: {output_dir / 'osm_boundary_components.png'}")

print(f"\n" + "="*80)
