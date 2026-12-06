"""Check alert database contents."""
import sqlite3
from pathlib import Path

db_path = Path("data/alerts/alerts.db")

if not db_path.exists():
    print("Database not found!")
    exit(1)

conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Count alerts
cursor.execute("SELECT COUNT(*) as count FROM alerts")
count = cursor.fetchone()['count']
print(f"\nTotal alerts in database: {count}")

# Get alert details
cursor.execute("""
    SELECT alert_id, monitoring_area, change_type, area_ha, status, 
           detected_at, created_at 
    FROM alerts
""")

print("\nAlert Records:")
print("-" * 100)
for row in cursor.fetchall():
    print(f"ID: {row['alert_id']}")
    print(f"  Area: {row['monitoring_area']}, Change: {row['change_type']}, Size: {row['area_ha']} ha")
    print(f"  Status: {row['status']}")
    print(f"  Detected: {row['detected_at']}")
    print()

# Count status history
cursor.execute("SELECT COUNT(*) as count FROM alert_status_history")
history_count = cursor.fetchone()['count']
print(f"Total status history entries: {history_count}")

# Get recent history
cursor.execute("""
    SELECT alert_id, old_status, new_status, changed_at, notes
    FROM alert_status_history
    ORDER BY changed_at DESC
    LIMIT 10
""")

print("\nRecent Status Changes:")
print("-" * 100)
for row in cursor.fetchall():
    old = row['old_status'] or 'None'
    print(f"{old} -> {row['new_status']} at {row['changed_at']}")
    if row['notes']:
        print(f"  Note: {row['notes']}")

conn.close()
print("\nDatabase check complete")
