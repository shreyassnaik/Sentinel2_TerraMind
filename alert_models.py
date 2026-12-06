"""Data models for the alert and investigation system.

Defines Pydantic models for request validation, response serialization,
and alert status management.
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator


class AlertStatus(str, Enum):
    """Alert review statuses with defined workflow."""
    NEW = "new"
    UNDER_REVIEW = "under_review"
    CONFIRMED = "confirmed"
    DISMISSED = "dismissed"
    RESOLVED = "resolved"


class ChangeType(str, Enum):
    """Types of detected changes (from actual pipeline)."""
    TO_BUILT_UP = "To_Built-up"  # Actual value from three_zone_monitoring.py
    # Add more as detection pipeline expands


# Status transition rules
VALID_STATUS_TRANSITIONS = {
    AlertStatus.NEW: [AlertStatus.UNDER_REVIEW, AlertStatus.DISMISSED],
    AlertStatus.UNDER_REVIEW: [AlertStatus.CONFIRMED, AlertStatus.DISMISSED, AlertStatus.RESOLVED],
    AlertStatus.CONFIRMED: [AlertStatus.RESOLVED],
    AlertStatus.DISMISSED: [],  # Terminal state
    AlertStatus.RESOLVED: []   # Terminal state
}


def is_valid_status_transition(current: AlertStatus, new: AlertStatus) -> bool:
    """Check if status transition is allowed."""
    return new in VALID_STATUS_TRANSITIONS.get(current, [])


# Request Models

class AlertCreateRequest(BaseModel):
    """Request to create a new alert from detected candidate."""
    monitoring_area: str = Field(..., description="Name of monitoring area (e.g., 'Bellandur Lake')")
    boundary_source: Optional[str] = Field(None, description="Boundary data source (e.g., 'OpenStreetMap')")
    boundary_id: Optional[str] = Field(None, description="Boundary identifier (e.g., 'relation/19751547')")
    change_type: str = Field(..., description="Type of detected change")
    geometry: Dict[str, Any] = Field(..., description="GeoJSON geometry object")
    area_m2: float = Field(..., gt=0, description="Area in square meters")
    area_ha: float = Field(..., gt=0, description="Area in hectares")
    crs: str = Field(..., description="Coordinate reference system (e.g., 'EPSG:32643')")
    source_date_1: str = Field(..., description="First observation date (ISO format)")
    source_date_2: str = Field(..., description="Second observation date (ISO format)")
    source_files: Optional[List[str]] = Field(None, description="Paths to source classification files")
    detection_config: Optional[Dict[str, Any]] = Field(None, description="Detection parameters used")
    comparison_id: Optional[str] = Field(None, description="Stable identifier for this comparison")
    candidate_key: Optional[str] = Field(None, description="Unique key for this candidate")
    
    @validator('geometry')
    def validate_geometry(cls, v):
        """Validate GeoJSON geometry structure."""
        if not isinstance(v, dict):
            raise ValueError("Geometry must be a GeoJSON object")
        if 'type' not in v or 'coordinates' not in v:
            raise ValueError("Geometry must have 'type' and 'coordinates'")
        valid_types = ['Point', 'LineString', 'Polygon', 'MultiPoint', 'MultiLineString', 'MultiPolygon']
        if v['type'] not in valid_types:
            raise ValueError(f"Invalid geometry type: {v['type']}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "monitoring_area": "Bellandur Lake",
                "boundary_source": "OpenStreetMap",
                "boundary_id": "relation/19751547",
                "change_type": "To_Built-up",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[788529.82, 1432495.47], [788559.82, 1432495.47], [788559.82, 1432375.47], [788529.82, 1432375.47], [788529.82, 1432495.47]]]
                },
                "area_m2": 10800.0,
                "area_ha": 1.08,
                "crs": "EPSG:32643",
                "source_date_1": "2020-04-13",
                "source_date_2": "2026-11-23",
                "source_files": ["outputs/land_cover_2020_improved.tif", "outputs/land_cover_2026_improved.tif"],
                "detection_config": {"buffer_distance_m": 100.0, "min_area_ha": 0.01}
            }
        }


class AlertStatusUpdateRequest(BaseModel):
    """Request to update alert review status."""
    new_status: AlertStatus = Field(..., description="New status to set")
    notes: Optional[str] = Field(None, description="Investigation notes for this status change")
    changed_by: Optional[str] = Field("api", description="User or system making the change")


class AlertNoteRequest(BaseModel):
    """Request to add investigation note."""
    note: str = Field(..., min_length=1, description="Investigation note text")
    author: Optional[str] = Field("api", description="Note author")


# Response Models

class AlertSummary(BaseModel):
    """Summary of an alert for list responses."""
    alert_id: str
    monitoring_area: str
    change_type: str
    area_ha: float
    status: AlertStatus
    detected_at: str
    created_at: str
    updated_at: str


class AlertDetail(BaseModel):
    """Full alert details."""
    alert_id: str
    monitoring_area: str
    boundary_source: Optional[str]
    boundary_id: Optional[str]
    change_type: str
    geometry: Dict[str, Any]
    area_m2: float
    area_ha: float
    centroid_x: Optional[float]
    centroid_y: Optional[float]
    crs: str
    source_date_1: str
    source_date_2: str
    source_files: Optional[str]  # JSON string
    detection_config: Optional[str]  # JSON string
    comparison_id: Optional[str]
    candidate_key: Optional[str]
    detected_at: str
    status: AlertStatus
    created_at: str
    updated_at: str
    notes: Optional[str]


class AlertCreateResponse(BaseModel):
    """Response after creating an alert."""
    alert_id: str
    status: AlertStatus
    created_at: str
    message: str


class AlertListResponse(BaseModel):
    """Response for alert list endpoint."""
    count: int
    alerts: List[AlertSummary]


class AlertStatusHistory(BaseModel):
    """Single status change record."""
    history_id: int
    alert_id: str
    old_status: Optional[str]
    new_status: str
    changed_at: str
    changed_by: Optional[str]
    notes: Optional[str]


class AlertHistoryResponse(BaseModel):
    """Response for alert history endpoint."""
    alert_id: str
    history: List[AlertStatusHistory]


class AlertStatusUpdateResponse(BaseModel):
    """Response after status update."""
    alert_id: str
    old_status: str
    new_status: str
    updated_at: str
    message: str


class AlertNoteResponse(BaseModel):
    """Response after adding note."""
    alert_id: str
    note_added: str
    added_at: str
    message: str
