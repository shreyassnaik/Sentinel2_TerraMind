"""Database operations for alert and investigation system.

Uses SQLite with standard library sqlite3 for persistence.
Manages alert records, status history, and duplicate prevention.
"""
import sqlite3
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from contextlib import contextmanager

from alert_models import AlertStatus, is_valid_status_transition


# Default database location in project data directory
DEFAULT_DB_PATH = Path("data/alerts/alerts.db")


class AlertDatabase:
    """Alert database manager using SQLite."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file. If None, uses default location.
        """
        self.db_path = db_path or DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Return rows as dict-like objects
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _initialize_schema(self):
        """Create database schema if it doesn't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Alerts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    alert_id TEXT PRIMARY KEY,
                    monitoring_area TEXT NOT NULL,
                    boundary_source TEXT,
                    boundary_id TEXT,
                    change_type TEXT NOT NULL,
                    geometry TEXT NOT NULL,
                    area_m2 REAL NOT NULL,
                    area_ha REAL NOT NULL,
                    centroid_x REAL,
                    centroid_y REAL,
                    crs TEXT NOT NULL,
                    source_date_1 TEXT NOT NULL,
                    source_date_2 TEXT NOT NULL,
                    source_files TEXT,
                    detection_config TEXT,
                    comparison_id TEXT,
                    candidate_key TEXT,
                    detected_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'new',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    notes TEXT,
                    CHECK (status IN ('new', 'under_review', 'confirmed', 'dismissed', 'resolved'))
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_monitoring_area ON alerts(monitoring_area)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_detected_at ON alerts(detected_at)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_change_type ON alerts(change_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_candidate_key ON alerts(candidate_key)")
            
            # Unique constraint for duplicate prevention
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_alerts_unique_candidate 
                ON alerts(candidate_key) 
                WHERE candidate_key IS NOT NULL
            """)
            
            # Status history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alert_status_history (
                    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT NOT NULL,
                    old_status TEXT,
                    new_status TEXT NOT NULL,
                    changed_at TEXT NOT NULL,
                    changed_by TEXT,
                    notes TEXT,
                    FOREIGN KEY (alert_id) REFERENCES alerts(alert_id) ON DELETE CASCADE
                )
            """)
            
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_history_alert_id ON alert_status_history(alert_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_history_changed_at ON alert_status_history(changed_at)")
            
            conn.commit()
    
    @staticmethod
    def generate_candidate_key(
        monitoring_area: str,
        source_date_1: str,
        source_date_2: str,
        change_type: str,
        geometry: Dict[str, Any]
    ) -> str:
        """Generate deterministic key for candidate identification.
        
        Uses monitoring area, dates, change type, and geometry centroid
        to create a stable identifier for duplicate detection.
        """
        # Extract centroid coordinates (simplified - use first point for consistent key)
        coords_str = ""
        if geometry.get('type') == 'Polygon' and geometry.get('coordinates'):
            coords = geometry['coordinates'][0]
            if coords:
                # Use first coordinate as representative point
                coords_str = f"{coords[0][0]:.2f},{coords[0][1]:.2f}"
        
        # Create stable key
        key_components = [
            monitoring_area,
            source_date_1,
            source_date_2,
            change_type,
            coords_str
        ]
        key_string = "|".join(key_components)
        
        # Hash for consistent length
        return hashlib.sha256(key_string.encode()).hexdigest()[:32]
    
    @staticmethod
    def _calculate_centroid(geometry: Dict[str, Any]) -> Tuple[Optional[float], Optional[float]]:
        """Calculate simple centroid from geometry (approximate)."""
        try:
            if geometry.get('type') == 'Polygon':
                coords = geometry['coordinates'][0]
                if coords:
                    xs = [c[0] for c in coords]
                    ys = [c[1] for c in coords]
                    return sum(xs) / len(xs), sum(ys) / len(ys)
        except Exception:
            pass
        return None, None
    
    def create_alert(self, alert_data: Dict[str, Any]) -> Tuple[str, bool]:
        """Create a new alert record.
        
        Args:
            alert_data: Alert data dictionary
            
        Returns:
            Tuple of (alert_id, is_new) where is_new is False if duplicate was found
            
        Raises:
            sqlite3.IntegrityError: If duplicate candidate_key exists
        """
        import uuid
        
        alert_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        # Generate candidate key if not provided
        candidate_key = alert_data.get('candidate_key')
        if not candidate_key:
            candidate_key = self.generate_candidate_key(
                alert_data['monitoring_area'],
                alert_data['source_date_1'],
                alert_data['source_date_2'],
                alert_data['change_type'],
                alert_data['geometry']
            )
        
        # Check for duplicate
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if candidate already exists (not dismissed)
            cursor.execute("""
                SELECT alert_id, status FROM alerts 
                WHERE candidate_key = ? AND status != 'dismissed'
            """, (candidate_key,))
            existing = cursor.fetchone()
            
            if existing:
                # Return existing alert ID, mark as not new
                return existing['alert_id'], False
            
            # Calculate centroid
            centroid_x, centroid_y = self._calculate_centroid(alert_data['geometry'])
            
            # Insert alert
            cursor.execute("""
                INSERT INTO alerts (
                    alert_id, monitoring_area, boundary_source, boundary_id,
                    change_type, geometry, area_m2, area_ha, centroid_x, centroid_y,
                    crs, source_date_1, source_date_2, source_files, detection_config,
                    comparison_id, candidate_key, detected_at, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert_id,
                alert_data['monitoring_area'],
                alert_data.get('boundary_source'),
                alert_data.get('boundary_id'),
                alert_data['change_type'],
                json.dumps(alert_data['geometry']),
                alert_data['area_m2'],
                alert_data['area_ha'],
                centroid_x,
                centroid_y,
                alert_data['crs'],
                alert_data['source_date_1'],
                alert_data['source_date_2'],
                json.dumps(alert_data.get('source_files')) if alert_data.get('source_files') else None,
                json.dumps(alert_data.get('detection_config')) if alert_data.get('detection_config') else None,
                alert_data.get('comparison_id'),
                candidate_key,
                now,
                'new',
                now,
                now
            ))
            
            # Record initial status in history
            cursor.execute("""
                INSERT INTO alert_status_history (
                    alert_id, old_status, new_status, changed_at, changed_by, notes
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (alert_id, None, 'new', now, 'system', 'Alert created from detected candidate'))
            
            conn.commit()
            
            return alert_id, True
    
    def get_alert(self, alert_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve alert by ID.
        
        Returns:
            Alert dict or None if not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts WHERE alert_id = ?", (alert_id,))
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
    
    def list_alerts(
        self,
        status: Optional[str] = None,
        change_type: Optional[str] = None,
        monitoring_area: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List alerts with optional filtering.
        
        Args:
            status: Filter by status
            change_type: Filter by change type
            monitoring_area: Filter by monitoring area
            date_from: Filter by detection date (ISO format)
            date_to: Filter by detection date (ISO format)
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of alert dictionaries
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = "SELECT * FROM alerts WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status)
            
            if change_type:
                query += " AND change_type = ?"
                params.append(change_type)
            
            if monitoring_area:
                query += " AND monitoring_area LIKE ?"
                params.append(f"%{monitoring_area}%")
            
            if date_from:
                query += " AND detected_at >= ?"
                params.append(date_from)
            
            if date_to:
                query += " AND detected_at <= ?"
                params.append(date_to)
            
            query += " ORDER BY detected_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [dict(row) for row in rows]
    
    def update_status(
        self,
        alert_id: str,
        new_status: str,
        notes: Optional[str] = None,
        changed_by: str = 'api'
    ) -> bool:
        """Update alert status with validation.
        
        Args:
            alert_id: Alert identifier
            new_status: New status to set
            notes: Optional notes for this status change
            changed_by: User or system making the change
            
        Returns:
            True if updated, False if not found or invalid transition
            
        Raises:
            ValueError: If status transition is invalid
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get current alert
            cursor.execute("SELECT status FROM alerts WHERE alert_id = ?", (alert_id,))
            row = cursor.fetchone()
            
            if not row:
                return False
            
            current_status = AlertStatus(row['status'])
            new_status_enum = AlertStatus(new_status)
            
            # Validate transition
            if not is_valid_status_transition(current_status, new_status_enum):
                valid_transitions = [s.value for s in VALID_STATUS_TRANSITIONS.get(current_status, [])]
                raise ValueError(
                    f"Invalid status transition from '{current_status.value}' to '{new_status}'. "
                    f"Valid transitions: {valid_transitions}"
                )
            
            # Update alert
            now = datetime.utcnow().isoformat()
            cursor.execute("""
                UPDATE alerts 
                SET status = ?, updated_at = ?
                WHERE alert_id = ?
            """, (new_status, now, alert_id))
            
            # Record in history
            cursor.execute("""
                INSERT INTO alert_status_history (
                    alert_id, old_status, new_status, changed_at, changed_by, notes
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (alert_id, current_status.value, new_status, now, changed_by, notes))
            
            conn.commit()
            return True
    
    def add_note(self, alert_id: str, note: str, author: str = 'api') -> bool:
        """Add investigation note to alert.
        
        Args:
            alert_id: Alert identifier
            note: Note text
            author: Note author
            
        Returns:
            True if added, False if alert not found
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Check alert exists
            cursor.execute("SELECT alert_id, notes FROM alerts WHERE alert_id = ?", (alert_id,))
            row = cursor.fetchone()
            
            if not row:
                return False
            
            # Append note with timestamp and author
            now = datetime.utcnow().isoformat()
            existing_notes = row['notes'] or ""
            new_note_entry = f"\n[{now}] ({author}): {note}"
            updated_notes = existing_notes + new_note_entry
            
            # Update alert
            cursor.execute("""
                UPDATE alerts 
                SET notes = ?, updated_at = ?
                WHERE alert_id = ?
            """, (updated_notes, now, alert_id))
            
            conn.commit()
            return True
    
    def get_history(self, alert_id: str) -> List[Dict[str, Any]]:
        """Get status change history for an alert.
        
        Args:
            alert_id: Alert identifier
            
        Returns:
            List of history records ordered by time
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM alert_status_history 
                WHERE alert_id = ? 
                ORDER BY changed_at ASC
            """, (alert_id,))
            rows = cursor.fetchall()
            
            return [dict(row) for row in rows]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get alert statistics summary.
        
        Returns:
            Dictionary with counts by status, change type, etc.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Count by status
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM alerts 
                GROUP BY status
            """)
            status_counts = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # Count by change type
            cursor.execute("""
                SELECT change_type, COUNT(*) as count 
                FROM alerts 
                GROUP BY change_type
            """)
            change_type_counts = {row['change_type']: row['count'] for row in cursor.fetchall()}
            
            # Total area affected
            cursor.execute("SELECT SUM(area_ha) as total_area FROM alerts WHERE status != 'dismissed'")
            total_area = cursor.fetchone()['total_area'] or 0.0
            
            # Total count
            cursor.execute("SELECT COUNT(*) as total FROM alerts")
            total_count = cursor.fetchone()['total']
            
            return {
                'total_alerts': total_count,
                'by_status': status_counts,
                'by_change_type': change_type_counts,
                'total_affected_area_ha': total_area
            }
