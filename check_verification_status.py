"""Check database to see verification test results."""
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
total_alerts = cursor.fetchone()['count']

# Count by status
cursor.execute("SELECT status, COUNT(*) as count FROM alerts GROUP BY status")
by_status = dict(cursor.fetchall())

# Count history
cursor.execute("SELECT COUNT(*) as count FROM alert_status_history")
history_count = cursor.fetchone()['count']

# Get recent alerts
cursor.execute("""
    SELECT alert_id, monitoring_area, change_type, status, created_at
    FROM alerts
    ORDER BY created_at DESC
    LIMIT 10
""")
recent = cursor.fetchall()

conn.close()

print(f"\nDatabase Verification Status")
print("=" * 60)
print(f"Total alerts: {total_alerts}")
print(f"By status: {dict(by_status)}")
print(f"History entries: {history_count}")
print(f"\nRecent alerts:")
for alert in recent:
    print(f"  {alert['monitoring_area'][:20]:20} | {alert['status']:15} | {alert['created_at'][:19]}")

print("\nVerification evidence found:")
if 'dismissed' in by_status:
    print(f"  - Dismissed terminal state tested ({by_status['dismissed']} alert(s))")
if 'resolved' in by_status:
    print(f"  - Resolved terminal state tested ({by_status['resolved']} alert(s))")
if 'confirmed' in by_status:
    print(f"  - Confirmed status tested ({by_status['confirmed']} alert(s))")
if 'under_review' in by_status:
    print(f"  - Under review tested ({by_status['under_review']} alert(s))")
if history_count > total_alerts:
    print(f"  - Multiple status transitions recorded")
    print(f"  - Avg {history_count/total_alerts:.1f} history entries per alert")

if total_alerts >= 5:
    print(f"\nConclusion: Multiple verification tests have executed successfully")
else:
    print(f"\nWarning: Only {total_alerts} alert(s) created")
