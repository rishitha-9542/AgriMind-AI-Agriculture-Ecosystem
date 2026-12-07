"""Farm, Plot, and Plot History ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin, utcnow


class Farm(TimestampMixin, db.Model):
    """Agricultural farm owned by a farmer and optionally assigned to a field officer."""

    __tablename__ = "farms"
    __table_args__ = (
        db.UniqueConstraint("owner_id", "name", name="uq_farms_owner_name"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    owner_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_officer_id = db.Column(
        BIGINT_PK,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name = db.Column(db.String(150), nullable=False)
    farm_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    location_address = db.Column(db.String(255), nullable=True)
    village_or_city = db.Column(db.String(100), nullable=True)
    district = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False, index=True)
    country = db.Column(db.String(100), nullable=False, default="India")
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    total_area_acres = db.Column(db.Numeric(10, 2), nullable=False)
    primary_water_source = db.Column(db.String(80), nullable=True)
    ownership_type = db.Column(db.String(40), nullable=False, default="owned")
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)

    owner = db.relationship("User", foreign_keys=[owner_id], back_populates="owned_farms")
    assigned_officer = db.relationship(
        "User",
        foreign_keys=[assigned_officer_id],
        back_populates="assigned_farms",
    )
    plots = db.relationship("FarmPlot", back_populates="farm", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self, include_plots: bool = False) -> dict:
        plots_count = self.plots.count()
        data = {
            "id": self.id,
            "owner_id": self.owner_id,
            "owner_name": self.owner.full_name if self.owner else None,
            "assigned_officer_id": self.assigned_officer_id,
            "assigned_officer_name": self.assigned_officer.full_name if self.assigned_officer else None,
            "name": self.name,
            "farm_code": self.farm_code,
            "description": self.description,
            "location_address": self.location_address,
            "village_or_city": self.village_or_city,
            "district": self.district,
            "state": self.state,
            "country": self.country,
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "total_area_acres": float(self.total_area_acres),
            "primary_water_source": self.primary_water_source,
            "ownership_type": self.ownership_type,
            "is_active": self.is_active,
            "plots_count": plots_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_plots:
            data["plots"] = [plot.to_dict() for plot in self.plots.order_by(FarmPlot.id.asc()).all()]
        return data


class FarmPlot(TimestampMixin, db.Model):
    """Individual cultivable plot belonging to a Farm."""

    __tablename__ = "farm_plots"
    __table_args__ = (
        db.UniqueConstraint("farm_id", "plot_code", name="uq_farm_plots_farm_code"),
    )

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    plot_code = db.Column(db.String(40), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    length_meters = db.Column(db.Numeric(8, 2), nullable=True)
    width_meters = db.Column(db.Numeric(8, 2), nullable=True)
    area_acres = db.Column(db.Numeric(10, 2), nullable=False)
    soil_type = db.Column(db.String(80), nullable=False, index=True)
    irrigation_type = db.Column(db.String(80), nullable=False, index=True)
    current_crop = db.Column(db.String(100), nullable=True)
    crop_variety = db.Column(db.String(100), nullable=True)
    planting_date = db.Column(db.Date, nullable=True)
    expected_harvest_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(40), nullable=False, default="active", index=True)
    notes = db.Column(db.Text, nullable=True)

    farm = db.relationship("Farm", back_populates="plots")
    history_entries = db.relationship(
        "PlotHistory",
        back_populates="plot",
        cascade="all, delete-orphan",
        order_by="PlotHistory.created_at.desc()",
        lazy="dynamic",
    )

    def to_dict(self, include_history: bool = False) -> dict:
        data = {
            "id": self.id,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "plot_code": self.plot_code,
            "name": self.name,
            "length_meters": float(self.length_meters) if self.length_meters is not None else None,
            "width_meters": float(self.width_meters) if self.width_meters is not None else None,
            "area_acres": float(self.area_acres),
            "soil_type": self.soil_type,
            "irrigation_type": self.irrigation_type,
            "current_crop": self.current_crop,
            "crop_variety": self.crop_variety,
            "planting_date": self.planting_date.isoformat() if self.planting_date else None,
            "expected_harvest_date": self.expected_harvest_date.isoformat() if self.expected_harvest_date else None,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_history:
            data["history"] = [entry.to_dict() for entry in self.history_entries.limit(50).all()]
        return data


class PlotHistory(db.Model):
    """Historical log of plot crop, status, and structural updates."""

    __tablename__ = "plot_histories"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    plot_id = db.Column(BIGINT_PK, db.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False, index=True)
    changed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type = db.Column(db.String(60), nullable=False)
    previous_status = db.Column(db.String(40), nullable=True)
    new_status = db.Column(db.String(40), nullable=True)
    previous_crop = db.Column(db.String(100), nullable=True)
    new_crop = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    plot = db.relationship("FarmPlot", back_populates="history_entries")
    changed_by = db.relationship("User", foreign_keys=[changed_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "plot_id": self.plot_id,
            "changed_by_id": self.changed_by_id,
            "changed_by_name": self.changed_by.full_name if self.changed_by else None,
            "event_type": self.event_type,
            "previous_status": self.previous_status,
            "new_status": self.new_status,
            "previous_crop": self.previous_crop,
            "new_crop": self.new_crop,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
