"""Phase 8 Satellite & Drone Remote Sensing ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class SatellitePassRecord(TimestampMixin, db.Model):
    """Multispectral satellite overpass metadata and radiometric quality record."""

    __tablename__ = "satellite_pass_records"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    provider = db.Column(db.String(50), nullable=False, default="Sentinel-2-L2A", index=True)
    tile_id = db.Column(db.String(60), nullable=False, index=True)
    captured_at = db.Column(db.DateTime, nullable=False, index=True)
    cloud_cover_pct = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    sun_elevation_deg = db.Column(db.Numeric(5, 2), nullable=False, default=52.0)
    spatial_resolution_m = db.Column(db.Numeric(6, 2), nullable=False, default=10.0)
    qa_status = db.Column(db.String(30), nullable=False, default="usable", index=True)
    bands_meta_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    recorded_by = db.relationship("User", foreign_keys=[recorded_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "provider": self.provider,
            "tile_id": self.tile_id,
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
            "cloud_cover_pct": float(self.cloud_cover_pct),
            "sun_elevation_deg": float(self.sun_elevation_deg),
            "spatial_resolution_m": float(self.spatial_resolution_m),
            "qa_status": self.qa_status,
            "bands_meta": self.bands_meta_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PlotVegetationIndex(TimestampMixin, db.Model):
    """Plot-level computed spectral vegetation indices and stress classification."""

    __tablename__ = "plot_vegetation_indices"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    pass_id = db.Column(
        BIGINT_PK, db.ForeignKey("satellite_pass_records.id", ondelete="SET NULL"), nullable=True, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    days_after_sowing = db.Column(db.Integer, nullable=False, default=30)
    ndvi_mean = db.Column(db.Numeric(6, 4), nullable=False)
    ndre_mean = db.Column(db.Numeric(6, 4), nullable=False)
    evi_mean = db.Column(db.Numeric(6, 4), nullable=False)
    ndwi_mean = db.Column(db.Numeric(6, 4), nullable=False)
    ndvi_std = db.Column(db.Numeric(6, 4), nullable=False, default=0.0)
    valid_pixel_pct = db.Column(db.Numeric(5, 2), nullable=False, default=100.0)
    dominant_vigor_class = db.Column(db.String(45), nullable=False, index=True)
    stress_hotspots_json = db.Column(db.JSON, nullable=False, default=list)
    vigor_distribution_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])
    sat_pass = db.relationship("SatellitePassRecord", foreign_keys=[pass_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "pass_id": self.pass_id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "days_after_sowing": self.days_after_sowing,
            "ndvi_mean": float(self.ndvi_mean),
            "ndre_mean": float(self.ndre_mean),
            "evi_mean": float(self.evi_mean),
            "ndwi_mean": float(self.ndwi_mean),
            "ndvi_std": float(self.ndvi_std),
            "valid_pixel_pct": float(self.valid_pixel_pct),
            "dominant_vigor_class": self.dominant_vigor_class,
            "stress_hotspots": self.stress_hotspots_json or [],
            "vigor_distribution": self.vigor_distribution_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DroneFlightPlan(TimestampMixin, db.Model):
    """Autonomous UAV photogrammetry / multispectral / spot-spray mission plan."""

    __tablename__ = "drone_flight_plans"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    mission_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    mission_type = db.Column(db.String(40), nullable=False, default="multispectral_survey")
    altitude_m = db.Column(db.Numeric(6, 2), nullable=False, default=45.0)
    swath_width_m = db.Column(db.Numeric(6, 2), nullable=False, default=18.0)
    overlap_pct = db.Column(db.Numeric(5, 2), nullable=False, default=75.0)
    cruise_speed_ms = db.Column(db.Numeric(5, 2), nullable=False, default=6.5)
    estimated_flight_minutes = db.Column(db.Numeric(7, 2), nullable=False)
    battery_packs_required = db.Column(db.Integer, nullable=False, default=1)
    scheduled_date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="planned", index=True)
    waypoints_summary_json = db.Column(db.JSON, nullable=False, default=dict)

    farm = db.relationship("Farm", foreign_keys=[farm_id])
    plot = db.relationship("FarmPlot", foreign_keys=[plot_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "mission_code": self.mission_code,
            "mission_type": self.mission_type,
            "altitude_m": float(self.altitude_m),
            "swath_width_m": float(self.swath_width_m),
            "overlap_pct": float(self.overlap_pct),
            "cruise_speed_ms": float(self.cruise_speed_ms),
            "estimated_flight_minutes": float(self.estimated_flight_minutes),
            "battery_packs_required": self.battery_packs_required,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "status": self.status,
            "waypoints_summary": self.waypoints_summary_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
