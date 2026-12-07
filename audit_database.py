"""Audit alert database for test records and data integrity."""
import sqlite3
from pathlib import Path

db_path = Path("data/alerts/alerts.db")

if not db_path.exists():
    print(f"Database not found at {db_path}")
    exit(1)

conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get all alerts
cursor.execute("SELECT * FROM alerts ORDER BY created_at DESC")
alerts = cursor.fetchall()

print(f"Total alerts in database: {len(alerts)}\n")
print("=" * 80)

for idx, alert in enumerate(alerts, 1):
    print(f"\nAlert #{idx}")
    print(f"  ID: {alert['alert_id']}")
    print(f"  Monitoring Area: {alert['monitoring_area']}")
    print(f"  Change Type: {alert['change_type']}")
    print(f"  Status: {alert['status']}")
    print(f"  Area: {alert['area_ha']} ha ({alert['area_m2']} m²)")
    print(f"  Created: {alert['created_at']}")
    print(f"  Detected: {alert['detected_at']}")
    print(f"  Dates: {alert['source_date_1']} -> {alert['source_date_2']}")
    print(f"  CRS: {alert['crs']}")
    if alert['notes']:
        print(f"  Notes: {alert['notes'][:100]}")
    print("-" * 80)

# Check for obviously test records
print("=" * 80)
print("POTENTIAL TEST RECORDS ANALYSIS")

test_keywords = ['test', 'fake', 'demo', 'example', 'sample']
flagged = []

for alert in alerts:
    area_name = alert['monitoring_area'].lower()
    change_type = (alert['change_type'] or '').lower()
    notes = (alert['notes'] or '').lower()
    
    for keyword in test_keywords:
        if keyword in area_name or keyword in change_type or keyword in notes:
            flagged.append({
                'id': alert['alert_id'],
                'area': alert['monitoring_area'],
                'type': alert['change_type'],
                'reason': f"Contains '{keyword}' in area/type/notes"
            })
            break

if flagged:
    print(f"\nFound {len(flagged)} potentially test-related records:")
    for record in flagged:
        print(f"\n  ID: {record['id'][:16]}...")
        print(f"  Area: {record['area']}")
        print(f"  Type: {record['type']}")
        print(f"  Reason: {record['reason']}")
else:
    print("\nNo obvious test records detected based on keywords")

conn.close()
