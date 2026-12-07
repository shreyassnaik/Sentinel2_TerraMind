"""Inspect alert database for test records."""
from alert_database import AlertDatabase

db = AlertDatabase()
alerts = db.list_alerts()

print(f"Total alerts in database: {len(alerts)}\n")

for alert in alerts:
    print(f"ID: {alert['alert_id'][:12]}...")
    print(f"  Area: {alert['monitoring_area']}")
    print(f"  Type: {alert['change_type']}")
    print(f"  Status: {alert['status']}")
    print(f"  Size: {alert['area_ha']} ha")
    print(f"  Created: {alert['created_at']}")
    print()
