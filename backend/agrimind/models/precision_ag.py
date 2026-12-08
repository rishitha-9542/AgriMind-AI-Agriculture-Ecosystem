"""Phase 6 Precision Agriculture Geospatial Management Zones & Variable-Rate Prescription ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class PlotGeoZone(TimestampMixin, db.Model):
    """GeoJSON spatial management sub-zone inside a FarmPlot with vegetation & moisture telemetry."""

    __tablename__ = "plot_geo_zones"
    __table_args__ = (
        db.UniqueConstraint("plot_id", "zone_code", name="uq_plot_geo_zone_code"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    zone_code = db.Column(db.String(40), nullable=False)
    zone_name = db.Column(db.String(120), nullable=False)
    zone_class = db.Column(db.String(30), nullable=False, default="moderate_vigor", index=True)
    area_acres = db.Column(db.Numeric(8, 3), nullable=False)
    centroid_lat = db.Column(db.Numeric(9, 6), nullable=True)
    centroid_lng = db.Column(db.Numeric(9, 6), nullable=True)
    geojson_polygon_json = db.Column(db.JSON, nullable=False)
    ndvi_score = db.Column(db.Numeric(5, 3), nullable=False, default=0.55)
    ndwi_score = db.Column(db.Numeric(5, 3), nullable=False, default=0.15)
    moisture_index = db.Column(db.Numeric(5, 2), nullable=False, default=45.0)
    slope_pct = db.Column(db.Numeric(5, 2), nullable=False, default=1.5)
    notes = db.Column(db.String(300), nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    prescriptions = db.relationship(
        "VariableRatePrescription",
        back_populates="zone",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_id": self.plot_id,
            "plot_name": self.plot.name if self.plot else None,
            "created_by_id": self.created_by_id,
            "zone_code": self.zone_code,
            "zone_name": self.zone_name,
            "zone_class": self.zone_class,
            "area_acres": float(self.area_acres),
            "centroid_lat": float(self.centroid_lat) if self.centroid_lat is not None else None,
            "centroid_lng": float(self.centroid_lng) if self.centroid_lng is not None else None,
            "geojson_polygon": self.geojson_polygon_json,
            "ndvi_score": float(self.ndvi_score),
            "ndwi_score": float(self.ndwi_score),
            "moisture_index": float(self.moisture_index),
            "slope_pct": float(self.slope_pct),
            "notes": self.notes,
            "prescriptions_count": self.prescriptions.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class VariableRatePrescription(TimestampMixin, db.Model):
    """Spatially targeted Variable-Rate Application (VRA) input dosage plan for a zone."""

    __tablename__ = "variable_rate_prescriptions"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_id = db.Column(
        BIGINT_PK, db.ForeignKey("plot_geo_zones.id", ondelete="CASCADE"), nullable=False, index=True
    )
    soil_test_id = db.Column(BIGINT_PK, db.ForeignKey("soil_tests.id", ondelete="SET NULL"), nullable=True)
    fertilizer_item_id = db.Column(
        BIGINT_PK, db.ForeignKey("fertilizer_inventory_items.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id = db.Column(
        BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    input_category = db.Column(db.String(40), nullable=False, index=True)
    target_rate_per_acre = db.Column(db.Numeric(10, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False, default="kg")
    total_quantity_required = db.Column(db.Numeric(12, 2), nullable=False)
    estimated_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    status = db.Column(db.String(20), nullable=False, default="draft", index=True)
    rationale = db.Column(db.String(300), nullable=False)
    applied_at = db.Column(db.DateTime, nullable=True)

    farm = db.relationship("Farm")
    plot = db.relationship("FarmPlot")
    zone = db.relationship("PlotGeoZone", back_populates="prescriptions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "zone_id": self.zone_id,
            "zone_name": self.zone.zone_name if self.zone else None,
            "zone_code": self.zone.zone_code if self.zone else None,
            "soil_test_id": self.soil_test_id,
            "fertilizer_item_id": self.fertilizer_item_id,
            "created_by_id": self.created_by_id,
            "input_category": self.input_category,
            "target_rate_per_acre": float(self.target_rate_per_acre),
            "unit": self.unit,
            "total_quantity_required": float(self.total_quantity_required),
            "estimated_cost": float(self.estimated_cost),
            "status": self.status,
            "rationale": self.rationale,
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PrecisionApplicationLog(TimestampMixin, db.Model):
    """Closed-loop as-applied telemetry log for a spatially targeted VRA prescription."""

    __tablename__ = "precision_application_logs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    prescription_id = db.Column(
        BIGINT_PK, db.ForeignKey("variable_rate_prescriptions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_id = db.Column(BIGINT_PK, db.ForeignKey("plot_geo_zones.id", ondelete="CASCADE"), nullable=False, index=True)
    applied_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    planned_quantity = db.Column(db.Numeric(12, 2), nullable=False)
    actual_quantity = db.Column(db.Numeric(12, 2), nullable=False)
    variance_pct = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    applicator_speed_kmh = db.Column(db.Numeric(5, 2), nullable=False, default=6.5)
    swath_accuracy_m = db.Column(db.Numeric(5, 2), nullable=False, default=0.4)
    gps_track_status = db.Column(db.String(30), nullable=False, default="verified", index=True)
    applied_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    prescription = db.relationship("VariableRatePrescription", foreign_keys=[prescription_id])
    zone = db.relationship("PlotGeoZone", foreign_keys=[zone_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prescription_id": self.prescription_id,
            "farm_id": self.farm_id,
            "plot_id": self.plot_id,
            "zone_id": self.zone_id,
            "zone_code": self.zone.zone_code if self.zone else None,
            "planned_quantity": float(self.planned_quantity),
            "actual_quantity": float(self.actual_quantity),
            "variance_pct": float(self.variance_pct),
            "applicator_speed_kmh": float(self.applicator_speed_kmh),
            "swath_accuracy_m": float(self.swath_accuracy_m),
            "gps_track_status": self.gps_track_status,
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
        }
